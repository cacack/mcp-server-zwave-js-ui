# Changelog

## [0.5.1](https://github.com/cacack/mcp-server-zwave-js-ui/compare/v0.5.0...v0.5.1) (2026-12-12)


### Bug Fixes

* make set_value and set_config_parameter work on real nodes ([bb09e9c](https://github.com/cacack/mcp-server-zwave-js-ui/commit/bb09e9ccfaae0b1a4bf171ec15298354fd623bd1))

## [0.5.0](https://github.com/cacack/mcp-server-zwave-js-ui/compare/v0.4.1...v0.5.0) (2026-12-12)


### Features

* add zwave_capture_logs tool for bounded log capture ([89f4ca0](https://github.com/cacack/mcp-server-zwave-js-ui/commit/89f4ca0e14aa71c2563c1f9badf93632b75a768b))
* add zwave_capture_logs tool for bounded log capture ([cf65c99](https://github.com/cacack/mcp-server-zwave-js-ui/commit/cf65c992868c80debada9250ab266716688da0f0))


### Bug Fixes

* **deps:** migrate to the mcp 2.x MCPServer API ([1f3bb21](https://github.com/cacack/mcp-server-zwave-js-ui/commit/1f3bb21da1a72f607a775d02714274db80e3512b))

## [0.4.1](https://github.com/cacack/mcp-server-zwave-js-ui/compare/v0.4.0...v0.4.1) (2026-08-02)


### Bug Fixes

* **deps:** cap mcp below 2.0 ([7ffb548](https://github.com/cacack/mcp-server-zwave-js-ui/commit/7ffb548199665d7f040a6100c0d5dd2db8084c2f))

## [0.4.0](https://github.com/cacack/mcp-server-zwave-js-ui/compare/v0.3.0...v0.4.0) (2026-07-11)


### ⚠ BREAKING CHANGES

* zwave_controller_info's `controller_type` and zwave_node_info's `protocol_version` change from a bare int to a `{"value": int, "label": str|null}` object.

### Features

* add write control and admin/lifecycle tools (levels 2–3) ([1b4a469](https://github.com/cacack/mcp-server-zwave-js-ui/commit/1b4a46949126a3bcf0367ff8aaad38179f960497))
* close level-2/3 gaps — node name/location, status polls, validation, hide-gate ([c700963](https://github.com/cacack/mcp-server-zwave-js-ui/commit/c700963438ad2da58048f7ed1cb4460dac775f85))


### Bug Fixes

* label controller_type and protocol_version enum ints ([62607cc](https://github.com/cacack/mcp-server-zwave-js-ui/commit/62607cce284dec2e0cfdab6d73bd41379245ef9c)), closes [#2](https://github.com/cacack/mcp-server-zwave-js-ui/issues/2)

## [0.3.0](https://github.com/cacack/mcp-server-zwave-js-ui/compare/v0.2.0...v0.3.0) (2026-07-10)


### Features

* scaffold read-only Z-Wave MCP server ([411ba39](https://github.com/cacack/mcp-server-zwave-js-ui/commit/411ba39ecbfbcf41c64f11281aff3e79e8da4ff3))
* scaffold read-only Z-Wave MCP server ([d0b13f9](https://github.com/cacack/mcp-server-zwave-js-ui/commit/d0b13f9335516d03d178c9f2aa2adfab88321a18))


### Bug Fixes

* **release:** correct release tag format and __version__ sync ([494ec99](https://github.com/cacack/mcp-server-zwave-js-ui/commit/494ec9967be074fc925389f8229154550c764527))
* **release:** correct release tag format and __version__ sync ([7695173](https://github.com/cacack/mcp-server-zwave-js-ui/commit/7695173790219ae4a38b76858ec5634590be7baa))

## [0.2.0](https://github.com/cacack/mcp-server-zwave-js-ui/compare/mcp-server-zwave-js-ui-v0.1.0...mcp-server-zwave-js-ui-v0.2.0) (2026-07-10)


### Features

* scaffold read-only Z-Wave MCP server ([411ba39](https://github.com/cacack/mcp-server-zwave-js-ui/commit/411ba39ecbfbcf41c64f11281aff3e79e8da4ff3))
* scaffold read-only Z-Wave MCP server ([d0b13f9](https://github.com/cacack/mcp-server-zwave-js-ui/commit/d0b13f9335516d03d178c9f2aa2adfab88321a18))

## Changelog
