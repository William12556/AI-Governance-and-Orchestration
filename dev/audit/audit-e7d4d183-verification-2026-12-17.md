# Verification Audit — oMLX WARNING Without Exception Text; Load Error Kept Across Redraws (change-e7d4d183)

Created: 2026 December 17

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Deviations](#40-deviations)
- [5.0 Mutations](#50-mutations)
- [6.0 Assessed Item](#60-assessed-item)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Closure Recommendation](#110-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-e7d4d183. It removes the exception text from the oMLX admin query WARNING line, and it keeps a failed Load or Unload error visible across Model tab redraws. The audit checked the claims of change-e7d4d183 v1.1, prompt-e7d4d183 (closed), report-e7d4d183 v1.0 and the merged code.
  - Range: `0944679..c93b5d2`, four commits from `41ab663` to `c93b5d2`. `0944679` is the starting commit of the implementing session (report §7.0). `main` holds the range through the merge commit `ea2c167`, which also merges change-d94195f2.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added one item: classify the observation in report §6.0 that `_log_url` keeps userinfo for a `base_url` without `//`, in both DEBUG lines. This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-03 are met as written, together with the precisions in the prompt (§3.1). FR-03 is met with the narrowing of P1 that D-01 records.
  - **Suite:** `0944679` gives 1415 passed and 4 skipped. `c93b5d2` gives 1421 passed and 4 skipped. `ea2c167`, the current `main`, gives 1431 passed and 4 skipped. The first two counts match report §3.0, and the third adds the 10 tests of change-d94195f2.
  - **Checkers:** `linter.py dev` reports 0 errors and 4 warnings. `protocol_checker.py dev` reports 0 errors and 0 warnings.
  - **Mutations:** M1 to M5 were re-run on the full suite. Each one is killed by exactly the tests that the report names (§5.0).
  - **Deviation:** D-01 is justified. The narrowing applies to one input and to records below WARNING only, and the cause lies outside the scope of the change (§4.0).
- **Assessed item:** the observation in report §6.0 is accurate, and it covers more inputs than the report states. Any `base_url` without `//` puts the whole authority into the logged path, so both DEBUG lines log the password or token. Under P02.10.1 this is an observation of this audit and not a finding, because change-e7d4d183 did not alter `_log_url` or either DEBUG line. It is a residual defect of change-fede76db FR-05. It is security-relevant and of low severity (§6.0, O-01).
- **Findings:** none.
- **Recommendation:** the stop condition for the change (P02.11) is met. Before the next release, the planner should raise O-01 as an issue (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** the session branch `claude/compassionate-cori-w0av8j`, which equalled `origin/main` (`ea2c167`) at the start. `git diff c93b5d2 ea2c167` is empty for `providers.py`, `chat-settings.js` and `test_webui_load_error_log.py`, so the merge left the code of the change unchanged. `git diff 09496f7 ea2c167` equals the diff of change-e7d4d183, so the merge needed no conflict resolution.
- **Documents read:**
  - governance P02.10 and P02.11, and `dev/README.md` §7.0;
  - change-e7d4d183 v1.1, prompt-e7d4d183 (closed) and report-e7d4d183 v1.0;
  - audit-fede76db-verification-2026-12-17 (§6.1, §6.2, O-02), whose layout this audit follows.
- **Environment:** a Linux container with Python 3.13.18. A virtual environment was built from `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest (`mcp` 1.30.0), and every run used it.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q`, `linter.py dev` and `protocol_checker.py dev` ran at `ea2c167`. The suite also ran in `git archive` extracts of `0944679`, `c93b5d2` and `09496f7`, the tip of change-d94195f2. Both checkers also ran at `c93b5d2`.
- **Code review:** `git diff 0944679 c93b5d2` was read line by line against FR-01 to FR-03 and the precisions in the prompt. The following code was read with it:
  - `query_omlx_context_window`, `query_models_api_context_window` and `_log_url` in `providers.py`;
  - `view`, `details`, `show`, `drawLoad`, `run`, `render` and `configChanged` in `chat-settings.js`;
  - `runBusy`, `interacting` and `afterInteraction` in `busy.js`;
  - `setup_logging` and the resolution buffer in `orchestrator.py`.
- **Mutations:** a script applied each of M1 to M5 to a fresh `git archive` extract of `ea2c167`. Each replaced text occurred exactly once. The full offline suite ran on each copy, with the five copies run in parallel (§5.0).
- **Probe (requested item):** `query_omlx_context_window` and `query_models_api_context_window` were each called with eight `base_url` forms, and all `engine` log records were captured (§6.0). P02.10.1 excludes probes of code that the change did not alter. This probe ran only because the request asked for the item.
- **Not repeated:** the headless smoke tests S1 to S3. The report states that the harness was not committed (report §3.0).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Evidence at `c93b5d2` | Status |
|---|---|---|
| FR-01 | The `except` branch of `query_omlx_context_window` is `status = f" (HTTP {exc.code})" if isinstance(exc, urllib.error.HTTPError) else ""` followed by `log.warning("oMLX admin query failed for '%s': %s%s", model_name, type(exc).__name__, status)`, which is the form in the prompt. The DEBUG line, the request and the return value `None` are unchanged. The remainder of the diff consists of the docstring and the comment. Neither the exception text nor the URL can reach the line | Met |
| FR-02 | `view` is created with `loadErrors: {}`. `drawLoad` wraps both actions as `runBusy(<button>, () => run(<action>))`. `run` first deletes `view.loadErrors[key]` and clears `err`. On success it is unchanged, so the entry stays deleted. On failure it sets `view.loadErrors[key] = e.message`, and it calls `render()` when the Model tab is open and the drawer is visible. Otherwise it writes `e.message` and removes the progress text. No path re-enables the captured buttons. `show` writes `view.loadErrors[key] \|\| m.load.error` after the load state row, and it writes only when one of them is set. `runBusy` is imported (line 43), and while `run` is under way `interacting()` is true, so `configChanged` waits through `afterInteraction` | Met |
| FR-03 | P1 (four cases), P2 and P3 are in `tests/webui/test_webui_load_error_log.py`, and M1 to M5 are run in §5.0. For the input `user:s3cret@127.0.0.1/v1`, P1 checks only the WARNING records (D-01) | Met (with D-01) |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Status |
|---|---|---|
| P1 to P3 pass | All pass at `ea2c167` and form part of the 1431 passed tests | Met |
| M1 to M5 each fail their tests | All were re-run and all were killed as required (§5.0) | Met |
| Smoke S1 to S3 pass | Report §3.0 only; not repeated | Not re-verified |
| No failures beyond the baseline; both checkers 0 errors | From 1415 to 1421 passed with 0 failed; both checkers report 0 errors | Met |
| The diff touches only `deliverable.files` and the prompt move | §7.2 | Met |
| The branch is pushed and not merged by the session; report §7.0 lists the branch, the starting commit and the hashes | Report §7.0 lists `claude/tender-tesla-0uwsjp`, `0944679` and the commits `41ab663` to `cf7ba9d`. The report commit `c93b5d2` cannot name its own hash | Met |

### 3.3 Edge Cases in the Prompt

- **Failed Load with the drawer closed:** `run` writes the error into the detached `err` and keeps the entry. `runBusy` then restores the Load button, which is still connected. The next `open` renders the tab, and `show` writes the kept error. This was confirmed by reading the code; neither a test nor the smoke tests exercise this path (report §6.0).
- **Planner and role sections on the same model key:** both sections show the kept error. The prompt accepts this behaviour, and the report observed it in S1.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Deviations

- **D-01 (P1 narrowed for `user:s3cret@127.0.0.1/v1`):** justified.
  - **Cause confirmed:** for that input `_log_url` returns `user:s3cret@127.0.0.1/admin/api/models` (probe in §6.0). The DEBUG line therefore holds the secret, and P1 as written cannot pass while FR-01 changes the WARNING line only. The prompt bars changes outside that line, so the stop condition applied.
  - **Extent:** for this one input, only the records below WARNING are excluded. The WARNING record of this input is still checked for the prefix, for the type-name form and for all three strings. The other three inputs are checked at every level. With the WARNING records still checked, the narrowing does not weaken the test of FR-01. M1 still fails all four P1 cases.
  - **Record:** the deviation is documented in report §5.0 and in the module docstring of the test file. The operator decision of 2026-12-17 is known only from these two sources. This audit cannot verify it independently.
  - **Consequence:** the residual DEBUG leak is not covered by any test. It is assessed in §6.0.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own extract of `ea2c167`, and the full offline suite then ran on that copy (1431 tests, 4 skipped).

| Mutation | Change applied | Failed tests | Required | Result |
|---|---|---|---|---|
| M1 | WARNING logs `exc` again (`"…: %s", model_name, exc`) | P1 (all four cases), P2 | P1 | Killed |
| M2 | HTTP status dropped (`status` replaced by `""` in the oMLX WARNING call only) | P2 | P2 | Killed |
| M3 | `runBusy` removed around `run('load')` | P3 | P3 | Killed |
| M4 | the failure path writes the error, removes the progress text and re-enables the captured buttons instead of calling `render()` | P3 | P3 | Killed |
| M5 | `show` writes `m.load.error` only | P3 | P3 | Killed |

- **Agreement with the report:** for every mutation, the set of failing tests equals the set in report §3.0. In each run, all other tests passed.
- **M1 texts:** the M1 run reproduces the leaks of audit-fede76db O-02 through the mutated line, for example `nonnumeric port: 's3cret@omlx.local'` and `unknown url type: 'omlx.local/v1?token=s3cret/…'`. P1 therefore detects a reintroduced leak.
- **M2 scope:** `query_models_api_context_window` has the same `type(exc).__name__, status)` text. M2 was applied to the oMLX call only.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Assessed Item

### 6.1 `_log_url` and a `base_url` without `//`

- **Report claim (§6.0):** `_log_url` does not remove userinfo from a `base_url` without `//`. A scheme-less `base_url` with userinfo reaches both the oMLX admin DEBUG line and the Models API DEBUG line. The report calls this "a new finding for the planner".
- **Mechanism:** `urllib.parse.urlsplit` recognises a netloc only after `//`. Without `//`, a leading `name:` is read as the scheme and the rest becomes the path, or the whole string becomes the path when there is no colon. `hostname` is then `None`, and `_log_url` rebuilds the string from the scheme and the path with an empty netloc. Userinfo that sits in the path is therefore kept. The query string is still removed.
- **Probe:** each form was passed to both functions, and the DEBUG `querying …` line of each call was captured:

| `base_url` | Logged URL (oMLX admin line) | Secret in either DEBUG line |
|---|---|---|
| `user:s3cret@127.0.0.1/v1` | `user:s3cret@127.0.0.1/admin/api/models` | **Yes** |
| `user:s3cret@127.0.0.1:9/v1` | `user:s3cret@127.0.0.1:9/admin/api/models` | **Yes** |
| `user:s3cret@omlx.local/v1` | `user:s3cret@omlx.local/admin/api/models` | **Yes** |
| `tok3n@127.0.0.1:9/v1` | `tok3n@127.0.0.1:9/admin/api/models` | **Yes (token)** |
| `http:user:s3cret@127.0.0.1:9/v1` (no `//`) | `http:user:s3cret@127.0.0.1:9/admin/api/models` | **Yes** |
| `127.0.0.1:9/v1?token=s3cret` | `127.0.0.1:9/v1` | No |
| `//user:s3cret@127.0.0.1:9/v1` | `//127.0.0.1:9/admin/api/models` | No |
| `http://user:s3cret@127.0.0.1:9/v1` | `http://127.0.0.1:9/admin/api/models` | No |

- **Extent:** the Models API line gives the same result for every form, for example `querying Models API: user:s3cret@127.0.0.1/v1/models/m1`. The leak is therefore not limited to "scheme-less with userinfo", the case the report names. Any form without `//` leaks, including a bare token before `@` and a mistyped scheme such as `http:` without the slashes. The two WARNING lines no longer leak: the oMLX line through FR-01 and the Models API line through change-8e6618ed.
- **Reach:**
  - **Engine:** `setup_logging` (`orchestrator.py`) writes the `engine` logger at DEBUG to `<state_dir>/engine_<timestamp>.LOG`. The resolution buffer replays DEBUG records into that file. The engine calls `query_omlx_context_window` for the live context window (line 941) and `OpenAICompatProvider.context_window` (`providers.py` lines 485 and 488). A run with such a `base_url` therefore writes the secret into its run log.
  - **GUI:** the GUI sets no level on the `engine` logger, so whether the GUI process emits these records depends on the logging configuration. This was not determined.
  - **Configuration:** a `base_url` without `//` cannot work, because urllib refuses it with `unknown url type` and the requests that follow fail. The leak therefore needs a misconfigured URL, and it is written each time the query runs until the URL is corrected.
- **Origin:** `_log_url` and both DEBUG call sites come from change-fede76db FR-05 (`519373f`). change-e7d4d183 altered neither of them (§3.1, `git diff`). Before change-fede76db, the DEBUG lines logged the raw URL, so the defect is a residue that change-fede76db reduced but did not remove. Audit-fede76db judged FR-05 as met, because "without userinfo" was read as the parsed netloc. A credential that the parser places in the path falls outside that reading.
- **Classification:**
  - **For this audit (P02.10.1):** observation O-01. It is a pre-existing defect on lines that the change did not alter, so it is not a finding of change-e7d4d183 and it creates no work from this audit. The report's wording "a new finding" is therefore not correct under P02.10.1.
  - **On its own merits:** low severity and security-relevant. A credential reaches a persistent log file. The exposure is limited by the DEBUG level, by the operator's own state directory and by the need for a non-working URL. Under P02.11 a security-relevant low item is treated as medium, and `dev/README.md` §7.0 bars a release while such an item is open as a finding. The planner should therefore raise it as an issue before the next release. This is the same route that took audit-fede76db O-02 to this change.
- **Possible remedy (for the planner's issue; not verified as a change):** `_log_url` returns `<url>` when `parts.netloc` is empty. According to the probe, this would cover all five leaking forms and leave the `//` forms unchanged. A test would add the five leaking forms to a P1-style check at every level, and it would restore the full check of D-01's input.
- **Confidence:** high for the mechanism and the probe results, which are reproducible with the table above. Medium for the reach in the engine, which was inferred from `setup_logging` and the call sites; no engine run was performed.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Commit | Suite | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `0944679` (baseline) | 1415 passed, 4 skipped, 0 failed | not re-run (report: 0 errors, 4 warnings) | not re-run (report: 0 errors) |
| `c93b5d2` (change tip) | 1421 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `09496f7` (change-d94195f2 tip) | 1425 passed, 4 skipped, 0 failed | — | — |
| `ea2c167` (`main`) | 1431 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** the counts match report §3.0 and §4.0. The 6 added tests are P1 (four cases), P2 and P3. At `ea2c167` the count is 1415 + 6 + 10, so the merge combines both changes without a lost or failing test.
- **Linter warnings:** the four warnings are the warnings that existed before the change (report §4.0).

### 7.2 Commit Scope

`git diff --name-status -M 0944679 c93b5d2` lists the following files:

- `ai/core/src/providers.py` and `ai/webui/static/chat-settings.js` (M);
- `tests/webui/test_webui_load_error_log.py` and `dev/reports/report-e7d4d183-…` (A);
- the prompt move (R100).

These are the files in `deliverable.files` and the prompt move. None of the files reserved for change-d94195f2 appears.

| Commit | Parent | Files | Matches its message |
|---|---|---|---|
| `41ab663` fix(core) | `0944679` | `providers.py` | Yes |
| `a63d011` fix(webui) | `41ab663` | `chat-settings.js` | Yes |
| `cf7ba9d` test(webui) | `a63d011` | `test_webui_load_error_log.py` | Yes |
| `c93b5d2` docs(dev) | `cf7ba9d` | report added, prompt moved | Yes |

The history of the change is linear. On `main`, `ea2c167` merges `09496f7`, because `main` had moved since the change-d94195f2 branch started (CLAUDE.md §4.0). The commits of this change keep their hashes.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

None. No acceptance criterion is unmet, no regression was found, and no defect was found on the lines that the change altered.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (requested item; pre-existing, security-relevant, low):** `_log_url` (change-fede76db FR-05) keeps the credential of any `base_url` without `//`. Both the oMLX admin DEBUG line and the Models API DEBUG line log it, and an engine run writes it to its run log (§6.0).
- **O-02:** P3 is a static check of the source. The runtime behaviour of FR-02 rests on the smoke tests S1 to S3 in report §3.0, which were not repeated.
- **O-03:** no test covers the branch of `run` for a failure with the drawer closed. No test covers the precision that `show` writes only when an error is set. M1 to M5 do not target either point. P02.10.1 excludes exploratory mutations, so this is recorded here only.
- **O-04:** a kept error is shown until the next Load or Unload of that model through the GUI. It is still shown if the load state later changes by other means, because `show` prefers `view.loadErrors[key]`. This follows FR-02 as specified.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-e7d4d183"
  title: "Verification audit — change-e7d4d183 oMLX WARNING without exception text; Load error kept across redraws"
  date: "2026-12-17"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/providers.py, ai/webui/static/chat-settings.js, tests/webui/test_webui_load_error_log.py (0944679..c93b5d2; merged in ea2c167; change-e7d4d183)"
  criteria:
    - "change-e7d4d183 rational.requirements FR-01 to FR-03; prompt-e7d4d183 precisions, constraints, P1 to P3, M1 to M5 and success criteria"
    - "deviation D-01"
    - "mutations M1 to M5 re-run on the full suite"
    - "regressions: full suite at 0944679, c93b5d2, 09496f7 and ea2c167; linter.py dev and protocol_checker.py dev at c93b5d2 and ea2c167"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "requested: classification of report §6.0 (_log_url keeps userinfo for a base_url without '//', both DEBUG lines)"
  exclusions:
    - "Smoke S1 to S3 (not repeated; harness not committed)"
    - "Live endpoints (oMLX, Models API)"
    - "Lines the change did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: _log_url keeps the credential of any base_url without '//'; both DEBUG lines log it and an engine run writes it to its run log (pre-existing, change-fede76db FR-05; security-relevant, low)"
  - "O-02: P3 is static; FR-02 runtime behaviour rests on report smoke S1 to S3, not repeated"
  - "O-03: no test covers the drawer-closed failure branch of run or show writing only when an error is set"
  - "O-04: a kept error is shown until the next GUI Load or Unload of that model, even if the load state changes by other means (as specified)"

metrics:
  items_audited: 20
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Close change-e7d4d183 after the operator live check in solax-modbus (with change-fede76db)"
  - "Raise O-01 as an issue before the next release (security-relevant low, treated as medium per P02.11; dev/README.md §7.0)"

traceability:
  design_refs:
    - "design-7d400678 §8.1 (no text change)"
  issue_refs:
    - "issue-e7d4d183"
  related_audits:
    - { audit_ref: "audit-fede76db", relationship: "remediated (O-02, F-01, O-01)" }

notes: "Suite offline on Linux (Python 3.13.18, venv from the requirements files): 0944679 1415 passed, 4 skipped; c93b5d2 1421 passed, 4 skipped; ea2c167 1431 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M5 killed with the report's failing sets."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial verification audit of change-e7d4d183"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Closure Recommendation

- **Stop condition (P02.11):** met. No acceptance criterion is unmet, no regression was found and no defect was introduced. audit-fede76db O-02, F-01 and O-01 are remediated, and the remedies rest on P1 to P3, M1 to M5 and the smoke tests in the report.
- **Planner actions:**
  - Record this audit in `dev/task.md` against the change-e7d4d183 row.
  - Raise O-01 as an issue before the next release. Under P02.10.1 it creates no work from this audit. It is, however, a security-relevant residue of change-fede76db FR-05, and `dev/README.md` §7.0 bars a release while such an item is open (§6.0, possible remedy).
- **Operator check (solax-modbus), together with change-fede76db, before both changes close:**
  - With oMLX stopped or a stubbed failure, a Load fails, and the error text stays visible after an engine state event and after the drawer is closed and reopened.
  - A later successful Load clears the error text.
  - The engine run log and the GUI log hold no oMLX WARNING with exception text.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial verification audit of change-e7d4d183 |

---

Copyright (c) 2026 William Watson. MIT License.
