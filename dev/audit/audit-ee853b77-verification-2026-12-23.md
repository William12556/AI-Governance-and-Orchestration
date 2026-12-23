# Verification Audit — RC1 Completion and RC1 Gate Findings (change-3a3db5d6, change-ee853b77)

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

- **Subject:** change-3a3db5d6 (RC1 completion: project summary, activity, load state, Waiting for you, proposals, related documents, tips, guide, requirements comparison) and change-ee853b77 v1.3 (gate findings of audit-9dac8a16, keywords of the task register, test run records), audited jointly.
- **State audited:** `origin/main` at `82f7ebb282dce804a9c9d6568e81924bc9187b0f`.
  - change-3a3db5d6: `2b52c5c`, `d66298a`, `f5615c2`, `68f7474`, `116d7c4`, `980fd77`, `5c7443f`, `977c426`, `fbd3562`, `959eafd`, `339d90e`. Base `f5f1740`, merge `30b7f29`.
  - change-ee853b77: `fb78122`, `8250dfe`, `dff5750`, `1515463`, `27d1f59`, `ee2de1c`, `92f395a`, `e933ae5`, `84f9030`, `478c964`, `6f50a65`. Base `c1c7204`, merge `fa4742f`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the changes and changed no file other than this audit.
- **Verdict:**
  - change-3a3db5d6: FR-01 to FR-09 are met. FR-03 introduced one low defect (F-01).
  - change-ee853b77: FR-03 to FR-07 are met. FR-01 and FR-02 are met as the prompt specifies them, but their text is not met in full (F-02, F-03).
  - Of audit-9dac8a16, F-03, F-04 and O-01 are closed. F-01 and F-02 are closed for the places they name; one indirect path of each remains (F-02, F-03 of this audit). The open part of FR-17-01 is closed (§6.0).
  - Y1 to Y18 and Z1 to Z16 are killed. The two forms of Z10 in `reviews.py` survive and are equivalent, as the report says (§7.0).
  - Suite: 2839 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.14.6. Both checkers: 0 errors.
- **Findings:** 3 low, 2 of them security-relevant. No critical, high, medium or info finding.
  - **F-01 (low, not security-relevant, change-3a3db5d6):** one malformed oMLX model list makes `GET /api/chat/bound` fail until the configuration changes, a model is loaded or unloaded in the GUI, or the GUI restarts.
  - **F-02 (low, security-relevant, change-ee853b77 FR-01):** the engine itself reads three kinds of files of its state folder through links and copies the text into places that the GUI shows.
  - **F-03 (low, security-relevant, change-ee853b77 FR-02):** a query or `;` parameter of `base_url` can still appear in the message of a provider that is not ready.
- **Stop condition (P02.11):** met for change-3a3db5d6; **not met** for change-ee853b77 (§11.0).
- **Release gate, findings part (dev/README.md §7.0 item 2): not met,** because F-02 and F-03 are open.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.8 to P02.11; issue, change, closed prompt and report of both changes; audit-9dac8a16; requirements-7d400678 v1.2; design-7d400678 v1.31; guide-webui.md v1.5.
- **Code read:** the complete diffs of `ai/` and `tests/` of both changes, and the present form of the functions they touch.
- **Environment:** Linux; Python 3.11.18 and 3.14.6; aiohttp 3.14.5, pytest 9.2.0, openai 3.76.1, anthropic 2.25.0. All keys and addresses were dummies; all servers were local stubs.
- **Mutations:** each in its own clone of `82f7ebb`, against the test files concerned, with Python 3.11.18; two unmutated clones as control.
- **Probes (scratch, not committed):**
  - **P1:** `GET /api/chat/bound` with odd model lists and configurations (16 cases with controls), repeated after 11 s and after one simulated day.
  - **P2:** `await_ready`, `complete` and, where supported, `stream` of the three provider kinds against a stub server that refuses, redirects, delays or repeats the request path; then `main_async` with 36 combinations of kind, address form and server answer, and `_completion_with_retry` with 18.
  - **P3:** 37 GET routes of the GUI, a planner request and a review, for four kinds of run and four places of a link (the files, `ai/state/tests`, `ai/state`, `ai`).
  - **P4:** the engine with `BLOCKED.md`, `audit-report.md` and an old log as links.
  - **P5:** engine reports in 19 forms and T08 records in 23 forms, each through the list and Close.
- **Judged by code reading and the changes' tests only:** engine-mcp behind links (H4, H5; Z10 for `server.py`); the JavaScript of change-3a3db5d6; the requirements comparison (report-3a3db5d6 §8.0), of which the two open rows were followed up and the others were not re-derived.
- **Not done:** the suite on macOS (operator); a browser smoke.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 change-3a3db5d6

| Id | Evidence | Result |
|---|---|---|
| FR-01 Project summary | `ai/webui/src/chat/runner.py:439` (`summarise`), `ai/webui/src/services/status.py:449` (`project_summary`, no model call), `ai/webui/src/chat/context.py:339` (`decision_prefixes`: the latest summary goes with the operator's next message); route `ai/webui/src/server.py:668`. Y1, Y2 killed | Met |
| FR-02 Activity | `ai/webui/src/services/activity.py:119` (`TABLE`, one entry per POST route), `:172` (`Recorder`, in memory), `:205` (middleware, successful requests only). Y3 to Y5 killed | Met |
| FR-03 Load state | `ai/webui/src/chat/runner.py:918` (`bound_models`), `:947` (`_ask_bound`); the Dashboard is drawn before the answer, `ai/webui/src/plugins/dashboard/screen.js:392`. Y6, Y7 killed | Met; introduced defect F-01 |
| FR-04 Waiting for you, badges | `ai/webui/src/services/status.py:139`, `:151`, `:174`; `ai/webui/src/chat/proposals.py:631`; `ai/webui/static/app.js:149`, `:162`. Y8 to Y11 killed | Met |
| FR-05 Proposal opens in Documents | `ai/webui/static/chat.js:677`, `:693`, `:949`; `ai/webui/static/app.js:332` (typed text). Y12 to Y14 killed | Met |
| FR-06 Next steps, related documents | `ai/webui/src/plugins/items/screen.js:144`, `:176`; `ai/webui/src/services/items.py:216`, `:451`; `ai/webui/src/services/documents.py:146` (folder check). Y15 to Y17 killed | Met |
| FR-07 Tips | `ai/webui/static/app.js:253` (`applyTips`), `:311` (observer of the chat region). Y18 killed | Met |
| FR-08 Guide | `ai/webui/doc/guide-webui.md` v1.4 row; `tests/webui/test_webui_rc1_completion_guide.py` | Met |
| FR-09 Comparison | report-3a3db5d6 §8.0 has 109 rows with code and test. Its two open rows: FR-05-01 settled by requirements v1.2 and design v1.31, FR-17-01 by change-ee853b77 FR-06 | Met |
| Commit scope | Deliverable files, report and prompt move. Two screens and one extended assertion in each of two existing tests are outside the list; they close gaps under FR-09 or follow from FR-04, and report §2.0 and §5.0 name them | Met |

### 3.2 change-ee853b77 (v1.3)

| Id | Evidence | Result |
|---|---|---|
| FR-01 Links in the state folder | `ai/core/src/engine_control.py:167`, `:176`, `:204`, `:214`, `:233`, `:343`, `:449`; the launch record is written by `write_atomic`, `:556`. Callers: `status.py:230`, `:231`, `:353`; `items.py:337`; `runner.py:2135`; `reviews.py:215`, `:242`, `:303`; `context.py:212`; `ai/webui/src/plugins/engine/routes.py:158` (known fields), `:173`, `:174`, `:191`; `ai/engine/mcp/server.py:124`. P3: no text of a target in any answer of the GUI, no 5xx. Z7 to Z12 killed. P4: the engine carries text of a target into its log and the archives, which the GUI shows | Met for all readers of the GUI and of engine-mcp; **"none … reaches a screen" is not met through the engine (F-02)** |
| FR-02 Not-ready messages | `ai/core/src/providers.py:226` (`_without_address`), `:522`, `:725`, `:743`; `:887` (refused address). P2: userinfo and fragment in no message. Z1, Z2 killed | Met for userinfo and fragment; **not for query and `;` parameter (F-03)** |
| FR-03 Audit list | `ai/webui/src/services/audits.py:230` (`_bare_heading`), `:267`, `:391`, `:468`; `ai/core/src/docs.py:69` (`repeated_keys`). P5. Z3 to Z6 killed | Met |
| FR-04 Test of key names | `tests/webui/test_webui_rc1_gate.py:452`, for `ai/webui/src/services/trace.py:106`. Z14 killed | Met |
| FR-05 Archive after audit runs only | `ai/engine/src/orchestrator.py:3344`. Z13 killed | Met |
| FR-06 Keywords explained by the manifest | `ai/governance/software-engineering/manifest.yaml` `help.statuses` (five keywords); `ai/core/src/manifest.py` `_load_help` (operator decision: a keyword of `task_register` is a known status); `ai/webui/src/plugins/tasks/screen.js:96`; `ai/webui/static/app.js:202`. No `register.status-` id remains in `ai/` or `tests/`. Z15 killed | Met |
| FR-07 Test run records | `ai/webui/src/services/tests.py:381` (`read_run`). P3, link at each of the four places. Z16 killed in both forms | Met |
| Commit scope | Deliverable files, report and prompt move; `ai/core/src/manifest.py` and `ai/webui/src/services/tests.py` by operator decision (report v1.1 §1.0) | Met |

The merges `30b7f29` and `fa4742f` add no code of their own. `82f7ebb` changes three `dev/` documents only.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

### 4.1 report-3a3db5d6

| Item | Assessment |
|---|---|
| §5.0, two changed assertions | **Accept.** Both are extended by `stage`; neither is weakened |
| §5.0, 1 compliance | **Accept** |
| §5.0, 2 phase | **Accept** as an equivalent |
| §5.0, 3 incomplete status while approval waits | **Accept** |
| §5.0, 4 "records the change for git" | **Accept** |
| §5.0, 5 what the activity list records | **Accept** |
| §5.0, 6 kept answer of the bound models | **Accept** the rule; its error case is F-01 |
| §5.0, 7 to 11 | **Accept** |
| §6.0, 1 the reason of Drop is not kept | **Confirmed**; low, not introduced |
| §6.0, 2 wording of FR-11-02 | **Confirmed**; document matter |
| §6.0, 3 macOS | Outstanding (operator) |

### 4.2 report-ee853b77

| Item | Assessment |
|---|---|
| §5.0, 1 budget, 2 reason of a stop, 3 engine-mcp, 4 launch record | **Accept.** P3; item 3 by H4 and H5 |
| §5.0, 5 evidence, 6 keyword-only argument | **Accept** |
| §5.0, 7 forms of the address | **Accept, incomplete.** Only the whole address is replaced; its path with parameter or query is not (F-03) |
| §5.0, 8 refused address | **Accept.** The new error keeps no reference to the client's exception |
| §5.0, 9 comparison of keys | **Accept.** Keys that YAML reads as equal but that are written differently are not reported (O-05) |
| §5.0, 10 active run | **Accept** |
| §6.0, 1 test run record written into a linked folder | **Confirmed**; pre-existing (O-04) |
| §6.0, 2 no accept stage behind a linked state folder | **Accept**; the guide names it |
| §6.0, 3 no repeated keys in `dev/audit/` | Not repeated |
| §6.0, 4 messages with an address | **Incomplete.** The case it calls untested, a server that repeats the address, shows query and `;` parameter (F-03, O-01) |
| §6.0, 5 macOS | Outstanding (operator) |
| Omission | The prompt asks to treat other reads of the state folder alike in the files of `deliverable.files` and to name any other in §6.0. The engine's own reads in `ai/engine/src/orchestrator.py`, a deliverable file, are neither changed nor named (F-02) |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Points Examined Closely

### 5.1 ChatService.bound_models (a)

**Yes: it can stay in the failing state.** `runner.py:943` stores the answer with `until` infinite; the end time is set only in the last lines of `_ask_bound`. When `_ask_bound` raises, the failed task is kept and every later request gets its exception.

| Trigger | Result (P1) |
|---|---|
| One answer `{"models": 5}`, `true` or `1.5` | 500 for this and each later request, although the server then answers correctly; the same after 11 s and after one simulated day. The provider is not asked again. One traceback per request in the log |
| Lists that hold strings, null or odd entries; `models` missing, null, a string or a mapping | State unknown; recovers after the normal time |
| `ai/config.yaml` with keys of different types in one mapping, for example `1:` beside `b:` | 500 as long as the file is so: `json.dumps(…, sort_keys=True)`, `runner.py:940`, cannot sort them. The other routes tested answer 200 |

- **It ends with** a changed value in `ai/config.yaml`, a model loaded or unloaded in the GUI, or a restart. A changed comment does not end it.
- **Effect:** the Planner card has no load state and the notices for models that are not loaded are missing, without a reason on the screen (`dashboard/screen.js:392`). The Dashboard itself stays usable.
- **Likelihood:** low. A list of the wrong JSON type is not expected from oMLX, but it is possible from another program on the port. This is my inference.

### 5.2 Credentials of base_url in Errors (b)

**Chained exception:** the original exception stays reachable through `from e`, but no code formats it.

- The only caller of `await_ready`, `orchestrator.py:3158` to `:3172`, writes `str(e)`.
- Tracebacks of model requests are formatted in `_completion_with_retry` (`orchestrator.py:640`, `:663`), which does not call `await_ready`. Its traceback includes the chain, after key replacement.
- In P2 neither the text nor the traceback of any error held userinfo or a fragment.

**Texts that show a dummy credential (P2):**

| Part of `base_url` | `await_ready` | `complete()` | `stream()` |
|---|---|---|---|
| Userinfo, plain or encoded; fragment | Never | Never | Never |
| `;` parameter, kind `anthropic` | **With every HTTP error answer** (SDK 2.25.0 adds the request path to its message) | The same | Not supported by this provider kind |
| `;` parameter, other kinds | **When the server repeats the path in its message** | The same | The same |
| Query, all kinds | **When the server repeats the path** | The same | The same |

- `await_ready`: the text reaches the engine log, `BLOCKED.md`, the console and the blocked detail of the Engine screen. This is F-03.
- `complete()` and `stream()`: engine log with traceback, `BLOCKED.md`, or the error message in the chat. Both are older than the change and outside the text of FR-02: O-01.

### 5.3 Readers of the State Folder (c)

| Reader | Through a link |
|---|---|
| Engine status, launch record, budget, evidence, file hashes, log list, live log, archive, test run records (GUI) | No text of a target (P3) |
| engine-mcp | No text of a target (H4, H5; the server opens no other state file) |
| Engine: `BLOCKED.md` after the work phase, `orchestrator.py:2535` | **Read; the text goes to the engine log and the console** |
| Engine: `audit-report.md` and `audit-index.md` in the archive step, `:694`, `:698`, `:763` | **Copied as a regular file to `ai/workspace/audit/`** |
| Engine: earlier logs, `archive_prior_logs`, `:1294`, when `loop.log_archive_dir` is set | **Copied as a regular file to the archive** |
| Engine: `review-feedback.txt`, `task.md` (`read_state`, `:918`), `work-summary.txt` (`:2325`), audit index and report (`:2245`, `:813`, `:325`) | Read; the text can reach the worker's or reviewer's request (O-03) |

The three rows in bold end on a screen, because the copy is no longer a link (F-02). In P4 the target's text was in `engine_control.run_log`, the function behind `GET /api/engine/runs/{id}`, for the first and the third, and in `audit-<uuid>-report.md` for the second.

### 5.4 Text that Disappears from the Audit List (d)

F-03 of audit-9dac8a16 is closed in both forms: the bare heading and the repeated key are listed, and Close answers 409. The following still gives no entry and no notice, and the audit can be closed at once:

| Form | Status |
|---|---|
| Heading with a subheading below it, for example `# HIGH: …` above clean blocks | As FR-03 specifies |
| Block heading whose name holds the finding, with `- No findings.` | Out of scope of the change |
| T08: findings under `Findings:` or inside `audit_info` | Out of scope of the change |
| T08: a second YAML block, text outside the block, a YAML comment | Pre-existing |
| T08: keys that YAML reads as equal but that are written differently (`true` and `yes`, `1` and `0x1`), and a key that overrides one of a merge (`<<`) | Pre-existing; not reported by `repeated_keys` |

- **An entry is listed without its full text** for a heading above field lines, a heading followed by a divider and prose, a group heading above a listed subheading, and an unknown key of a T08 entry. A disposition is needed in each case.
- **Not in the list at all, so not closable either:** a T08 record with unreadable YAML, several YAML documents, a top level that is no mapping, or a `yml` fence.

All rows are recorded as O-05.

### 5.5 Files the Planner Has Not Read (e)

| File | Change | Assessment |
|---|---|---|
| `ai/webui/src/chat/runner.py:2135` | `engine_state` gets `project_root` | Correct; killed by Z10 |
| `ai/webui/src/services/items.py:337` | The same | Correct; killed by Z10. A run that is not read belongs to no item |
| `ai/webui/src/services/status.py:230`, `:231`, `:353` | The same, budget included | Correct; `:230`, `:231` and `:353` killed by Z10 |
| `ai/webui/src/help-catalogue.yaml` | The five texts `register.status-*` removed, a comment added | Correct; the manifest has all five keywords |
| `ai/webui/doc/guide-webui.md` v1.5 | §10.0: heading without text, repeated key; §17.0: links in the state folder | The new sentences are right for the GUI. §17.0 does not say that the engine follows links (F-02). An older sentence of §10.0 is wider than the code (O-07) |

No defect was found in these five files.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding | State |
|---|---|
| audit-9dac8a16 F-01 (security) | Closed for the Engine screen, the Dashboard, engine-mcp and the planner's evidence (P3, H4, H5; Z7 to Z12). An indirect path through the engine remains: F-02 |
| audit-9dac8a16 F-02 (security) | Closed for the reported case, userinfo (P2; Z1, Z2). Query and `;` parameter in a repeated path remain: F-03 |
| audit-9dac8a16 F-03 (security) | Closed in both forms (P5; Z3 to Z6) |
| audit-9dac8a16 F-04 | Closed (Z14) |
| audit-9dac8a16 O-01 (security) | Closed (Z13) |
| FR-17-01, open part (keywords of the task register) | Closed (Z15) |
| FR-05-01, open part (Table of Contents) | Closed by requirements-7d400678 v1.2 and design-7d400678 v1.31 |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| Y1 | summary sent as a planner message | 6 | G2, G1 |
| Y2 | running check removed | 1 | G1 |
| Y3 | POST route without a table entry | 1 | G3 |
| Y4 | activity text with the free text of the body | 2 | G4 |
| Y5 | recorded without the status check | 1 | G4 |
| Y6 | one listing per role | 4 | G5 |
| Y7 | notice for the state unknown too | 3 | G5 |
| Y8 | kind commit left out | 1 | G6 |
| Y9 | report ready to close left out | 1 | G6 |
| Y10 | Start run posts a start | 1 | G7 |
| Y11 | requests not shared within a round | 1 | G8 |
| Y12 | proposal of another session opens (by its reply: 1; by the change of session: 1) | 1 each | G9 |
| Y13 | proposal opens on page load | 3 | G9 |
| Y14 | note of typed text ignored | 3 | G10 |
| Y15 | Write with planner enabled for a later stage | 1 | G11 |
| Y16 | uuid compared as a substring | 1 | G12 |
| Y17 | related route without its folder check | 1 | G12 |
| Y18 | tips left on after switching off | 1 | G13 |
| Z1 | address shown in one of the three messages, each in turn | 17, 19, 17 | H1 |
| Z2 | exception text not cleaned | 36 | H1 |
| Z3 | headings without text not listed | 9 | H2 |
| Z4 | comparison of heading levels removed | 6 | H2 |
| Z5 | repeated keys at the top level only | 6 | H3 |
| Z6 | entries for repeated keys left out | 8 | H3 |
| Z7 | `read_launch_record` with `read_text` | 28 | H4, H5 |
| Z8 | `_valid_record` with `read_text` | 12 | H4 |
| Z9 | `_evidence` with `read_text` | 13 | H4, H5 |
| Z10 | `project_root` not passed, 11 callers in turn | 1 to 9 each | H5; `_file_hash` by H4 |
| Z10, `reviews.py:242`, `:303` | the same | 0 each | **Survive; equivalent, see below** |
| Z11 | status unknown for a linked folder | 19 | H5, H4 |
| Z12 | `start()` with `write_text` | 1 | H6 |
| Z13 | recipe set not asked | 1 | H7 |
| Z14 | mutation V9 of audit-9dac8a16 | 4 | H8 |
| Z15 | text of one keyword removed | 1 | H9 |
| Z16 | `read_run` with `read_text`; without the project root only | 4; 3 | H10 |
| Control | no mutation: completion tests; gate tests | 0; 0 | 71 and 196 passed |

**The two forms of Z10 are equivalent.** Both callers in `reviews.py` use only `status` and `rc` of the answer. In `engine_state` the argument changes only `blocked_detail`, `stopped_detail`, `stopped`, `task_file` and `task_ref`; `status` and `rc` are computed before and without it. No test can tell the forms apart, so they are no test gap and no info finding.

| Run at `82f7ebb` | Result |
|---|---|
| Suite, `tests/engine tests/webui tests/core`, Python 3.11.18, without other load | 2839 passed, 2 skipped, 0 failed (277 s) |
| Suite, Python 3.14.6, without other load | 2839 passed, 2 skipped, 0 failed (271 s) |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

No regression was found.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | — | `ai/webui/src/chat/runner.py:940`, `:943`, `:947` | **Introduced by change-3a3db5d6 (FR-03): a failed answer for the bound models is kept without an end** (§5.1). After one model list of the wrong JSON type, `GET /api/chat/bound` answers 500 until the configuration changes, a model is loaded or unloaded in the GUI, or the GUI restarts, and the provider is not asked again. A configuration with keys of different types in one mapping gives 500 as long as it is so. The Planner card then lacks its load state and the notices, without a reason. No other function is affected. **Remediation:** treat an error in the evaluation of a list as state unknown and set the end time in a `finally`; build the key without sorting keys of different types; one test each |
| F-02 | Low | SR | `ai/engine/src/orchestrator.py:2535`; `:694`, `:698`, `:763`; `:1294` | **Unmet part of change-ee853b77 FR-01: text of a link's target still reaches a screen through the engine** (§5.3). The engine reads `BLOCKED.md`, `audit-report.md`, `audit-index.md` and, with a log archive, earlier logs through links, and writes their text into its log or into regular files that the GUI shows. Confirmed in P4 for the first, the second and the fourth; for `audit-index.md` by the code. Any readable text file can be the target. Limits: the link must be made by project code, for example in a gate, since the worker's tools cannot make one; the reads are older than the change. The precisions of the prompt name only the readers of the GUI and of engine-mcp, but the prompt makes the text of FR-01 the measure and lists `orchestrator.py` as a deliverable. **Remediation:** read `BLOCKED.md` with `engine_control.read_state_file`; leave out a source that is a link, with a warning, in `_archive_report`, in the copy of the index and in `archive_prior_logs`; one test each |
| F-03 | Low | SR | `ai/core/src/providers.py:226` (`_without_address`), used at `:522`, `:725`, `:743` | **Unmet part of change-ee853b77 FR-02: a query or `;` parameter of `base_url` can appear when a provider is not ready** (§5.2). Only the whole address is replaced; the path with its parameter or query, as an error text repeats it, stays. Confirmed in P2 with `main_async`: `… not reachable after 0.05s: 404 {"detail":"Not Found"} (path: /v1;token=KEY0dummy/v1/models)` for kind `anthropic`, without any repetition by the server; `Error code: 404 - unknown url /v1;token=KEY0dummy/models` for the other kinds with a server that repeats the path. The text is in the engine log, in `BLOCKED.md`, on the console and on the Engine screen. Limits: a credential in this place is unusual, and with a query the SDKs build an address that does not work. Userinfo, the case of audit-9dac8a16 F-02, never appears. **Remediation:** refuse a query, a fragment and a `;` parameter in `base_url` with a `ConfigError` that names the setting only, or replace the path with parameter and query as well; one test per kind |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

All are pre-existing and create no work by themselves (P02.10.1).

- **O-01 (security-relevant):** errors of `complete()`, `stream()` and the oMLX calls of the Model tab show a query or `;` parameter of `base_url` in the cases of §5.2, in the engine log, `BLOCKED.md`, the chat or the answer of `/api/chat/model`; the remediation of F-03 by refusal would settle this too.
- **O-02 (security-relevant):** the HTTP client of the SDKs logs each request at INFO level with the full address, userinfo included. Neither the engine nor the GUI has a handler for that logger, so nothing is written by default.
- **O-03 (security-relevant):** the engine puts the text of linked state files (`review-feedback.txt`, `task.md`, `work-summary.txt`, audit index and report) into the requests of worker and reviewer (by the code, not probed).
- **O-04:** the GUI writes test run records into a linked state or tests folder (report-ee853b77 §6.0 item 1).
- **O-05 (security-relevant):** the forms of §5.4 give no entry, or an entry without its full text, in the audit list.
- **O-06:** `GET /api/chat/model` answers 500 for one malformed model list; the next request succeeds.
- **O-07:** guide-webui.md §10.0 says that every text below the Findings heading is listed; the text of a heading with a subheading is not.
- **O-08 (O-04 of that audit is security-relevant):** O-02 to O-07 of audit-9dac8a16 were out of scope of change-ee853b77 and remain; only O-05 and O-06 were seen again here (P5).

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-ee853b77"
  title: "Verification audit — change-3a3db5d6 RC1 completion and change-ee853b77 RC1 gate findings"
  date: "2026-12-23"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main 82f7ebb; change-3a3db5d6 commits 2b52c5c, d66298a, f5615c2, 68f7474, 116d7c4, 980fd77, 5c7443f, 977c426, fbd3562, 959eafd, 339d90e (base f5f1740); change-ee853b77 commits fb78122, 8250dfe, dff5750, 1515463, 27d1f59, ee2de1c, 92f395a, e933ae5, 84f9030, 478c964, 6f50a65 (base c1c7204)"
  criteria:
    - "change-3a3db5d6 rational.requirements FR-01 to FR-09"
    - "change-ee853b77 v1.3 rational.requirements FR-01 to FR-07"
    - "prompt-3a3db5d6 G1 to G14, Y1 to Y18; prompt-ee853b77 H1 to H9, Z1 to Z15; H10 and Z16 of report-ee853b77"
    - "report-3a3db5d6 and report-ee853b77, sections 5.0 and 6.0"
    - "audit-9dac8a16 F-01 to F-04 and O-01; the open part of FR-17-01"
    - "the five points named by the operator: bound_models, credentials in errors, readers of the state folder, the audit list, files the planner has not read"
    - "release gate dev/README.md §7.0 item 2, findings part"
  exclusions:
    - "A key written as a path segment of base_url (accepted by the operator)"
    - "The suite on macOS (operator)"
    - "Browser smoke and combined RC1 live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/chat/runner.py:940, :943, :947 bound_models, _ask_bound"
      id: "F-01"
      description: "Not security-relevant, introduced by change-3a3db5d6: after one malformed oMLX model list GET /api/chat/bound answers 500 until the configuration changes, a model is loaded or unloaded in the GUI, or the GUI restarts"
    - location: "ai/engine/src/orchestrator.py:2535, :694, :698, :763, :1294"
      id: "F-02"
      description: "Security-relevant, unmet part of change-ee853b77 FR-01: the engine reads BLOCKED.md, the audit artifacts and earlier logs through links and writes their text into its log and archives, which the GUI shows"
    - location: "ai/core/src/providers.py:226 _without_address"
      id: "F-03"
      description: "Security-relevant, unmet part of change-ee853b77 FR-02: a query or semicolon parameter of base_url appears in the message of a provider that is not ready when the error text repeats the request path"
  info: []

observations:
  - "O-01 (pre-existing, security-relevant): errors of complete(), stream() and the oMLX calls show a query or semicolon parameter of base_url in the same cases"
  - "O-02 (pre-existing, security-relevant): the HTTP client logs the full address at INFO level; no handler is configured"
  - "O-03 (pre-existing, security-relevant): the engine puts the text of linked state files into the requests of worker and reviewer"
  - "O-04 (pre-existing): the GUI writes test run records into a linked folder"
  - "O-05 (pre-existing, security-relevant): some forms of an audit report give no entry, or one without its full text"
  - "O-06 (pre-existing): GET /api/chat/model answers 500 once for a malformed model list"
  - "O-07 (pre-existing): one sentence of guide-webui.md section 10.0 is wider than the code"
  - "O-08 (pre-existing): O-02 to O-07 of audit-9dac8a16 were out of scope and remain; its O-04 is security-relevant"

metrics:
  items_audited: 16
  findings_total: 3
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 3
    info: 0

recommendations:
  - "F-02 and F-03: one small remediation change before the release"
  - "F-01: include it in that change, else record it in dev/task.md as deferred"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-3a3db5d6"
    - "issue-ee853b77"
  related_audits:
    - "audit-9dac8a16"

notes: "Linux; Python 3.11.18 and 3.14.6 each 2839 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. Y1 to Y18 and Z1 to Z16 killed; the two forms of Z10 in reviews.py survive and are equivalent. Probes P1 to P5 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-23"
    changes: ["Initial verification audit of change-3a3db5d6 and change-ee853b77"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

| Question | change-3a3db5d6 | change-ee853b77 |
|---|---|---|
| Unmet acceptance criterion? | No | **Yes: FR-01 (F-02) and FR-02 (F-03), in part** |
| Regression? | No | No |
| Introduced defect of medium severity or higher? | No; F-01 is low | No |
| **Stop condition (P02.11)** | **Met.** F-01 is recorded in the task register as deferred, or corrected with the next change | **Not met** |

**Release gate, dev/README.md §7.0 item 2, findings part: not met.**

| Question | Answer |
|---|---|
| Critical, high or medium finding open? | **No.** This audit has none; for the older audits this rests on audit-9dac8a16 §11.0, which was not repeated |
| Security-relevant low finding open? | **Yes: F-02 and F-03 of this audit.** F-03 of audit-9dac8a16 is closed; what remains of its F-01 and F-02 is contained in F-02 and F-03 here |
| Both checkers | 0 errors |
| Suite on macOS | Outstanding (operator) |

**Decision for the operator:**

1. **Recommended:** one small remediation change for F-02 and F-03, with F-01. The corrections are local: four reads in `orchestrator.py`, one rule for `base_url`, one `finally` and one key. P02.11 allows one remediation round for change-ee853b77. Its verification can be limited to these points.
2. Alternative: narrow FR-01 to the readers of the GUI and of engine-mcp and FR-02 to userinfo, and accept F-02 and F-03 explicitly. P02.11 treats security-relevant low findings as medium, so this needs a recorded exception.

**Until then:** no credential belongs in `base_url`, in any of its parts.

**Afterwards:** the suite on macOS and the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial verification audit of change-3a3db5d6 and change-ee853b77 |

---

Copyright (c) 2026 William Watson. MIT License.
