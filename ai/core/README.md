Created: 2026 October 23

# Core Component

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Rules](#20-rules)
- [Version History](#version-history)

---

## 1.0 Purpose

`ai/core/` holds code shared between framework components (`ai/engine/`, `ai/webui/`). Code moves here only when more than one component needs it.

`src/` holds these modules:

- `atomic.py`: writes a file atomically (temporary file in the same folder, then replace);
- `docs.py`: reads a document's first YAML block and its title;
- `engine_control.py`: starts, stops and resets the engine, tells whether a run is alive, lists its runs with their gates and logs, and reads the engine status and context budget;
- `manifest.py`: finds, loads and validates the governance model's manifest;
- `mcp_client.py`: connects to the MCP servers and dispatches tool calls;
- `parser.py`: parses tool calls written in a model's text;
- `paths.py`: gives the state folder (`loop.state_dir`, else `ai/state`);
- `plainfiles.py`: opens files without following symbolic links and tells whether a folder of the project is or passes through one;
- `providers.py`: the model providers with complete and streamed answers, and the role bindings of `ai/config.yaml`;
- `scope.py`: tells write tools from read-only ones and checks the worker's write scope;
- `stages.py`: derives the stage of each work item from its documents and the committed approvals.

Their requirements are in `requirements.txt`. Tests that use `ai/core/` alone are in `tests/core/`; tests that also exercise the engine are in `tests/engine/`. The engine keeps its own atomic write helpers for now.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Rules

1. Layout follows the other components: `src/`, optional `doc/`, `requirements.txt`, tests in `tests/core/`.
2. `core` imports no other framework component. `engine` and `webui` may import `core`.
3. `core` may locate other components' folders by path, as data, without importing their code: `manifest.py` resolves `ai/engine/recipes/` and `ai/governance/` from the `ai/` folder.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-10-23 | Initial document: folder reserved (change-14cf601f) |
| 1.1 | 2026-11-14 | Layout conformance with README.md v4.5: Table of Contents formatted as a bulleted list (dev/task.md work item 7a) |
| 1.2 | 2026-12-03 | §1.0: holds the six shared modules; §2.0 rule 3: other components located by path, not imported (change-3ea20c48) |
| 1.3 | 2026-12-03 | §1.0: `paths.py` (change-12dc7ae4) |
| 1.4 | 2026-12-03 | §1.0: `engine_control.py` and `docs.py` (change-1577d969) |
| 1.5 | 2026-12-06 | §1.0: `atomic.py` and `providers.stream()` (change-e534ddb0) |
| 1.6 | 2026-12-22 | §1.0: every module of `src/`, `engine_control.py` with start, stop, runs and liveness (change-a4efecdd FR-07) |
| 1.7 | 2026-12-22 | §1.0: `plainfiles.py` (change-9dac8a16 FR-03, after change-a4efecdd) |

---

Copyright (c) 2026 William Watson. MIT License.
