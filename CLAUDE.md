# CLAUDE.md

## Project Overview

Python MCP server for Z-Wave device management. It connects to the
`zwave-js-server` WebSocket exposed by [Z-Wave JS UI](https://github.com/zwave-js/zwave-js-ui)
(the "Z-Wave JS Server" port, default 3000 — **not** the 8091 web UI) and
exposes the Z-Wave network as MCP tools.

Scope is delivered in levels:
1. **Read-only** (done) — controller info, node listing/detail, values, config parameters.
2. **Read/write** (done) — set values, set config parameters, set node name/location, manage associations.
3. **Admin/lifecycle** (mostly done) — inclusion/exclusion, re-interview, network heal, remove failed node, plus rebuild/firmware status polls. **Triggering OTA firmware still pending** (see below).

Read-only lockdown: setting `ZWAVE_JS_READ_ONLY` (`1`/`true`/`yes`/`on`) makes `server._apply_read_only()` remove every tool in `commands.MUTATING_TOOLS` from the MCPServer registry at import, so a locked server never advertises them (the pattern used by `mcp-server-vyos`).

Device-changing code lives only in `commands.py` (the tools, which register on the shared `app.mcp`) and `commands_client.py` (the library calls). `server.py` and `client.py` only read. `tests/test_boundaries.py` enforces this by parsing the source: `commands.py`'s tools must equal `MUTATING_TOOLS`, read-only modules may call only the library methods in its `READ_ONLY_CALLS`, and only `commands.py` imports `commands_client`. A new device-changing tool goes in `commands.py` and `MUTATING_TOOLS`; its action goes in `commands_client.py`. Those three files are human-merge paths for the hive.

## Commands

```bash
mise run setup                 # .venv from uv.lock (uv sync --locked, as CI)
mise run test                  # what CI runs; tasks live in mise.toml
mise run lint
ZWAVE_JS_URL=ws://<host>:3000 uv run python -m zwave_js_ui_mcp  # run server (stdio)
```

The coverage floor (`--cov-fail-under` in `mise.toml`'s `test` task) only ratchets up; never lower it. It lives in `mise.toml`, not `pyproject.toml`, because automated contributors may edit `pyproject.toml` but can't change `mise.toml`.

## Architecture

- `src/zwave_js_ui_mcp/server.py` — MCP tool registration (MCPServer). Tools are thin: connect, delegate to a projection, return the dict.
- `src/zwave_js_ui_mcp/client.py` — the entire backend. `connected_driver()` opens/tears down a connection; `project_*` functions turn library model objects into plain JSON-serializable dicts.

**The tool layer never touches a `zwave-js-server-python` object** — only the dicts `client.py` returns. This isolates the transport so it can be swapped without touching tools.

## Key Design Decisions

- Depends on `zwave-js-server-python` (the Home Assistant library) for connection, schema negotiation, and — decisive for level 3 — firmware/heal **progress events**. This pins **Python >= 3.12** (the library's floor).
- Connection is **per tool call** (open → wait for full-state dump → read → close), matching the stateless MCP style. `client.listen()` must run as a background task for `driver_ready` to fire and for `async_send_command` futures to resolve.
- Mutating ops fit the per-call model because they are single request→response or fire-and-forget: `set_value`/`set_config` validate against live metadata then wait for the command result; inclusion/exclusion and network heal only toggle server-side controller state (a later `stop_*` call ends them). Long-running ops surface progress by a **poll tool** (`zwave_rebuild_routes_status`, `zwave_firmware_update_status`) rather than event streaming. **Triggering an OTA firmware update does not fit** — flashing streams progress over minutes, longer than one tool call, so it's deferred until a persistent-connection design lands. Interactive S2 inclusion (DSK/PIN grant over events) likewise can't complete statelessly; `begin_inclusion` documents this.
- Configuration-CC (112) values are excluded from `zwave_node_values` and surfaced only by `zwave_node_config`, so parameters aren't reported twice.
- Server URL via `ZWAVE_JS_URL` (default `ws://localhost:3000`). The WS server needs no auth by default; only the 8091 UI does.

## Integration Risk (validate against a live server)

- **Protocol schema version.** The library negotiates a schema version with the server; a library much newer than the `zwave-js-server` bundled in your Z-Wave JS UI image can raise `InvalidServerVersion`. If connecting fails on version, pin `zwave-js-server-python` to a release matching the deployed Z-Wave JS UI. This is the first thing to confirm when wiring up the read-only level.

## CI / Contribution Flow

- `main` is protected by a ruleset requiring PRs (0 approvals) with the **`CI Success`** and **GitGuardian** checks green — no direct pushes. Work on a branch, open a PR, self-merge when green.
- **Merge with `/cacack:merge`, not raw `gh pr merge --merge`.** The repo uses merge commits (squash/rebase disabled); `gh pr merge` defaults the merge-commit body to the conventional PR title (`feat: …`), which release-please parses as a second commit and duplicates every CHANGELOG entry. The merge-commit body must be **de-conventionalized prose** (PR title with the `type(scope):` prefix stripped) so release-please counts only the branch commit. See #20.
- `CI Success` is the aggregate job in `.github/workflows/ci.yml` (test matrix + lint + dependency-review). The required check is that job's name.
- Releases/PyPI publish via release-please (`release-please.yml`, App-token auth) + a tag-triggered `release.yml` that publishes to PyPI via trusted publishing. **One-time setup required before publishing works:** a dedicated GitHub App (contents + pull-requests write) installed on the repo with its `RELEASE_PLEASE_APP_CLIENT_ID` + `RELEASE_PLEASE_APP_PRIVATE_KEY` repo secrets, a PyPI trusted-publisher pointing at `release.yml`'s `publish-pypi` job, and a `pypi` GitHub environment with no approval rule: merging the release PR is the human gate. (A required-reviewer rule once stalled v0.4.1 until its run expired after 30 days; see #28.) Until configured, release automation is inactive but does not block PRs.
- **uv.lock on release PRs:** release-please bumps the version in `pyproject.toml`/`__init__.py` but not `uv.lock`, whose own-project version then goes stale and fails CI's `uv sync --locked`. `release-please.yml` has a follow-up step that finds the open release PR itself (`gh pr list`, branch prefix `release-please--`; the action's `pr` output is empty when a hidden-type commit rebuilds the branch), checks it out, runs `uv lock`, and commits the refreshed lock, so the release PR (and `main` after merge) stays `--locked`-clean. Any change to how the lock or version is tracked must keep these in sync.

## Testing

- Projections are pure functions tested with lightweight fakes (`tests/test_client.py`) — no live server needed.
- Tool plumbing is tested by patching `connected_driver` with a fake driver (`tests/test_server.py`).
- For end-to-end checks, point `ZWAVE_JS_URL` at a real server via a gitignored `.env`.
