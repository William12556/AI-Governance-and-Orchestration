# Verification Audit — Hardening Batch Part 1, Services (change-a0ffeb1d)

Created: 2026 December 22

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Planner Items and Security](#50-planner-items-and-security)
- [6.0 Closed Findings](#60-closed-findings)
- [7.0 Mutations, Suite and Checkers](#70-mutations-suite-and-checkers)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Stop Condition and Recommendation](#110-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-a0ffeb1d, part 1 of the hardening batch: links in log and guide paths, engine liveness and Stop, commit-first, git paths and ssh, test runner and log lines, register and audit records, test isolation.
- **State audited:** `origin/main` at `f2d09104b9f1a1cbb9fc7fe8197cc0871cd9af5e`. Commits of the change: `61fe4ec`, `b20ae43`, `cad833d`, `ef88977`, `fd852a2`, `bb6d362`, `9907054`, `2f322cb`, `8bd00c2`, `b989917`, `1d6b774`, and the closing commit `e457242`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than its audits.
- **Verdict:**
  - FR-04, FR-05, FR-07 and FR-08 are met. FR-01, FR-02, FR-03 and FR-06 are met as the prompt specifies them, but their text in the change promises more than the code does (§3.0).
  - The planner's five items are all **confirmed** by probes (§5.1).
  - Report §5.0: 25 items accepted, one of them (item 1) subject to the run on macOS. Report §6.0: items 1, 3 and 4 become findings.
  - N1 to N14 are killed. Of seven extra probes six are killed; Y3 survives.
  - Suite: 2204 passed, 2 skipped, 0 failed (Python 3.13). Both checkers: 0 errors.
- **Findings:** 1 medium (security-relevant), 4 low (one security-relevant), 2 info.
  - **F-01 (medium, security-relevant):** text of an engine audit report that is not in the known format is neither listed nor reported, and the audit can be closed.
  - **F-02 (low, security-relevant):** the Engine screen follows symbolic links for logs.
- **Older findings still present:** audit-ad2cccfe O-01 and audit-9d647a8e F-07 (O-01, O-02).
- **Stop condition (P02.11): not met**, because of F-01.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.0 and §7.1; governance P02.10, P02.11; issue, change v1.2, prompt (closed) and report of a0ffeb1d; the rows of the closed findings in their audits.
- **Code read:** the complete diff `b88fc92..e457242` of `ai/`, and the present form of `engine_control.py`, `services/logs.py`, `git.py`, `audits.py`, `tests.py`, `plugins/engine/routes.py`, `ai/engine/mcp/server.py` (stop), `security.py` and `providers._log_url`.
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0, offline. The suite with Python 3.11: audit-3da86f31.
- **Mutations:** each in its own clone of `f2d0910`, against the test files concerned.
- **Probes (scratch, not committed):**
  - **P1:** `engine_findings`, `report` and `close` with reports in other formats.
  - **P2:** a linked log file and a linked archive folder through `runs`, `run_log`, `GET /api/engine/runs/{id}` and the live log's follower; the Logs screen's list for comparison.
  - **P3:** `git.diff` of an untracked link to a file outside the repository.
  - **P4:** finding ids of T08 documents, 13 forms.
  - **P5:** `stop_engine` of engine-mcp after a run that has ended while its process is still there.
  - **P6:** an engine start (stubbed process) and a test run sent shortly after each other; a test run while only the launch record names a live run.
  - **P7:** 8 forms of trailer lines, compared with `git interpret-trailers`.
  - **P8:** a guide folder replaced by a link; the rule for an old STOP with a left-over launch record; Cancel while the test process is being started; a GET with a foreign Origin; `_log_url`.
- **Not re-run:** the browser smoke S1 to S4 of report §3.0, and the runs with a polluted logger (H20 covers them).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | Logs: `plain_folder` compares the real path with the real root joined with the lexical path, for readable paths, `ai/`, state and archive folder. `open_plain` compares the entry before and after the open with the descriptor; `read` checks the containment again. Guides use the same helper. N1 to N3 killed. The Engine screen, which reads the same two folders, does not use these rules | Met for Logs and guides; **not for the Engine screen (F-02)** |
| FR-02 | STOP is honoured when the launch record names the process (N4). `live_run` decides for `start`, the Engine routes and the audit start (N5). Start refuses during a test run and holds `writer.LOCK` (Y1, Y2, Y7). A left-over audit index is announced and confirmed. The exclusion has a gap (F-03); engine-mcp's stop has its own rule (F-06) | Met except F-03 |
| FR-03 | Path sets are compared before anything is committed (N6), the decision is recorded in `on_commit` (N7), later failures name the commit. Trailer lines are refused, except with a space before the colon (F-05) | Met except F-05 |
| FR-04 | `literal()` builds every path argument (N8); no `GIT_*_PATHSPECS` variable reaches git or a hook; ssh batch mode only without an ssh command of the operator; `show` accepts only a hash that `log` lists (Y4) | Met |
| FR-05 | ASCII digits; flush timer (N9); first record before the run is active; bounded output; node ids as targets; one line splitter (N10) | Met |
| FR-06 | Link only for a free row that may start (N11, Y6), with a warning otherwise; opened sessions recorded and reused (Y5); Close moves both files or none; two findings under one heading, "No findings" beside other text, unknown severities and undecodable reports as specified (N13, N14). "Every finding of an engine audit report is listed" does not hold (F-01); "every finding id" does not hold for T08 ids with a space (F-04) | **Not met (F-01)** |
| FR-07 | The fixture restores the logger in all three folders (N12). `test_d2_run_git_env` calls printenv per name. Confirmation on macOS is outstanding | Met on Linux |
| FR-08 | `_validate_write_scope(..., protected=())` passes the set to `scope.check` | Met |
| Commit scope | The commits touch only `deliverable.files` and the prompt move | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

**Report §5.0**

| Item | Assessment |
|---|---|
| 1 another cause of the macOS failures | **Accept.** The cause was shown with an older pytest; only a run on macOS can confirm it. That run needs audit-3da86f31 F-01 first |
| 2 H20 in a process of its own | **Accept** |
| 3 linked folders named with their key | **Accept** |
| 4 linked readable path ignored for audit indexes | **Accept.** The same rule |
| 5 a replaced log is refused once | **Accept** |
| 6 a removed guide gives 500 | **Accept.** Unchanged behaviour |
| 7 STOP rule through the launch record | **Accept.** The order is safe: the Stop route needs a live run, so the record exists before a STOP can. Remainder: O-05 |
| 8 refusal also for ad-hoc audits | **Accept** |
| 9 audit index note only without a live run | **Accept** |
| 10 path check first, and again in the lock | **Accept.** The second check has no test (F-07) |
| 11 trailer rule for the operator's edits on the card | **Accept** |
| 12 a timeout is a failed approval | **Accept.** The commit is named in both cases |
| 13 pathspec variables not passed on | **Accept.** They would change `:(literal)` |
| 14 full hash only | **Accept** |
| 15 combined diff of a merge | **Accept** |
| 16 a large commit is cut, with a notice | **Accept** |
| 17 the diff card scrolls into view | **Accept** |
| 18 counts follow every line | **Accept** |
| 19 lone carriage return stays | **Accept** |
| 20 event type `opened` | **Accept.** The trace shows it by its name; harmless |
| 21 deleted session opened anew; second Accept 409 | **Accept** |
| 22 failed way back names the file | **Accept** |
| 23 more actions refused for undecodable reports | **Accept.** Consistent |
| 24 two "No findings" lines give one unknown entry | **Accept.** It fails safe |
| 25 alias `_apply_locked` | **Accept.** The prompt allows it |

**Report §6.0**

| Item | Assessment |
|---|---|
| 1 Engine history reads linked folders | **Confirmed, and wider: F-02** |
| 2 Settings accepts a readable path that is a link | No action. Logs reports it and reads nothing |
| 3 engine-mcp's `stop_engine` | **Confirmed: F-06** |
| 4 T08 ids with a space or above 64 characters | **Confirmed: F-04** |
| 5 a field written twice gives two findings | No action. It fails safe |
| 6 register that is not UTF-8 gives 500 | No action |
| 7 keyboard focus lost on Git | No action. For the live check |
| 8 placeholder of the targets field | No action |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Planner Items and Security

### 5.1 The Planner's Five Items

| Item | Result | Evidence |
|---|---|---|
| 1 `_log_files`, `run_log` and the live log follow links | **Confirmed (F-02)** | P2: a file `engine_20270101-000000.LOG` in the state folder that links to a file outside the project is listed by `runs`, returned by `run_log` and by `GET /api/engine/runs/{id}`, and streamed line by line by the follower. A linked archive folder is read too. The Logs screen lists neither |
| 2 `git.diff` shows the target of an untracked link | **Confirmed (O-03)** | P3: the content of a file outside the repository is shown as added lines. After the commit, git shows the link itself |
| 3 text below a heading of another format | **Confirmed (F-01)** | P1, §5.2 |
| 4 T08 ids with a space or more than 64 characters | **Confirmed (F-04)** | P4: `SEC 01`, `a: b`, `- a` and 65 characters give 400; nine other unusual ids work, `"`, `[x]`, `null` and `1.5` among them |
| 5 `stop_engine` does not use `live_run` | **Confirmed (F-06)** | P5: `live_run` gives none, `stop_engine` answers `requested: true` and leaves a STOP |

### 5.2 Hidden Findings (F-01)

Each of these reports gives an empty list, no warning, and Close succeeds:

| Report text | Listed |
|---|---|
| `### src/a.py - load`, then a paragraph with a high finding | Nothing |
| `## src/a.py: load` (one colon) or `## src/a.py::load` (no spaces), then a paragraph | Nothing |
| A paragraph without any heading | Nothing |
| `- No findings.`, then `---` or a subheading, then a paragraph with a finding | Nothing |
| An empty report | Nothing |

- Field lines (`- **Severity:** …`) are found under any heading, so a model that keeps the field format but not the heading is safe.
- In a complete finding, a further finding written with `*` bullets or as prose is dropped as well.
- The auditor is a local model with a fixed output recipe; a deviating format is a realistic case, not an attack.

### 5.3 Links and Replacement Races

- `open_plain` and `plain_folder` hold against a link, another file, a FIFO and a linked folder put in place at each step (H1 to H3, N1 to N3).
- Guides: the file is checked, its folder is not. A guide folder replaced by a link between discovery and read is followed (P8; O-04). The time window is one request or one reply.

### 5.4 Liveness, Start and Stop

- `live_run` gives the right answer for a run record that is live, ended with the same pid, or of another pid, and for a missing record.
- **Two Starts:** excluded by the route's lock, `writer.LOCK` and `live_run`. **Start and audit start:** excluded by `writer.LOCK` (Y7).
- **Start and test run:** not excluded in both directions (F-03). P6: a test run sent while Start was still checking (four trials, 0 to 0.1 s later) was accepted, and the engine was launched after it. A test run is also accepted while only the launch record names the live run.
- **Reset and audit start:** the two hold different locks (O-06).

### 5.5 Commit-First

- A path set that differs is refused before a commit, and the proposal stays pending.
- The commit is recorded in the first step after it was made. Every later failure keeps the record and names the commit.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Closed Findings

| Finding | State |
|---|---|
| audit-6a770fc6 F-01 (security), F-02 | Closed for the Logs screen (N1, N2). The Engine screen has the same defect: F-02 |
| audit-250201d5 F-02 (security) | Closed (N3); narrower remainder O-04 |
| audit-4ada53af F-03, F-04 | Closed (N4, N5) |
| audit-4ada53af F-05, F-06 | Closed (N6, N7) |
| audit-4ada53af F-07, F-08, F-09, F-10 | Closed (Y4, N10, H12, status text) |
| audit-4ada53af F-11 | Closed except the form of F-05 |
| audit-f7120c1b F-01, F-02 | Closed (N8, H11; FR-08) |
| audit-c33c9452 F-05, F-06, F-07, O-01 | Closed (H14 to H16, N9) |
| audit-c33c9452 F-08 | Closed for the runner; screens: audit-a4efecdd |
| audit-c33c9452 F-11 | Closed for a test run that is active when Start is pressed; race: F-03 |
| audit-af917615 F-03, O-07 | Closed (N11, Y6) |
| audit-af917615 F-04 | Closed (Y7) |
| audit-af917615 F-05 | Closed (Y5, H19) |
| audit-af917615 F-09 | Closed as that finding proposed (bounded length, no whitespace); remainder F-04 |
| audit-af917615 O-04, D-07 | Closed (H7; public `apply_locked`) |
| report-6a18c2a1 §6.0 items 1 to 3 | Closed as reported (N13, N14, H21); other shapes F-01 |
| macOS suite 2026-12-20 | Open until a run on macOS |

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations, Suite and Checkers

Test files: `test_webui_hardening_services.py`, `test_hardening_engine.py`, and per mutation the test file of the service concerned.

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| N1 | lexical comparison of the root removed | 5 | H1 |
| N2 | descriptor and second containment check removed | 9 | H2, H3 |
| N3 | guides opened without the link check | 3 | H3 |
| N4 | launch record ignored for STOP | 1 | H4 |
| N5 | ended run ignored in `live_run` | 4 | H5 |
| N6 | path comparison of commit-first removed | 3 | H8 |
| N7 | decision recorded at the end | 2 | H9 |
| N8 | paths without `:(literal)` | 6 | H11, `test_webui_git.py` |
| N9 | flush timer removed | 1 | H14 |
| N10 | `splitlines` in the follower | 1 | H17 |
| N11 | `link_locked` without the status check | 1 | H18 |
| N12 | logger fixture not applied automatically | 4 | H20 |
| N13 | last value of a repeated field wins | 2 | H21 |
| N14 | a "No findings" line skips a block with other text | 3 | H21 |
| Y1 | Start allowed during a test run | 1 | H6 |
| Y2 | audit start allowed during a test run | 1 | H6 |
| Y3 | second path check, inside the lock, removed | 0 | **Survives (F-07)** |
| Y4 | `show` accepts a shortened hash | 1 | H13 |
| Y5 | opened sessions not reused | 2 | H19 |
| Y6 | a row with an ID is linked again | 1 | H18 |
| Y7 | Start without `writer.LOCK` | 1 | H6 |

| Run at `f2d0910` | Result |
|---|---|
| Suite, `tests/engine tests/webui tests/core`, Python 3.13 | 2204 passed, 2 skipped, 0 failed |
| Suite with Python 3.11 | See audit-3da86f31 §7.0 |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Medium | SR | `ai/webui/src/services/audits.py` `engine_findings` | **Findings of an engine audit report can disappear without notice** (§5.2; planner item 3). Text is kept only below a heading of the exact form `## path :: name`. FR-06 says that every finding of the report is listed. Such an audit shows no finding and no warning and can be closed, so a security finding of the auditor can be lost. The defect is older; the change's own criterion is not met. **Remediation:** list every section that has text outside a known block with severity unknown and the present "no readable finding" text; do the same for an empty report. Test the shapes of §5.2 |
| F-02 | Low | SR | `ai/core/src/engine_control.py` `_log_files`, `run_log`, `_summarise`; `ai/webui/src/plugins/engine/routes.py` `current_log`, `LogFollower` | **The Engine screen follows links for logs** (planner item 1, P2). FR-01 says that a state or archive folder that is or passes through a link admits nothing. A link can be made by project code that a gate runs; its target's text is then shown, and "Ask planner" can send it to the planner's provider. An archive folder outside the project is read as well. **Remediation:** use `plain_folder` and `open_plain`, moved to `ai/core/src/`, in the four places |
| F-03 | Low | — | `ai/webui/src/plugins/engine/routes.py` `start`; `ai/webui/src/services/tests.py` `engine_running`, `Runner.check` | **An engine run and a test run can still start together** (P6). Start looks for a test run only once, before its slower checks. The test runner looks at `engine_state`, which does not know a run before its first `run.json`, and takes no lock. Both then run on the same files. **Remediation:** use `live_run` in the test runner, and take `writer.LOCK` there for the check and the activation |
| F-04 | Low | — | `ai/webui/src/services/audits.py` `finding_of`, `check_ref` | **T08 finding ids with a space or more than 64 characters cannot get a disposition** (planner item 4). FR-06 says every finding id; the prompt narrowed it. The audit cannot be closed in the GUI, which fails safe. **Remediation:** accept any id the report lists; or show a warning that names the id |
| F-05 | Low | — | `ai/webui/src/chat/proposals.py` `COMMIT_TRAILER` | **A trailer with a space before the colon is accepted** (P7). `Co-Authored-By : x` passes, and `git interpret-trailers` reads it as a trailer. FR-03 says that a planner's message may not carry trailer lines. **Remediation:** allow blanks before the colon in the pattern |
| F-06 | Info | — | `ai/engine/mcp/server.py:268-275` | **engine-mcp's `stop_engine` has its own liveness rule** (planner item 5, P5). The prompt says that the common rule holds for engine-mcp too. After a run that has ended it can report a stop as requested. The STOP left behind is removed by the next start. **Remediation:** call `live_run` |
| F-07 | Info | — | `ai/webui/src/chat/runner.py` `_approve_locked` | **The second path check has no test** (Y3). It covers a document that changes between the first check and the lock. **Remediation:** one test that changes the review's documents in between |

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

**Older items the planner asked about**

- **O-01 (pre-existing, security-relevant): audit-ad2cccfe O-01 is still present.** `providers._log_url` returns `omlx.local/v1;token=s3cret` and `omlx.local/s3cret/v1` unchanged, and the same holds for a URL with a host (`https://h/v1;token=s3cret`). The text is logged at DEBUG. Userinfo is removed in every form tried. The Settings screen shows the same forms (audit-3da86f31 F-02).
- **O-02 (pre-existing, security-relevant): audit-9d647a8e F-07 is still present.** A GET with a foreign Origin is answered with 200; there is no CORS header. The mitigation "GET routes have no side effects" no longer holds in full: `GET /api/tasks/` writes the register's facts since change-af917615. The `SameSite=Strict` cookie does not stop a page of another port on localhost.

**Others**

- **O-03 (pre-existing, change-4ada53af; security-relevant):** `git.diff` reads an untracked symbolic link through the link (planner item 2). The text goes to the browser only. `open_plain` with a line "symbolic link to …" would settle it.
- **O-04 (security-relevant):** a guide folder that is replaced by a link between discovery and read is followed (§5.3). Very small window.
- **O-05:** `mcp-run.json` stays after a run. When a later run started on a command line happens to have the same pid (likely only in a container), an old STOP is honoured and that run stops at once (P8).
- **O-06 (pre-existing):** Reset holds the route lock, an audit start holds `writer.LOCK`. A Reset between the start's checks and its launch can remove the new audit index.
- **O-07 (pre-existing):** Cancel in the moment in which the test process is being started waits for the step's own end instead of ending it (P8).
- **O-08:** two quick selections of commits on the Git screen can show the slower answer.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-a0ffeb1d"
  title: "Verification audit — change-a0ffeb1d hardening batch part 1, services"
  date: "2026-12-22"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main f2d0910; commits 61fe4ec, b20ae43, cad833d, ef88977, fd852a2, bb6d362, 9907054, 2f322cb, 8bd00c2, b989917, 1d6b774, e457242 (base b88fc92)"
  criteria:
    - "change-a0ffeb1d v1.2 rational.requirements FR-01 to FR-08"
    - "prompt-a0ffeb1d H1 to H21, N1 to N14 and success criteria"
    - "report-a0ffeb1d §5.0 items 1 to 25 and §6.0 items 1 to 8"
    - "findings named as closed in report-a0ffeb1d §1.0"
    - "the planner's items 1 to 5; audit-ad2cccfe O-01; audit-9d647a8e F-07"
    - "security: links, replacement races, liveness, start and stop races, commit-first"
  exclusions:
    - "Smoke S1 to S4 (not re-run; report §3.0)"
    - "The suite on macOS (operator)"
    - "Visual parity (combined RC1 live check, V-10)"

findings:
  critical: []
  high: []
  medium:
    - location: "ai/webui/src/services/audits.py engine_findings"
      id: "F-01"
      description: "Security-relevant: text of an engine audit report below a heading of another format, without a heading or after a No findings block is neither listed nor reported; the audit can be closed"
  low:
    - location: "ai/core/src/engine_control.py _log_files, run_log; plugins/engine/routes.py current_log, LogFollower"
      id: "F-02"
      description: "Security-relevant: the Engine screen's run history, run view and live log follow symbolic links"
    - location: "ai/webui/src/plugins/engine/routes.py start; ai/webui/src/services/tests.py Runner.check"
      id: "F-03"
      description: "An engine run and a test run started within the same moment both run"
    - location: "ai/webui/src/services/audits.py finding_of"
      id: "F-04"
      description: "T08 finding ids with a space or more than 64 characters cannot get a disposition"
    - location: "ai/webui/src/chat/proposals.py COMMIT_TRAILER"
      id: "F-05"
      description: "A trailer line with a space before the colon is accepted in a planner's commit message"
  info:
    - location: "ai/engine/mcp/server.py:268"
      id: "F-06"
      description: "stop_engine of engine-mcp does not use engine_control.live_run"
    - location: "ai/webui/src/chat/runner.py _approve_locked"
      id: "F-07"
      description: "The second path check of commit-first has no test (mutation Y3 survives)"

observations:
  - "O-01 (pre-existing, security-relevant): audit-ad2cccfe O-01 still present"
  - "O-02 (pre-existing, security-relevant): audit-9d647a8e F-07 still present; GET /api/tasks/ has a side effect"
  - "O-03 (pre-existing, security-relevant): git.diff of an untracked symbolic link shows its target"
  - "O-04 (security-relevant): a guide folder replaced by a link after discovery is followed"
  - "O-05: an old STOP is honoured when a left-over launch record has the pid of a later run"
  - "O-06 (pre-existing): Reset and audit start hold different locks"
  - "O-07 (pre-existing): Cancel while the test process is being started waits for the step's end"
  - "O-08: the slower of two commit selections can be shown last"

metrics:
  items_audited: 8
  findings_total: 7
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 4
    info: 2

recommendations:
  - "F-01: list every section with text that is no known block, and an empty report, as unknown"
  - "F-02, O-03: use the link rules of the Logs screen in engine_control, the Engine routes and git.diff"
  - "F-03: live_run and writer.LOCK in the test runner"
  - "O-01: decide together with audit-3da86f31 F-02"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-a0ffeb1d"
  related_audits:
    - "audit-6a18c2a1"
    - "audit-3da86f31"
    - "audit-a4efecdd"
    - "audit-ad2cccfe"
    - "audit-9d647a8e"

notes: "Offline on Linux (Python 3.13.18, aiohttp 3.14.5, git 2.43.0, Node 22.24.0). f2d0910: 2204 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. N1 to N14 killed; Y1, Y2, Y4 to Y7 killed, Y3 survives. Probes P1 to P8 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-22"
    changes: ["Initial verification audit of change-a0ffeb1d"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Stop Condition and Recommendation

- **Stop condition (P02.11): not met for change-a0ffeb1d.** The criterion "every finding of an engine audit report is listed" is not met (F-01, medium). There is no regression.
- **Required:** one remediation round with F-01. F-02 is a security-relevant low finding, which P02.11 treats as medium and dev/README.md §7.0 item 2 requires to be closed before the release; it belongs in the same round.
- **Advised in the same round:** F-03 and F-05, which are small. F-04, F-06 and F-07 can go to `dev/task.md`.
- **Operator decision:** O-01 to O-03 are older and create no work by themselves (P02.10.1). O-01 and O-03 are the same kind of defect as audit-3da86f31 F-02 and F-02 above and could be settled with them.
- **On macOS:** the full suite after the correction of audit-3da86f31 F-01, to close the finding "macOS suite 2026-12-20".
- **Closure:** after the remediation and the combined RC1 live check (dev/README.md §7.1).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial verification audit of change-a0ffeb1d |

---

Copyright (c) 2026 William Watson. MIT License.
