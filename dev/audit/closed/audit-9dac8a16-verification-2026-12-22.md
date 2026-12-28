# Verification Audit — RC1 Remediation Round (change-9dac8a16)

Created: 2026 December 22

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

- **Subject:** change-9dac8a16, the remediation round for the four verification audits of 2026-12-22: listing of audit findings, protection of the audit records, symbolic links, credentials in addresses and traces, reads from other origins, engine and test run exclusion, Python 3.11.
- **State audited:** `origin/main` at `19bd23a5dbd845faa8a5189eac0acee3b74a48d0`. Commits of the change: `36920c1`, `b077925`, `1dcf6d5`, `e6e7423`, `ef84604`, `08cfcbd`, `235b9b8`, `8304f89`, `001cf13`, `a732441`, `1480efa`, `afa4d02`, `5e4a32d`, `7580539`, `f1eb1a0`, `19bd23a`. Base: `ba03f10`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than this audit.
- **Verdict:**
  - Both medium findings (audit-a0ffeb1d F-01, audit-3da86f31 F-01) are closed as reported. Every probe that led to a finding of issue-9dac8a16 now gives the intended result (§6.0).
  - FR-02 and FR-05 to FR-09 are met. FR-01, FR-03 and FR-04 are met as the prompt specifies them, but their text in the change promises more than the code does (§3.0).
  - Report §5.0: 16 items accepted, item 9 with a consequence it does not name. Report §6.0: item 3 is **wrong** and item 4 is incomplete (F-01).
  - W1 to W21, and W6 for free-text runs only, are killed. Of 12 further probes 11 are killed; one survives (F-04).
  - Suite: 2409 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.14.6. Both checkers: 0 errors.
- **Findings:** 3 low (all security-relevant), 1 info. No critical, high or medium finding.
  - **F-01 (low, security-relevant):** the Engine screen still reads `mcp-run.json`, `run.json` and a linked state folder through symbolic links.
  - **F-02 (low, security-relevant):** the engine's "not ready" messages contain the full `base_url` with its credential; they reach the log, `BLOCKED.md` and the Engine screen.
  - **F-03 (low, security-relevant):** a finding that stands only on a `#` line, or under a repeated key of a T08 record, is still not listed.
- **Release gate, findings part (dev/README.md §7.0 item 2): not met.** No medium finding is open over all active audits; the three security-relevant low findings above are (§11.0).
- **Operator decision of 2026-12-22, after this audit:** the acceptance of F-01 to F-03 recorded in v1.1 was given in error and is withdrawn. The findings are open and are remediated by change-ee853b77 (§11.1).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.10, P02.11; issue-9dac8a16; change-9dac8a16 v1.2; prompt-9dac8a16 (closed); report-9dac8a16 v1.1; design-7d400678 v1.29 §6.0, §7.9, §9.1; all active audits in `dev/audit/`; `dev/task.md`.
- **Code read:** the complete diff `ba03f10..19bd23a` of `ai/` and `tests/`, and the present form of the files it touches.
- **Environment:** Linux; Python 3.11.18, 3.13.18 and 3.14.6 (the newest that could be installed); aiohttp 3.14.5, pytest 9.2.0; Chromium with Playwright. All keys and addresses were dummies.
- **Mutations:** each in its own clone of `19bd23a`, against the test files concerned (Python 3.13.18).
- **Probes (scratch, not committed):**
  - **P1:** `engine_findings` with the 10 report shapes of the earlier audits and 17 new ones.
  - **P2:** T08 documents of the earlier audits; 1500 generated documents with odd and colliding ids, each through listing, disposition, read-back and Close; repeated and misplaced keys.
  - **P3:** each state file, the launch record, the run record and the state folder replaced by a link to a file or folder outside the project, through all Engine routes.
  - **P4:** the orchestrator with a scripted provider and 19 tool calls, in 18 combinations: worker, loop and reviewer, each with free text, a task file, a T03 prompt, a T03 prompt that names the report, an audit task file and the audit text.
  - **P5:** `_log_url`, `binding.endpoint` and the live queries; then the real orchestrator against a stub server that does not list the configured model.
  - **P6:** key replacement in tool arguments: plain, escaped, nested, as key name, in broken JSON and encoded.
  - **P7:** `start_locked`: 60 rounds with one to four requests cancelled at random moments; 40 waiting requests; Cancel during the start; 11 spellings of an API path with a foreign origin.
  - **P8:** Cancel at four fixed moments, at `ba03f10` and at `19bd23a`.
  - **P9 (Chromium):** all eleven screens through `127.0.0.1` and `localhost`; the event stream; a page on another port; trace rendering; engine and test run exclusion; disposition and Close.
- **Judged by code reading and the change's tests only, without a separate probe:** the log list, archive, follower, `git.diff`, guide and trace rules for links (R6 to R9), and trailers (R15).
- **Not done:** the suite on macOS (operator); the full suite with 3.13.18.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | P1, P2. All reported shapes are listed; an empty report gives an entry. Ids are unique in 1500 of 1500 generated documents, no disposition is shared, and every listed id can receive one. A finding written only on a `#` line and entries under a repeated T08 key are not listed. The prompt asks for the first ("a heading without any text gives nothing by itself"); the change says "every text … that is not a known 'No findings' entry appears" and "every entry of a T08 findings block is listed" | Met as specified in the prompt; **the change's text is not met in two forms (F-03)** |
| FR-02 | P4: in all 18 combinations no write, edit, move or delete of the worker reached `ai/workspace/audit/`, except on the file that the deliverables name. The reviewer dispatched no write. The engine's own archiving works. W6, W6 for free text only, W7, V6 and V10 killed | Met |
| FR-03 | One module, `ai/core/src/plainfiles.py`, serves the core and the GUI. Logs, archive, follower, state texts, untracked files, guides and trace follow the rule (W8 to W12, V2, V7, V8 killed). The prompt lists the state texts but not the two JSON records or the state folder; the change says "the Engine screen … follow[s] no symbolic link" | Met for diff, guides and trace; **not for the Engine screen (F-01)** |
| FR-04 | P5: every form of audit-3da86f31 F-02 and audit-a0ffeb1d O-01 is clean in `_log_url` and `endpoint`; W13 and W14 killed. The engine's readiness messages do not use this rule | Met for the two functions the prompt names; **"neither a screen nor a log line" is not met (F-02)** |
| FR-05 | P6, P9: the written trace holds no occurrence of the key and four replacements; the secret typed into the chat is kept, and both confirmations say so. W15, V3 and V4 killed | Met; test gap F-04 |
| FR-06 | P9: from a page on another port, fetch (cors and no-cors), image, script, frame, event source and navigation all give 403, and the register is unchanged. The GUI's own pages and its event stream work. W16, W17 and V5 killed | Met |
| FR-07 | P7, P9: never two runs, no lock kept, no unrecorded run. W18 to W20, V1 and V11 killed | Met |
| FR-08 | 141 Python files compile with 3.11, 3.13 and 3.14; the suite passes with 3.11.18 and 3.14.6 | Met on Linux |
| FR-09 | Trailers with blanks before the colon are refused; the second path check has a test (W21 killed); both provider chips carry tips in the browser; result colours by R16 | Met |
| Commit scope | The changed files are the deliverables, the prompt move and `tests/engine/test_audit_run_scope.py`, which change v1.2 allows | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

**Report §5.0**

| Item | Assessment |
|---|---|
| 1 free-text runs covered by operator decision | **Accept.** P4 confirms the rule; the changed test still checks the other writes |
| 2 text of a refusal by the write scope | **Accept.** The write is refused either way |
| 3 400 for ids with control characters, else 404 | **Accept** |
| 4 `guide_files` keeps its paths | **Accept** |
| 5 tip names `provider.state-*` | **Accept** |
| 6 version rows | **Accept** |
| 7 "No findings" under another heading is unknown | **Accept.** It fails safe |
| 8 no folder inside the audit folder | **Accept** |
| 9 `run.json` and `mcp-run.json` as before | **Accept as a reading of the prompt.** The item does not say that their targets' content is shown (F-01) |
| 10 `;` in the host part; errors of the oMLX calls | **Accept** for these calls. The readiness messages were overlooked (F-02) |
| 11 no rendering without a readable configuration | **Accept.** It fails safe. The limit of 8 characters comes from the prompt |
| 12 `start_locked` in a worker thread | **Accept.** P7; side effect O-03 |
| 13 Cancel between activation and task | **Accept.** V11 killed; the neighbouring gap is older (O-02) |
| 14 fixed delays in R13 | **Accept.** P7 adds random ones |
| 15 only two result classes | **Accept** |
| 16 comment commits | **Accept.** They change no code |

**Report §6.0**

| Item | Assessment |
|---|---|
| 1 key as a path segment | Accepted by the operator (change `out_of_scope`); no finding |
| 2 ids can move in reports disposed of earlier | **Confirmed** by the code. Close stays refused until the new entry has a disposition. The advice to look at such reports once is right |
| 3 linked state folder, "no content of its files" | **Wrong.** P3: `blocked_detail` shows the text of the target's `BLOCKED.md`, and `record` its launch record (F-01) |
| 4 engine-mcp reads the launch record without the link rule | **Confirmed, and wider:** the GUI uses the same function (F-01) |
| 5 `.complete` as a link | **Confirmed.** No action; no content is shown |
| 6 test that depends on the machine's load | It passed in both runs of this audit. No action |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Points Examined Closely

### 5.1 New Ways to Hide a Finding or to Share a Disposition

| Form | Listed |
|---|---|
| `- No findings.` block, then `### High: SQL injection in src/b.py login()` with nothing below | Nothing; Close is possible |
| `- No findings.` block, then lines `#1 High: …`, `#2 High: …` | Nothing; Close is possible |
| A real finding, then a finding only on a `#` line | The first only |
| `## src/a.py :: load HIGH key in source` with `- No findings.` below | Nothing |
| T08: `high: [...]` and later `high: []`; two `findings:` blocks | The last one only, without a warning |
| T08: `Findings:` in another letter case, or `findings` inside `audit_info` | Nothing |
| 13 other shapes, among them code fence, table, comment, form feed, "No findings except …" | Listed |

- **Shared dispositions:** none found (P2).

### 5.2 Writes to `ai/workspace/audit/`

- No tool call of a worker reaches the folder in any mode (FR-02).
- Two other paths exist: the engine's archive step (O-01), and project code that a gate runs, which the write scope does not cover. The second is an inference from the code and was not probed.

### 5.3 Links in the Reads of the Engine Screen

| Read | Through a link |
|---|---|
| `STOP`, `STOPPED.md`, `BLOCKED.md`, `.complete`, `iteration.txt`, `context-budget.md`, `awaiting-approval.md`, task and audit index | No content shown |
| Log list, run view, live log, archive | Not followed |
| `mcp-run.json` | **The whole JSON mapping of the target is returned in `record`** |
| `run.json` | **`task_file`, `task_ref` and the stop fields of the target are shown**, on the Dashboard too |
| The state folder itself | **`BLOCKED.md` and `mcp-run.json` of the target are shown** |

### 5.4 `start_locked` with Cancelled Requests

- 60 rounds: at most one request started a run; after each round the runner was idle and `writer.LOCK` free.
- Cancel is effective before the process start begins and once the process runs. In between it waits for the end of the step: 6.02 s for a 6 s command, the same at `ba03f10` (O-02).

### 5.5 Key Replacement in Tool Arguments

- Replaced: plain, `\u`-escaped, in nested JSON, as a key name, in lists and in broken JSON.
- Kept: a key in base64 or URL-quoted, split over two lines, in one of two equal JSON keys when escaped, and a key with quotes or backslashes in JSON nested three times (O-04).

### 5.6 Read Rule and Screens

- Through both addresses: eleven screens, no console error, no response of 400 or above. A change of `ai/task.md` refreshes the Task register through the event stream.
- An address typed directly gives 200. The other host name gives 401, as before (cookie).
- None of the 11 path spellings passes the rule: 403, or 404 without a route.
- No regression was found in Engine, Audits, Settings, Tests, Logs, Git and Documents.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding | State |
|---|---|
| audit-a0ffeb1d F-01 (medium, security) | Closed as reported (P1; W1 to W3). Other, narrower forms: F-03 |
| audit-a0ffeb1d F-02 (security) | Closed for logs, archive and live log (W8, W9). The records of the same screen: F-01 |
| audit-a0ffeb1d F-03 | Closed (P7, P9; W18, W19) |
| audit-a0ffeb1d F-04 | Closed (P2) |
| audit-a0ffeb1d F-05 | Closed (R15) |
| audit-a0ffeb1d F-06 | Closed (W20) |
| audit-a0ffeb1d F-07 | Closed (W21) |
| audit-a0ffeb1d O-01 = audit-ad2cccfe O-01 (security) | Closed (P5; W13). The accepted path segment remains |
| audit-a0ffeb1d O-02 = audit-9d647a8e F-07 (security) | Closed (P9; W16, W17) |
| audit-a0ffeb1d O-03 (security) | Closed (W10) |
| audit-a0ffeb1d O-04 (security) | Closed (W11) |
| audit-6a18c2a1 F-01 (security) | Closed (P4; W6, also for free text only) |
| audit-6a18c2a1 O-02, O-03 (security) | Closed as reported (P2; W4, W5). Repeated keys: F-03 |
| audit-3da86f31 F-01 (medium) | Closed (suite with 3.11.18) |
| audit-3da86f31 F-02 (security) | Closed for the Providers tab (P5; W14). Another path to a screen: F-02 |
| audit-3da86f31 F-03 (security) | Closed (P6, P9; W15) |
| audit-3da86f31 O-02 (security) | Closed (W12) |
| audit-a4efecdd F-01, O-01 | Closed (P9; R16) |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

W1 to W21 are those of the prompt, V1 to V12 are additional probes.

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| W1 | text in another format not listed | 9 | audit tests |
| W2 | empty report gives no entry | 4 | audit tests |
| W3 | text beside field lines dropped | 4 | audit tests |
| W4 | T08 entries that are no mapping skipped | 6 | audit tests |
| W5 | equal ids not numbered | 2 | R4 |
| W6 | audit folder not protected | 6 | R5, A3 |
| W6, free text | audit folder not protected in free-text runs only | 5 | R5, A3 |
| W7 | exception for the named deliverable removed | 2 | R5 |
| W8 | log list and archive without the link rule (entry only: 3; folder only: 6) | 11 | R6 |
| W9 | live log opened through links | 2 | R6 |
| W10 | `git.diff` without the link rule | 3 | R7; its FIFO case hangs under this mutation and was run apart |
| W11 | guide path not compared after the open | 1 | R8 |
| W12 | trace folder not checked | 4 | R9 |
| W13 | `;` not cut | 6 | R10 |
| W14 | address without a host shown | 9 | R10 |
| W15 | tool arguments not parsed for keys | 1 | R11 |
| W16 | `Origin` not checked | 1 | R12 |
| W17 | `Sec-Fetch-Site` not checked | 1 | R12 |
| W18 | `live_run` not asked by the test runner | 5 | R13, V5 of the runner tests |
| W19 | start without the lock (Tests only: 1; Logs only: 1) | 2 | R13 |
| W20 | `stop_engine` with its own rule | 2 | R14 |
| W21 | second path check removed | 1 | R15 |
| V1 | a cancelled request goes on waiting and starts | 1 | R13 |
| V2 | folder not checked after the open | 2 | R6 |
| V3 | literal key left out beside another source | 1 | R11 |
| V4 | shorter key replaced first | 1 | R11 |
| V5 | read rule for GET only, not HEAD | 1 | R12 |
| V6 | audit folder compared with letter case | 3 | R5 |
| V7 | state texts read through links | 4 | R6 |
| V8 | trace headers read through links | 1 | R9 |
| V9 | key names inside tool arguments not replaced | 0 | **Survives (F-04)** |
| V10 | folder that holds the audit folder not protected | 13 | R5 |
| V11 | Cancel does not wait for the task | 1 | R13 |
| V12 | ids not put on one line | 6 | R4 |

| Run at `19bd23a` | Result |
|---|---|
| Suite, `tests/engine tests/webui tests/core`, Python 3.11.18 | 2409 passed, 2 skipped, 0 failed, 1 warning (audit-3da86f31 O-05) |
| Suite, Python 3.14.6 | 2409 passed, 2 skipped, 0 failed |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | SR | `ai/core/src/engine_control.py:184` (`_valid_record`), `:403` (`read_launch_record`), `:174` (`_read_text`); `ai/webui/src/plugins/engine/routes.py:179` | **The Engine screen still reads through links** (§5.3). `run.json` and `mcp-run.json` are read with `read_text`, and `GET /api/engine/` returns the launch record whole. With `mcp-run.json` as a link to a JSON file outside the project, all its fields reach the browser; an `access_token` did in P3. `_read_text` checks the last path component only, so a linked state folder shows the target's `BLOCKED.md`. Limits: the target must be a JSON mapping or a file with a state file's name, and the link must be made by project code, since the worker's tools cannot make one. The reads are older; FR-03 and report §6.0 item 3 state the opposite. **Remediation:** read both records through `open_plain`; admit the state folder through `plain_folder` for the status as for the logs; return only the known fields of the launch record |
| F-02 | Low | SR | `ai/core/src/providers.py:514`, `:705`, `:706`; `ai/engine/src/orchestrator.py`, provider readiness | **A credential in `base_url` appears when a provider is not ready.** The messages hold the full address. They go to the engine log at ERROR level, to `BLOCKED.md`, to the console output and, as the blocked detail, to the Engine screen. Confirmed for `openai_compatible` with a model the server does not list, a likely configuration error: `… not available at http://u:KEY@127.0.0.1:8765/v1`. By the code also for kind `anthropic` with an unreachable own address. The messages are older; FR-04 says that neither a screen nor a log line shows userinfo. **Remediation:** `_log_url(self.base_url)` in the three messages, with one test per message |
| F-03 | Low | SR | `ai/webui/src/services/audits.py:219` (`_section_findings`), `:242` (`engine_findings`), `:352` (`t08_findings`) | **Two ways to lose a finding remain** (§5.1). (a) A finding that stands only on a `#` line gives no entry and no warning when the report has another entry, `- No findings.` included; the audit can then be closed. (b) In a T08 record, a repeated severity key or `findings` key keeps the last value only. Narrower than audit-a0ffeb1d F-01, since any text below the heading makes the entry appear, hence low. guide-webui.md §10.0 says that every text below the Findings heading is listed. **Remediation:** (a) list a heading that is no block heading and has neither text nor a subheading below it as unknown; (b) refuse repeated keys when the T08 block is loaded, with the existing notice for unreadable records |
| F-04 | Info | — | `ai/webui/src/services/trace.py:106`; R11 | **The replacement of keys in key names of tool arguments has no test** (V9 survives). The code is right (P6). **Remediation:** one more argument in R11 |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (pre-existing, change-b4e8c012; security-relevant):** a worker can add an audit record indirectly. When an ordinary loop run ships and its worker has written `ai/state/audit-report.md`, the engine archives that file as a new `audit-<uuid>-report` file (P4). Nothing is overwritten and a disposition marker is removed, but the Audits screen then shows a report that no auditor wrote. Archiving only in audit runs would settle it.
- **O-02 (pre-existing; audit-a0ffeb1d O-07):** Cancel while the test process is being started waits for the end of the step (P8). Checking `_cancelled` directly after the process start would settle it.
- **O-03 (introduced, FR-07):** each waiting test start occupies one thread of the default pool until `writer.LOCK` is free. With 40 waiting requests on 4 processors the run history did not answer within 3 s; afterwards one start succeeded and 39 were refused. One operator with the GUI's buttons is unlikely to reach this.
- **O-04 (security-relevant):** key replacement in the trace is by text, so the encoded or divided forms of §5.5 stay. A Keychain key is not replaced while a set `api_key_env` takes precedence over it (from the code); such a key is not in use. The confirmation tells the operator to expect other secrets.
- **O-05:** T08 entries can be listed with less than they hold: an entry whose text stands under an unknown key shows its location only, and an entry below `low` with its own `severity: critical` is shown as low. Both are listed and need a disposition.
- **O-06 (pre-existing):** a T08 document whose YAML cannot be read, for example an unquoted `description: F-01: x`, does not appear in the list of audits. It cannot be closed there either.
- **O-07:** a comment line inside a code fence of an engine report counts as a heading and can give an additional unknown entry. It fails safe.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-9dac8a16"
  title: "Verification audit — change-9dac8a16 RC1 remediation round"
  date: "2026-12-22"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main 19bd23a; commits 36920c1, b077925, 1dcf6d5, e6e7423, ef84604, 08cfcbd, 235b9b8, 8304f89, 001cf13, a732441, 1480efa, afa4d02, 5e4a32d, 7580539, f1eb1a0, 19bd23a (base ba03f10)"
  criteria:
    - "change-9dac8a16 v1.2 rational.requirements FR-01 to FR-09"
    - "prompt-9dac8a16 R1 to R16, W1 to W21 and success criteria"
    - "report-9dac8a16 §5.0 items 1 to 16 and §6.0 items 1 to 6"
    - "findings of issue-9dac8a16, by the probes of the audits that raised them"
    - "security: hidden findings, shared dispositions, writes to the audit records, links, cancelled starts, key replacement, reads from other origins"
    - "release gate dev/README.md §7.0 item 2, findings part, over all active audits"
  exclusions:
    - "A key written as a path segment of base_url (accepted by the operator, change out_of_scope)"
    - "The suite on macOS (operator)"
    - "Visual parity (combined RC1 live check, V-10)"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/core/src/engine_control.py _valid_record, read_launch_record, _read_text; ai/webui/src/plugins/engine/routes.py status"
      id: "F-01"
      description: "Security-relevant: the Engine screen reads run.json, mcp-run.json and a linked state folder through symbolic links; the launch record is returned whole"
    - location: "ai/core/src/providers.py:514, :705, :706; ai/engine/src/orchestrator.py provider readiness"
      id: "F-02"
      description: "Security-relevant: messages for a provider that is not ready contain base_url with its userinfo; they reach the engine log, BLOCKED.md and the Engine screen"
    - location: "ai/webui/src/services/audits.py _section_findings, engine_findings, t08_findings"
      id: "F-03"
      description: "Security-relevant: a finding that stands only on a line starting with a number sign, and entries under a repeated key of a T08 record, are not listed; the audit can be closed"
  info:
    - location: "ai/webui/src/services/trace.py:106; tests/webui/test_webui_rc1_remediation.py R11"
      id: "F-04"
      description: "The replacement of keys in key names of tool arguments has no test (mutation V9 survives)"

observations:
  - "O-01 (pre-existing, security-relevant): the engine archives ai/state/audit-report.md of an ordinary loop run as a new audit record"
  - "O-02 (pre-existing): Cancel while the test process is being started waits for the end of the step"
  - "O-03 (introduced): waiting test starts occupy threads of the default pool"
  - "O-04 (security-relevant): encoded or divided keys, and a Keychain key overridden by api_key_env, are not replaced in the trace"
  - "O-05: some T08 entries are listed with less than they hold"
  - "O-06 (pre-existing): a T08 document with unreadable YAML does not appear in the list of audits"
  - "O-07: a comment line in a code fence of an engine report counts as a heading"

metrics:
  items_audited: 9
  findings_total: 4
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 3
    info: 1

recommendations:
  - "F-01: open_plain for both records, plain_folder for the state folder, known fields only in the answer"
  - "F-02: _log_url in the three readiness messages"
  - "F-03: list a heading without text and without subheading as unknown; refuse repeated keys in a T08 block"
  - "Operator decision 2026-12-22: the acceptance of F-01 to F-03 (v1.1) is withdrawn; remediation by change-ee853b77 (§11.1)"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-9dac8a16"
  related_audits:
    - "audit-6a18c2a1"
    - "audit-3da86f31"
    - "audit-a0ffeb1d"
    - "audit-a4efecdd"
    - "audit-9d647a8e"
    - "audit-ad2cccfe"

notes: "Linux; Python 3.11.18 and 3.14.6 each 2409 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. W1 to W21 and W6 for free text killed; V1 to V8 and V10 to V12 killed, V9 survives. Probes P1 to P9 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial verification audit of change-9dac8a16"]
  - version: "1.1"
    date: "2026-12-22"
    changes: ["Operator decision recorded: F-01 to F-03 accepted for RC1"]
  - version: "1.2"
    date: "2026-12-22"
    changes: ["Planner, by operator decision: the acceptance of v1.1 was given in error and is withdrawn; F-01 to F-03 are open; change-ee853b77"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

**Stop condition (P02.11): not met for change-9dac8a16.** There is no medium finding and no functional regression, but P02.11 treats the security-relevant low findings F-01 to F-03 as medium.

**Release gate, dev/README.md §7.0 item 2, over all active audits in `dev/audit/`:**

| Question | Answer |
|---|---|
| Critical, high or medium finding open? | **No.** Those of audit-c33c9452, audit-4ada53af, audit-9d647a8e and audit-af917615 were closed by change-6a770fc6, change-f7120c1b, change-250201d5 and change-6a18c2a1, as the audits of those changes record; those of audit-a0ffeb1d and audit-3da86f31 are closed by this change |
| Security-relevant low finding open? | **Yes: F-01, F-02 and F-03 of this audit.** All older ones are closed |
| Security-relevant info findings that remain | audit-250201d5 F-03 (hard links in a guide folder; no action recommended there). The gate does not count info findings |
| Security-relevant observations that remain | O-01 and O-04 of this audit. P02.10.1: they create no work by themselves |
| Suite on macOS | Outstanding (operator) |
| Both checkers | 0 errors |

**Decision that was put to the operator.** dev/README.md §7.1 rule 3 allows one remediation round per batch, and this was that round. Two ways remain:

1. **Recommended:** permit one small further change for F-01 to F-03. The corrections are local: two reads and one folder check, three messages, two listing rules. Its verification can be limited to these points. F-04 and O-01 fit into it.
2. Record F-01 to F-03 as accepted, and lower the promises of change FR-01, FR-03 and FR-04, guide-webui.md §10.0 and §17.0 and report §6.0 item 3 to what the code does.

F-02 is the most likely to occur in use: it needs only a credential in `base_url` and a wrong model name.

**Afterwards:** the suite on macOS and the combined RC1 live check (dev/README.md §7.1 rule 5).

### 11.1 Operator Decision

- **Decision (2026-12-22, replaces v1.1):** v1.1 of this audit recorded that the operator accepts F-01, F-02 and F-03. That acceptance was given in error, and the operator has withdrawn it. The findings and their severity are unchanged; they are open.
- **Remediation:** way 1 of §11.0, as change-ee853b77 with F-01 to F-04 and O-01, after change-3a3db5d6.
- **Release gate:** no exception exists. F-01 to F-03 stand against the release until change-ee853b77 is verified.
- **Until they are corrected:** no credential belongs in `base_url` (F-02), and an engine audit report is read in full before Close (F-03).

**Planner notes to the findings (2026-12-22):**

| Finding | Note |
|---|---|
| F-01 | `work-summary.txt` and `awaiting-approval.md` are read through links too (`ai/webui/src/chat/context.py` `_evidence`); their text goes to the planner model. Included in change-ee853b77 |
| F-03 (b) | There is no notice for unreadable T08 records: such a record is left out of the list (O-06). Repeated keys are therefore listed as additional findings instead of refusing the record |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial verification audit of change-9dac8a16 |
| 1.1 | 2026-12-22 | §1.0, §10.0, §11.1: operator decision, F-01 to F-03 accepted for RC1; findings unchanged |
| 1.2 | 2026-12-22 | §1.0, §10.0, §11.1 (planner, by operator decision): the acceptance was given in error and is withdrawn; remediation by change-ee853b77; planner notes to F-01 and F-03 |

---

Copyright (c) 2026 William Watson. MIT License.
