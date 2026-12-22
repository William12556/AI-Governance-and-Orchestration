Created: 2026 December 22

# Implementation Report: Web GUI RC1 Gate Findings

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

prompt-ee853b77 (change-ee853b77) is implemented except FR-06. FR-06 conflicts with existing tests and needs a decision of the operator.

| Requirement | State |
|---|---|
| FR-01 Links in the engine's state folder | Met |
| FR-02 No credential of `base_url` in a message | Met |
| FR-03 Headings without text, repeated keys | Met |
| FR-04 A configured key as the name of a JSON key | Met (test only) |
| FR-05 An audit report is archived after an audit run only | Met |
| FR-06 Keyword texts in the manifest | **Not delivered; decision needed** |

**FR-06, the conflict.** With the five keys in `help.statuses`, four tests of `tests/core/test_manifest_task_register.py` fail: `test_t1_without_block_valid`, two cases of `test_t1_invalid_names_key` and `test_t1_block_not_mapping`. They copy the shipped manifest and remove or damage its `task_register` block. The loader accepts a key of `help.statuses` only when the manifest declares that status, and it checks `help` before `task_register`. The help text of a keyword that is no longer declared is therefore the first error. The prompt excludes both a change of the loader and a changed assertion. The parts of FR-06 depend on each other (without the manifest texts the chips lose their tips), so none of them is committed.

**Decision needed**, one of:

1. **Change `ai/core/src/manifest.py` (recommended).** Load `task_register` before `help`, and drop unknown `help.statuses` keys when the manifest has no `task_register` block, as the loader already does without a `documents` block. This is a change of about three lines. It also keeps a manifest valid from which someone removes `task_register`.
2. **Change the set-up of the tests.** The copies of the manifest are made without the five texts. The assertions stay, but such a manifest remains invalid for a user.

Both were tried in a copy. With option 1, `tests/core`, H9 and the tests of the task register, the help and the manifest pass unchanged (534 passed, 1 skipped); the full suite was not run with it. With option 2 in `test_manifest_task_register.py`, `test_a9_get_tasks[without rules]` of `test_webui_b1_remediation.py` still fails and needs the same change.

**Result without FR-06:** full suite 2827 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.13.18, after one timing failure in an earlier run (§3.0). H1 to H8 pass. Smoke H-S1 and H-S2 pass. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/engine_control.py` | `read_state_file`, `linked_folder`; `project_root` for `engine_state`, `read_launch_record` and `read_budget`; `start()` replaces a linked `mcp-run.json` (FR-01) |
| `ai/engine/mcp/server.py` | The launch record through `read_launch_record` (FR-01) |
| `ai/webui/src/services/status.py`, `items.py`, `ai/webui/src/chat/runner.py` | Pass the project root (FR-01) |
| `ai/webui/src/plugins/engine/routes.py` | Passes the project root; shows the known fields of the launch record only (FR-01) |
| `ai/webui/src/chat/context.py`, `reviews.py` | The planner's evidence and the evidence hashes follow no link (FR-01) |
| `ai/core/src/providers.py` | `_without_address`; messages of `await_ready`; a refused address (FR-02) |
| `ai/core/src/docs.py` | `repeated_keys` (FR-03) |
| `ai/webui/src/services/audits.py` | Headings without text; repeated keys (FR-03) |
| `ai/engine/src/orchestrator.py` | `main_async` archives after an audit run only (FR-05) |
| `ai/webui/doc/guide-webui.md` | Version 1.5: §10.0, §17.0 |
| `tests/engine/test_rc1_gate_engine.py` | New: H1, H7, engine and engine-mcp part of H4 to H6 |
| `tests/webui/test_webui_rc1_gate.py` | New: H2 to H6, H8, screen part of H1 |

Not changed although listed in `deliverable.files`: `manifest.yaml`, `help-catalogue.yaml` and `plugins/tasks/screen.js` (FR-06), and `ai/core/README.md`, which lists modules and no functions.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

| Run | Python 3.11.18 | Python 3.13.18 |
|---|---|---|
| Baseline (`c1c7204`) | 2643 passed, 2 skipped | 2643 passed, 2 skipped |
| Final (`92f395a`) | 2827 passed, 2 skipped | 2827 passed, 2 skipped (second run) |

After `92f395a` only this report and the closed prompt were committed.

**First 3.13 run:** one failure, `test_webui_chat_routes.py::test_6f872f37_t2_reply_off_loop`. It measured a gap of 0.210 s in the event loop against a limit of 0.2 s. The browser smoke ran on the same 4 CPUs at that time. Alone, the test measured 0.066 to 0.112 s at the starting commit and 0.069 to 0.109 s at the final commit (10 runs each). The repeated full run without other load passed. My conclusion is that the load caused it; the test can fail again on a busy machine.

**H1 to H9:** H1 to H8 pass; each test name starts with its number. H9 was written with FR-06 and passes in the copy with option 1 of §1.0; it is not committed.

**Mutations** (each in its own clone, not committed; Python 3.13):

| Id | Result |
|---|---|
| Z1, three messages | H1 fails for each |
| Z2 | H1 fails (36 cases) |
| Z3, Z4 | H2 fails (9 and 6 cases) |
| Z5, Z6 | H3 fails (6 and 8 cases) |
| Z7, Z8, Z9 | H4 fails |
| Z10, eleven callers | H5 fails for each, or H4 for the evidence files of a review; three only after added tests, see below |
| Z11 | H5 fails |
| Z12 | H6 fails |
| Z13 | H7 fails |
| Z14 | H8 fails (4 cases) |
| Z15 | H9 fails, in the copy with FR-06 |

- **Z10, first run:** the mutations of `items()`, of the approvals in `runner.py` and of the budget on the Dashboard passed all tests. The product was correct; the tests did not look at these answers. `92f395a` adds the assertions, and all three now fail.
- **Z10, not counted:** the two `engine_state` calls in `reviews.py` pass without `project_root` too. Their answers hold the status and the exit code only, which do not depend on it.

**Smoke** (headless Chromium, stub provider and stub orchestrator):

| Id | Result |
|---|---|
| H-S1 | `ai/state` as a link to a folder with a shipped run: Engine shows SHIP; the text of the target is in no answer of the server and on no screen |
| H-S2 | A report with a clean block and the line `## The parser drops the last row (high)`: the heading is listed with severity unknown, Close audit is disabled; after No action with a reason it is enabled, and the report is moved to `closed/` |

All 11 screens loaded without a console error or a failed response.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Start | End |
|---|---|---|
| `linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four warnings concern documents this change does not touch.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

**Deviation:** FR-06 is left out because of the conflict in §1.0. No existing assertion was changed.

**Judgement calls:**

1. **FR-01, budget.** `read_budget` also gets the project root; the percentage is content of the target. Behind a linked folder the budget is unknown.
2. **FR-01, reason of a stop.** Behind a linked folder `stopped` is shown only when it is "requested" or "forced"; any other value is text of the target.
3. **FR-01, engine-mcp.** The process id is read separately, so that `pid_alive` stays right behind a linked folder.
4. **FR-01, launch record.** The overrides are reduced to the text values of worker and reviewer, also inside `record`. A task that is no text ties the run to no item.
5. **FR-01, evidence.** The evidence is read with `engine_control.read_state_file`, which applies the rules of `plainfiles` and opens a file again that the engine replaced during the open. A linked evidence file has a fixed value in place of its hash, so a review counts it as changed.
6. **FR-01, signature.** `project_root` is a keyword-only parameter, because an existing test sets the defaults of `engine_state`.
7. **FR-02, forms of the address.** The redacted form of `base_url` and the form of the SDK client (percent-encoded, for example) are replaced as well.
8. **FR-02, refused address.** The SDK's HTTP client can quote a part of an invalid address in its error. `make_provider` now raises a `ConfigError` that names the setting only.
9. **FR-03, comparison of keys.** Keys are compared by tag and value: `yes` and `true` are different keys. A repeated `<<` is listed too.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Test run records.** `ai/webui/src/services/tests.py` line 386 reads `<state folder>/tests/<id>.json` with `read_text`, so it follows a link; the Tests screen can show content of the target. The file is not in `deliverable.files`. Recommendation: treat it in the next change.
2. **Accept stage behind a linked state folder.** The task of the run is not read there, so no item belongs to the run. The GUI then does not offer the accept stage of an item after a shipped run. This follows from FR-01; the guide names the cause (§17.0).
3. **Repeated keys.** None in the 82 files of `dev/audit/` and `dev/audit/closed/`.
4. **Messages with an address.** A search of `ai/core/src/`, `ai/engine/` and `ai/webui/src/` found no other message that shows `base_url`. The errors of a chat or a completion are only redacted, not cleaned of the address; with 8 unusual addresses the OpenAI SDK's text for provider kind `omlx` was "Connection error." without the address. A server that repeats the address in its own error text was not tested.
5. **macOS.** The suite and the smoke ran on Linux. The run on macOS follows after the merge, as the prompt's notes say.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/magical-pasteur-hcpbnu` (pushed again under its earlier name), starting commit `c1c7204921629e7d34c6e1031a1ee95f11f9db5d` (`origin/main`). Not merged; no pull request.

| Commit | Content |
|---|---|
| `fb78122` | FR-02 |
| `8250dfe` | FR-03 |
| `dff5750` | FR-01 |
| `1515463` | FR-05 |
| `27d1f59` | FR-04 |
| `ee2de1c` | Guide |
| `92f395a` | FR-01, tests (Z10) |
| The commit of this report | Report; prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial report (prompt-ee853b77) |

---

Copyright (c) 2026 William Watson. MIT License.
