Created: 2026 November 26

# Markdown Conflict Review — 2026-11-26 (report-7aca6ac1)

**UUID:** `7aca6ac1`
**Captured:** 2026-11-26
**Status:** Open

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 F-01 T03 Schema Enum Omits mistral_vibe](#40-f-01-t03-schema-enum-omits-mistral_vibe)
- [5.0 F-02 Audit Loop Guides Omit Mitigation of High Findings](#50-f-02-audit-loop-guides-omit-mitigation-of-high-findings)
- [6.0 F-03 README Lists Document Authoring as Planned](#60-f-03-readme-lists-document-authoring-as-planned)
- [7.0 F-04 D-17 Cites the Wrong Overwatch Constraint](#70-f-04-d-17-cites-the-wrong-overwatch-constraint)
- [8.0 F-05 Phase Numbering in design-63c98596](#80-f-05-phase-numbering-in-design-63c98596)
- [9.0 Observations](#90-observations)
- [10.0 Recommendations](#100-recommendations)
- [Version History](#version-history)

---

## 1.0 Purpose

This report records the nightly review of Markdown documents changed in the window for statements that conflict with other documents in the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-11-25 00:54 +0100 to 2026-11-26 00:54 +0100 (Europe/Berlin).
- Commit range: `b04dcb29..HEAD` (`85f24ed9`, `044816a3`, `63f279ee`).
- Uncommitted changes: checked; none to Markdown files.
- Excluded: this task's own reports, including the three scheduled reports moved to `dev/reports/closed/`.
- Documents searched: 341 Markdown files.
- Assertions extracted from added and removed lines were searched across all other non-excluded documents. Internal links and heading anchors of the changed documents were checked; none is broken.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `ai/governance/software-engineering/governance.md` | Modified | `63f279ee` |
| `ai/governance/software-engineering/templates/T03-prompt.md` | Modified | `63f279ee` |
| `ai/governance/software-engineering/templates/T08-audit.md` | Modified | `63f279ee` |
| `ai/profiles/mistral-vibe.md` | Modified | `63f279ee` |
| `dev/task.md` | Modified | `044816a3`, `63f279ee` |
| `ai/governance/software-engineering/doc/guide-audit-loop.md` | Modified | `044816a3` |
| `docs/guide-audit-loop.md` | Modified | `044816a3` |
| `ai/profiles/README.md` | Modified | `044816a3` |
| `dev/README.md` | Modified | `044816a3` |
| `docs/guide-profile-selection.md` | Modified | `044816a3` |
| `dev/reports/closed/report-b3a503a2-autonomous-session-2026-11-14.md` | Renamed from `dev/reports/` | `044816a3` |
| `dev/proposals/proposal-5bcd46ad-ai-go-pivot.md` | Modified | `85f24ed9` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 F-01 T03 Schema Enum Omits mistral_vibe

`ai/governance/software-engineering/templates/T03-prompt.md:26` (added):

> `target_profile: ""  # engine, claude_code, claude_omlx, or mistral_vibe — governs tactical_brief requirement`

`ai/governance/software-engineering/templates/T03-prompt.md:221-227` (schema, unchanged):

> `target_profile:` / `type: string` / `enum:` / `- engine` / `- claude_code` / `- claude_omlx` / `- ael`

`ai/governance/software-engineering/governance.md:921` and `ai/profiles/mistral-vibe.md:104` now direct the planner to set `target_profile: mistral_vibe`. A prompt that does so fails validation against the template's own schema.

- Classification: Confirmed (internal contradiction within T03).
- Severity: High.
- Resolution: add `mistral_vibe` to the `target_profile` enum in `T03-prompt.md` and record it in T03 Version History 1.17.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 F-02 Audit Loop Guides Omit Mitigation of High Findings

`ai/governance/software-engineering/doc/guide-audit-loop.md:185` and `docs/guide-audit-loop.md:185` (added in `044816a3`):

> `| critical, high | Security risk, data loss potential, or critical conformance violation | Remediated before audit closure |`

`ai/governance/software-engineering/governance.md:422-423` (changed in `63f279ee`, five minutes later):

> `- Critical: remediated before audit closure (P02.6)`
> `- High: remediated, or mitigated with documented human acceptance, before audit closure (P02.6, P02.8.1)`

Both guides state that their table follows P02.11. Governance 12.14 split critical and high; the guides were aligned with 12.13 and still require remediation of every high finding.

- Classification: Confirmed.
- Severity: Medium.
- Resolution: change both copies of `guide-audit-loop.md` §6.0 to separate rows for critical and high, matching P02.11.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 F-03 README Lists Document Authoring as Planned

`dev/proposals/proposal-5bcd46ad-ai-go-pivot.md:56` (added):

> `| D-17 | The second governance model (document authoring), planned as a demonstrator, is withdrawn. A further governance model is added only when a concrete use exists. ...`

`README.md:45` and `README.md:52`:

> `Items marked *Planned* do not yet exist.`
> `| Document authoring | *Planned* |`

- Classification: Confirmed.
- Severity: Medium. The README is the public entry point and presents a withdrawn item as planned.
- Resolution: remove the row from `README.md` §2.1, or mark it withdrawn; the `User-defined models` row is unaffected.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 F-04 D-17 Cites the Wrong Overwatch Constraint

`dev/proposals/proposal-5bcd46ad-ai-go-pivot.md:56` (added):

> `It has write access, which supersedes the read-only constraint (CON-07) and the static-HTML, no-server architecture of Project Overwatch for the GUI.`

`dev/requirements/requirements-0c6aedee-project-overwatch.md:65` and `:71`:

> `| CON-01 | Read-only. The tool must not create, edit, or delete any file in ...`
> `| CON-07 | Document authorship (creation of any governance document) remains exclusively a Strategic Domain function. The tool must not create, propose, pre-fill, or stage document content of any kind. |`

The read-only constraint is CON-01. CON-07 is the document-authorship constraint. A reader may conclude that D-17 lifts the prohibition on GUI-authored documents, or that CON-01 still binds the GUI.

- Classification: Confirmed (mis-citation). Whether D-17 also intends to supersede CON-07 is Speculative.
- Severity: Medium.
- Resolution: correct D-17 in the proposal to cite CON-01, and state explicitly whether CON-07 still applies to the Phase 3 GUI.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 F-05 Phase Numbering in design-63c98596

`dev/proposals/proposal-5bcd46ad-ai-go-pivot.md:173` and `:175` (added):

> `| 3 | Web GUI | — |` (table row) and `The former Phase 3 (second governance model: document authoring) was withdrawn (D-17).`

`dev/design/design-63c98596-recursive-governance-cycle.md:432`, `:434`, `:435`, `:436`:

> `| Phase 3: second governance model (document authoring) under ai/governance/<name>/ | proposal-5bcd46ad; ... | Tests per-model ceilings and plan-check inputs (§5.3, §6.2) |`
> `... | Only arises with a second governance model (Phase 3, above) |`
> `| Phase 4: central web GUI; ai/webui/ is its component | proposal-5bcd46ad; report-14cf601f | ...`
> `... | Reconsidered within Phase 4 |`

design-63c98596 §10.2 is part of an active concept (v0.2) and cites proposal-5bcd46ad as the source of these phase numbers. The concept also relies on the withdrawn second model to test per-model ceilings.

- Classification: Confirmed for the numbering. The effect on the concept's test plan (§5.3, §6.2) is Speculative.
- Severity: Low.
- Resolution: update the §10.2 transfer table of `design-63c98596`: web GUI as Phase 3; the second-governance-model row marked withdrawn (D-17), with the dependent test inputs reconsidered.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

1. `dev/requirements/requirements-14e05e35-engine-generalisation.md:242-243` assigns document authoring to Phase 3 and the web GUI to Phase 4. The document records the closed Phase 2 scope and is treated as historical; it is not reported as a finding.
2. `ai/engine/doc/guide-engine-operations.md:229` names only `claude_code` and `claude_omlx` as profiles that do not use `tactical_brief`. The statement is incomplete after governance 12.14 but does not contradict it.
3. `dev/smoke/ai/` holds an older copy of the framework (for example `dev/smoke/ai/governance/software-engineering/templates/T08-audit.md:73` still lists `follow_up`). It is a smoke-test fixture and was not treated as current guidance.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Recommendations

1. Correct F-01 first; it causes schema-validation failure for any prompt that follows the new governance text.
2. Align both copies of `guide-audit-loop.md` with governance 12.14 P02.11 (F-02).
3. Update `README.md` §2.1 and proposal D-17 (F-03, F-04).
4. Update the transfer table of `design-63c98596` when the concept is next revised (F-05).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-11-26 | Initial report: F-01 to F-05. |

---

Copyright (c) 2026 William Watson. MIT License.
