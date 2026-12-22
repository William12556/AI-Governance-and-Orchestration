# Verification Audit — RC1 Batch B2, Settings (change-3da86f31)

Created: 2026 December 22

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Security and Data Safety](#50-security-and-data-safety)
- [6.0 Closed Findings](#60-closed-findings)
- [7.0 Mutations, Suite and Checkers](#70-mutations-suite-and-checkers)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Recommendation](#110-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-3da86f31, RC1 batch B2: Settings screen, one validated write of `ai/config.yaml`, trace rendering, release check.
- **State audited:** `origin/main` at `f2d09104b9f1a1cbb9fc7fe8197cc0871cd9af5e`. Commits of the change: `233f723`, `932abc0`, `a12cb11`, `5556596`, `e5b8485`, `7d54872`, `74ab645`, and the closing commit `e239374`. Lines that change-a4efecdd rewrote later (`settings.validate`, FR-09) are read in their present form.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than its audits.
- **Verdict:**
  - The functional requirements FR-01 to FR-07 are met against the code. Two constraints of the prompt are not: Python 3.11 (F-01) and "no key value reaches the browser, a log or a rendered session file" (F-02, F-03).
  - Report §5.0: 25 of 26 items accepted; item 1 is a process deviation. Report §6.0: items 1 and 2 are resolved by change-a4efecdd, item 6 is extended by F-03.
  - M1 to M11 are killed. A fuzz run of 8605 generated configurations found no lost comment and no altered line outside the intended change.
  - Suite: 2204 passed, 2 skipped, 0 failed with Python 3.13. With Python 3.11 the suite **stops at collection**; with one line corrected in a scratch copy the result is again 2204 passed, 2 skipped.
- **Findings:** 1 medium, 2 low (both security-relevant).
  - **F-01 (medium):** `tests/webui/test_webui_settings.py:159` is not valid Python 3.11; the full suite cannot run there.
  - **F-02 (low, security-relevant):** the Providers tab shows a credential that stands in some malformed or unusual `base_url` forms.
  - **F-03 (low, security-relevant):** a provider key from `ai/config.yaml` that occurs in a session is written to the committed trace file.
- **Stop condition (P02.11): not met**, because of F-01. One remediation round is required; it is one line.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.10, P02.11; issue, change, prompt (closed) and report of 3da86f31; design-7d400678 v1.28 §7.11, §9.1, §14.1; audit-b5ecda1f (closed).
- **Code read:** `services/config_writer.py`, `settings.py`, `trace.py`, `release.py`; `plugins/settings/` (routes and screen); the changed parts of `chat/runner.py` and `sessions.py`; `chat/binding.py`; the three new test files.
- **Environment:** Linux, Python 3.13.18 and 3.11.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0, offline.
- **Mutations:** each in its own clone of `f2d0910`, against the test files concerned.
- **Probes (scratch, not committed):**
  - **P1:** a fuzz of `config_writer.apply_many` with 8605 generated configurations: layouts, comments, line ends and final newline varied; the result compared line by line and as parsed YAML.
  - **P2:** a set of `base_url` forms with a credential, through `binding.endpoint` and the routes; six unreadable configurations with a key at the damaged place; all routes of the plugin with logging at DEBUG.
  - **P3:** a session that quotes a configured key in a message, in tool arguments and in an error, rendered to the trace; `ai/workspace/trace` as a symbolic link.
  - **P4:** a role change with only the launch record of an engine run present.
  - **P5:** Python 3.11: compilation of every `.py` file, and the suite with the faulty line corrected in a scratch copy (operator request).
- **Not re-run:** the browser smoke S1 to S6 of report §3.0. The screen's behaviour is judged from the code and the Node tests (T16).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `apply_many` works under `writer.LOCK`: digest check, placing with all refusals collected, one parse, comparison with the intended configuration, check, comparison with the bytes read, one `write_atomic`. P1: 8380 files written, 225 change sets refused, 0 violations; a refusal never wrote. M1 to M4 killed | Met |
| FR-02 | `view` returns revision, values, defaults, locked fields, providers without keys, and built-in gates. `validate` lists every error. Rules of `logs.py` and `tests.py` are shared as public functions. M5 killed. The unchanged-value rule is that of change-a4efecdd FR-09 | Met |
| FR-03 | GET and POST through `ChatService.save_settings`; exact keys of body and values; stale revision gives 409 with `changed: true`; the role check runs before and inside the write. M6 killed. "No key value in any answer" does not hold for every `base_url` (F-02) | Met except F-02 |
| FR-04 | Ten tabs; draft in the module; rebase per field; error list; no `innerHTML`, inline style or script. Read in code; T16 passes | Met |
| FR-05 | Rendering refuses the Project session, open or unknown items, pending proposals, open reviews and running replies. The session is removed only after the file was read back and compared. Fences are longer than any run of backticks. M7 to M10 killed. The constraint on keys does not hold (F-03) | Met except F-03 |
| FR-06 | `release.check` reads one manifest of the clone, compares numeric parts, quotes both paths with `shlex.quote`; no subprocess, no network call. M11 killed | Met |
| FR-07 | Catalogue entry, control texts, guide §13.0, template comments, plugins README present | Met |
| Prompt: Python 3.11+ | `test_webui_settings.py` does not compile with 3.11 | **Not met (F-01)** |
| Commit scope | The commits touch only `deliverable.files` and the prompt move. `test_webui_screens.py` has the one permitted row. `chat.js` was changed under the condition the prompt gives (report item 19) | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

**Report §5.0**

| Item | Assessment |
|---|---|
| 1 `7d54872` pushed with a failing test | **Process deviation, no action.** Disclosed, and mended by the next commit. The final state is what the operator merged |
| 2 guide words "as designed", "batch B" | **Accept.** An existing assertion was not changed; that is the rule. The wording is now historical |
| 3 M1 found by T4 | **Accept, confirmed** (M1 fails two tests, T4 among them). The comparison is a second barrier |
| 4 status of a combined refusal | **Accept** |
| 5 `changed: true` also for a change during the write | **Accept.** The screen rebases in both cases |
| 6 quoted child keys refused; anchors elsewhere allowed | **Accept.** Confirmed by P1 |
| 7 default texts of the loop | **Accept** |
| 8 control characters checked in changed texts only | **Accept.** An unchanged text is not written |
| 9 changed locked field is an error | **Accept** |
| 10 role without a model is an error; duplicates after normalising | **Accept** |
| 11 removals last | **Accept** |
| 12 null counts as absent | **Accept** |
| 13 missing session file refused | **Accept.** Protects a finished rendering |
| 14 unreadable lines named, not rendered | **Accept.** The session is removed afterwards, so such a line is lost; the document says how many there were |
| 15 unexpected event shape keeps the session | **Accept** |
| 16 approval shows the output of `approve.py` | **Accept.** The chat stores nothing better |
| 17 speakers | **Accept** |
| 18 refusal text for the Project session | **Accept** |
| 19 `chat.js` changed | **Accept.** The prompt's condition applies |
| 20 `fetch` in the screen | **Accept.** The request token and headers are those of `api.post` |
| 21 number fields as text fields | **Accept** |
| 22 no redraw while a field has the focus | **Accept** |
| 23 entries with a comma not editable | **Accept.** Nothing is lost |
| 24 `timeout_seconds` kept, not shown | **Accept** |
| 25 `~` expanded in the command | **Accept** |
| 26 one help entry for locked fields | **Accept** |

**Report §6.0**

| Item | Assessment |
|---|---|
| 1 `anthropic` provider blocks every save | Resolved by change-a4efecdd FR-09 (see that audit) |
| 2 no planner; framework path not mounted | Resolved by change-a4efecdd FR-09 for unchanged values |
| 3 `webui:` without a value | No action. Refused, nothing written |
| 4 planner's model always listed | No action |
| 5 provider name with "/" | No action |
| 6 a typed key is not removed on rendering | **F-03.** The same holds for a key that the configuration holds, which the program could recognise |
| 7 second file after an index rebuild | No action. Nothing is lost |
| 8 guide §7.0 and §10.0 on batch B1 | See audit-a4efecdd (FR-07 of that change) |
| 9 first Save refused after an outside change | No action. It fails safe |
| 10 `errors` list not passed on by `app.js` | No action |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Security and Data Safety

### 5.1 `config_writer.apply_many`

- **Comments and other lines (P1):** 0 violations in 8380 writes. Every line outside the change is identical, line ends and the final newline included. A comment inside a rewritten list is refused, not lost. The one comment that goes is the one on the line of a removed key, as specified.
- **Revision conflict:** a digest that does not fit gives 409 and no write. The file is compared again with the bytes read directly before the replacement. The remaining window, an editor save in the instant of the replacement, is the one that design §7.11 documents.
- **All or nothing:** every refusal is collected before anything is written (M2, M3 killed).

### 5.2 Keys

| Place | Result (P2, P3) |
|---|---|
| `api_key`, `api_key_env`, headers in GET and POST answers | No value shown |
| `base_url` with ordinary userinfo, query or fragment | No value shown |
| `base_url` without a host part (`user:KEY@host:8000/v1`, `KEY@host/v1`), with a `;` parameter or with the key in the path | **Shown** by `GET /api/settings/` (**F-02**) |
| Log at DEBUG during all routes of the plugin | No value found |
| Unreadable configuration | The parser's message is shown. It holds a value only when that value was written as a YAML alias or tag (`*KEY`, `!KEY`); O-01 |
| Trace file | A configured key in a message, in tool arguments or in an error is written (**F-03**) |

### 5.3 Trace Rendering

- Quoted text cannot change the structure of the document, and the file names match no pattern of the linter.
- When `ai/workspace/trace` is a symbolic link to a folder outside the project, the file is written there and the session is removed (O-02).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

Issue and change name no audit finding as closed. Design §14.1 assigns to B2 "the deferred config-writer findings of audit-b5ecda1f":

| Finding | Check | State |
|---|---|---|
| audit-b5ecda1f F-01, duplicate top-level key | Extended to `loop` and `gates` (FR-01, T3); P1 produced no duplicate key | Closed |
| audit-b5ecda1f F-02, hand edit during the write | Comparison directly before the replacement also in `apply_many` (T5) | Closed to the documented remainder (§5.1) |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

Test files: `test_webui_config_writer_settings.py`, `test_webui_settings.py`, `test_webui_trace.py`, `test_webui_model_tab_roles.py`, `test_webui_hardening_screens.py`, `test_webui_screens.py`.

| Id | Mutation | Failed tests |
|---|---|---|
| M1 | comparison with the intended configuration removed | 2 |
| M2 | `apply_many` stops at the first refusal | 2 |
| M3 | revision check removed | 1 |
| M4 | comments inside a list dropped silently | 7 |
| M5 | `validate` returns the first error only | 3 |
| M6 | engine-run check of role changes removed | 2 |
| M7 | reasoning rendered | 1 |
| M8 | session removed before the comparison | 4 |
| M9 | session of an open item accepted | 2 |
| M10 | fence fixed at three backticks | 4 |
| M11 | command built without quoting | 2 |

| Run at `f2d0910` | Result |
|---|---|
| Suite, Python 3.13.18 | 2204 passed, 2 skipped, 0 failed |
| Suite, Python 3.11.18, unchanged | **Stops at collection, 2 errors:** `test_webui_settings.py`, and `test_webui_hardening_screens.py`, which imports it |
| Suite, Python 3.11.18, line 159 corrected in a scratch copy (three parts in parallel) | 2204 passed, 2 skipped, 0 failed; one warning (O-05) |
| Compilation with Python 3.11.18 of all `.py` files below `ai/`, `bin/`, `tests/` | 138 files, 1 error: `test_webui_settings.py:159` |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Medium | — | `tests/webui/test_webui_settings.py:159` | **The suite does not run with Python 3.11.** An f-string expression holds a backslash; that is valid from Python 3.12 only. Collection stops, so no test runs in a plain `pytest` call. CLAUDE.md and the prompt name Python 3.11+, and the release gate asks for the full suite on macOS, where the operator uses 3.11. The program files are not affected. The line came with `932abc0`; the session tested only with a newer version. **Remediation:** build the text outside the f-string; run the suite once with 3.11. A compile check with the lowest supported version would find this class of error |
| F-02 | Low | SR | `ai/webui/src/services/settings.py:211-226`; `ai/webui/src/chat/binding.py:135` | **The Providers tab can show a credential from `base_url`.** `binding.endpoint` removes userinfo only when the URL has a host part, and never touches the path. Shown in full: `user:KEY@host:8000/v1`, `KEY@host/v1`, `https:/u:KEY@h/v1`, `https://host/v1;token=KEY`. The function is older (change-b6ea5352) and the prompt names it, but the Settings screen is a new place that shows it, for every provider. Local only, behind the session token. **Remediation:** return no endpoint when the URL has no host part; cut `;` parameters. One rule shared with `providers._log_url` would also settle audit-ad2cccfe O-01 |
| F-03 | Low | SR | `ai/webui/src/services/trace.py` `write`; `ai/webui/src/plugins/settings/screen.js` `renderToTrace` | **A configured key can reach a committed file.** `ai/chat/sessions/` is ignored by git, `ai/workspace/trace/` is committed. Rendering copies messages, tool arguments and errors without a check, and the confirmation does not mention it. P3: a literal `api_key` of `ai/config.yaml` appeared three times in the file. The prompt says that no key value reaches a rendered session file. **Remediation:** replace the values of the configured keys before writing, as `provider.redact` does for errors, and say in the confirmation that typed secrets are kept |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01:** the parser's message for an unreadable `ai/config.yaml` is passed on; it can hold a key that was written as a YAML alias or tag by mistake. Unlikely; the same text is shown by older routes.
- **O-02 (security-relevant):** `trace.write` follows a symbolic link at `ai/workspace/trace`. The project's owner must have made the link.
- **O-03:** a role change is refused by `engine_state`, not by `engine_control.live_run`. In the moments between the start of a run and its first `run.json` the change is accepted (P4). The engine reads the file once at start, so the run uses either the old or the new roles.
- **O-04:** the import from one test file into another lets one faulty file stop two.
- **O-05 (pre-existing):** with Python 3.11 one test (`test_t12_two_sessions_of_one_item`) gives `PytestUnraisableExceptionWarning`, "Event loop is closed", from a subprocess transport. The test passes.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-3da86f31"
  title: "Verification audit — change-3da86f31 web GUI RC1 batch B2, Settings"
  date: "2026-12-22"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main f2d0910; commits 233f723, 932abc0, a12cb11, 5556596, e5b8485, 7d54872, 74ab645, e239374 (base ee892d1)"
  criteria:
    - "change-3da86f31 rational.requirements FR-01 to FR-07"
    - "prompt-3da86f31 constraints, T1 to T16, M1 to M11 and success criteria"
    - "report-3da86f31 §5.0 items 1 to 26 and §6.0 items 1 to 10"
    - "deferred config-writer findings of audit-b5ecda1f (design §14.1 B2)"
    - "design-7d400678 v1.28 §7.11, §9.1; governance P02"
    - "security: comments and lines kept, revision conflict, keys in answers, logs and trace files"
    - "operator request: Python 3.11, suite and compilation"
  exclusions:
    - "Smoke S1 to S6 (not re-run; report §3.0)"
    - "Visual parity (combined RC1 live check, V-10)"

findings:
  critical: []
  high: []
  medium:
    - location: "tests/webui/test_webui_settings.py:159"
      id: "F-01"
      description: "Backslash inside an f-string expression: not valid in Python 3.11; the full suite stops at collection"
  low:
    - location: "ai/webui/src/services/settings.py:211"
      id: "F-02"
      description: "Security-relevant: GET /api/settings/ shows a credential in a base_url without a host part, in a ';' parameter or in the path"
    - location: "ai/webui/src/services/trace.py write"
      id: "F-03"
      description: "Security-relevant: a configured provider key that occurs in a session is written to the committed trace file"
  info: []

observations:
  - "O-01: the parser's message can hold a key written as a YAML alias or tag"
  - "O-02 (security-relevant): trace.write follows a symbolic link at ai/workspace/trace"
  - "O-03: a role change is accepted between the start of a run and its first run.json"
  - "O-04: one test file imports another; a faulty file stops both"
  - "O-05 (pre-existing): an 'Event loop is closed' warning with Python 3.11"

metrics:
  items_audited: 7
  findings_total: 3
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 2
    info: 0

recommendations:
  - "F-01: correct the line and run the suite with Python 3.11"
  - "F-02: no endpoint without a host part; cut ';' parameters"
  - "F-03: replace configured key values when rendering; mention typed secrets in the confirmation"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-3da86f31"
  related_audits:
    - "audit-b5ecda1f"
    - "audit-6a18c2a1"
    - "audit-a0ffeb1d"
    - "audit-a4efecdd"

notes: "Offline on Linux (Python 3.13.18 and 3.11.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0). f2d0910 with 3.13: 2204 passed, 2 skipped; with 3.11: collection stops, corrected scratch copy 2204 passed, 2 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M11 killed. Probes P1 to P5 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial verification audit of change-3da86f31"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

- **Stop condition (P02.11): not met for change-3da86f31.** F-01 is an unmet constraint and an introduced defect of medium severity. The functional requirements are met, and there is no regression in program code.
- **Required:** one remediation round with F-01, before the release suite on macOS. F-02 and F-03 are security-relevant low findings, which P02.11 treats as medium and dev/README.md §7.0 item 2 requires to be closed before the release; they belong in the same round.
- **Verification of the round:** the corrected suite with Python 3.11, one test per form of F-02, and one test with a configured key for F-03.
- **Observations** O-01 to O-05 do not hold the change open. O-02 fits the link rules of change-a0ffeb1d.
- **Closure:** after the remediation and the combined RC1 live check (dev/README.md §7.1).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial verification audit of change-3da86f31 |

---

Copyright (c) 2026 William Watson. MIT License.
