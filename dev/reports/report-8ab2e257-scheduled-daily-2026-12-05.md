Created: 2026 December 05

# Markdown Conflict Review — 2026-12-05 (report-8ab2e257)

**Type:** Scheduled daily Markdown conflict review
**Window:** 2026-12-04 00:54 +0100 to 2026-12-05 00:54 +0100 (Europe/Berlin)
**Commit range:** `f51f4431..39ac0279` (branch `main`)
**Status:** Open

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Nonexistent Provider Path in Design §8.1](#40-finding-f-01-nonexistent-provider-path-in-design-81)
- [5.0 Finding F-02: Requirement Range in change-e534ddb0](#50-finding-f-02-requirement-range-in-change-e534ddb0)
- [6.0 Finding F-03: Reserved Plugin Ids and the Chat Routes](#60-finding-f-03-reserved-plugin-ids-and-the-chat-routes)
- [7.0 Observations](#70-observations)
- [8.0 Recommendations](#80-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in Markdown documents changed in the window that conflict with other documents in the project. Only conflicts that can be substantiated by quoting both sides are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window start: 2026-12-04 00:54 +0100; window end: 2026-12-05 00:54 +0100.
- Commit range: `f51f4431..39ac0279`. The base is the parent of the oldest commit in the window (`9b74ef3c`).
- Uncommitted changes: checked; the working tree held no uncommitted or untracked `*.md` changes.
- Excluded: `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled reports (`dev/reports/report-*-scheduled-daily-*.md`), including `report-c7ed0c83-scheduled-daily-2026-12-04.md` added in the window.
- Documents searched: 394.
- Assertions extracted from added and removed lines (paths, links and anchors, identifiers, configuration keys, routes, version numbers, requirement ranges, normative rules) were searched in all other non-excluded documents. Internal links and heading anchors of the active changed documents were checked by script.
- Documents under `closed/` were treated as historical records and checked only for statements presented as current guidance.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/governance/software-engineering/governance.md` | Modified | `20a094d` |
| `ai/webui/src/plugins/README.md` | Modified | `a9949c1` |
| `dev/task.md` | Modified | `9b74ef3`, `20a094d`, `26dd391`, `a5ad8b8`, `e6a8f52`, `39ac027` |
| `dev/design/design-7d400678-web-gui.md` | Modified | `9b74ef3`, `4329a1f`, `e6a8f52` |
| `dev/issue/issue-e534ddb0-webui-planner-chat.md` | Added | `e6a8f52` |
| `dev/change/change-e534ddb0-webui-planner-chat.md` | Added, modified | `e6a8f52`, `274c84d` |
| `dev/prompt/prompt-e534ddb0-webui-planner-chat.md` | Added | `e6a8f52` |
| `dev/issue/closed/issue-b82c3087-webui-template-metadata-documents.md` | Added, modified, renamed | `9b74ef3`, `20a094d`, `26dd391` |
| `dev/change/closed/change-b82c3087-webui-template-metadata-documents.md` | Added, modified, renamed | `9b74ef3`, `453374c`, `4329a1f`, `d47db49`, `20a094d`, `26dd391` |
| `dev/prompt/closed/prompt-b82c3087-webui-template-metadata-documents.md` | Added, modified, renamed | `9b74ef3`, `4329a1f`, `d47db49`, `61d87d8` |
| `dev/reports/closed/report-b82c3087-webui-template-metadata-documents.md` | Added, modified, renamed | `55cabd6`, `c25e530`, `61d87d8`, `26dd391` |
| `dev/audit/closed/audit-b82c3087-verification-2026-12-04.md` | Added, renamed | `f8025bd`, `26dd391` |
| `dev/issue/closed/issue-7517d2b2-list-details-split.md` | Added, modified, renamed | `20a094d`, `26dd391`, `39ac027` |
| `dev/change/closed/change-7517d2b2-list-details-split.md` | Added, modified, renamed | `20a094d`, `26dd391`, `a5ad8b8`, `39ac027` |
| `dev/prompt/closed/prompt-7517d2b2-list-details-split.md` | Added, renamed | `20a094d`, `7b1ae0b` |
| `dev/reports/closed/report-7517d2b2-list-details-split.md` | Added, renamed | `7b1ae0b`, `39ac027` |
| `dev/audit/closed/audit-7517d2b2-verification-2026-12-04.md` | Added, renamed | `a5d9f32`, `39ac027` |
| `dev/issue/closed/issue-ea3a0388-fill-screen-bottom-edge.md` | Added, modified, renamed | `a5ad8b8`, `39ac027` |
| `dev/change/closed/change-ea3a0388-fill-screen-bottom-edge.md` | Added, modified, renamed | `a5ad8b8`, `e6a8f52`, `39ac027` |
| `dev/prompt/closed/prompt-ea3a0388-fill-screen-bottom-edge.md` | Added, renamed | `a5ad8b8`, `fbe2ed3` |
| `dev/reports/closed/report-ea3a0388-fill-screen-bottom-edge.md` | Added, modified, renamed | `fbe2ed3`, `f252a56`, `39ac027` |
| `dev/audit/closed/audit-ea3a0388-verification-2026-12-04.md` | Added, renamed | `560103b`, `39ac027` |

No active document references the pre-move paths of the documents renamed into `closed/`.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Nonexistent Provider Path in Design §8.1

`dev/design/design-7d400678-web-gui.md:261` (line amended in v1.6):

> Uses `make_provider` and the `providers:` block from `ai/core/providers.py`.

`ai/core/README.md:19`:

> Since change-3ea20c48 (2026-12-03), `src/` holds `providers.py`, `mcp_client.py`, `manifest.py`, `stages.py`, `parser.py` and `scope.py`

`dev/issue/issue-e534ddb0-webui-planner-chat.md:27`:

> `- { name: "providers", file_path: "ai/core/src/providers.py" }`

The file `ai/core/providers.py` does not exist; the module is `ai/core/src/providers.py`.

- Classification: Confirmed.
- Severity: Low. The intended module is unambiguous from §13.0 and the work item documents.
- Resolution: change `dev/design/design-7d400678-web-gui.md` §8.1 to `ai/core/src/providers.py`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding F-02: Requirement Range in change-e534ddb0

`dev/change/change-e534ddb0-webui-planner-chat.md:64`:

> `proposed_behavior: "See prompt-e534ddb0 FR-01 to FR-11."`

`dev/prompt/prompt-e534ddb0-webui-planner-chat.md:81`:

> `description: "Twelve requirements, FR-01 to FR-12, with the tests listed under testing.unit_tests."`

The prompt's success criteria (`dev/prompt/prompt-e534ddb0-webui-planner-chat.md:184`) also require FR-01 to FR-12. The change record omits FR-12 (tests).

- Classification: Confirmed.
- Severity: Low. A verification audit that measures the implementation against the change record could omit the FR-12 test cases.
- Resolution: change `dev/change/change-e534ddb0-webui-planner-chat.md` to "FR-01 to FR-12", with a version history entry, since the record is approved.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding F-03: Reserved Plugin Ids and the Chat Routes

`ai/webui/src/plugins/README.md:46` (§3.0, document revised in v1.2):

> The ids `shell` and `events` are reserved for the server's `/api/shell` and `/api/events`.

`dev/prompt/prompt-e534ddb0-webui-planner-chat.md:92`:

> FR-09 (D, routes) In server.py (the chat is part of the shell, not a screen plugin), under /api/chat/: …

`dev/design/design-7d400678-web-gui.md:426`:

> The loader reads every plugin folder at startup, registers its routes under `/api/<id>/`

Once FR-09 is implemented, the server owns `/api/chat/`, and a plugin with id `chat` would register routes under the same prefix. The README names only `shell` and `events` as reserved. The prompt forbids editing any README file (`dev/prompt/prompt-e534ddb0-webui-planner-chat.md:73`), and its closing notes schedule only an update of `ai/core/README.md`.

- Classification: Speculative. The conflict arises when change-e534ddb0 is implemented; whether the loader must reserve `chat` depends on the implementation.
- Severity: Low.
- Resolution: after the implementation of change-e534ddb0, add `chat` to the reserved ids in `ai/webui/src/plugins/README.md` §3.0, or record in the change why no reservation is needed.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

- `dev/design/design-7d400678-web-gui.md:262` states that `stream()` is added for the OpenAI-compatible and Anthropic providers, while `prompt-e534ddb0` FR-01 makes `AnthropicProvider.stream` raise `ProviderError` and `change-e534ddb0` lists Anthropic streaming as out of scope. This agrees with requirements FR-03-02 (Anthropic listed but not usable) and is not reported as a conflict.
- The `roles.planner` to `webui.planner` rename (design v1.6) left no current reference to `roles.planner` outside the design's own amendment notes.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Recommendations

- Correct F-01 and F-02 before the verification audit of change-e534ddb0, so the audit reads consistent references.
- Decide F-03 during the planner review of the change-e534ddb0 session branch.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-05 | Initial report: F-01 and F-02 Confirmed, F-03 Speculative. |

---

Copyright (c) 2026 William Watson. MIT License.
