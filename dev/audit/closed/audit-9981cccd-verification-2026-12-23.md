# Verification Audit — RC1 State Reads and Addresses (change-9981cccd)

Created: 2026 December 23

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Points Examined Closely](#50-points-examined-closely)
- [6.0 Closed Findings](#60-closed-findings)
- [7.0 Mutations, Suite and Checkers](#70-mutations-suite-and-checkers)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Recommendation](#110-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-9981cccd v1.2, the remediation of audit-ee853b77. No other change was audited.
- **State audited:** `origin/main` at `d0c4a444bb94b5fc14b7cc8ea4a6c4ab9fbee56a`. Commits `754d8ee`, `abed35a`, `3fdd511`, `278f659`, `37c5e65`, `2e00f54`; base `690be9e`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than this audit.
- **Verdict:**
  - FR-01, FR-02 and FR-03 are met. FR-01 has one edge case of info severity (F-03).
  - F-01 to F-03, O-01, O-03, O-06 and O-07 of audit-ee853b77 are closed (§6.0).
  - X1 to X13 are killed. One additional read, in a branch that no code calls, survives (F-04).
  - Suite: 2969 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.14.6. Both checkers: 0 errors.
- **Findings:** 2 low, 1 of them security-relevant; 2 info. No critical, high or medium finding.
  - **F-01 (low, security-relevant):** a piece of the secret key can remain in an error text when a part of `base_url` overlaps the beginning of the key there. Before the change the whole key was replaced.
  - **F-02 (low, not security-relevant):** an `audit-index.md` that is a link switches off the scope lock and the coverage check, so an audit run with open items ends with SHIP. Before the change it did not.
  - **F-03 (info):** `--task` with another name of the state folder still reads a linked task file.
  - **F-04 (info):** a surviving mutation in an unused branch.
- **Stop condition (P02.11):** **not met** for change-9981cccd, because of F-01 alone; **met** for change-ee853b77 (§11.0).
- **Release gate, findings part (dev/README.md §7.0 item 2): not met,** because F-01 is open.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.10 and P02.11; issue, change v1.2, closed prompt and report of the change; audit-ee853b77; design-ael-orchestrator §5.4 and §5.8.
- **Code read:** the complete diff `690be9e..2e00f54`, both new test files and both changed guides.
- **Environment:** Linux; Python 3.11.18 and 3.14.6; aiohttp 3.14.5, pytest 9.2.0, openai 3.76.1, anthropic 2.25.0. All keys and addresses were dummies; all servers were local stubs.
- **Mutations:** each in its own clone of `d0c4a44`, against both new test files and `test_rc1_gate_engine.py` (236 tests), with Python 3.11.18; two unmutated clones as control.
- **Probes** (scratch, written anew, not committed), with controls at `690be9e`:
  - **P1:** `GET /api/chat/bound` with 15 model lists, again after 11 s and after one simulated day; 22 odd values at each of 21 places of `ai/config.yaml`; 15 complete or missing configuration files.
  - **P2:** `await_ready`, `complete` and `stream` of the three provider kinds: 16 values at 8 places of the address against 7 forms of repetition, and 5 other server behaviours (34,494 texts); `main_async` with 36 combinations; `_completion_with_retry` with 18.
  - **P4:** the engine with each of 20 state files and old logs as a link, before the start in three modes and during the work or the review, and with all of them at once (103 runs); three spellings of `--task`.
  - **P6 (point a):** 18 audit runs with nine states of `audit-index.md`, before and during the run, at both revisions.
  - **P7 (point b):** 12 overlaps of key and address part; the engine with three provider kinds and four routes of the GUI.
- **Judged by the change's tests and mutations only:** the linked state folder (J8, X13).
- **Not done:** the suite on macOS (operator); a browser smoke.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 State files | `ai/engine/src/orchestrator.py:176` (`_state_bytes`), `:192` (`_state_text`) with twelve callers; appends `:204`; copies `:228` (`_write_new`), `:816`, `:822`, `:1402`; linked folder `:215`, called at `:814`, `:1389`; `STOP` `:571`, `:601`; `BLOCKED.md` `:2642`; `ai/engine/src/gates.py:75`. P4: in 103 runs no text of a target in log, console, archive or request, and no target changed; at `690be9e` the text appeared for `BLOCKED.md`, `STOP`, `audit-index.md`, `audit-report.md` and old logs. X8 to X13 killed | **Met**; edge case F-03 |
| "A run still ends as it does now" | P4: the exit code differs from `690be9e` for `audit-index.md` only, apart from the refused `--task` | Met for the two files the sentence names; **not for `audit-index.md` (F-02)** |
| FR-02 Address parts | `ai/core/src/providers.py:233` (`_address_parts`), `:257` (`_redacted`), `:273` (`_without_address`), `:425`, `:741`; unchained errors `:576`, `:781`, `:794`, `:798`; `ai/webui/src/chat/runner.py:918` (redact, then cut), `ai/webui/src/chat/omlx_admin.py:76`. P2: no dummy in any of the 36 runs and 18 retries (at `690be9e`: 12 and 12). X1 to X4 killed | **Met**; introduced defect F-01 |
| FR-02, limits | In P2 only two forms showed a value: HTML-escaped `'`, and `+` shown as a space by a server that decodes the query as a form. The server changes the value in both, which v1.2 leaves out of scope | Within the accepted limits |
| FR-03 Bound models | `ai/webui/src/chat/omlx_admin.py:108` (`load_state`); `ai/webui/src/chat/runner.py:954` (key), `:970` (`finally`), `:972` (`_bound_answer`), `:886` (`_omlx_key`). P1: 200 in all cases; the right state after 11 s. At `690be9e` the lists `5`, `true` and `1.5` gave 500 even after one day. X5 to X7 killed | **Met** |
| Guides | `ai/webui/doc/guide-webui.md` v1.6 §10.0, §17.0; `ai/engine/doc/guide-engine-operations.md` v1.42 §2.4, §3.0 | Met; §2.4 is incomplete (F-02) |
| Commit scope | The six commits touch only files of `deliverable.files`; `53a919c` adds the report and moves the prompt. No existing test file is changed | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

| Item of report-9981cccd | Assessment |
|---|---|
| §5.1 list of state reads | **Complete** for `ai/engine/src/`. A search found no other read, append or copy |
| §5.2 error texts | **Confirmed.** Every place that formats a provider's error uses `redact` |
| §5.3, 1 unchained errors, 2 second pass, 3 trailing `/`, 4 cut after redaction | **Accept** |
| §5.3, 5 key, 6 other causes | **Accept.** P1 |
| §5.3, 7 one warning | **Accept.** For `work-summary.txt` the syntax gate adds a second one |
| §5.3, 8, 9, 10 | **Accept** |
| §5.3, 11 `--task`, run log | **Accept, incomplete:** the folder is compared by its spelling (F-03) |
| §3.0, X8 "twelve reads" | **Incomplete.** There are thirteen; the one left out survives (F-04) |
| §6.0, 1 and 2 limits of FR-02 | Accepted by change v1.2 |
| §6.0, 3 HTTP 500 for a value that PyYAML cannot convert | Not repeated; recorded in `dev/task.md` |
| §6.0, 4 linked audit index | **Confirmed, understated.** It is new for a link and changes the end of the run (F-02) |
| §6.0, 5 and 6 | **Accept**; macOS outstanding (operator) |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Points Examined Closely

### 5.1 Audit Index That Is a Link or Missing (a)

**For a link: yes, a SHIP without the checks is easier than at `690be9e`. For a missing index: no, the behaviour is the same.** In P6 the reviewer answered SHIP in every run.

| `audit-index.md` | `690be9e` | `d0c4a44` |
|---|---|---|
| Regular, open items | No SHIP | No SHIP |
| **Link to an index with open items, from the start** | **No SHIP** (coverage check) | **SHIP** |
| **The same link, made during the run** | **No SHIP** | **SHIP** |
| Link to an index with all items checked, to a text without items, to `/dev/null` | SHIP | SHIP |
| Regular, but emptied or all items checked during the run | SHIP | SHIP |
| Missing or dangling from the start | Loop recipes; SHIP | The same |
| Removed or dangling during the run | SHIP | SHIP |

- **Cause:** `_parse_audit_items` (`orchestrator.py:2346`) returns no items for a link. `_check_audit_scope` and `_count_unchecked_audit_items` read "no items" as "nothing to check", while `_select_recipe_set` still selects the audit recipes.
- **Further effects:** the worker gets no next item when the link is there from the start, and the archive holds the report without its index.
- **What the operator sees:** one warning in the log that the file is not read. Nothing says that the checks are off.
- **Not security-relevant:** whoever can make the link can also empty, check off or remove the file, with the same result at both revisions. The worker can do the first two with its normal tools. The case that remains is a link that the operator or a script makes in good faith.

### 5.2 Overlap of an Address Part with the Secret Key (b)

**Yes, a piece of the key can remain.** `_redacted` replaces matches from left to right. An address part that begins before the key and ends inside it is replaced first; the rest of the key is then no longer found.

| Dummy key `KEYID123.SECRETdummy` and address | Text of the server | Result |
|---|---|---|
| `?key=KEYID123` | `Incorrect API key=KEYID123.SECRETdummy` | `Incorrect API API-KEY-REDACTED.SECRETdummy` |
| `;key=KEYID123` | `bad ;key=KEYID123.SECRETdummy` | `bad ;API-KEY-REDACTED.SECRETdummy` |
| `?k=KEYI` | `k=KEYID123.SECRETdummy` | `API-KEY-REDACTEDD123.SECRETdummy` |
| `?key=KEYID123` | the key without `key=` before it | Key replaced completely |
| The key itself in the address, with or without more text | the key, with or without its name | Key replaced completely |
| An address part inside the key, or directly before it | the key | Key replaced completely |

- **At `690be9e`** the key was replaced completely in all rows, because it was the only text looked for.
- **End to end, first row:** the piece `SECRETdummy` is in the engine log, `BLOCKED.md`, the blocked detail and the console for all three provider kinds. In the GUI, with the address of the second row, it is in the model information, the answer to Load, the model list and the stored chat session.
- **Three conditions together:** the address holds the beginning of the key, for example a key id of the form `id.secret`; the error text shows the key; and the same characters as in the address stand directly before it. I consider this unlikely.
- **The same cause leaves a piece of an address part** when it overlaps the key's end or another part.
- **Origin:** the prompt specifies "in one pass and longest first". That order decides only between matches that begin at the same character.

### 5.3 New Tests and Guide Texts (c)

**Tests** (130 cases): they check results, not only calls. They use a real stub server and the real SDK clients, and none weakens an existing test. Points for the planner:

- **J2 misses F-01 by one text.** Its provider has the part `k=abcdefgh` and the key `abcdefghij`, but the text `k=abcdefghij` is not tried; it gives `API-KEY-REDACTEDij`.
- **J6 fixes the behaviour of F-02.** `test_j6_the_audit_index` links to a file with an open item and expects exit code 0. A correction of F-02 has to change this test.
- **J4 depends on time.** After the first answer, two further requests must finish within 0.3 s. It did not fail in any run here, also not with four test runs in parallel.

**Guides:**

| Text | Assessment |
|---|---|
| guide-webui.md §10.0, exception for a heading with a subheading | Correct; closes O-07 |
| guide-webui.md §17.0, the engine follows no link | Correct |
| guide-engine-operations.md §3.0, parts of `base_url` | Correct, apart from the overlap of F-01 |
| guide-engine-operations.md §2.4, "Such a file counts as absent … Two files keep their effect" | **Incomplete.** A linked `audit-index.md` still selects the audit recipes, and its checks are off; the guide says neither (F-02) |
| §2.4, "A linked `work-summary.txt` is replaced by the list of the observed writes" | Correct only when the phase wrote a file outside the state folder; else the link stays and counts as absent |
| §2.4, linked state folder; both version rows | Correct |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding of audit-ee853b77 | State |
|---|---|
| F-01 Bound models keep an error | **Closed** (P1; X5 to X7) |
| F-02 (security) Engine carries text of links to a screen | **Closed** (P4; X8, X9, X12) |
| F-03 (security) Query and `;` parameter in not-ready messages | **Closed** (P2; X1 to X3) |
| O-01 (security) The same in `complete()`, `stream()` and oMLX calls | **Closed** (P2; J3) |
| O-03 (security) Text of linked state files in requests | **Closed** (P4, J6; X8, X10); edge case F-03 |
| O-06 HTTP 500 of `GET /api/chat/model` | **Closed** (P1; X5) |
| O-07 Sentence of guide-webui.md §10.0 | **Closed** |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| X1 | redact without the address parts | 52 | J1, J2, J3 |
| X2 | whole part only; with items, without values | 50; 50 | J1, J2, J3 |
| X3 | without decoded and encoded forms; each alone | 30; 6, 24 | J1 |
| X4 | replacements in turn | 2 | J2 |
| X5 | `load_state` without its check | 9 | J4 |
| X6 | end time without `finally` | 1 | J4 |
| X7 | key with `sort_keys` | 8 | J5 |
| X8 | twelve reads with `open()`, in turn | 1 to 3 each | J6, J7 |
| X8, `orchestrator.py:777` | the same | 0 | **Survives (F-04)** |
| X9 | linked `STOP`, `BLOCKED.md` ignored; time of the target, two places | 3, 1; 1, 1 | J6 |
| X10 | linked `work-summary.txt` counted as present | 2 | J6 |
| X11 | append to the manifest, to `BLOCKED.md`; log of the run | 1, 3; 1 | J6 |
| X12 | copy of report, index, logs with `copy2`; destination not exclusive | 2, 2, 2; 1 | J6, J7 |
| X13 | check of the linked folder removed: audit, logs | 4, 2 | J8 |
| Report §3.0, additional | `exists` for `lexists`; cut before the redaction | 1; 8 | J7; J3 |
| Control | no mutation, twice | 0; 0 | 236 passed each |

Removing only the check of the append to `BLOCKED.md`, and not the read before it, is equivalent: the read already returns for a link.

| Run at `d0c4a44` | Result |
|---|---|
| Suite, `tests/core tests/engine tests/webui`, Python 3.11.18, without other load | 2969 passed, 2 skipped, 0 failed (323 s) |
| Suite, Python 3.14.6, without other load | 2969 passed, 2 skipped, 0 failed (324 s) |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

The suite shows no regression. F-01 and F-02 are changes of behaviour that no test covers as a fault.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

"SR" marks security-relevant findings. No remediation is drafted.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | SR | `ai/core/src/providers.py:267` to `:270` (`_redacted`) | **Introduced by `754d8ee` (FR-02), and a regression of the key replacement: a piece of the secret key can remain in an error text** (§5.2). Condition: a part of `base_url` ends with the characters with which the key begins, and the text shows the key directly after the rest of that part. Confirmed with `main_async` for all three provider kinds (log, `BLOCKED.md`, console, blocked detail) and with four routes of the GUI. This breaks requirements-14e05e35 NFR-05 (no key in logs or state files) in that case. Limits: the address must hold the beginning of the key, and the server must repeat the key in this form |
| F-02 | Low | — | `ai/engine/src/orchestrator.py:2355`, used at `:2372`, `:2391`, `:2413`; `ai/engine/doc/guide-engine-operations.md` §2.4 | **Introduced by `3fdd511` (FR-01): with a linked `audit-index.md` neither the scope lock nor the coverage check works, and an audit run with open items ends with SHIP** (§5.1). At `690be9e` the coverage check refused it. This follows from the rule "a link counts as absent" but contradicts the sentence of FR-01 that a run still ends as before, and design-ael-orchestrator §5.8. The log names the file, not the effect; the guide does not mention it. `dev/task.md` already defers the point, without saying that it is new for a link |
| F-03 | Info | — | `ai/engine/src/orchestrator.py:3101` | **Edge case of FR-01: `--task` recognises a file of the state folder by the spelling of its path.** With the project root written through a link, a linked `ai/state/task.md` is read, and its text is in the log, in `task.md` and in the request (P4). The relative, the dotted and the direct absolute path are refused as intended. Not security-relevant: the operator names the file, and `--task` reads any other file through a link too. The GUI is not affected: `engine_control.start` runs the engine in the resolved project root, where both of its task paths are recognised (code read, no probe) |
| F-04 | Info | — | `ai/engine/src/orchestrator.py:776`, `:777` (`_archive_report`) | **Surviving mutation:** the read for a call without `data` can be replaced by `open()` without a failing test. The only caller, `:853`, always passes `data`, so the branch is not used. No action needed |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

All are pre-existing or outside the change and create no work by themselves (P02.10.1).

- **O-01:** an `audit-index.md` that is emptied, checked off or removed during a run ends in SHIP without the checks, at both revisions; `dev/task.md` holds the missing index.
- **O-02 (security-relevant in part):** O-02, O-04, O-05 and O-08 of audit-ee853b77 are out of scope of this change and remain; they were not repeated.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-9981cccd"
  title: "Verification audit — change-9981cccd RC1 state reads and addresses"
  date: "2026-12-23"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main d0c4a44; change-9981cccd commits 754d8ee, abed35a, 3fdd511, 278f659, 37c5e65, 2e00f54 (base 690be9e)"
  criteria:
    - "change-9981cccd v1.2 rational.requirements FR-01 to FR-03; scope.out_of_scope is binding"
    - "prompt-9981cccd J1 to J8, X1 to X13"
    - "report-9981cccd sections 5.0 and 6.0"
    - "audit-ee853b77 F-01 to F-03, O-01, O-03, O-06, O-07"
    - "the three points named by the operator: audit index as a link or missing, overlap of address part and key, new tests and guide texts"
    - "release gate dev/README.md section 7.0 item 2, findings part"
  exclusions:
    - "The out_of_scope list of change-9981cccd v1.2"
    - "The suite on macOS (operator)"
    - "Browser smoke and combined RC1 live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/core/src/providers.py:267 _redacted"
      id: "F-01"
      description: "Security-relevant, introduced by 754d8ee: a piece of the secret key can remain in an error text when a part of base_url overlaps the beginning of the key; at 690be9e the whole key was replaced"
    - location: "ai/engine/src/orchestrator.py:2355 _parse_audit_items; guide-engine-operations.md section 2.4"
      id: "F-02"
      description: "Not security-relevant, introduced by 3fdd511: a linked audit-index.md switches off the scope lock and the coverage check, so an audit run with open items ends with SHIP; the guide does not say so"
  info:
    - location: "ai/engine/src/orchestrator.py:3101 main_async"
      id: "F-03"
      description: "Edge case of FR-01, not security-relevant: --task with another name of the state folder reads a linked task file"
    - location: "ai/engine/src/orchestrator.py:777 _archive_report"
      id: "F-04"
      description: "Surviving mutation of X8 in a branch that no code calls"

observations:
  - "O-01 (pre-existing): an audit index that is emptied, checked off or removed during a run ends in SHIP without the checks"
  - "O-02 (pre-existing, security-relevant in part): O-02, O-04, O-05 and O-08 of audit-ee853b77 remain, out of scope"

metrics:
  items_audited: 3
  findings_total: 4
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 2
    info: 2

recommendations:
  - "F-01: correct before the release, or accept by a recorded operator exception"
  - "F-02: take it along when F-01 is corrected, else keep it deferred in dev/task.md with the correct wording"

traceability:
  design_refs:
    - "design-7d400678"
    - "design-ael-orchestrator"
  issue_refs:
    - "issue-9981cccd"
  related_audits:
    - audit_ref: "audit-ee853b77"
      relationship: "verification"

notes: "Linux; Python 3.11.18 and 3.14.6 each 2969 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. X1 to X13 killed; one additional form of X8 survives in an unused branch. Probes not committed."

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial verification audit of change-9981cccd"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

| Question | change-9981cccd | change-ee853b77 |
|---|---|---|
| Unmet acceptance criterion? | No; F-03 is an edge case without an effect on the purpose of FR-01 | No longer: its FR-01 and FR-02 are met through change-9981cccd |
| Regression? | **Yes, F-01** (key replacement). F-02 also changes behaviour, but follows from the specified rule and is already deferred by the planner | No |
| Introduced defect of medium severity or higher? | F-01 is a security-relevant low, which P02.11 treats as medium | No |
| **Stop condition (P02.11)** | **Not met, because of F-01 alone** | **Met.** Its remediation round is complete and closes audit-ee853b77 F-02 and F-03; it can close after the combined RC1 live check (dev/README.md §7.1 rule 5) |

**Release gate, dev/README.md §7.0 item 2, findings part: not met.**

| Question | Answer |
|---|---|
| Critical, high or medium finding open? | **No.** For the older audits this rests on audit-ee853b77 §11.0, which was not repeated |
| Security-relevant low finding open? | **Yes: F-01.** F-02 and F-03 of audit-ee853b77 are closed |
| Both checkers | 0 errors |
| Suite on macOS | Outstanding (operator) |

**Decision for the operator:**

1. **Recommended:** correct F-01. The place is one function, and one text added to J2 shows the fault. F-02 can be taken along. This is a further round after change-9981cccd and needs an exception to dev/README.md §7.1 rule 3.
2. **Alternative:** accept F-01 by a recorded exception. The condition is rare, and the measure below prevents it in practice. The findings part of the gate is then met, and the stop condition of change-9981cccd as well.

**Until then:** no part of a key, its id included, belongs in `base_url`.

**Afterwards:** the suite on macOS and the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial verification audit of change-9981cccd |

---

Copyright (c) 2026 William Watson. MIT License.
