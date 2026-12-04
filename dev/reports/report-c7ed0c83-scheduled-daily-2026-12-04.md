Created: 2026 December 4

# Markdown Conflict Review — 2026-12-04 (report-c7ed0c83)

**Type:** Scheduled daily Markdown conflict review
**Window:** 2026-12-03 00:54 +0100 to 2026-12-04 00:54 +0100 (Europe/Berlin)
**Commit range:** `d94bb0a..f51f443`

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Module Location in design-ael-orchestrator.md](#40-finding-f-01-module-location-in-design-ael-orchestratormd)
- [5.0 Finding F-02: Test Location in ai/core/README.md](#50-finding-f-02-test-location-in-aicorereadmemd)
- [6.0 Observations](#60-observations)
- [7.0 Recommendations](#70-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in Markdown documents changed during the window that conflict with other statements in the project. Only conflicts that can be shown by quoting both sides are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-03 00:54:32 +0100 to 2026-12-04 00:54:32 +0100.
- Commit range: base `d94bb0a` (parent of `d5fdc40`, the oldest commit in the window) to HEAD `f51f443` on `main`.
- Uncommitted changes: checked; the working tree held no uncommitted or untracked `*.md` changes.
- Changed set: 31 documents, after excluding the reports of this task (`dev/reports/report-*-scheduled-daily-*.md`).
- Documents searched: 368 non-excluded `*.md` files.
- Checks: file paths and module locations named in added lines, dangling references to the renamed documents (moved to `closed/`), internal links and heading anchors of every changed document, and internal consistency of each changed active document. Documents under `closed/` were treated as historical records.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/core/README.md` | Modified | ad1e24e, b709313, 34fb18f |
| `ai/engine/README.md` | Modified | ad1e24e |
| `ai/profiles/mistral_api.md` | Modified | ad1e24e |
| `ai/profiles/mlx_devstral_magistral_heterogeneous.md` | Modified | ad1e24e |
| `ai/webui/src/plugins/README.md` | Added | cc85215, a5acda2 |
| `dev/audit/closed/audit-12dc7ae4-verification-2026-12-03.md` | Added | 5ef3532, 4559a4c |
| `dev/audit/closed/audit-1577d969-verification-2026-12-03.md` | Added | 4c37cdf, f51f443 |
| `dev/audit/closed/audit-3ea20c48-verification-2026-12-03.md` | Added | d1fc0f2, 7ca7d7d |
| `dev/audit/closed/audit-8df7d823-verification-2026-11-30.md` | Renamed from `dev/audit/audit-8df7d823-verification-2026-11-30.md` | d5fdc40 |
| `dev/change/closed/change-12dc7ae4-webui-server-shell.md` | Added | c120ac0, cb1590e, b709313, 4559a4c |
| `dev/change/closed/change-1577d969-webui-dashboard-items.md` | Added | 629f296, 4da4ff6, f51f443 |
| `dev/change/closed/change-3ea20c48-core-move.md` | Added | f8caf38, 51b94b8, ad1e24e, 7ca7d7d |
| `dev/change/closed/change-8df7d823-closed-documents-in-checkers.md` | Renamed from `dev/change/change-8df7d823-closed-documents-in-checkers.md` | d5fdc40 |
| `dev/change/closed/change-b572aa29-closed-items-dashboard.md` | Added | 4da4ff6, ad24c70, 34fb18f, f51f443 |
| `dev/design/design-7d400678-web-gui.md` | Modified | f8caf38, c120ac0, 629f296 |
| `dev/design/design-ael-orchestrator.md` | Modified | ad1e24e |
| `dev/issue/closed/issue-12dc7ae4-webui-server-shell.md` | Added | c120ac0, b709313, 4559a4c |
| `dev/issue/closed/issue-1577d969-webui-dashboard-items.md` | Added | 629f296, 4da4ff6, f51f443 |
| `dev/issue/closed/issue-3ea20c48-core-move.md` | Added | f8caf38, ad1e24e, 7ca7d7d |
| `dev/issue/closed/issue-8df7d823-closed-documents-in-checkers.md` | Renamed from `dev/issue/issue-8df7d823-closed-documents-in-checkers.md` | d5fdc40 |
| `dev/issue/closed/issue-b572aa29-closed-items-dashboard.md` | Added | 4da4ff6, 34fb18f, f51f443 |
| `dev/prompt/closed/prompt-12dc7ae4-webui-server-shell.md` | Added | c120ac0, cb1590e, 9e8a640 |
| `dev/prompt/closed/prompt-1577d969-webui-dashboard-items.md` | Added | 629f296, de7a797 |
| `dev/prompt/closed/prompt-3ea20c48-core-move.md` | Added | f8caf38, 51b94b8, c55dcf3 |
| `dev/prompt/closed/prompt-b572aa29-closed-items-dashboard.md` | Added | 4da4ff6, ad24c70, 0a5632f |
| `dev/reports/closed/report-12dc7ae4-webui-server-shell.md` | Added | 4718f53, 9e8a640, 4559a4c |
| `dev/reports/closed/report-1577d969-webui-dashboard-items.md` | Added | de7a797, f51f443 |
| `dev/reports/closed/report-3ea20c48-core-move.md` | Added | cbe9286, c55dcf3, 7ca7d7d |
| `dev/reports/closed/report-8df7d823-closed-documents-in-checkers.md` | Renamed from `dev/reports/report-8df7d823-closed-documents-in-checkers.md` | d5fdc40 |
| `dev/reports/closed/report-b572aa29-closed-items-dashboard.md` | Added | ac300dd, 0a5632f, f51f443 |
| `dev/task.md` | Modified | d5fdc40, ad1e24e, 7ca7d7d, c120ac0, b709313, 4559a4c, 629f296, 4da4ff6, 34fb18f, f51f443 |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Module Location in design-ael-orchestrator.md

The §2.0 scope table was updated for change-3ea20c48; the §3.2 module structure in the same document was not.

`dev/design/design-ael-orchestrator.md:48` (changed in `ad1e24e`):

> | Deliverable covered | `ai/engine/src/orchestrator.py`, `ai/core/src/mcp_client.py`, `ai/core/src/parser.py` |

`dev/design/design-ael-orchestrator.md:119-126`:

> └── src/
>     ├── orchestrator.py           # entry point, loop control, budget, state I/O
>     ├── mcp_client.py              # MCPClient — stdio MCP session management
>     └── parser.py                  # parse_tool_calls — Mistral/Cohere text parsing
>
> No package (`__init__.py` absent); `orchestrator.py` imports `mcp_client` and
> `parser` via `sys.path.insert(0, os.path.dirname(__file__))`.

The tree sits under `ai/engine/`. The import statement also contradicts `ai/engine/README.md:73`:

> `orchestrator.py` and `approve.py` add `ai/core/src/` to the import path

- Classification: Confirmed.
- Severity: Medium. A reader or agent using §3.2 as the as-built structure looks for `mcp_client.py` and `parser.py` in `ai/engine/src/`, where they no longer exist, and assumes the wrong import mechanism.
- Suggested resolution: change `dev/design/design-ael-orchestrator.md` §3.2: show `mcp_client.py` and `parser.py` under `ai/core/src/` and state that `orchestrator.py` adds `ai/core/src/` to the import path.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding F-02: Test Location in ai/core/README.md

Sentences added in `b709313` and `34fb18f` were inserted between the module list of change-3ea20c48 and the sentence that described its tests, so consecutive sentences give two locations for "their" tests.

`ai/core/README.md:19`:

> Since change-1577d969, `engine_control.py` holds the read-only engine status (run record `run.json`, context budget, state files), used by `engine-mcp` and the web GUI, and `docs.py` reads a document's first YAML block and title; their tests are in `tests/core/`. Their requirements are in `requirements.txt`. Their tests are in `tests/engine/`, because they also exercise the engine; `tests/core/` is for tests that use `ai/core/` alone.

In v1.2 (`ad1e24e`) the final sentence followed the list of the six moved modules directly. `dev/design/design-7d400678-web-gui.md:476` confirms the intended meaning: "The existing test modules of the moved code also exercise `orchestrator.py`, so they stay in `tests/engine/`".

- Classification: Confirmed.
- Severity: Low. The design document resolves the referent; the README alone does not.
- Suggested resolution: change `ai/core/README.md` §1.0: move "Their requirements are in `requirements.txt`. Their tests are in `tests/engine/` …" directly after the sentence naming the six modules of change-3ea20c48, or name the modules explicitly in that sentence.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. `dev/design/design-7d400678-web-gui.md:261` names `ai/core/providers.py`; the same document uses `ai/core/src/` elsewhere (line 183: `ai/core/src/engine_control.py`), and the module is at `ai/core/src/providers.py`. The line predates the window and was not changed in it, so it is recorded here rather than as a finding.
2. All references to the earlier, non-`closed/` paths of the 23 changed documents now in `closed/` are themselves in `closed/` documents; no active document references an old path.
3. No broken internal links or heading anchors were found in the changed documents.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recommendations

1. Correct `dev/design/design-ael-orchestrator.md` §3.2 (F-01).
2. Reorder the sentences of `ai/core/README.md` §1.0 (F-02).
3. Correct `ai/core/providers.py` to `ai/core/src/providers.py` in `dev/design/design-7d400678-web-gui.md` §8.1 when the document is next amended (Observation 1).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial report: scheduled daily Markdown conflict review |

---

Copyright (c) 2026 William Watson. MIT License.
