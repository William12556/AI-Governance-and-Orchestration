# Markdown Conflict Review — 2026-12-09 (report-c43bcc5c)

Created: 2026 December 9

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding 1: Approval with Uncommitted Documents](#40-finding-1-approval-with-uncommitted-documents)
- [5.0 Finding 2: Approval and Review Endpoints in Design §5.2](#50-finding-2-approval-and-review-endpoints-in-design-52)
- [6.0 Observations](#60-observations)
- [7.0 Recommendations](#70-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report lists statements in the Markdown documents changed in the review window that conflict with other documents of the project. Only conflicts that can be shown by quoting both sides are reported.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-08 00:54 +0100 to 2026-12-09 00:54 +0100 (Europe/Berlin).
- Commit range: `8f53f54..04aea7d` on `main` (base: the parent of `ff9092f`, the oldest commit in the window).
- Uncommitted changes: checked. The only uncommitted Markdown files are earlier reports of this task, which are excluded; no uncommitted change was reviewed.
- Documents searched: 417 Markdown files, excluding `.git/`, `.obsidian/`, `.pytest_cache/`, `node_modules/` and this task's reports.
- Assertions extracted from the added and removed lines (paths, links, identifiers, endpoints, version numbers, normative rules) were searched across all other documents. Closed prompts, audit records, Version History tables and dated reports were treated as historical.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `README.md` | Modified | `04aea7d` |
| `dev/design/design-7d400678-web-gui.md` | Modified (v1.8) | `ff9092f` |
| `dev/reports/report-b93e1a9b-webui-documents-proposals.md` | Added, then modified (v1.1) | `11ca499`, `1fe9f08` |
| `dev/prompt/closed/prompt-b93e1a9b-webui-documents-proposals.md` | Renamed from `dev/prompt/` (100 %) | `1fe9f08` |
| `dev/audit/audit-b93e1a9b-verification-2026-12-08.md` | Added | `70e7de3` |
| `dev/issue/issue-6e97d1c0-webui-approvals.md` | Added | `8a4091a` |
| `dev/change/change-6e97d1c0-webui-approvals.md` | Added | `8a4091a` |
| `dev/prompt/prompt-6e97d1c0-webui-approvals.md` | Added | `8a4091a` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding 1: Approval with Uncommitted Documents

The 2d triple allows Approve with uncommitted documents. The design's v1.4 amendment, which remains current, forbids it. The v1.9 design text that the prompt prescribes does not amend that paragraph, so applying it verbatim leaves the design contradicting itself.

`dev/design/design-7d400678-web-gui.md:504`:

> "Commit documents, then approve" (FR-07-03) and `propose_commit_message` come with the Git service in increment 3; until then the review card approves only committed documents and otherwise says that the documents must be committed first.

`dev/prompt/prompt-6e97d1c0-webui-approvals.md:150-152` (design_text (c), to be added to §7.4):

> Until increment 3 brings commit-first, Approve is allowed with uncommitted documents: the approval records them as they are, and the card says so (operator decision 2026-12-08).

Supporting statements: `dev/change/change-6e97d1c0-webui-approvals.md:52` ("Block approval while documents are uncommitted: rejected by the operator 2026-12-08") and `dev/issue/issue-6e97d1c0-webui-approvals.md:25-26` ("Approve is allowed with uncommitted documents, with a notice"). The design_text edits (a) to (e) at `prompt-6e97d1c0:137-157` touch the status line, §7.4, §9.1 and Version History only; `change-6e97d1c0:43` lists the same sections.

- Classification: Confirmed.
- Severity: Medium. After v1.9, §7.4 and §14.0 give opposite rules for the same action. An implementing session or the verification audit can judge the implementation non-conforming against §14.0, or a later increment can reinstate the block.
- Resolution: change `prompt-6e97d1c0` before implementation by adding a design_text edit that amends `design-7d400678:504` (for example, replacing the clause after "until then" with a reference to the v1.9 rule in §7.4), and add §14.0 to `affected_designs` in `change-6e97d1c0`.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding 2: Approval and Review Endpoints in Design §5.2

The change document cites design §5.2 for a request body and a route that §5.2 does not contain, and the v1.9 design text does not update §5.2.

`dev/change/change-6e97d1c0-webui-approvals.md:68`:

> New routes POST /api/reviews and POST /api/approvals {uuid, stage, session, review} (design §5.2; commit_first comes with increment 3).

`dev/design/design-7d400678-web-gui.md:123`:

> | Approvals | `POST /api/approvals` `{uuid, stage, commit_first}` | Run the approval sequence (FR-07) |

§5.2 (`design-7d400678:115-134`) has no `/api/reviews` entry. `prompt-6e97d1c0:79` (FR-04) specifies the body `{uuid, stage, session, review}`; `issue-6e97d1c0:36` names §5.2 among the affected design sections, while `change-6e97d1c0:43` and the design_text at `prompt-6e97d1c0:137-157` do not include it.

- Classification: Confirmed.
- Severity: Low. The prompt's FR-02 and FR-04 are explicit, so the implementation is not at risk; the design's endpoint table will be wrong after 2d.
- Resolution: change `prompt-6e97d1c0` to add a §5.2 edit to design_text (the `POST /api/reviews` route and the `{uuid, stage, session, review}` body, with `commit_first` deferred to increment 3), and add §5.2 to `affected_designs` in `change-6e97d1c0`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- `design-7d400678:206` (§7.4 item 3, "Call the `approve()` function of `approve.py`") contradicts `design-7d400678:503` (approvals "run `approve.py <uuid> <stage>` as a subprocess … the GUI does not import engine code"). The contradiction predates the window; design_text edit (b) of `prompt-6e97d1c0:139-143` removes it.
- `design-7d400678:285` classifies `assess_approval` as kind "GUI, proposal", while `prompt-6e97d1c0:78` defines it as a recording-only tool that appends an assessment event. This depends on how "proposal" is read and is not reported as a finding.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recommendations

1. Amend `prompt-6e97d1c0` design_text before the implementing session starts: add the §14.0 edit (Finding 1) and the §5.2 edit (Finding 2).
2. Add §5.2 and §14.0 to `affected_designs` in `change-6e97d1c0`.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-09 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
