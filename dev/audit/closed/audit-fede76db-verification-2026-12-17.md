# Verification Audit — Web GUI Model Tab Defect Bundle (change-fede76db)

Created: 2026 December 17

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Changed Assertion and Deviations](#40-changed-assertion-and-deviations)
- [5.0 Mutations](#50-mutations)
- [6.0 Assessed Items](#60-assessed-items)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Closure Recommendation](#110-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-fede76db, the web GUI Model tab defect bundle. Claims audited: change-fede76db v1.1, prompt-fede76db (closed), report-fede76db v1.0 and the merged code.
  - Range: `153cb99..c870cc4` on `main`. Six commits, `519373f` to `c870cc4`. `153cb99` is the implementing session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added two assessments: (a) `run()` in `chat-settings.js` re-enabling Load while the load state is unknown; (b) whether the oMLX WARNING line (`str(exc)`) can carry credentials from `base_url`. This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-07 are met as written, with the prompt's precisions (§3.1).
  - **Suite:** `153cb99` gives 1401 passed, 4 skipped. `a54cd35` (current `main`, which holds `c870cc4`) gives 1415 passed, 4 skipped. Both match report §3.0.
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings, and `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** 12 of the 13 prompt mutations (all but N9) were re-run on the full suite. Each is killed by exactly the tests the report names (§5.0).
  - **Deviations:** D-01 and D-02 are justified; the changed T7 assertion is the one the prompt permits (§4.0).
- **Assessed items:**
  - (a) The report's observation is inaccurate as stated: `run()` cannot re-enable Load while the drawn state is `unknown`. A related effect of FR-01 on `run()` is recorded as F-01 (§6.1).
  - (b) Yes. For a `base_url` with userinfo and no explicit port, the oMLX WARNING line contains the password. The line predates the change, so it is recorded as observation O-02. It is security-relevant (§6.2).
- **Findings:** one, F-01 (low, not security-relevant). A Model tab redraw during an in-flight Load or Unload discards the error text of a failed action. The analysis is from code reading; the effect was not reproduced in a browser.
- **Recommendation:** the change stop condition (P02.11) is met. The planner should decide whether to raise O-02 as a change before the next release (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** session branch `claude/tender-franklin-wlxnew`, equal to `origin/main` (`a54cd35`) at the start. `a54cd35` adds only the change-d94195f2 documents after `c870cc4`. The history `153cb99..c870cc4` is linear, so `main` holds the implementing commits unchanged.
- **Documents read:**
  - governance P02.10 and P02.11; `dev/README.md` §7.0;
  - change-fede76db v1.1, prompt-fede76db (closed) and report-fede76db v1.0;
  - audit-c618f79d-verification-2026-12-17, whose layout this audit follows.
- **Environment:** Linux container, Python 3.13.18. The system Python has `mcp` 2.x, which fails at collection of `tests/engine/test_engine_mcp.py`. A virtual environment with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest (`mcp` 1.30.0) was used for every run.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q`, `linter.py dev` and `protocol_checker.py dev` at `a54cd35`. The suite also ran in a `git archive` extract of `153cb99`.
- **Code review:** `git diff 153cb99 c870cc4` was read line by line against FR-01 to FR-07 and the prompt's precisions. The following were read with it: `apply`, `_top_level` and `PARENTS` (`config_writer.py`); `details`, `drawLoad`, `run` and `configChanged` (`chat-settings.js`); `runBusy` and `afterInteraction` (`busy.js`); `onMessage` and the `state` handler (`chat.js`); `query_omlx_context_window` and `query_models_api_context_window` (`providers.py`); `window` and `set_role` (`runner.py`).
- **Mutations:** 12 of N1 to N13 were applied by script to fresh `git archive` extracts of `a54cd35`. Each replaced text occurred exactly once, except N6, which replaces both DEBUG lines. The full offline suite ran on each copy, four at a time (§5.0).
- **Probe (item b):** `query_omlx_context_window` was called with six `base_url` forms, and the WARNING records were captured (§6.2).
- **Not repeated:** the headless smoke S1 to S3. Its harness is not committed (report §3.0).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Evidence at `c870cc4` | Status |
|---|---|---|
| FR-01 | `chat.js` `state` handler: the existing `config` line is kept, and `if (areas.includes('engine') && !areas.includes('config')) settings.configChanged();` is added. `onMessage` calls `settings.configChanged()` after `loadSession()` inside `if (data.session === state.current)`. `configChanged` and its guards are unchanged. A state event naming both areas calls it once (D-02) | Met |
| FR-02 | `drawLoad`: `load.disabled` includes `state === 'unknown'`, and the title is set to the specified text for `unknown`. Unload is unchanged | Met |
| FR-03 | `_refuse_unfound_parent(text, old, kind)` runs after the kind checks and before `_intended`. It raises `ConfigWriteError` (default status 409) with `<name>: written in a form the GUI cannot edit (a quoted key or a byte order mark); edit ai/config.yaml by hand`, keyed by the parent, when `PARENTS[kind]` is in the parsed file and `_top_level` finds no line. Nothing is written | Met |
| FR-04 | `write_atomic(path, data, check=None)` calls `check()` after `os.chmod` and before `os.replace`, inside the `try` whose `except BaseException` removes the temporary file. `apply` keeps the re-read and passes `unchanged`, which raises `CONCURRENT` when the file no longer holds `raw`. No other caller of `write_atomic` changed (`git diff` shows the one call site) | Met |
| FR-05 | `_log_url` rebuilds the netloc from `hostname` and `port`, writes IPv6 hosts in brackets, drops the query and fragment, and returns `<url>` on any exception. Both DEBUG lines use it; the request URL is unchanged | Met |
| FR-06 | K1 to K11 in `tests/webui/test_webui_defect_bundle.py`; K12 is the exact comparison in `test_t7_context_for_item_session`. Each covers the scenario the prompt names | Met |
| FR-07 | design-7d400678: the §7.11 and §8.1 sentences are verbatim, the status line reads `2026-12-17 (v1.16 to v1.18)`, and row 1.18 is as specified. No other design text changed | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Status |
|---|---|---|
| K1 to K12 pass | All pass at `a54cd35` (part of the 1415) | Met |
| N1 to N13 each fail their tests | 12 re-run, all killed as required; N9 taken from the report (§5.0) | Met (sampled) |
| Smoke S1 to S3 pass | Report §3.0 only; not repeated | Not re-verified |
| No key, userinfo or query token in any log record in K6 | K6 asserts this over all records at all levels, and it passes. N6 fails it | Met (see O-02 for forms outside K6) |
| No failures beyond the baseline; both checkers 0 errors | 1401 → 1415 passed, 0 failed; 0 errors in both checkers | Met |
| Diff touches only `deliverable.files` and the prompt move | §7.2 | Met |
| Branch pushed, not merged by the session; report §7.0 lists the commits | Report §7.0 lists `519373f` to `a18d6a7`; `c870cc4` is the report commit itself | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Changed Assertion and Deviations

- **T7 (`test_t7_context_for_item_session`):** the prefix slice `[:len(summary)]` and `>= 1` became an exact list and `== 4`. This is the one change the prompt's constraints permit (FR-06, audit-c618f79d O-02). N11 now fails T7, as well as R1 to R4 and R7.
- **D-01 (K7):** justified. FR-04 puts a second comparison inside `write_atomic`, so a hand edit made before the re-read is refused with `CONCURRENT` even without the re-read. K7 as specified would therefore survive N7. The added assertion `writes == []` separates the two refusals, and N7 now fails K7. The prompt's assertions are unchanged.
- **D-02 (FR-01 form):** justified. `test_g11_chat_picker_and_css` (`tests/webui/test_webui_model_tab_roles.py:498`) asserts the substring `if (areas.includes('config')) settings.configChanged();`. A combined condition would not contain it, and existing assertions may not change. The two-line form calls `configChanged` once for any event that names `config`, `engine` or both, which is the specified behaviour.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own extract of `a54cd35`, and the full offline suite was run on it (1415 tests, 4 skipped).

| Mutation | Change applied | Failed tests | Required | Result |
|---|---|---|---|---|
| N1 | `engine` line removed from the `state` handler | K1 | K1 | Killed |
| N2 | `configChanged` removed from `onMessage` | K1 | K1 | Killed |
| N3 | `\|\| state === 'unknown'` removed from `drawLoad` | K2 | K2 | Killed |
| N4 | `_refuse_unfound_parent` call removed | K3 (all four cases) | K3 | Killed |
| N5 | `check()` call removed from `write_atomic` | K4, K5 | K4, K5 | Killed |
| N6 | `_log_url(url)` replaced with `url` in both DEBUG lines | K6 | K6 | Killed |
| N7 | re-read before the write removed | K7 | K7 | Killed |
| N8 | `set_role` passes no check to `_write` | K8 | K8 | Killed |
| N9 | — | — | K9 | Not re-run (report: killed) |
| N10 | cache key `(model,)` | K9 | K9 | Killed |
| N11 | change-16b7d8f8 inner cut loop restored (from `git show` of the change-c618f79d commit) | T7, R1, R2, R3, R4, R7 | K12 | Killed |
| N12 | first cut step of 2 (`cut += 2 if cut == 0 else 1`) | K11 | K11 | Killed |
| N13 | `context.context_window` called on the event loop thread | K10 | K10 | Killed |

The failing sets equal those in report §3.0 for every re-run mutation.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Assessed Items

### 6.1 (a) `run()` re-enabling Load while the load state is unknown

- **Report claim (§6.0):** `run()` re-enables Load and Unload after a failed action, so Load can become enabled for state `unknown` until the next redraw.
- **Code:** `drawLoad` puts one button in `actions`, the one for the drawn state. For `unknown` that is a disabled Load. `button()` binds a plain `click` listener, and a disabled button receives no click, so `run()` cannot start from a drawn `unknown` state. `run()` captures the buttons at its start (`loadBtns`) and on failure restores them to enabled. Those buttons were enabled when clicked, so this restores the state drawn at the click, not `unknown`. A Model tab render builds new section parts (`sectionParts`), so after a redraw the restored buttons are detached and have no effect.
- **Conclusion:** the claim is inaccurate as stated. FR-02 holds: Load is never enabled while the drawn load state is `unknown`. What remains is pre-existing. A failed Load (for example, because oMLX has just become unreachable) restores Load to enabled under the stale drawn state until the next redraw, because the failure path neither redraws nor re-reads the state.
- **Related effect of FR-01:** `run()` does not use `runBusy`, so `interacting()` is false while a Load or Unload request is under way, and `afterInteraction` does not defer a redraw. Before the change, a redraw during the request needed a state event of area `config`, which a load does not cause. FR-01 adds redraws on every `engine` state event and every reply of the open session. When one arrives during the request, the tab is redrawn, and the progress text and any failure text of `run()` go to the detached `err` and `actions` elements. The error text of a failed Load is then not shown. This is F-01.
- **Confidence:** high for the control flow, which is fully visible in `chat-settings.js` and `busy.js`. The F-01 effect was not reproduced in a browser. It can be verified with the report's smoke setup: start a Load against a stub that fails after a delay, write `ai/state/run.json` during the delay, and check that the error text is not shown.

### 6.2 (b) Credentials in the oMLX WARNING line

- **Line:** `log.warning("oMLX admin query failed for '%s': %s", model_name, exc)` in `query_omlx_context_window` (`ai/core/src/providers.py`). change-fede76db did not alter it. FR-05 covers the DEBUG lines only. The Models API query logs only the exception type and HTTP status (change-8e6618ed) and is not affected.
- **Probe:** `query_omlx_context_window("m1", base)` with WARNING capture:

| `base_url` | WARNING text | Credential in the line |
|---|---|---|
| `http://user:s3cret@127.0.0.1:9/v1` | `<urlopen error [Errno -2] Name or service not known>` | No |
| `http://user:s3cret@omlx.local/v1` | `nonnumeric port: 's3cret@omlx.local'` | **Yes: the password** |
| `http://tok3n@omlx.local/v1` | `<urlopen error [Errno -2] Name or service not known>` | No |
| `user:s3cret@127.0.0.1/v1` | `<urlopen error unknown url type: user>` | Username only |
| `omlx.local/v1?token=s3cret` | `unknown url type: 'omlx.local/v1?token=s3cret/admin/api/models?model_id=m1'` | **Yes: the query token** |
| `http://127.0.0.1:9/v1?token=s3cret` | `<urlopen error [Errno 111] Connection refused>` | No |

- **Cause:** urllib does not remove userinfo from the host. `http.client` then splits `user:s3cret@omlx.local` at the last colon and raises `InvalidURL("nonnumeric port: '<rest>'")` from the connection constructor, outside urllib's `URLError` wrapping. A URL without a scheme raises `ValueError` with the full URL.
- **Reach:** the function runs from the GUI (`runner.window`, `model_info`) and from the engine (`orchestrator.py` live query; `OpenAICompatProvider`), at WARNING, which is logged by default. The second form, userinfo with a password and the default port, is the usual way to write credentials in a URL.
- **Why K6 passes:** K6 uses an explicit port, which gives the name-resolution error and no credential. The report's statement "Neither holds a credential" is correct for K6 only.
- **Conclusion:** yes, the WARNING line can carry credentials from `base_url`. Under P02.10.1 this is a pre-existing defect on a line the change did not alter, so it is observation O-02, not a finding. It is security-relevant, and `dev/README.md` §7.0 bars a release with an open security-relevant low finding, so the planner should decide whether to raise it (§11.0). A remedy in the style of change-8e6618ed would log `type(exc).__name__` and the HTTP status only.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Commit | Suite | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `153cb99` | 1401 passed, 4 skipped, 0 failed | not re-run (report: 0 errors, 4 warnings) | not re-run (report: 0 errors) |
| `a54cd35` | 1415 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** they match report §3.0 and §4.0. The 14 added tests are K1 to K11, with K3 as four cases.

### 7.2 Commit Scope

`git diff --name-status -M 153cb99 c870cc4` lists `ai/core/src/atomic.py`, `ai/core/src/providers.py`, `ai/webui/src/services/config_writer.py`, `ai/webui/static/chat-settings.js`, `ai/webui/static/chat.js`, `dev/design/design-7d400678-web-gui.md`, `tests/webui/test_webui_chat_services.py` (M), `tests/webui/test_webui_defect_bundle.py`, `dev/reports/report-fede76db-…` (A) and the prompt move (R100). These are the files in `deliverable.files` and the prompt move.

| Commit | Files | Matches its message |
|---|---|---|
| `519373f` fix(core) | `atomic.py`, `providers.py` | Yes |
| `368a84f` fix(webui) | `config_writer.py`, `chat-settings.js`, `chat.js` | Yes |
| `b42558b` test(webui) | `test_webui_chat_services.py`, `test_webui_defect_bundle.py` | Yes |
| `d47ab4a` docs(dev) | design-7d400678 | Yes |
| `a18d6a7` test(webui) | `test_webui_defect_bundle.py` (D-01) | Yes |
| `c870cc4` docs(dev) | report added, prompt moved | Yes |

Each commit has one parent, and the history is linear.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

### F-01 (low): a Model tab redraw during an in-flight Load or Unload discards the failure text

- **Class:** defect introduced by the change (FR-01 call sites, with the pre-existing `run()`); low, not security-relevant.
- **Evidence:** §6.1. `run()` does not use `runBusy`, so `afterInteraction` does not defer `configChanged` during the request. FR-01 makes redraws during a request likely when an engine run is active or a reply of the open session ends. A failure then writes `err.textContent` and removes the progress text in detached elements.
- **Impact:** the operator does not see why a Load or Unload failed, unless the next draw reports it through `m.load.error`. The file, the server state and the model are unaffected.
- **Confidence:** inferred from code; not reproduced. The verification is described in §6.1.
- **Recommended action:** run `run()` under `runBusy` (or count it in `interacting()`), so that a redraw waits for the action to end. On failure, redraw instead of re-enabling the captured buttons, which also removes the stale enabled Load of §6.1. Per P02.11 (other low), record it in `dev/task.md` as deferred.

No unmet acceptance criterion and no regression was found.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (item a):** report-fede76db §6.0 says that `run()` can enable Load for state `unknown`. It cannot, because a drawn `unknown` state has a disabled Load and `run()` cannot start from it. The pre-existing residue is an enabled Load under a stale drawn state after a failed action (§6.1).
- **O-02 (item b, security-relevant, pre-existing):** the oMLX WARNING line logs `str(exc)`. With `http://user:<password>@host/v1` (no port) it logs the password. With a scheme-less `base_url` it logs the full URL, including a query token (§6.2).
- **O-03:** FR-03 calls `_top_level` before `_intended`, so its refusals for a duplicate parent key or a one-line parent now come before the legacy and provider checks. The file is still unchanged in every case; only which refusal message appears first changes.
- **O-04:** N9 and the smoke S1 to S3 were not repeated. Their results rest on report §3.0.
- **O-05:** the container's system Python has `mcp` 2.x, which the engine does not support. `ai/engine/requirements.txt` pins `mcp` to 1.x, so an install from the requirements file is needed before the suite runs.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-fede76db"
  title: "Verification audit — change-fede76db web GUI Model tab defect bundle"
  date: "2026-12-17"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/atomic.py, ai/core/src/providers.py, ai/webui/src/services/config_writer.py, ai/webui/static/chat.js, ai/webui/static/chat-settings.js, tests/webui/test_webui_defect_bundle.py, tests/webui/test_webui_chat_services.py, design-7d400678 v1.18 (153cb99..c870cc4; change-fede76db)"
  criteria:
    - "change-fede76db rational.requirements FR-01 to FR-07; prompt-fede76db precisions, constraints, K1 to K12, N1 to N13 and success criteria"
    - "the changed assertion of test_t7_context_for_item_session and deviations D-01, D-02"
    - "mutations N1 to N8 and N10 to N13 re-run on the full suite"
    - "regressions: full suite at 153cb99 and a54cd35; linter.py dev and protocol_checker.py dev at a54cd35"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "requested: (a) run() in chat-settings.js and Load while unknown; (b) credentials in the oMLX WARNING line"
  exclusions:
    - "Smoke S1 to S3 and mutation N9 (not repeated)"
    - "Live endpoints (oMLX, Mistral API)"
    - "Lines the change did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01: a Model tab redraw caused by FR-01 during an in-flight Load or Unload discards the failure text, because run() does not use runBusy (inferred from code; not reproduced)"
  info: []

observations:
  - "O-01: report §6.0 claim on run() enabling Load for state unknown is inaccurate; residue is a stale enabled Load after a failed action (pre-existing)"
  - "O-02: oMLX WARNING line logs str(exc); a password in userinfo without a port, or a query token in a scheme-less base_url, reaches the log (pre-existing, security-relevant)"
  - "O-03: FR-03 moves _top_level's duplicate and one-line refusals ahead of the legacy and provider checks"
  - "O-04: N9 and smoke S1 to S3 not repeated"
  - "O-05: system mcp 2.x; the suite needs the requirements file installed"

metrics:
  items_audited: 31
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Close change-fede76db after the operator live check in solax-modbus"
  - "Record F-01 in dev/task.md as deferred (P02.11, other low)"
  - "Decide whether to raise O-02 as a change before the next release (dev/README.md §7.0)"

traceability:
  design_refs:
    - "design-7d400678 v1.18 §7.11, §8.1"
  issue_refs:
    - "issue-fede76db"
  related_audits:
    - { audit_ref: "audit-b5ecda1f", relationship: "remediated (F-01, F-02, F-03)" }
    - { audit_ref: "audit-0ba10345", relationship: "remediated (F-05)" }
    - { audit_ref: "audit-8e6618ed", relationship: "remediated (O-01)" }
    - { audit_ref: "audit-c618f79d", relationship: "remediated (F-01, O-02)" }

notes: "Suite offline on Linux (Python 3.13.18, venv from the requirements files): 153cb99 1401 passed, 4 skipped; a54cd35 1415 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors at a54cd35. N1 to N8 and N10 to N13 killed with the report's failing sets."

version_history:
  - version: "1.0"
    date: "2026-12-17"
    changes: ["Initial verification audit of change-fede76db"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Closure Recommendation

- **Stop condition (P02.11):** met. There is no unmet acceptance criterion, no regression and no introduced defect of medium severity or higher. F-01 is low and not security-relevant.
- **Planner actions:**
  - Record this audit in `dev/task.md` against the change-fede76db row, and add F-01 as `Deferred`.
  - O-02 is pre-existing, so under P02.10.1 it creates no work from this audit. It is security-relevant, however, and `dev/README.md` §7.0 bars a release while such an item is open as a finding. Decide whether to raise it as an issue (a WARNING line by exception type and HTTP status, as change-8e6618ed did for the Models API query).
- **Operator check (solax-modbus), before closing the change:**
  - with the Model tab open, an engine run start and end redraw the tab;
  - a reply of the open session updates the Planner section's context use;
  - with oMLX stopped, the load state reads `unknown` and Load is disabled with its title.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-17 | Initial verification audit of change-fede76db |

---

Copyright (c) 2026 William Watson. MIT License.
