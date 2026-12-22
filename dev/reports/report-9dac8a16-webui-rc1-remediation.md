Created: 2026 December 22

# Implementation Report: Web GUI RC1 Remediation

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-9dac8a16 (change-9dac8a16) is implemented; all nine requirements are met and no finding of the issue was left out.

- **FR-02** was completed after an operator decision: the audit folder is protected in free-text runs too (§5.0 item 1).
- **Result:** full suite 2409 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.13.18. R1 to R16 pass. W1 to W21 each fail their tests. Smoke R-S1 to R-S4 pass. Both checkers report 0 errors.

**Findings of issue-9dac8a16:**

| Finding | Subject | Requirement | State |
|---|---|---|---|
| audit-6a18c2a1 F-01 | An engine run can write recorded dispositions | FR-02 | Closed, free-text runs included (§5.0 item 1) |
| audit-6a18c2a1 O-02 | T08 entries that are text, or a list, are skipped | FR-01 | Closed |
| audit-6a18c2a1 O-03 | Equal T08 ids share one disposition | FR-01 | Closed |
| audit-3da86f31 F-01 | The suite does not run with Python 3.11 | FR-08 | Closed |
| audit-3da86f31 F-02 | A credential of `base_url` is shown | FR-04 | Closed |
| audit-3da86f31 F-03 | A configured key reaches a committed file | FR-05 | Closed |
| audit-3da86f31 O-02 | `trace.write` follows a link | FR-03 | Closed |
| audit-a0ffeb1d F-01 | Findings of an engine report disappear | FR-01 | Closed |
| audit-a0ffeb1d F-02 | The Engine screen follows links for logs | FR-03 | Closed |
| audit-a0ffeb1d F-03 | An engine run and a test run start together | FR-07 | Closed |
| audit-a0ffeb1d F-04 | Ids with a blank or over 64 characters | FR-01 | Closed |
| audit-a0ffeb1d F-05 | A trailer with a blank before the colon | FR-09 | Closed |
| audit-a0ffeb1d F-06 | `stop_engine` has its own liveness rule | FR-07 | Closed |
| audit-a0ffeb1d F-07 | The second path check has no test | FR-09 | Closed |
| audit-a0ffeb1d O-01 | `_log_url` keeps a token after `;` | FR-04 | Closed for `;`; a key in a path segment stays (§6.0 item 1) |
| audit-a0ffeb1d O-02 | A GET with a foreign Origin is answered | FR-06 | Closed |
| audit-a0ffeb1d O-03 | `git.diff` reads through a link | FR-03 | Closed |
| audit-a0ffeb1d O-04 | A guide folder replaced by a link | FR-03 | Closed |
| audit-a4efecdd F-01 | The provider status chip has no tip | FR-09 | Closed |
| audit-a4efecdd O-01 | A shipped run has the colour of a blocked one | FR-09 | Closed |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/plainfiles.py` | New: `open_plain`, `plain_folder`, `open_below`, `NotPlainError`, `LINKED` (FR-03) |
| `ai/core/src/engine_control.py` | Logs, state texts and budget are not read through links (FR-03) |
| `ai/core/src/scope.py`, `ai/engine/src/orchestrator.py` | Audit folder protected from the worker in every run (FR-02) |
| `ai/core/src/providers.py`, `ai/webui/src/chat/binding.py` | One rule for a shown address (FR-04); `configured_keys` (FR-05) |
| `ai/core/README.md` | The new module, with a version row (FR-03) |
| `ai/engine/mcp/server.py` | `stop_engine` asks `live_run` (FR-07) |
| `ai/webui/src/security.py` | Rule for reads (FR-06) |
| `ai/webui/src/chat/tools.py`, `services/help.py` | Guides (FR-03); id texts of the proposal tools (FR-01) |
| `ai/webui/src/chat/proposals.py` | `COMMIT_TRAILER` (FR-09) |
| `ai/webui/src/chat/runner.py` | Register reference (FR-01); address errors (FR-04); keys of a rendering (FR-05) |
| `ai/webui/src/services/audits.py` | Engine and T08 reports, ids (FR-01) |
| `ai/webui/src/services/git.py`, `logs.py`, `trace.py` | Links (FR-03); trace: replaced keys (FR-05) |
| `ai/webui/src/services/tests.py`, `plugins/tests/routes.py`, `plugins/logs/routes.py` | `engine_running`, `start_locked` (FR-07) |
| `ai/webui/src/plugins/engine/routes.py` | Current log and live log (FR-03) |
| `ai/webui/src/plugins/settings/screen.js`, `items/screen.js`, `help-catalogue.yaml` | Confirmation (FR-05); tips and classes (FR-09) |
| `ai/webui/doc/guide-webui.md`, `ai/engine/doc/guide-engine-operations.md` | FR-09, each with a version row |
| `tests/webui/test_webui_settings.py`, `test_webui_hardening_services.py`, `test_webui_tests_service.py` | The three exceptions the prompt names |
| `tests/engine/test_audit_run_scope.py` | Assertions of `test_a3_same_task_without_the_audit_index` (FR-02; added to the deliverables by the operator decision) |
| `tests/webui/test_webui_rc1_remediation.py`, `tests/engine/test_rc1_remediation_engine.py` | New: R1 to R16 |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (`tests/core tests/engine tests/webui`):

| Run | Commit | Python | Passed | Skipped | Failed |
|---|---|---|---|---|---|
| Baseline | `ba03f10` | 3.11.18 | – | – | Collection stops with 2 errors (audit-3da86f31 F-01) |
| Baseline | `ba03f10` | 3.13.18 | 2204 | 2 | 0 |
| Before the decision on FR-02 | `afa4d02` | 3.11.18 | 2405 | 2 | 0 |
| Before the decision on FR-02 | `afa4d02` | 3.13.18 | 2405 | 2 | 0 |
| Final | `7580539` | 3.11.18 | 2409 | 2 | 0 |
| Final | `7580539` | 3.13.18 | 2409 | 2 | 0 |

- The final runs were split into three parts that ran at the same time (1171, 475 and 763 passed), in a clone of the commit.
- 3.13.18 is the newest Python at hand.
- **One failure in an earlier run:** at `a732441`, 3.11 gave 1 failed and 2404 passed. `test_6f872f37_t2_reply_off_loop` measured an event-loop delay of 0.356 s against its limit of 0.2 s. In 50 runs each of that test, the starting commit and this branch gave the same median (0.08 s), a largest value of 0.12 s and 0.16 s, and no failure. The full runs before and after it passed. Inference: load on the test machine, not a regression. The test may fail again on a busy machine.
- 3.11 also gives one `PytestUnraisableExceptionWarning`, "Event loop is closed" (audit-3da86f31 O-05).
- Every `.py` file below `ai/`, `bin/` and `tests/` compiles with 3.11 and 3.13.

**Tests of the prompt:**

| Test | Result |
|---|---|
| R1 to R4 (FR-01) | Pass |
| R5 (FR-02) | Pass, with four free-text runs: worker and loop, each with a task text and with a task file |
| R6 to R9 (FR-03), R10 (FR-04), R11 (FR-05), R12 (FR-06) | Pass |
| R13, R14 (FR-07) | Pass |
| R15, R16 (FR-09) | Pass |

**Mutations** (each in its own clone, against the test files concerned, not committed; W6 at `7580539`, all others at `001cf13`; the code that they mutate has not changed since):

| Mutation | Failed cases | Which |
|---|---|---|
| W1 prose under another heading dropped | 9 | R1 |
| W2 an empty report gives no finding | 4 | R1 |
| W3 additional text dropped | 4 | R2 |
| W4 text entries of T08 skipped | 5 | R3 |
| W5 equal ids not numbered | 2 | R4 |
| W6 audit folder not protected | 53 | R5, with the four free-text runs, and `test_a3_same_task_without_the_audit_index` |
| W6 for free-text runs only (folder passed only with a write scope) | 5 | The same four runs and `test_a3_same_task_without_the_audit_index` |
| W7 no exception for deliverables | 2 | R5 |
| W8 links accepted in `_log_files` | 9 | R6 |
| W9 the live log reads through a link | 2 | R6 |
| W10 `git.diff` reads through a link | 4 | R7 |
| W11 second check of the guide path removed | 1 | R8 |
| W12 trace folder not checked | 4 | R9 |
| W13 `;` not cut | 4 | R10 |
| W14 endpoint shown without a host part | 9 | R10 |
| W15 redaction of tool arguments removed | 1 | R11 |
| W16 Origin rule for GET removed | 1 | R12 |
| W17 Sec-Fetch-Site rule removed | 1 | R12 |
| W18 `engine_running` from `engine_state` | 5 | R13 |
| W19 test routes without `writer.LOCK` | 4 | R13; with only the Tests route or only the Logs route changed, 1 each |
| W20 `stop_engine` with the launch record only | 2 | R14 |
| W21 second path check removed | 1 | R15 |

**Smoke** (`001cf13`, not repeated: the completion of FR-02 changes nothing the steps use; headless Chromium, the GUI started with `ai/webui/start`, a stub provider on 127.0.0.1 and a stub orchestrator):

| Step | Observed | Result |
|---|---|---|
| R-S1 | Through 127.0.0.1 and through localhost: eleven screens load; a row added to `ai/task.md` on disk appears in Task register; no console error and no response of 400 or above | Pass |
| R-S2 | A run is started; its log lines appear while it runs, with the chip running; Run tests is disabled with the reason; the history then shows SHIPPED | Pass |
| R-S3 | A report with a paragraph under another heading: one finding, severity unknown, with its heading. Close audit is disabled, then enabled after No action with a reason; report and index are in `closed/` | Pass |
| R-S4 | The confirmation names the replaced keys and the kept secrets; the file holds `API-KEY-REDACTED` in both places, not the dummy key; another typed secret is kept, as the text says | Pass |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

**Operator decision of 2026-12-22**

1. **FR-02, free-text runs.** `test_a3_same_task_without_the_audit_index` expected that a free-text worker writes `ai/workspace/audit/audit-1a2b3c4d-report.md`, so these runs were first left out and reported as open. The operator decided that they are covered, since they are the case of audit-6a18c2a1 F-01, and allowed the assertions of that test to change. `tests/engine/test_audit_run_scope.py` was added to `deliverable.files` by this decision; the closed prompt document was not edited. Now `run_phase` passes the audit folder in every worker phase, also without a write scope. In that test the write is refused and the file keeps its content; the other three writes succeed and the scope stays None.

**Smaller conflicts with existing tests**

2. **FR-02:** a write that the write scope refuses already keeps the text "outside the declared scope" (`test_a2`); the new text appears where the scope would allow the write.
3. **FR-01:** an unlisted id with whitespace or control characters stays 400 (`test_t10_dispose_refusals`); any other unlisted id gives 404.
4. **FR-03:** `guide_files` keeps its paths (`test_r1_guide_files_skip_links`). The resolved paths come from the new `guide_sources`.
5. **FR-09:** the tips are `provider.state-*`, not `settings.*`, because `test_t16_every_control_has_a_text_in_the_catalogue` fixes the exact set of the latter.
6. **Version rows:** `test_p12_layout_and_anchors` wants `change-a4efecdd` in the last row of three documents. The new rows name it after change-9dac8a16.

**Judgement calls**

7. **FR-01:** `- No findings` below a heading of another format is listed as unknown. Empty T08 entries and a severity of zero or false give nothing; any other single value is one finding. A `|` in an id is escaped in the task register.
8. **FR-02:** a folder inside the audit folder cannot be created, only the folder itself or one above it.
9. **FR-03:** `run.json` and `mcp-run.json` are read as before. A state file that the engine replaces during the read is opened again. A dangling link counts as a missing file.
10. **FR-04:** a `;` between `//` and the path gives `<url>`. Errors of the oMLX calls that quote the address, password included, are shown as `not reachable: <type>`.
11. **FR-05:** when `ai/config.yaml` cannot be read, nothing is rendered (409), because the keys are then unknown. Keys below 8 characters are not replaced, since they would match ordinary text.
12. **FR-07:** the lock is taken in a worker thread by a new `Runner.start_locked`; `start` is unchanged for its callers. A request cancelled while it waits starts nothing. When the run is active already, it goes on and can be cancelled as usual.
13. **FR-07:** a Cancel that arrives between the activation of a run and the creation of its task waits for the task and ends it.
14. **FR-07:** R13 uses 20 fixed delays from 0 to 57 ms in mixed order instead of random ones, so a failure can be repeated.
15. **FR-09:** only SHIPPED and running got the classes of the Engine screen in the work item details. Any other result, such as `stopped`, keeps `s-blocked` there.
16. **Commits:** three commits after FR-09 correct finding ids in comments and docstrings; they change no code.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

Not fixed in this change.

1. **Security-relevant:** a key written as a path segment of `base_url` is still shown: `http://host/KEY/v1` in the DEBUG log line and on the screens, `host/KEY/v1` in the log line only. Path segments are outside FR-04; the guide says that a key never belongs in `base_url`.
2. **Security-relevant:** the ids F-n follow the file order, as the prompt requires. In an engine report disposed of before this change, a newly listed entry can move them (probe: the former F-1 is now F-2). Each recorded disposition then stands at another finding, and at least one finding becomes open, so Close is refused until it has a disposition. Reports with recorded dispositions and text in another format should be looked at once.
3. When the state folder itself is a link, its status is still shown, though no content of its files. *Corrected (v1.2): the texts of its `BLOCKED.md` and its launch record are shown (audit-9dac8a16 F-01).*
4. engine-mcp reads the launch record without the link rule. *Added (v1.2): so does the GUI (audit-9dac8a16 F-01).*
5. A `.complete` that is a link gives the status SHIP on the Engine screen, but not `shipped` in engine-mcp.
6. `test_6f872f37_t2_reply_off_loop` depends on the machine's load (§3.0).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/magical-pasteur-hcpbnu`; starting commit `ba03f1063aab38a29206bb977b3bcb4c0f1d9304`.

| Commit | Content |
|---|---|
| `36920c1447e718c679fa945ebef0cee5c7e39dab` | FR-08 |
| `b0779257dd2e25bf0c15e1cffc35509f2b54df68` | FR-01 |
| `1dcf6d50e511693319f10020d06229bb4642ac98` | FR-02 |
| `e6e7423091d5819d3f4c3e5a7b66d4ed9d2d23f3` | FR-03 |
| `ef84604a1269a71d62202f35c445ef29f7b296b4` | FR-04 |
| `08cfcbdd4bb55ed766806f9ae37b7d69334e4cfc` | FR-05 |
| `235b9b89df7ec0edf038f636d1cd502b68a4020b` | FR-06 |
| `8304f898a04644960b57a1cbbc77f08af7b3ef09` | FR-07 |
| `001cf13725e7a2c7607c33c577ae2b444b4a47da` | FR-09 |
| `a732441c71012f8359ca3a493d0220024025def7` | Finding ids in comments (FR-07) |
| `1480efae0336d8be995b50c93b7f8c63ac916a73` | Finding id in a comment (FR-03) |
| `afa4d02f6faf829aa3cc24fe2d744d96ca3d5415` | Finding ids in comments and docstrings |
| `5e4a32d6ff2badf18f2cf529d1c24357e5af9880` | This report (1.0) and the prompt move |
| `758053943b33f9157907a224c922005acf12375d` | FR-02: free-text runs (operator decision) |
| Closing commit | This report (1.1) |

The branch is pushed. It is not merged into `main`, and no pull request was opened. Issue and change stay active.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial report: implementation, tests, mutations, smoke, governance checks and commits |
| 1.1 | 2026-12-22 | FR-02 completed for free-text runs by operator decision: §1.0, §2.0, §3.0, §5.0 item 1, §7.0 |
| 1.2 | 2026-12-22 | §6.0 items 3 and 4 corrected by the planner after audit-9dac8a16 (F-01) |

---

Copyright (c) 2026 William Watson. MIT License.
