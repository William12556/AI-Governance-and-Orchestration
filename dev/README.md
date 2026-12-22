Created: 2026 October 23

# Framework Development (dev/)

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Governance](#20-governance)
- [3.0 Folder Map](#30-folder-map)
- [4.0 Task Register](#40-task-register)
- [5.0 Requirements](#50-requirements)
- [6.0 Repository Layout](#60-repository-layout)
- [7.0 Release and Stabilisation](#70-release-and-stabilisation)
- [Version History](#version-history)

---

## 1.0 Purpose

`dev/` holds the artefacts for extending AI-G&O itself. It exists only in
this repository. `bin/propagate.sh` copies `ai/` only, so nothing in `dev/`
and nothing in this document reaches downstream projects.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Governance

1. Framework development follows `ai/governance/software-engineering/governance.md`, with `dev/` in place of `ai/workspace/`.
2. Where this document and `governance.md` differ, this document applies to `dev/`.
3. Prompt documents (T03) are exempt from the Version History requirement; their `iteration` field and git history record changes.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Folder Map

| Folder | Content |
|---|---|
| `issue/`, `change/`, `prompt/` | T06/T07/T03 triples; closed triples in `closed/` |
| `audit/` | Audits; closed audits in `closed/` |
| `requirements/`, `design/` | Framework requirements and designs; superseded documents in `closed/` |
| `proposals/`, `reports/` | Proposals and reports; closed documents in `closed/` |
| `smoke/`, `smoke-fixtures/` | Engine smoke-test harness and fixtures |
| `eval/` | Evaluation probes |
| `tools/` | Migration scripts and mapping files |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Task Register

1. `dev/task.md` is the single register of open framework work. It follows governance P00.20, with the location `dev/task.md` in place of `ai/task.md`.
2. It holds all open work: open triples, items not yet raised as a triple, and deferred or parked items.
3. Format: one table with the columns ID, Item, Status and References. Status starts with one keyword: `Active`, `Planned`, `Open — not raised`, `Deferred` or `Parked`.
4. A row is removed once its outcome is recorded (a closed triple, or an explicit drop). Git history preserves prior state.
5. It is exempt from document conventions: no table of contents, section numbering or version history.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Requirements

1. Requirements for extending AI-G&O are held in `dev/requirements/`.
2. Format: prose with FR/NFR/CON tables. The T01 YAML template is not used.
3. T01 applies to downstream project requirements, where a local model consumes them.

Moved from governance P11.7 (governance 12.4).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Repository Layout

1. The governance P10.6 folder structure applies to downstream projects, not to this repository.
2. This repository has no `ai/workspace/`; `dev/` takes its place.
3. Top level: `ai/` (framework, propagated), `bin/` (framework scripts), `dev/` (this folder), `docs/` (user guides), `tests/` (framework tests), plus `CLAUDE.md`, `README.md` and `LICENSE`.

Moved from governance P10.6 and corrected (governance 12.4).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Release and Stabilisation

1. Audits of framework changes follow governance P02.10 (audit classes) and P02.11 (triage and stop conditions). An open register row does not by itself prevent a release.
2. A release is done when:
   - no critical, high or medium finding is open;
   - no security-relevant low finding is open;
   - the full test suite passes on macOS;
   - `linter.py` and `protocol_checker.py` report 0 errors on `dev/`.
3. A freeze starts with each release. It ends by operator decision; it has no fixed length.
4. During a freeze, a change is made only for a defect observed in use on a downstream test project (GTach, solax-modbus) that is of medium severity or higher, or security-relevant. Other work waits in `dev/task.md` with status `Deferred — post-release`.
5. Releases are propagated to the downstream test projects GTach and solax-modbus.

### 7.1 RC1 Build Exception (Web GUI)

Applies only to the RC1 batches of `design-7d400678` §14.1 (A, C1, B, C2 and hardening). It ends when the RC1 release gate (item 2 above) is met. Approved by the operator 2026-12-19.

1. Each batch is one issue, change and prompt.
2. The session works through the batch's screens on its own: it commits per screen, fixes its own test failures, and records each judgement call as a deviation in the implementation report. It stops only on a conflict with the design, the requirements or existing tests.
3. Each batch has one verification audit and at most one remediation round. The remediation round covers only medium or higher findings and security-relevant findings.
4. No new change is raised for low findings, observations or usability items during batches A to C2. The session lists them in its implementation report; the planner records them in `dev/task.md` for the hardening batch.
5. One combined live check follows hardening. It checks each screen against the prototype (`requirements-7d400678` V-10).
6. At most two sessions run at a time: A with C1, then B with C2, under the shared touch-point rules of `design-7d400678` §14.2. From 2026-12-22 (operator decision) one session works through the remaining prompts in order on one branch: 6a18c2a1, 3da86f31, a0ffeb1d, a4efecdd. The full suite passes before the next prompt starts. The audits follow in a separate session, one report per change.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-10-23 | Initial document: dev/ rules moved out of governance.md (P11.7, P10.6 repository note) and the project instructions; task register replaces dev/todo.md and dev/backlog.md |
| 1.1 | 2026-11-14 | Layout conformance with README.md v4.5: Table of Contents formatted as a bulleted list (dev/task.md work item 7a) |
| 1.2 | 2026-11-18 | §7.0 Release and Stabilisation: release definition of done, freeze rule, downstream test projects (governance 12.13) |
| 1.3 | 2026-11-25 | §2.0 item 3: prompt documents exempt from the Version History requirement (report-882c2104 F-01) |
| 1.4 | 2026-12-19 | §7.1 RC1 build exception for the web GUI batches (operator decisions 2026-12-18; approved 2026-12-19) |
| 1.5 | 2026-12-22 | §7.1 item 6: one session for the remaining RC1 prompts, audits afterwards (operator decision 2026-12-22) |

---

Copyright (c) 2026 William Watson. MIT License.
