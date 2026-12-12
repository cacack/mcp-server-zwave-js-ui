"""MCP tools that change Z-Wave devices or the network.

Write (level 2): set values, config parameters, node name/location,
associations. Admin/lifecycle (level 3): re-interview, single-node and
network route rebuild, inclusion/exclusion, remove failed node.

Every tool here is listed in `MUTATING_TOOLS`, which `server.py` removes from
the registry when `ZWAVE_JS_READ_ONLY` is set. `tests/test_boundaries.py`
checks that this module and `MUTATING_TOOLS` agree, and that read-only modules
never change devices. Changes to this file need a person to merge them.
"""

from __future__ import annotations

from zwave_js_ui_mcp import client, commands_client
from zwave_js_ui_mcp.app import mcp


@mcp.tool()
async def zwave_set_value(
    node_id: int, value_id: str, value: bool | int | float | str
) -> dict:
    """Set a Z-Wave value and report the command outcome.

    `value_id` is the id from zwave_node_values (e.g. "5-38-0-targetValue").
    `value` must match the value's type (a number, bool, or string as its
    metadata describes). Returns the command status (SUCCESS, WORKING, FAIL,
    QUEUED for a sleeping node, etc.) with any message. Raises ValueError for
    an unknown node id; the value must exist on the node and be writeable.

    Args:
        node_id: The Z-Wave node id, e.g. 5
        value_id: The value id from zwave_node_values
        value: The new value to set
    """
    async with client.connected_driver() as driver:
        return await commands_client.set_value(driver, node_id, value_id, value)


@mcp.tool()
async def zwave_set_config_parameter(
    node_id: int, parameter: int, value: int, bitmask: int | None = None
) -> dict:
    """Set a node's manufacturer configuration parameter.

    `parameter` is the parameter number (the `property` field from
    zwave_node_config). `bitmask` is the optional partial-parameter bit mask
    (its `property_key`); omit it for whole-parameter writes. Returns the
    command status (ACCEPTED or QUEUED). Raises ValueError for an unknown node.

    Args:
        node_id: The Z-Wave node id, e.g. 5
        parameter: The configuration parameter number
        value: The new integer value
        bitmask: Optional partial-parameter bit mask
    """
    async with client.connected_driver() as driver:
        return await commands_client.set_config_parameter(
            driver, node_id, parameter, value, bitmask
        )


@mcp.tool()
async def zwave_set_node_name(node_id: int, name: str) -> dict:
    """Set a node's friendly name.

    Raises ValueError for an unknown node id.

    Args:
        node_id: The Z-Wave node id, e.g. 5
        name: The new name for the node
    """
    async with client.connected_driver() as driver:
        return await commands_client.set_node_name(driver, node_id, name)


@mcp.tool()
async def zwave_set_node_location(node_id: int, location: str) -> dict:
    """Set a node's location label.

    Raises ValueError for an unknown node id.

    Args:
        node_id: The Z-Wave node id, e.g. 5
        location: The new location for the node
    """
    async with client.connected_driver() as driver:
        return await commands_client.set_node_location(driver, node_id, location)


@mcp.tool()
async def zwave_add_association(
    node_id: int,
    group: int,
    target_node_id: int,
    source_endpoint: int | None = None,
    target_endpoint: int | None = None,
) -> dict:
    """Add an association from a source node's group to a target node.

    Associations let a device control another directly (e.g. a switch driving
    a light). Use zwave_association_groups to pick a valid group. Raises
    ValueError for an unknown source node id.

    Args:
        node_id: The source Z-Wave node id, e.g. 5
        group: The association group id on the source node
        target_node_id: The node id to associate into the group
        source_endpoint: Optional source endpoint (defaults to the root device)
        target_endpoint: Optional target endpoint (defaults to the root device)
    """
    async with client.connected_driver() as driver:
        return await commands_client.add_association(
            driver, node_id, group, target_node_id, source_endpoint, target_endpoint
        )


@mcp.tool()
async def zwave_remove_association(
    node_id: int,
    group: int,
    target_node_id: int,
    source_endpoint: int | None = None,
    target_endpoint: int | None = None,
) -> dict:
    """Remove an association from a source node's group to a target node.

    Raises ValueError for an unknown source node id.

    Args:
        node_id: The source Z-Wave node id, e.g. 5
        group: The association group id on the source node
        target_node_id: The associated node id to remove from the group
        source_endpoint: Optional source endpoint (defaults to the root device)
        target_endpoint: Optional target endpoint (defaults to the root device)
    """
    async with client.connected_driver() as driver:
        return await commands_client.remove_association(
            driver, node_id, group, target_node_id, source_endpoint, target_endpoint
        )


@mcp.tool()
async def zwave_reinterview_node(node_id: int) -> dict:
    """Re-run a node's interview to refresh its capabilities and values.

    Fire-and-forget: returns once the interview is requested; the interview
    itself runs in the background and can take a while for battery devices.
    Raises ValueError for an unknown node id.

    Args:
        node_id: The Z-Wave node id, e.g. 5
    """
    async with client.connected_driver() as driver:
        return await commands_client.reinterview_node(driver, node_id)


@mcp.tool()
async def zwave_rebuild_node_routes(node_id: int) -> dict:
    """Rebuild mesh network routes for a single node.

    Returns {node_id, success}. Raises ValueError for an unknown node id.

    Args:
        node_id: The Z-Wave node id, e.g. 5
    """
    async with client.connected_driver() as driver:
        return await commands_client.rebuild_node_routes(driver, node_id)


@mcp.tool()
async def zwave_begin_rebuilding_routes() -> dict:
    """Start a network-wide route rebuild (network heal).

    Returns once the rebuild is started; it proceeds in the background across
    the whole mesh. Use zwave_stop_rebuilding_routes to cancel.
    """
    async with client.connected_driver() as driver:
        return await commands_client.begin_rebuilding_routes(driver)


@mcp.tool()
async def zwave_stop_rebuilding_routes() -> dict:
    """Stop an in-progress network-wide route rebuild."""
    async with client.connected_driver() as driver:
        return await commands_client.stop_rebuilding_routes(driver)


@mcp.tool()
async def zwave_remove_failed_node(node_id: int) -> dict:
    """Remove a node the controller has marked failed from the network.

    Only works on nodes the controller considers failed (dead/unreachable).
    Raises ValueError for an unknown node id.

    Args:
        node_id: The Z-Wave node id, e.g. 5
    """
    async with client.connected_driver() as driver:
        return await commands_client.remove_failed_node(driver, node_id)


@mcp.tool()
async def zwave_begin_inclusion(strategy: str = "default") -> dict:
    """Put the controller into inclusion mode to add a new node.

    Returns as soon as inclusion mode is entered; put the device into pairing
    mode to complete the add. `strategy` is one of "default", "s2", "s0", or
    "insecure". Note: interactive S2 security bootstrap (DSK/PIN grant) cannot
    complete through this stateless server — use the Z-Wave JS UI for secure
    inclusion. Use zwave_stop_inclusion to cancel.

    Args:
        strategy: Inclusion strategy — "default", "s2", "s0", or "insecure"
    """
    async with client.connected_driver() as driver:
        return await commands_client.begin_inclusion(driver, strategy)


@mcp.tool()
async def zwave_stop_inclusion() -> dict:
    """Take the controller out of inclusion mode."""
    async with client.connected_driver() as driver:
        return await commands_client.stop_inclusion(driver)


@mcp.tool()
async def zwave_begin_exclusion() -> dict:
    """Put the controller into exclusion mode to remove a node.

    Returns as soon as exclusion mode is entered; put the device into its
    exclusion/unpair mode to complete removal. Use zwave_stop_exclusion to
    cancel.
    """
    async with client.connected_driver() as driver:
        return await commands_client.begin_exclusion(driver)


@mcp.tool()
async def zwave_stop_exclusion() -> dict:
    """Take the controller out of exclusion mode."""
    async with client.connected_driver() as driver:
        return await commands_client.stop_exclusion(driver)


# Tools that change network or device state. When ZWAVE_JS_READ_ONLY is set
# these are removed from the registry (see _apply_read_only), so a locked-down
# server never even advertises them.
MUTATING_TOOLS = frozenset(
    {
        "zwave_set_value",
        "zwave_set_config_parameter",
        "zwave_set_node_name",
        "zwave_set_node_location",
        "zwave_add_association",
        "zwave_remove_association",
        "zwave_reinterview_node",
        "zwave_rebuild_node_routes",
        "zwave_begin_rebuilding_routes",
        "zwave_stop_rebuilding_routes",
        "zwave_remove_failed_node",
        "zwave_begin_inclusion",
        "zwave_stop_inclusion",
        "zwave_begin_exclusion",
        "zwave_stop_exclusion",
    }
)
