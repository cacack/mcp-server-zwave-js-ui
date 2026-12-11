# Planner overlay

- Label with the `type:*` and `class:*` labels, not GitHub's defaults
  (`bug`, `enhancement`, `documentation`, ...). Every issue needs one
  `type:*`; work someone asked for is `class:unplanned`.
- Layout: MCP tools are registered in `src/zwave_js_ui_mcp/server.py` and
  stay thin; everything that talks to the Z-Wave JS server is in
  `src/zwave_js_ui_mcp/client.py`.
- **Device-command code** is any tool in `server._MUTATING_TOOLS` and the
  `client.py` functions behind it (set value, config parameters, names,
  associations, inclusion/exclusion, heal, remove failed node). These
  change a real Z-Wave network and the unit tests only use mocks. Say in
  the proposal when an issue touches this code, and propose acceptance
  criteria that cover read-only mode (`ZWAVE_JS_READ_ONLY`) and that
  `_MUTATING_TOOLS` stays complete.
- Prefer acceptance criteria that name a test in `tests/`.
