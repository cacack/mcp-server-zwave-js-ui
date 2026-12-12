"""The boundary between read-only code and code that changes devices.

Code that changes Z-Wave devices or the network lives only in `commands.py`
(the MCP tools) and `commands_client.py` (the actions). Everything else only
reads. These tests check that by reading the source, not by trusting a list
someone has to remember to update:

- every tool `commands.py` defines is in `MUTATING_TOOLS`, which read-only
  mode removes, and no other module defines a tool listed there;
- read-only modules call only the library methods on `READ_ONLY_CALLS`, so a
  new device-changing call outside the commands modules fails here;
- only `commands.py` imports `commands_client`, and read-only modules use
  `commands` for nothing but `MUTATING_TOOLS`.

This file, `commands.py` and `commands_client.py` are human-merge paths for
the hive: changes to them always need a person to merge. Adding a library
call to `READ_ONLY_CALLS` is a claim that it only reads; check it.
"""

from __future__ import annotations

import ast
from pathlib import Path

from zwave_js_ui_mcp import commands

PKG = Path(__file__).resolve().parents[1] / "src" / "zwave_js_ui_mcp"
COMMAND_MODULES = {"commands.py", "commands_client.py"}

# Library methods read-only modules may call. Everything else the library
# offers with the async_ prefix, or a raw send_command, is off limits there.
READ_ONLY_CALLS = frozenset(
    {
        "async_get_association_groups",
        "async_get_associations",
        "async_is_firmware_update_in_progress",
        "async_start_listening_logs",
        "async_stop_listening_logs",
    }
)


def _tree(name: str) -> ast.Module:
    return ast.parse((PKG / name).read_text(), filename=name)


def _read_only_modules() -> list[str]:
    """Every module in the package, subpackages included, except the two
    command modules."""
    return sorted(
        str(p.relative_to(PKG))
        for p in PKG.rglob("*.py")
        if str(p.relative_to(PKG)) not in COMMAND_MODULES
    )


def _tool_names(tree: ast.Module) -> set[str]:
    """Functions decorated with `@mcp.tool(...)`."""
    names = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for dec in node.decorator_list:
            target = dec.func if isinstance(dec, ast.Call) else dec
            if isinstance(target, ast.Attribute) and target.attr == "tool":
                names.add(node.name)
    return names


DYNAMIC_ATTR = frozenset({"getattr", "setattr", "delattr"})
DYNAMIC_CODE = frozenset({"eval", "exec", "compile", "__import__"})


def _attributes(tree: ast.Module) -> set[str]:
    """Attribute names used, including literal names passed to getattr."""
    names = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute)}
    for n in ast.walk(tree):
        if (
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Name)
            and n.func.id in DYNAMIC_ATTR
            and len(n.args) > 1
            and isinstance(n.args[1], ast.Constant)
            and isinstance(n.args[1].value, str)
        ):
            names.add(n.args[1].value)
    return names


def _imported_modules(tree: ast.Module) -> set[str]:
    found = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.rsplit(".", 1)[-1] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                found.add(node.module.rsplit(".", 1)[-1])
            found.update(alias.name for alias in node.names)
    return found


def test_commands_tools_are_exactly_the_mutating_tools():
    assert _tool_names(_tree("commands.py")) == set(commands.MUTATING_TOOLS)


def test_no_read_only_module_defines_a_mutating_tool():
    for name in _read_only_modules():
        overlap = _tool_names(_tree(name)) & commands.MUTATING_TOOLS
        assert not overlap, f"{name} defines mutating tools {sorted(overlap)}"


def test_read_only_modules_call_only_read_methods():
    for name in _read_only_modules():
        attrs = _attributes(_tree(name))
        library = {a for a in attrs if a.startswith("async_")}
        unexpected = sorted(library - READ_ONLY_CALLS)
        assert not unexpected, (
            f"{name} calls {unexpected}; device-changing calls belong in "
            "commands_client.py (or, if it only reads, add it to READ_ONLY_CALLS)"
        )
        raw = sorted(a for a in attrs if "send_command" in a)
        assert not raw, f"{name} sends raw commands {raw}"


def test_device_changing_calls_live_in_commands_client():
    calls = {
        a for a in _attributes(_tree("commands_client.py")) if a.startswith("async_")
    }
    assert calls, "commands_client.py makes no library calls"
    assert calls.isdisjoint(READ_ONLY_CALLS)


def test_only_commands_imports_commands_client():
    for name in _read_only_modules():
        assert "commands_client" not in _imported_modules(_tree(name)), (
            f"{name} imports commands_client"
        )


def test_read_only_modules_use_commands_only_for_the_tool_list():
    """A read-only tool calling commands.zwave_set_value(...) would change a
    device without being hidden in read-only mode."""
    for name in _read_only_modules():
        tree = _tree(name)
        for node in ast.walk(tree):
            if (
                isinstance(node, ast.Attribute)
                and isinstance(node.value, ast.Name)
                and node.value.id == "commands"
            ):
                assert node.attr == "MUTATING_TOOLS", (
                    f"{name} uses commands.{node.attr}"
                )
            if isinstance(node, ast.ImportFrom) and (node.module or "").endswith(
                "commands"
            ):
                used = {alias.name for alias in node.names}
                assert used <= {"MUTATING_TOOLS"}, f"{name} imports {sorted(used)}"


def test_read_only_modules_name_attributes_literally():
    """A computed attribute name (getattr(node, "async_set_" + x)) or dynamic
    code would hide a device-changing call from the checks above."""
    for name in _read_only_modules():
        for node in ast.walk(_tree(name)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
                if node.func.id in DYNAMIC_CODE:
                    raise AssertionError(f"{name} uses {node.func.id}()")
                if node.func.id in DYNAMIC_ATTR:
                    arg = node.args[1] if len(node.args) > 1 else None
                    assert isinstance(arg, ast.Constant) and isinstance(
                        arg.value, str
                    ), f"{name} line {node.lineno}: {node.func.id} with a computed name"
        assert "importlib" not in _imported_modules(_tree(name)), (
            f"{name} imports importlib"
        )
