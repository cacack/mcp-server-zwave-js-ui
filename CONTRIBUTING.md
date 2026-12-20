# Contributing

Day-to-day commands, layout and CI rules are in `CLAUDE.md`. Run `mise run test` and `mise run lint` before opening a pull request.

## How the hive works here

Automated roles from [hive](https://github.com/cacack/hive) act on issues and pull requests in this repository. You will see their comments, labels and reviews. This section says what each role does and where a person decides. For how the system works, read hive's `USAGE.md` in that repository. This file does not restate it, and `USAGE.md` is the authority if the two differ.

### Roles

| Role | Triggered by | What it can change |
| --- | --- | --- |
| Planner | A new issue, or the `needs-triage` label | Comments a proposal (labels, acceptance criteria, likely duplicates, questions). It proposes only. |
| Builder | The `ready` or `rework` label on an issue | Pushes a branch and opens or updates a pull request. It cannot merge. It cannot edit workflows or the paths in `protected_paths`. |
| Inspector | The `in-review` label | Reviews a pull request and posts a verdict. It reads only. |
| Judge | The `inspected` label | Rules on a reviewed pull request: merge, rework or human. Scripts check the ruling and can stop a merge. |
| Reconciler | An hourly schedule | Flags stuck issues and issues with untrusted labels for a maintainer, and restarts the Planner on issues where its event was missed. It uses no AI. |

### Labels

| Label | Meaning | Who sets it |
| --- | --- | --- |
| `needs-triage` | Asks the Planner to run again on an issue. | Maintainer |
| `triaged` | The issue has been read and planned. | Planner or maintainer |
| `ready` | A maintainer approved the issue for the Builder. | Maintainer only |
| `rework` | The pull request needs another Builder round. | Inspector, Judge or a maintainer |
| `in-review` | The pull request is ready for the Inspector. | Hive scripts or a maintainer; see `USAGE.md` |
| `inspected` | The Inspector has reviewed the pull request. | Hive scripts |
| `human-merge` | A person must merge this pull request. | Hive scripts |
| `needs-human` | A role could not continue and wants a person. | Hive roles and scripts |
| `agent-stop` | Hold the hive off this issue or pull request. | Maintainer only |
| `hive-stop` | Stops every role on the repository. `hive-stop:ROLE` stops one role. | Maintainer only, by creating the label |

Labels from roles other than a maintainer are not trusted as approval. Only a maintainer can approve work for the Builder.

### Paths that always wait for a person

The policy file `.github/hive/hive.toml` is the authority for the paths below. Ordinary code merges automatically on the Judge's ruling once CI and the coverage floor pass. A pull request that touches any of these gets `human-merge`, and only a person merges it:

- Dependencies and the toolchain (`pyproject.toml`, `uv.lock`, `mise.lock`): a changed package or tool checksum affects everything that is built and released.
- Device-command code (`src/zwave_js_ui_mcp/commands*.py`): this code changes a real Z-Wave network, and the unit tests use mocks.
- `tests/test_boundaries.py`: this test keeps device-command code in its own files.

Hive also holds back changes to workflows and its own control files. That rule is built into hive and is not in `hive.toml`; see `USAGE.md`. The Builder also cannot change `mise.toml`, which holds the coverage floor.
