"""MCP server for Z-Wave device management via zwave-js-server.

This module holds the read-only tools (level 1): controller info, node
listing/detail, values, config params, association views, rebuild-routes and
firmware-update status, and bounded log capture. Tools that change devices
(levels 2 and 3) live in `commands.py`, which registers on the same instance.

Setting ZWAVE_JS_READ_ONLY removes those tools (`commands.MUTATING_TOOLS`) from
the registry entirely, so a locked-down server only exposes the read tools.

Not yet implemented: triggering an OTA firmware update. Flashing streams
progress events over minutes, which the per-call connection model can't observe
within one tool call; delivering it needs a persistent-connection design (see
CLAUDE.md). `zwave_firmware_update_status` reports whether one is in progress.
"""

from __future__ import annotations

from zwave_js_ui_mcp import client
from zwave_js_ui_mcp.app import mcp


@mcp.tool()
async def zwave_controller_info() -> dict:
    """Get Z-Wave controller and network summary.

    Returns the controller's home id, type, SDK/API/firmware versions, RF
    region, primary/inclusion state, and node counts. Use this first for a
    quick health snapshot of the mesh. `controller_type` is a
    {"value": int, "label": str} object (label is null for an unmapped code).
    """
    async with client.connected_driver() as driver:
        return client.project_controller(driver)


@mcp.tool()
async def zwave_list_nodes() -> list[dict]:
    """List all Z-Wave nodes with a one-line summary each.

    Each entry has node id, name, location, status (alive/asleep/dead/etc.),
    readiness, listening/routing/sleep capability, security, manufacturer,
    device label, firmware version, and interview stage. Use zwave_node_info
    for full detail on a single node.
    """
    async with client.connected_driver() as driver:
        return [
            client.project_node_summary(node)
            for node in driver.controller.nodes.values()
        ]


@mcp.tool()
async def zwave_node_info(node_id: int) -> dict:
    """Get full detail for a single Z-Wave node.

    Includes device class, supported command classes, endpoint count, security
    class, protocol version, last-seen time, and signal statistics, on top of
    the summary fields. `protocol_version` is a {"value": int, "label": str}
    object (label is null for an unmapped code). Raises ValueError if the node
    id is unknown.

    Args:
        node_id: The Z-Wave node id, e.g. 5
    """
    async with client.connected_driver() as driver:
        return client.project_node_detail(client.get_node(driver, node_id))


@mcp.tool()
async def zwave_node_values(node_id: int) -> list[dict]:
    """List a node's current values (excluding configuration parameters).

    Returns each value's id, command class, endpoint, property, current
    reading, and metadata (label, unit, type, range, states, writeability).
    Configuration parameters are reported separately by zwave_node_config.
    Raises ValueError if the node id is unknown.

    Args:
        node_id: The Z-Wave node id, e.g. 5
    """
    async with client.connected_driver() as driver:
        return client.project_node_values(client.get_node(driver, node_id))


@mcp.tool()
async def zwave_node_config(node_id: int) -> list[dict]:
    """List a node's configuration parameters and their current values.

    Returns each manufacturer-defined parameter with its current value,
    default, allowed range or named states, unit, size, and writeability —
    the device-specific tuning knobs (LED behavior, report intervals, motion
    sensitivity, etc.). Set a parameter with zwave_set_config_parameter.
    Raises ValueError if the node id is unknown.

    Args:
        node_id: The Z-Wave node id, e.g. 5
    """
    async with client.connected_driver() as driver:
        return client.project_node_config(client.get_node(driver, node_id))


@mcp.tool()
async def zwave_rebuild_routes_status() -> dict:
    """Report whether a network-wide route rebuild (heal) is in progress.

    Returns {"is_rebuilding": bool | null} from the controller state. Poll this
    after zwave_begin_rebuilding_routes to track a heal to completion.
    """
    async with client.connected_driver() as driver:
        return client.rebuild_routes_status(driver)


@mcp.tool()
async def zwave_firmware_update_status() -> dict:
    """Report whether an OTA firmware update is currently in progress.

    Returns {"in_progress": bool}. (Triggering an update is not yet supported;
    see the project roadmap.)
    """
    async with client.connected_driver() as driver:
        return await client.firmware_update_status(driver)


@mcp.tool()
async def zwave_association_groups(node_id: int, endpoint: int | None = None) -> dict:
    """List a node's association groups and their capabilities.

    Returns each group id mapped to its max node count, lifeline flag,
    multi-channel flag, and label. Use this to find the group to pass to
    zwave_add_association. Raises ValueError for an unknown node id.

    Args:
        node_id: The source Z-Wave node id, e.g. 5
        endpoint: Optional endpoint index (defaults to the root device)
    """
    async with client.connected_driver() as driver:
        return await client.get_association_groups(driver, node_id, endpoint)


@mcp.tool()
async def zwave_associations(node_id: int, endpoint: int | None = None) -> dict:
    """List a node's current associations, keyed by group id.

    Each group maps to a list of association targets ({node_id, endpoint}).
    Raises ValueError for an unknown node id.

    Args:
        node_id: The source Z-Wave node id, e.g. 5
        endpoint: Optional endpoint index (defaults to the root device)
    """
    async with client.connected_driver() as driver:
        return await client.get_associations(driver, node_id, endpoint)


# --- Log capture: read-only, so it stays available when ZWAVE_JS_READ_ONLY
# is set. ---


@mcp.tool()
async def zwave_capture_logs(
    duration_s: float = client.LOG_DEFAULT_DURATION_S,
    max_entries: int = client.LOG_DEFAULT_MAX_ENTRIES,
    node_id: int | None = None,
    level: str | None = None,
) -> dict:
    """Capture Z-Wave JS server log entries for a short, bounded window.

    Listens to the server's live log stream and returns once `duration_s`
    seconds pass or `max_entries` entries are collected. The server keeps no
    history, so only entries logged during the capture appear; trigger the
    activity of interest (e.g. a re-interview) while it runs. Needs server
    schema 31 or later, otherwise an error is raised. `level` only filters what
    the server already emits; it cannot raise the server's own log verbosity,
    so an empty result may mean the server log level is higher. The result's
    `limit_reached` is true when `max_entries` ended the capture early.

    Args:
        duration_s: Seconds to listen, > 0 and at most 60 (default 10)
        max_entries: Maximum entries to return, 1 to 1000 (default 200)
        node_id: Only entries about this node id
        level: Minimum severity: error, warn, info, http, verbose, debug, silly
    """
    async with client.connected_driver() as driver:
        return await client.capture_logs(
            driver, duration_s, max_entries, node_id, level
        )


# The device-changing tools register on `mcp` when commands is imported.
from zwave_js_ui_mcp import commands  # noqa: E402

_MUTATING_TOOLS = commands.MUTATING_TOOLS


def _apply_read_only() -> None:
    """Remove the mutating tools from the registry when read-only is enabled."""
    if client.read_only():
        for name in _MUTATING_TOOLS:
            mcp.remove_tool(name)


_apply_read_only()


def main() -> None:
    mcp.run(transport="stdio")


if __name__ == "__main__":
    main()
