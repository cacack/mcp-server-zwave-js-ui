"""Actions that change Z-Wave devices or the network.

This is the only module that calls the library's device-changing methods
(set a value or parameter, rename, associations, interview, routes,
inclusion, exclusion, removing a failed node). Read-only code lives in
`client.py`; `tests/test_boundaries.py` checks the split, and changes to this
file need a person to merge them.

Each action takes a connected `Driver` (see `client.connected_driver`) and
returns a plain dict describing the outcome.
"""

from __future__ import annotations

from typing import Any

from zwave_js_server.const import InclusionStrategy
from zwave_js_server.exceptions import InvalidNewValue, NotFoundError, SetValueFailed
from zwave_js_server.model.association import AssociationAddress
from zwave_js_server.model.driver import Driver
from zwave_js_server.model.node import Node
from zwave_js_server.util.node import async_set_config_parameter

from zwave_js_ui_mcp.client import get_node


def project_set_value_result(result: Any) -> dict:
    """Outcome of a setValue command as a plain dict.

    `result` is a library SetValueResult, or None when the server returns no
    result (the command was queued for a sleeping node).
    """
    if result is None:
        return {"status": "QUEUED", "message": None, "remaining_duration": None}
    remaining = getattr(result, "remaining_duration", None)
    return {
        "status": result.status.name,
        "message": result.message,
        "remaining_duration": str(remaining) if remaining is not None else None,
    }


def project_set_config_result(result: Any) -> dict:
    """Outcome of a config parameter write (a SetConfigParameterResult)."""
    inner = getattr(result, "result", None)
    supervision = getattr(getattr(inner, "status", None), "name", None)
    return {"status": result.status.name, "supervision": supervision}


def _check_writeable(metadata: Any, target: str) -> None:
    """Raise ValueError if the target's metadata marks it read-only."""
    if metadata.writeable is False:
        raise ValueError(f"{target} is not writeable")


def _check_numeric_range(metadata: Any, new_value: Any, target: str) -> None:
    """Raise ValueError if a numeric new_value falls outside metadata min/max.

    Booleans (binary switches) and non-numeric values are left to the device.
    """
    if isinstance(new_value, bool) or not isinstance(new_value, (int, float)):
        return
    if metadata.min is not None and new_value < metadata.min:
        raise ValueError(f"{target}: {new_value} is below minimum {metadata.min}")
    if metadata.max is not None and new_value > metadata.max:
        raise ValueError(f"{target}: {new_value} is above maximum {metadata.max}")


def _check_type(metadata: Any, new_value: Any, target: str) -> None:
    """Raise ValueError if new_value's type contradicts the metadata type.

    Only the plain "boolean", "number" and "string" metadata types are
    enforced; others (buffers, arrays, "any") are left to the device.
    """
    expected = getattr(metadata, "type", None)
    is_bool = isinstance(new_value, bool)
    if expected == "boolean":
        ok = is_bool
    elif expected == "number":
        ok = isinstance(new_value, (int, float)) and not is_bool
    elif expected == "string":
        ok = isinstance(new_value, str)
    else:
        return
    if not ok:
        raise ValueError(
            f"{target} expects a {expected} but got "
            f"{type(new_value).__name__} ({new_value!r})"
        )


async def set_value(
    driver: Driver, node_id: int, value_id: str, new_value: Any
) -> dict:
    """Set a node value by value_id and report the command outcome.

    Validates against the value's live metadata: raises ValueError if the node
    or value_id is unknown, the value is not writeable, its type contradicts the
    metadata type, or a numeric value is out of the metadata's range.
    """
    node = get_node(driver, node_id)
    value = node.values.get(value_id)
    if value is None:
        raise ValueError(f"No value {value_id!r} on node {node_id}")
    target = f"Value {value_id!r}"
    _check_writeable(value.metadata, target)
    _check_type(value.metadata, new_value, target)
    _check_numeric_range(value.metadata, new_value, target)
    result = await node.async_set_value(value, new_value, wait_for_result=True)
    return project_set_value_result(result)


def _find_config_value(node: Node, parameter: int, bitmask: int | None) -> Any:
    """The root-endpoint configuration value for a parameter and bit mask, or None.

    Root endpoint only, because the library write helper looks there too.
    """
    for cv in node.get_configuration_values().values():
        if (
            cv.endpoint == 0
            and cv.property_ == parameter
            and cv.property_key == bitmask
        ):
            return cv
    return None


async def set_config_parameter(
    driver: Driver,
    node_id: int,
    parameter: int,
    new_value: int,
    bitmask: int | None = None,
) -> dict:
    """Set a manufacturer configuration parameter and report the outcome.

    `parameter` is the parameter number (the `property` field from
    project_node_config); `bitmask` is the optional partial-parameter bit mask
    (its `property_key`). Validates against the parameter's live metadata:
    raises ValueError if the node or parameter is unknown, the parameter is not
    writeable, the value is out of range, or the device rejects the write.
    """
    node = get_node(driver, node_id)
    cv = _find_config_value(node, parameter, bitmask)
    if cv is None:
        suffix = f"[{bitmask}]" if bitmask is not None else ""
        raise ValueError(
            f"No configuration parameter {parameter}{suffix} on node {node_id}"
        )
    target = f"Parameter {parameter}"
    _check_writeable(cv.metadata, target)
    _check_numeric_range(cv.metadata, new_value, target)
    # The library helper writes through node.async_set_value, so size and
    # format come from the node's metadata. (The raw API can't take a bitmask
    # together with an explicit size and format, so it is not used here.)
    try:
        _, result = await async_set_config_parameter(
            node, new_value, parameter, property_key=bitmask
        )
    except (
        SetValueFailed,
        NotFoundError,
        InvalidNewValue,
        NotImplementedError,
    ) as exc:
        raise ValueError(f"{target}: {exc}") from exc
    return project_set_config_result(result)


async def set_node_name(driver: Driver, node_id: int, name: str) -> dict:
    """Set a node's name."""
    node = get_node(driver, node_id)
    await node.async_set_name(name)
    return {"status": "ok", "node_id": node_id, "name": name}


async def set_node_location(driver: Driver, node_id: int, location: str) -> dict:
    """Set a node's location."""
    node = get_node(driver, node_id)
    await node.async_set_location(location)
    return {"status": "ok", "node_id": node_id, "location": location}


async def add_association(
    driver: Driver,
    node_id: int,
    group: int,
    target_node_id: int,
    source_endpoint: int | None = None,
    target_endpoint: int | None = None,
) -> dict:
    """Add `target_node_id` to a source node's association group."""
    get_node(driver, node_id)
    source = AssociationAddress(
        driver.controller, node_id=node_id, endpoint=source_endpoint
    )
    target = AssociationAddress(
        driver.controller, node_id=target_node_id, endpoint=target_endpoint
    )
    await driver.controller.async_add_associations(
        source, group, [target], wait_for_result=True
    )
    return {"status": "added", "node_id": node_id, "group": group}


async def remove_association(
    driver: Driver,
    node_id: int,
    group: int,
    target_node_id: int,
    source_endpoint: int | None = None,
    target_endpoint: int | None = None,
) -> dict:
    """Remove `target_node_id` from a source node's association group."""
    get_node(driver, node_id)
    source = AssociationAddress(
        driver.controller, node_id=node_id, endpoint=source_endpoint
    )
    target = AssociationAddress(
        driver.controller, node_id=target_node_id, endpoint=target_endpoint
    )
    await driver.controller.async_remove_associations(
        source, group, [target], wait_for_result=True
    )
    return {"status": "removed", "node_id": node_id, "group": group}


async def reinterview_node(driver: Driver, node_id: int) -> dict:
    """Re-run a node's interview (refreshInfo). Fire-and-forget."""
    node = get_node(driver, node_id)
    await node.async_refresh_info()
    return {"status": "started", "node_id": node_id}


async def rebuild_node_routes(driver: Driver, node_id: int) -> dict:
    """Rebuild mesh routes for a single node."""
    node = get_node(driver, node_id)
    success = await driver.controller.async_rebuild_node_routes(node)
    return {"node_id": node_id, "success": success}


async def begin_rebuilding_routes(driver: Driver) -> dict:
    """Start a network-wide route rebuild (network heal)."""
    success = await driver.controller.async_begin_rebuilding_routes()
    return {"status": "started", "success": success}


async def stop_rebuilding_routes(driver: Driver) -> dict:
    """Stop an in-progress network-wide route rebuild."""
    success = await driver.controller.async_stop_rebuilding_routes()
    return {"status": "stopped", "success": success}


async def remove_failed_node(driver: Driver, node_id: int) -> dict:
    """Remove a node the controller has marked failed from the network."""
    node = get_node(driver, node_id)
    await driver.controller.async_remove_failed_node(node)
    return {"status": "removed", "node_id": node_id}


async def begin_inclusion(driver: Driver, strategy: str = "default") -> dict:
    """Put the controller into inclusion mode to add a node.

    Returns as soon as inclusion mode is entered; the physical add and any
    secure (S2) bootstrap happen afterward via events this stateless call does
    not observe. Raises ValueError for an unknown strategy.
    """
    key = strategy.strip().lower()
    if key not in _INCLUSION_STRATEGIES:
        raise ValueError(
            f"Unknown inclusion strategy {strategy!r}; "
            f"expected one of {sorted(_INCLUSION_STRATEGIES)}"
        )
    success = await driver.controller.async_begin_inclusion(_INCLUSION_STRATEGIES[key])
    return {"status": "inclusion_started", "strategy": key, "success": success}


async def stop_inclusion(driver: Driver) -> dict:
    """Take the controller out of inclusion mode."""
    success = await driver.controller.async_stop_inclusion()
    return {"status": "inclusion_stopped", "success": success}


async def begin_exclusion(driver: Driver) -> dict:
    """Put the controller into exclusion mode to remove a node."""
    success = await driver.controller.async_begin_exclusion()
    return {"status": "exclusion_started", "success": success}


async def stop_exclusion(driver: Driver) -> dict:
    """Take the controller out of exclusion mode."""
    success = await driver.controller.async_stop_exclusion()
    return {"status": "exclusion_stopped", "success": success}


# Inclusion strategies exposed to callers as short strings. SMART_START is
# omitted: it needs QR/provisioning data that doesn't fit a stateless call.
_INCLUSION_STRATEGIES = {
    "default": InclusionStrategy.DEFAULT,
    "s2": InclusionStrategy.SECURITY_S2,
    "s0": InclusionStrategy.SECURITY_S0,
    "insecure": InclusionStrategy.INSECURE,
}
