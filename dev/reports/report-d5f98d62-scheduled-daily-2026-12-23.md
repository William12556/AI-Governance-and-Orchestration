Created: 2026 December 23

# Markdown Conflict Review — 2026-12-23 (report-d5f98d62)

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Write Scope of Audit Runs](#40-finding-1-write-scope-of-audit-runs)
- [5.0 Finding 2: Archiving the Audit Report Before Reset](#50-finding-2-archiving-the-audit-report-before-reset)
- [6.0 Finding 3: Endpoint List of the Design](#60-finding-3-endpoint-list-of-the-design)
- [7.0 Finding 4: Document Versions in the Task Register Row](#70-finding-4-document-versions-in-the-task-register-row)
- [8.0 Recommendations](#80-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in the Markdown documents changed in the review window that conflict with other documents of the project. Only conflicts substantiated by quoted passages are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-22 00:54 +0100 to 2026-12-23 00:54 +0100 (Europe/Berlin).
- Commit range: `a2727a0..c1c7204` (base is the parent of the oldest commit in the window, `8b8a353e`).
- Uncommitted changes: checked; the working tree held no uncommitted or untracked `*.md` changes.
- Documents searched: 581 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and the scheduled reports.
- Changed documents: 47. `dev/audit/audit-af917615-verification-2026-12-21.md` appears in the diff of the range but was committed before the window and is not included.
- Audit records, closed prompts, implementation reports and Version History rows were treated as historical. The copy below `dev/smoke/` is a test fixture and was not treated as guidance.
- Internal links and heading anchors of all changed documents were checked; none is broken.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `CLAUDE.md` | Modified | f46affee |
| `README.md` | Modified | f46affee |
| `ai/core/README.md` | Modified | f46affee, e6e74230 |
| `ai/engine/doc/guide-engine-operations.md` | Modified | f46affee, 001cf137, 75805394 |
| `ai/governance/software-engineering/governance.md` | Modified | f46affee |
| `ai/governance/software-engineering/primer.md` | Modified | f46affee |
| `ai/webui/doc/guide-webui.md` | Modified | 74ab6456, 8452e957, f46affee, 001cf137, 75805394, fbd35629 |
| `ai/webui/src/plugins/README.md` | Modified | 74ab6456, f46affee, d66298a8, 68f7474f, 980fd77c, 977c426f, fbd35629 |
| `dev/README.md` | Modified | a74012a0 |
| `dev/audit/audit-3da86f31-verification-2026-12-22.md` | Added | 9f5b69e1, ee7e3aaf |
| `dev/audit/audit-6a18c2a1-verification-2026-12-22.md` | Added | 68956474 |
| `dev/audit/audit-9dac8a16-verification-2026-12-22.md` | Added | 871758ff, ba78a2bb, 97acd45c |
| `dev/audit/audit-a0ffeb1d-verification-2026-12-22.md` | Added | ee7e3aaf |
| `dev/audit/audit-a4efecdd-verification-2026-12-22.md` | Added | de45bf86 |
| `dev/change/change-3a3db5d6-webui-rc1-completion.md` | Added | f5f17402 |
| `dev/change/change-3da86f31-webui-settings.md` | Added | a74012a0 |
| `dev/change/change-6a18c2a1-webui-b1-remediation.md` | Added | e297db0c, a7ef4490 |
| `dev/change/change-9dac8a16-webui-rc1-remediation.md` | Added | ba03f106, 19bd23a5 |
| `dev/change/change-a0ffeb1d-webui-hardening-services.md` | Added | a74012a0, 964018cd, bda812c6 |
| `dev/change/change-a4efecdd-webui-hardening-screens.md` | Added | a74012a0, bda812c6 |
| `dev/change/change-ee853b77-webui-rc1-gate-findings.md` | Added | 97acd45c, c1c72049 |
| `dev/design/design-7d400678-web-gui.md` | Modified | a74012a0, bda812c6, ba03f106, f5f17402, c1c72049 |
| `dev/issue/issue-3a3db5d6-webui-rc1-completion.md` | Added | f5f17402 |
| `dev/issue/issue-3da86f31-webui-settings.md` | Added | a74012a0 |
| `dev/issue/issue-6a18c2a1-webui-b1-remediation.md` | Added | e297db0c |
| `dev/issue/issue-9dac8a16-webui-rc1-remediation.md` | Added | ba03f106 |
| `dev/issue/issue-a0ffeb1d-webui-hardening-services.md` | Added | a74012a0 |
| `dev/issue/issue-a4efecdd-webui-hardening-screens.md` | Added | a74012a0 |
| `dev/issue/issue-ee853b77-webui-rc1-gate-findings.md` | Added | 97acd45c, c1c72049 |
| `dev/prompt/closed/prompt-3a3db5d6-webui-rc1-completion.md` | Added, then renamed to `closed/` | f5f17402, 339d90e9 |
| `dev/prompt/closed/prompt-3da86f31-webui-settings.md` | Added, then renamed to `closed/` | a74012a0, e239374a |
| `dev/prompt/closed/prompt-6a18c2a1-webui-b1-remediation.md` | Added, then renamed to `closed/` | e297db0c, 90e5bbb8 |
| `dev/prompt/closed/prompt-9dac8a16-webui-rc1-remediation.md` | Added, then renamed to `closed/` | ba03f106, 5e4a32d6 |
| `dev/prompt/closed/prompt-a0ffeb1d-webui-hardening-services.md` | Added, then renamed to `closed/` | a74012a0, 964018cd, 1d6b774b |
| `dev/prompt/closed/prompt-a4efecdd-webui-hardening-screens.md` | Added, then renamed to `closed/` | a74012a0, 964018cd, bda812c6, f2d09104 |
| `dev/prompt/prompt-ee853b77-webui-rc1-gate-findings.md` | Added | 97acd45c, c1c72049 |
| `dev/reports/report-3a3db5d6-webui-rc1-completion.md` | Added | 339d90e9 |
| `dev/reports/report-3da86f31-webui-settings.md` | Added | e239374a |
| `dev/reports/report-6a18c2a1-webui-b1-remediation.md` | Added | 90e5bbb8 |
| `dev/reports/report-9dac8a16-webui-rc1-remediation.md` | Added | 5e4a32d6, f1eb1a08, 97acd45c |
| `dev/reports/report-a0ffeb1d-webui-hardening-services.md` | Added | 1d6b774b, e457242e |
| `dev/reports/report-a4efecdd-webui-hardening-screens.md` | Added | f2d09104 |
| `dev/requirements/requirements-7d400678-web-gui.md` | Modified | c1c72049 |
| `dev/task.md` | Modified | e297db0c, a7ef4490, a74012a0, ba03f106, f5f17402, 97acd45c, c1c72049 |
| `docs/claude/primer.md` | Modified | f46affee |
| `docs/guide-install.md` | Modified | f46affee |
| `docs/guide-orchestration.md` | Modified | f46affee |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Write Scope of Audit Runs

`ai/engine/doc/guide-engine-operations.md:334` (§8.7, changed in the window):

> For a T03 prompt task the worker may write only the prompt's `deliverable.files`, the governance model's `writable_paths` (SE: `tests/`) and the state directory (change-bdc6820f). Free-text tasks keep project-root containment, without the audit folder.

`dev/design/design-7d400678-web-gui.md:256` (§7.9, changed in the window):

> An audit run writes in the state folder only: when the audit recipes are selected and the task is not a T03 prompt, the worker's write scope is the state folder (v1.27, change-6a18c2a1).

`ai/webui/doc/guide-webui.md:187` (§10.0, changed in the window) agrees with the design: "The run writes in the engine state only".

An audit run with a free-text task is, according to the engine guide, contained only by the project root less the audit folder; according to the design and the GUI guide, it may write only in the state folder. The engine guide omits the rule introduced by change-6a18c2a1 (FR text: "When the audit recipes are selected and the task is not a T03 prompt, the worker's write scope is the state folder only.").

- Classification: Confirmed.
- Severity: Low. The implemented scope is stricter than the engine guide states; a reader or recipe author relying on the engine guide expects writes outside the state folder to succeed and meets refusals.
- Resolution: `ai/engine/doc/guide-engine-operations.md` §8.7 should state that a run with the audit recipes and no T03 prompt writes only in the state folder.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Archiving the Audit Report Before Reset

`ai/engine/doc/guide-engine-operations.md:67` (§2.3, changed in the window):

> The audit index and report are removed: copy them to `ai/workspace/audit/` before resetting when the audit run did not end with SHIP. After an audit run ends with SHIP the engine copies the index and the report there itself, as `audit-<uuid>-index.md` and `audit-<uuid>-report.md`

`ai/governance/software-engineering/doc/guide-audit-loop.md:217` and `docs/guide-audit-loop.md:217` (§7.3, followed by §7.4 Reset engine state):

> `cp ai/state/audit-report.md ai/workspace/audit/audit-<uuid>-<name>.md`

The audit-loop guide instructs an unconditional manual copy under a descriptive name before every reset. The engine guide limits the manual copy to runs that did not end with SHIP, because the engine archives the pair itself after SHIP. Following the audit-loop guide after a SHIP leaves two copies of one report in `ai/workspace/audit/` under different names; the Audits screen lists both reports and asks for dispositions on each. The audit-loop guide also does not mention the index, which reset now removes.

- Classification: Confirmed.
- Severity: Low.
- Resolution: both copies of `guide-audit-loop.md` §7.3 should follow the engine guide: no manual copy after SHIP; otherwise copy the report and the index under the names the engine uses. §7.5 (`mv … audit-<uuid>-<name>.md`) should be aligned with the same names.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Finding 3: Endpoint List of the Design

`dev/design/design-7d400678-web-gui.md:119-121` (§5.2, changed in the window):

> | Status | `GET /api/dashboard/`, `GET /api/dashboard/activity`, `GET /api/chat/bound`, `POST /api/chat/summary` | …
>
> | Work items | `GET /api/items`, `GET /api/items/{uuid}` | …
>
> | Documents | `GET /api/docs`, `GET /api/docs/view?path=<document>`, `POST /api/docs/{uuid}/{kind}` | …

`dev/design/design-7d400678-web-gui.md:701` (Version History): "1.27 … §5.2 routes aligned with the code"; row 1.30 names "related documents" among the §5.2 amendments.

`ai/webui/src/plugins/README.md:63-65` (§4.0, changed in the window, "rows and routes of all plugins checked against the code"):

> `dashboard` … `GET /api/dashboard/compliance`
>
> `items` … `GET /api/items/activity?uuid=`, `GET /api/items/related?uuid=`, `GET /api/items/stages`
>
> `docs` … `GET /api/docs/related?path=`

The routes exist in `ai/webui/src/plugins/dashboard/routes.py`, `items/routes.py` and `docs/screen.js`. Design §5.2 omits them while its version history states that §5.2 matches the code.

- Classification: Speculative. §5.2 does not declare itself exhaustive; the conflict rests on the version-history claim.
- Severity: Low.
- Resolution: `dev/design/design-7d400678-web-gui.md` §5.2 should add the compliance, activity, stages and related routes at its next revision.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Finding 4: Document Versions in the Task Register Row

`dev/task.md:37` (Status column of the `7d400678` row, changed in the window):

> 2 with an open part: FR-05-01 amended by requirements v1.2 and design v1.31

`dev/task.md:37` (References column of the same row):

> `requirements-7d400678` v1.1; `design-7d400678` v1.26 §14.1

The row cites requirements v1.1 and design v1.26 as its references while its own status text records requirements v1.2 and design v1.31, which are the current versions of both documents.

- Classification: Confirmed.
- Severity: Low.
- Resolution: the References column of the `7d400678` row in `dev/task.md` should cite requirements v1.2 and design v1.31.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Recommendations

1. Add the audit-run write scope to `guide-engine-operations.md` §8.7 (Finding 1).
2. Align both copies of `guide-audit-loop.md` §7.3 to §7.5 with the archiving rule of `guide-engine-operations.md` §2.3 (Finding 2).
3. Complete design §5.2 at the next design revision (Finding 3).
4. Update the References column of the `7d400678` row in `dev/task.md` (Finding 4).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial report (scheduled daily Markdown conflict review) |

---

Copyright (c) 2026 William Watson. MIT License.
