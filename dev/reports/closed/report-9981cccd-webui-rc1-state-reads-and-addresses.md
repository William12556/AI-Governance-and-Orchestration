Created: 2026 December 23

# Implementation Report: Web GUI RC1 State Reads and Addresses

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

prompt-9981cccd (change-9981cccd) is implemented completely.

| Requirement | State |
|---|---|
| FR-01 The engine follows no link in its state folder | Met |
| FR-02 No credential part of `base_url` in a provider's error text | Met; two limits in §6.0, 1 and 2 |
| FR-03 Bound models: malformed lists, errors, configurations | Met |

**Result:** full suite 2969 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.13.18. J1 to J8 pass. Every mutation X1 to X13 is detected. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/core/src/providers.py` | `_address_parts`, `_redacted`; `redact()` of both classes; `_without_address` compares after redact; `await_ready` chains no exception (FR-02) |
| `ai/webui/src/chat/omlx_admin.py` | `load_state` accepts any listing (FR-03); an answer is not cut before it is redacted (FR-02) |
| `ai/webui/src/chat/runner.py` | `bound_models`, `_ask_bound`, `_omlx_key` (FR-03); `_omlx_error` (FR-02) |
| `ai/engine/src/orchestrator.py` | `_state_bytes`, `_state_text`, `_append_state_text`, `_nothing_to_archive`, `_write_new` and their callers (FR-01) |
| `ai/engine/src/gates.py` | `syntax_check` follows no link (FR-01) |
| `ai/webui/doc/guide-webui.md` | Version 1.6: §10.0, §17.0 |
| `ai/engine/doc/guide-engine-operations.md` | Version 1.42: new §2.4, §3.0 |
| `tests/engine/test_rc1_state_reads.py` | New: J1 (provider calls and engine runs), J2, J6 to J8 |
| `tests/webui/test_webui_rc1_addresses.py` | New: J1 (chat), J3 to J5 |

Not changed although listed in `deliverable.files`: `ai/webui/src/chat/binding.py`. Its error text of a model list is redacted (FR-02).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

| Run | Python 3.11.18 | Python 3.13.18 |
|---|---|---|
| Baseline (`690be9e`) | 2839 passed, 2 skipped | 2839 passed, 2 skipped |
| `37c5e65` | 2967 passed, 2 skipped, 2 failed | 2967 passed, 2 skipped, 2 failed |
| Final (`2e00f54`) | 2969 passed, 2 skipped | 2969 passed, 2 skipped |

After `2e00f54` only this report and the move of the prompt were committed. No other load ran during the runs. The 3.11 run ended with one warning (a subprocess transport of the standard library closed after its event loop); the baseline run with 3.11 had one too.

**The two failures at `37c5e65`** were mine: `test_p12_layout_and_anchors` expects that the last version row of both guides names change-a4efecdd. My rows did not. `2e00f54` adds "after change-a4efecdd", as the earlier rows have it.

**J1 to J8:** all pass; each test name starts with its number.

| Id | Covered |
|---|---|
| J1 | Three provider kinds, two forms of the dummies, HTTP 404, 401 and 500; `await_ready`, `complete` and `stream` with tracebacks; `main_async` up to log, `BLOCKED.md`, console and blocked detail; the chat's error event |
| J2 | Overlaps with a secret, parts equal to pieces of `API-KEY-REDACTED`, a second pass, addresses without parts, addresses that cannot be parsed |
| J3 | GET and POST `/api/chat/model…`, the model list, a value at the place where a long answer is cut |
| J4 | Eight malformed lists through both routes; an unexpected error |
| J5 | Six odd configurations, five that cannot be used, odd values inside the provider, a `kind` that is no text |
| J6 | Each state file that the engine reads, as a link; the two appends; the log of the run; replacement during the read; line ends and invalid UTF-8 |
| J7 | Earlier logs, audit index and report; dangling links at source and destination; bytes, times and mode |
| J8 | `ai/state` and `ai/` as links, with and without a log archive; a linked project root; a state folder outside; calls without a project root |

**Mutations** (each in its own clone of `278f659`, the two additional ones of `37c5e65`; not committed; Python 3.13; number of failed cases):

| Id | Result |
|---|---|
| X1 | J1, J3 fail (42) |
| X2 | J1 fails (40); with the items but without the values too (40) |
| X3 | J1 fails (30); without the decoded forms only 6, without the encoded forms only 24 |
| X4 | J2 fails (2) |
| X5 | J4 fails |
| X6 | J4 fails (1) |
| X7 | J5 fails (8) |
| X8, twelve reads in turn | J6 or J7 fails for each |
| X9 | J6 fails for `STOP` (3) and for `BLOCKED.md` (1); also for the time of the target in place of the link's (1) |
| X10 | J6 fails (2) |
| X11, two appends and the log of the run | J6 fails for each |
| X12, three copies | J7 fails for each; also for a destination that is opened without the exclusive mode |
| X13, audit and logs | J8 fails for each (4 and 2) |

One additional mutation, `os.path.exists` in place of `lexists` for the archived log, passed at first: the exclusive write refused the dangling link as well, and only a message on the console differed. J7 now asserts that this message is absent and fails. An additional mutation that cuts the oMLX answer before the redaction fails J3 (7).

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

**Deviation:** none. No existing assertion or fixture was changed.

### 5.1 State reads, appends and copies in `ai/engine/src/`

Line numbers of `37c5e65`. "Reader" is `_state_bytes` or `_state_text`, both on `engine_control.read_state_file`.

| Place | Access | Treatment |
|---|---|---|
| `orchestrator.py:398` `_validate_audit_report_write` | reads `audit-report.md` | Reader; a link counts as absent |
| `:572` `stop_requested` | reads `STOP` | Reader; a link stops, requester `unknown`, empty text, the link's own time |
| `_remove_stale_stop` | time of `STOP` | The link's own time |
| `:777` `_archive_report`, `:816`, `:822` `_archive_audit_artifacts` | copies report and index | One read by the reader, written to a new name; a linked report: nothing is archived; a linked index is left out |
| `:1013` `read_state` | reads `task.md`, `review-feedback.txt` | Reader; a link counts as absent |
| `:1402` `archive_prior_logs` | copies `*.log` | As the audit; a link is left out |
| `:1461` `setup_logging` | opens `engine_<time>.LOG` for appending | A link with this name is removed, not followed |
| `:2355` `_parse_audit_items` | reads `audit-index.md` (next item, scope lock, coverage) | Reader; a link counts as absent |
| `:2429` `_extract_deliverables` | reads `work-summary.txt` (pytest and command gates, read evidence, `[DELIVERABLES]`) | Reader; a link counts as absent |
| `:276` `_synthesize_work_summary` | existence of `work-summary.txt` | A link counts as absent and is replaced |
| `:346` `_append_observed_manifest` | appends to `work-summary.txt` | A link is left out |
| `:2642` `run_loop` | reads `BLOCKED.md` | Reader; a link blocks and gives `NOT_READ` |
| `:3028`, `:3031` `_annotate_blocked_return` | reads and appends to `BLOCKED.md` | Reader; a link is left out |
| `:3102` `main_async` | `--task` that names a file directly in the state folder | Reader; a link ends the run with exit code 1 |
| `gates.py:75` `syntax_check` | reads `work-summary.txt` | `read_state_file`; a link counts as absent |
| `write_state`, `_write_run_record` | write | Unchanged: they replace the name and follow no link |
| Existence of `audit-index.md`, `.complete`, `work-complete.txt`, `BLOCKED.md`, `audit-report.md` | no content | Unchanged |
| `engine_control.read_launch_record` in `_remove_stale_stop` | reads `mcp-run.json` | Unchanged: it follows no link since change-ee853b77 |
| `approve.py`, `linter.py`, `protocol_checker.py` | — | No access to the state folder |

### 5.2 Error texts of providers

The planner's finding is confirmed: every caller passes the text through `redact`.

| Place | Text |
|---|---|
| `providers.py:572`, `:777`, `:795` `await_ready` | `_without_address`, which redacts first |
| `providers.py:503` `stream` | `redact` |
| `orchestrator.py:709`, `:719`, `:742` `_completion_with_retry` | Error and traceback through `_redact`. Its `RuntimeError` is chained, but `run_phase` catches it and shows nothing of it |
| `orchestrator.py` `main_async`, provider not ready | The text of `await_ready` |
| `binding.py:362` model list | `redact`. Without a provider the text is not redacted; it then stems from the construction, where `make_provider` replaces an address error by a `ConfigError` without the address |
| `runner.py:930` `load_state`, `:1211` `load_model` | `_omlx_error`: redact, then cut |
| `runner.py:2439` reply error | `redact` |

### 5.3 Judgement calls

1. **FR-02, exceptions of `await_ready`.** They were chained to the exception of the SDK, whose text quotes the address. A formatted traceback would show it, so they are no longer chained. No caller formats one today.
2. **FR-02, second pass.** `redact` leaves an `API-KEY-REDACTED` that the text already holds as it is. Some texts pass through `redact` twice.
3. **FR-02, form without a trailing "/".** The SDK appends "/" to the address, also behind a query. Each part is therefore also looked for without it.
4. **FR-02, oMLX answers.** `omlx_admin` cut a long answer to 500 characters before the caller redacted it, so the first part of a value, or of the key, could remain. The runner now redacts first and shows at most 2000 characters. This limit now also applies to the `detail` of an answer, which had none.
5. **FR-03, key.** The key is the `repr` of the configuration. It is built in the worker thread together with the read.
6. **FR-03, other causes of an error.** The text "Every configuration that YAML can express gives an answer" also covered three cases outside the key: a value that PyYAML cannot convert (`2026-13-45`), odd values inside the provider, and a `kind` that is no text. The first gives an answer without roles, the second the state unknown (HTTP 400 for load and unload), the third `kind: null`.
7. **FR-01, one warning.** A file read several times in a run is named by one warning. The syntax gate has its own warning for `work-summary.txt`.
8. **FR-01, call of `archive_prior_logs`.** The stubs of five existing test files accept two arguments only. `main_async` passes the project root and the list of warnings only when a log archive is configured.
9. **FR-01, warnings before the log exists.** Earlier logs are archived before the run log is opened. The warnings go to the console and are then written to the log.
10. **FR-01, dangling links.** A dangling `BLOCKED.md` or `STOP` does not block or stop, as before.
11. **FR-01, `--task` in the state folder** and **the run log** are not named in the prompt; the text of FR-01 covers both.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Escaped characters in a credential.** A value of `base_url` that holds `"` or `\` appears in a JSON answer in escaped form (`\"`, `\\`). This form is not looked for, because the prompt defines the forms. Confirmed in a probe with the load state of a model. Usual tokens hold neither character.
2. **Changed address parts.** A server that shows only a piece of a value, or a value in another encoding such as base64, is not covered.
3. **Values that PyYAML cannot convert.** With `odd: 2026-13-45` in `ai/config.yaml`, `GET /api/chat/models`, `/api/chat/model` and `/api/chat/roles` answer 500, as before. The cause is `binding.parse_config`, which catches `yaml.YAMLError` only; `binding.py` could be changed for FR-02 only.
4. **Linked audit index.** The run is still an audit, but it has no items to check: neither the scope lock nor the coverage check can stop a SHIP. This follows from "a link counts as absent"; the warning in the log names the file.
5. **State files outside the deliverable files.** `engine_control.start` opens `mcp-<random id>.log` for writing. The name cannot be known in advance, so a prepared link is not possible.
6. **macOS.** The suite ran on Linux. The run on macOS follows after the merge, as the prompt's notes say.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/magical-pasteur-hcpbnu`, created again from `origin/main` after its deletion; starting commit `690be9e722439ce1613668cc9140a7dda47d53e8`. Not merged; no pull request.

| Commit | Content |
|---|---|
| `754d8eee8dfb0d5e40a15ca2be648638a6be4a11` | FR-02 |
| `abed35a7f93e090a7c879683f981a83673e8ec0f` | FR-03 |
| `3fdd511db9216465026198b7712e88fadd70fd36` | FR-01 |
| `278f6596544094411388b39759c862399423d503` | Guides |
| `37c5e65e3adc3d0fbd7b2a5e6b62dc10e9f394b3` | FR-02, cut after the redaction; J7 assertion |
| `2e00f5437191f78f1bcc37143517668db0943faf` | Guides, version rows |
| The commit of this report | Report 1.0; prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-23 | Initial report (prompt-9981cccd) |

---

Copyright (c) 2026 William Watson. MIT License.
