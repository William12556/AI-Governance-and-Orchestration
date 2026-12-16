# Verification Audit — Provider Context Window Remediation (change-8e6618ed)

Created: 2026 December 16

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-8e6618ed, the one remediation round (P02.11) of change-0ba10345. It remediates audit-0ba10345 F-01 to F-05. The claims audited are issue-8e6618ed, change-8e6618ed v1.0, prompt-8e6618ed (closed) and report-8e6618ed v1.0.
  - Implementing session (branch `claude/charming-hopper-wtb96v`): six commits, `c946534` to `f8074d1` (§5.3).
  - Range requested: `269f8fa..f8074d1` on `main`. `269f8fa` is the session's starting commit (report §7.0) and the commit that added the triple.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request added the repetition of audit-0ba10345's probes K1 to K6, G1 to G4 and X1, and its mutations M1, M3, R4, R6 and E2. This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-05 of change-8e6618ed are met as the prompt specifies (§3.1).
  - **audit-0ba10345 findings:** F-01 to F-04 are closed. F-05 is closed for M1, M3, R4, R6 and E2. Its window-cache and worker-thread mutations (C1 to C5, C8) were deferred to `dev/task.md` by operator decision and are outside this round (§3.3).
  - **Key exposure:** at `f8074d1` no probe finds the key in any log record at any level, in any response body or at a redirect target (K1 to K6, G1 to G4). At `269f8fa` the same probes reproduce F-01 (K4, K5, G3, G4) and F-02 (K3) (§3.4).
  - **Mutations:** N1 to N9 each fail their target tests, with the report's counts. M1, M3, R4, R6 and E2 (= N5 to N9) are killed. Seven additional mutations A1 to A7 are killed as well (§4.0).
  - **Suite:** `269f8fa` 1341 passed, 4 skipped; `f8074d1` 1358 passed, 4 skipped. `linter.py dev` gives 0 errors and 4 warnings at both commits. `protocol_checker.py dev` gives 0 errors and 0 warnings at both (§5.1).
  - **Changed existing assertions:** two, both permitted by the prompt's constraints (§5.2).
  - **Commit scope:** limited to `deliverable.files`, the report and the prompt move (§5.3).
  - **Findings:** none at any severity (§6.0).
- **Recommendation:** change-8e6618ed meets the change stop condition and can close. change-0ba10345 has used its remediation round, and none of its findings remains open in this round's scope. It can close after the operator's live check in solax-modbus, which both change records name. One observation (O-01: endpoint credentials in `base_url` reach the engine's DEBUG run log) should go into the task register (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. The audit worked on session branch `claude/tender-lamport-mex2gl`, which was at `f54fcdc` (= `origin/main`) when the audit started. `f54fcdc` is `f8074d1` plus one `dev/task.md` commit (O-08).
- **Documents read:**
  - governance P02.10 and P02.11;
  - change-8e6618ed, issue-8e6618ed, prompt-8e6618ed (closed; constraints, precisions, H1 to H8, N1 to N9, success criteria);
  - report-8e6618ed v1.0;
  - audit-0ba10345-verification-2026-12-16, whose layout this audit follows.
- **Environment:** Linux container (run as root), Python 3.13.18, with `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest installed.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` in `git archive` extracts of `269f8fa` and `f8074d1`.
  - `linter.py dev` and `protocol_checker.py dev` at both commits.
- **Code review:** `git diff 269f8fa f8074d1` was read line by line against FR-01 to FR-05 of change-8e6618ed and the prompt's precisions. The call sites it depends on were read with it:
  - `providers.py`: `OpenAICompatProvider.live_context_window` and `redact`, `make_provider`, `_resolve_api_key`;
  - `context.py`: `summary_line`, `_paired`, `decision_prefixes`, `build`;
  - `orchestrator.py`: `resolve_context_window` (legacy path), `setup_logging`;
  - `binding.py`: `endpoint`.
- **Mutations:** each of N1 to N9 and A1 to A7 was applied by script to its own copy of the `f8074d1` tree. Each replaced text occurred exactly once, and each result compiled. The full offline suite ran on each copy, four in parallel. The copies were removed afterwards (§4.0).
- **Probes** (one scratch test module, run in copies of both trees; not committed):
  - **K1 to K6:** `OpenAICompatProvider(kind='openai_compatible')` against two local HTTP servers, as in audit-0ba10345 §2.0. One serves the Models API: `200` with `max_context_length`, a `401` whose reason phrase echoes `Bearer <key>`, or a `302` to the second server. A handler on the root logger at DEBUG recorded every record. For each case the probe recorded the requests each server received and searched every record for the key, its repr form and the key stripped of whitespace.
  - **G1 to G4:** `GET /api/chat/model?session=project` on the real app (`server.create_app`) with the default `make_provider` factory and the default `window_query`. The planner provider is `openai_compatible` with `api_key_env`, pointing at the local server, and `context.context_window: 16384`. The probe checked the response body, every log record at DEBUG and the requests received.
  - **X1:** `context.build` with audit-0ba10345's X1 events (`Alpha first.`, an accepted decision, `Beta second.`, a long answer, a long last message; window 1,000). X3 (the observable effect of M1) and a three-message merge were run alongside.
  - **P1:** `query_models_api_context_window` with a `base_url` holding userinfo or a query token, and with keys holding U+2028 or U+0085 (O-01, O-09).
- **Scope limits:**
  - No live endpoint was reached (oMLX, Mistral API).
  - Pre-existing behaviour, and behaviour on lines this round did not alter, is recorded under observations only (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

Requirement ids follow change-8e6618ed `rational.requirements`; the prompt uses the same numbering.

| FR | Requirement (abridged) | Evidence at `f8074d1` | Result |
|---|---|---|---|
| FR-01 | A key with a character below U+0020 or U+007F: `None` without a request, WARNING `live context window query skipped for <model>: the key contains a control character`. A failure: WARNING `live context window query failed for <model>: <type name>` plus ` (HTTP <status>)` for an `HTTPError`; no exception text, repr or header; DEBUG URL line kept | `_has_control_character` and the check run before the `try` block, for a non-empty `str` key only. The `except` block logs `type(exc).__name__` and, for `urllib.error.HTTPError`, `exc.code`. The key replacement and `redact()` are no longer in the log path. H1 (4 keys), H2 (5 failures) at DEBUG; K4 to K6, G3, G4 skipped with the fixed line; K2, G2 `HTTPError (HTTP 401)`. N1, N2, A1 to A3 killed | Met |
| FR-02 | Opener from `build_opener(_NoRedirect)`; `redirect_request` returns `None`; a 3xx is a failure logged with its status; no other handler change | `_NoRedirect(urllib.request.HTTPRedirectHandler)` returns `None`. `build_opener` replaces the default redirect handler with its subclass and keeps the other defaults, the proxy handler included. H3 (302, 307), K3 (302): `None`, the second server receives no request, `HTTPError (HTTP 302)`. N3, A4, A7 killed | Met |
| FR-03 | A merged entry keeps the events of all its messages, first first; summarised, it gives one summary line per event, in order; request content, `last_user` and merge rules unchanged; `_paired` and `summary_line` unchanged | `_merged` stores a copy of the first event with `MERGED_EVENTS` (the event list); `_entry_events` returns that list or `[event]`. `assemble` writes `summary_line` for each event of each entry before `cut`. `_paired` and `summary_line` are not in the diff. The session events are not mutated (E7's `json.dumps` check). H4, its three-message case; X1 and X5 (§3.4). N4, A5, A6 killed | Met |
| FR-04 | Template: the `model_context_windows` comments state the fallback role and oMLX's `max_context_window`; both Magistral-Small-2509 entries 131072; no other line | Lines 129 to 131 carry the prompt's comment texts word for word, and the two Magistral values are `131072`. The diff of `ai/engine/config.template.yaml` is these three lines. The value agrees with `ai/profiles/mlx_devstral_magistral_heterogeneous.md` and `docs/setup-apple-silicon-mlx-magistral.md` | Met |
| FR-05 | Tests that fail under M1, M3, R4, R6 and E2 | H5 (M1), H6 (M3), H7 (R4, R6), H8 (E2) added. N5 to N9 each kill their mutation (§4.0) | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| H1 to H8 pass; edge case (three merged messages) | All 17 new tests pass at `f8074d1` (§5.1) | Met |
| N1 to N9 each fail their test | §4.0, with the report's counts and failing sets | Met |
| No key, `Bearer` header value or exception message in any log record at any level in H1 to H3 and H7 | The tests assert it at DEBUG (`_assert_no_leak`, H7's loop). N7 (headers at DEBUG) fails H2, H3 and H7. The probes confirm it outside the suite (§3.4) | Met |
| Full suite: no failure beyond the baseline | 1341 → 1358 passed, 4 skipped at both, the same skips | Met |
| Both checkers 0 errors on `dev/` | §5.1 | Met |
| Existing assertions changed only as permitted | §5.2 | Met |
| `git diff` against main touches only `deliverable.files` and the prompt move | §5.3 | Met |
| Docstrings and comments name change-8e6618ed and the FR; each changed code file's module docstring names change-8e6618ed | `providers.py` and `context.py` module docstrings; `_NoRedirect`, `_has_control_character`, `query_models_api_context_window`, `MERGED_EVENTS`, `_merged`, `_entry_events` and the `assemble` comment name the change and the FR | Met |
| Commit types per the deliverable | `fix(core)`, `fix(webui)`, `docs(engine)`, `test(engine)`, `test(webui)`, `docs(dev)` | Met |
| Report in the README layout, sections 1.0 to 7.0, every changed assertion; §7.0 branch, starting commit and hashes | Present. §7.0 lists the branch, the full starting commit and five hashes; the last commit is described, not hashed (a commit cannot hold its own hash). §2.0 line numbers checked against both commits | Met |
| Commits pushed to the session branch, not merged by the session | `main` reached `f8074d1` by fast-forward. The session branch is no longer on `origin` (O-08) | Met |
| Prompt closed by `git mv`; issue and change left active | `R100` rename to `dev/prompt/closed/`; issue `open`, change `approved` | Met |

### 3.3 Closure of audit-0ba10345 Findings

| Finding | Remediation | Evidence | Result |
|---|---|---|---|
| F-01 (medium): key ending in CR or LF logged in repr form | FR-01 | K4, K5, G3, G4: at `269f8fa` the WARNING holds `Invalid header value b'Bearer <key>\r'` (or `\n`); at `f8074d1` the query is skipped with the fixed line and no record holds the key. H1, N1 | Closed |
| F-02 (low, security-relevant): bearer follows a redirect to another host | FR-02 | K3: at `269f8fa` the second server receives `Bearer <key>` and the value 4096 comes from it; at `f8074d1` the second server receives nothing and the WARNING is `HTTPError (HTTP 302)`. H3 (302, 307), N3, A4, A7 | Closed |
| F-03 (low): summarised merged entry keeps only its first message's line | FR-03 | X1: at `269f8fa` the summary holds `Alpha first.` and `Ans.`; at `f8074d1` it holds `Alpha first.`, `Beta second.`, `Ans.` in that order. X5: three lines for three merged messages. H4, N4 | Closed |
| F-04 (low): template comments say the entries override the live value | FR-04 | Lines 129 to 131 as §3.1; Magistral 131072 per the operator decision | Closed |
| F-05 (info): surviving mutations | FR-05 | M1, M3, R4, R6, E2 killed (= N5 to N9). C1 to C5 and C8 are out of the round's scope (change `out_of_scope`) and recorded in `dev/task.md` (`f54fcdc`); not re-run | Closed for the round's scope |

### 3.4 Key Exposure and Summary Probes

| Probe | Case | `269f8fa` | `f8074d1` |
|---|---|---|---|
| K1 | Well-formed key, `200` | 4096; no key in the log; bearer to the configured host only | The same |
| K2 | `401` whose reason phrase echoes `Bearer <key>` | `None`; WARNING `HTTP Error 401: Unauthorized Bearer API-KEY-REDACTED` | `None`; WARNING `HTTPError (HTTP 401)` |
| K3 | `302` to a second host | 4096 from the second host; **second host receives the bearer** | `None`; second host receives no request; WARNING `HTTPError (HTTP 302)` |
| K4 | Key ending in `\r` | `None`; **key in the WARNING** | `None`; no request; WARNING `skipped … control character`; no key |
| K5 | Key ending in `\n` | `None`; **key in the WARNING** | As K4 |
| K6 | Key with an inner `\n` followed by text | `None`; **key in the WARNING** (O-02) | As K4 |
| G1 | GUI, well-formed key | `262144`, `provider`; no key; two requests per GET | The same |
| G2 | GUI, `401` echoing the header | `16384`, `ai/config.yaml`; no key | The same; two WARNING `HTTPError (HTTP 401)` |
| G3 | GUI, key ending in `\r` | `16384`, `ai/config.yaml`; status 200; **key in two WARNING records** | `16384`, `ai/config.yaml`; status 200; no request; two fixed WARNING lines; no key |
| G4 | GUI, key ending in `\n` | As G3 at `269f8fa` | As G3 at `f8074d1` |
| X1 | Merged `Alpha` + `Beta` summarised | Lines `Alpha first.`, `Ans.` | Lines `Alpha first.`, `Beta second.`, `Ans.` |
| X3 | user, assistant, user (4,000 characters), user; window 1,000 | Request ends with the merged operator message; 2 summarised | The same |
| X5 | Three merged operator messages summarised | One line (`One.`) | Three lines (`One.`, `Two.`, `Three.`) |

- No response body held the key in any G case at either commit.
- In the GUI no module configures a handler for the `engine` logger (audit-0ba10345 §3.3). The fixed WARNING lines of G3 and G4 therefore go to the GUI's stderr through the last-resort handler, without the key.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh copy of the `f8074d1` tree. The full offline suite ran on each. The suite has 1358 tests.

| Mutation | Change applied | Result | Failing tests | Report §3.0 |
|---|---|---|---|---|
| N1 | Key check removed (`if False:`) | 4 failed | H1 (all four keys) | same (4) |
| N2 | `' ' + str(exc)` appended to the failure log | 9 failed | H2 (5), H3 (2), E3 `test_e3_failures_are_redacted` (2) | same (9) |
| N3 | `urllib.request.urlopen` instead of the opener | 17 failed | H2 (5), H3 (2), E3 window (7), E3 failures (2), `test_e3_no_bearer_without_key` | same (17) |
| N4 | Summary of a merged entry from its first event only | 3 failed | H4, H4 three-message case, `test_e7_merged_message_is_last_user_and_one_summary_line` | same (3) |
| N5 = M1 | `last_user` computed on the history before `_merged` | 1 failed | H5 | same (1) |
| N6 = M3 | Second merged message taken from its event (decision prefix dropped) | 1 failed | H6 | same (1) |
| N7 = R4 | DEBUG URL line also logs the headers | 8 failed | H2 (5), H3 (2), H7 | same (8) |
| N8 = R6 | Bearer from the provider's secret, not `client.api_key` | 1 failed | H7 | same (1) |
| N9 = E2 | Legacy path without `kind = "omlx"` | 1 failed | H8 | same (1) |
| A1 | Key check for `\r` and `\n` only | 2 failed | H1 `\x00`, H1 `\x7f` | — |
| A2 | Key check without U+007F | 1 failed | H1 `\x7f` | — |
| A3 | HTTP status omitted from the failure log | 4 failed | E3 failures `[error0]`, H2 401, H3 (2) | — |
| A4 | `_NoRedirect.redirect_request` delegates to the default handler (follows) | 2 failed | H3 (2) | — |
| A5 | Merged events in reverse order | 3 failed | H4, H4 three-message case, E7 merged | — |
| A6 | `_entry_events` returns `[event]` only | 3 failed | H4, H4 three-message case, E7 merged | — |
| A7 | Default `HTTPRedirectHandler` added to the opener as well | 2 failed | H3 (2) | — |

- N1 to N9 fail their target tests, with the same counts and failing sets as report §3.0.
- The audit's own mutation texts for N5 to N9 are the definitions of audit-0ba10345 §4.0 (M1, M3, R4, R6, E2). All five survived at `3af5885` and are killed at `f8074d1`.
- A1 to A7 are exploratory (O-10). Their purpose was to check that the new tests distinguish the boundaries of FR-01 to FR-03, not only the prompt's mutations. None survives.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `269f8fa` (baseline) | 1341 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `f8074d1` (after) | 1358 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** the same as the report. 1358 = 1341 + 17 new tests (H1 4, H2 5, H3 2, H4 2, H5 1, H6 1, H7 1, H8 1).
- **Skips:** the same four at both commits: `test_stages.py:806` and `test_overwatch.py:574` (case-sensitive file system), `test_tracking_state_hygiene.py:207` and `test_overwatch.py:298` (run as root).
- **Linter warnings:** the same four at both commits. Designs 14e05e35, 7d400678 and eb782f83 lack `metadata.schema_type`, and design-eb782f83 has one anchor that is not found.
- **Proxy:** this container sets `HTTP(S)_PROXY`. H3 and H7 pass because their `no_proxy` fixture clears it; the suite needs no other setting.

### 5.2 Changed Existing Assertions

| File:line (`269f8fa` → `f8074d1`) | Test | Change | Permission | Result |
|---|---|---|---|---|
| `test_providers.py:980` → `988–989` | `test_e3_failures_are_redacted` | `_E3_KEY not in warning and P.REDACTED in warning` → `warning.endswith(("HTTPError (HTTP 401)", "TimeoutError"))` and `_E3_KEY not in warning` | E3 failure-log text (FR-01) | Permitted |
| `test_webui_chat_services.py:556–558` → `557–560` | `test_e7_merged_message_is_last_user_and_one_summary_line` | summary lines `Old one.`, `Old answer.` → `Old one.`, `Old two.`, `Old answer.` | E7 summary lines of a merged entry (FR-03) | Permitted |

- `git diff 269f8fa f8074d1 -- tests/` removes two lines: the two `before` lines above. Everything else is added.
- The `_e3` helper (`test_providers.py:937–949` → `937–956`) now stubs `build_opener` and fails the test if `urlopen` is called. It changes the stub, not an existing assertion (O-04). Report §2.0 records it.
- The report's line numbers for both rows are correct at both commits.

### 5.3 Commit Scope

| Commit | Paths |
|---|---|
| `c946534` fix(core) | `ai/core/src/providers.py` |
| `fbea08c` fix(webui) | `ai/webui/src/chat/context.py` |
| `8a785fc` docs(engine) | `ai/engine/config.template.yaml` (lines 129 to 131) |
| `475990b` test(engine) | `tests/engine/test_providers.py` |
| `c6c3ba8` test(webui) | `tests/webui/test_webui_chat_services.py` |
| `f8074d1` docs(dev) | `dev/reports/report-8e6618ed-provider-context-window-remediation.md` (new, v1.0); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff -M 269f8fa f8074d1` touches seven paths: the files in `deliverable.files`, the report and the prompt move.
- No design, governance file, template other than `config.template.yaml`, checker, README, `dev/task.md` or other document was changed.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

None.

### 6.4 Low

None.

### 6.5 Info

None. No mutation of N1 to N9 or A1 to A7 survives.

**Considered and not a finding**

- **Non-latin-1 keys and C1 controls (P1):** a key holding U+2028 passes the FR-01 check; `http.client` then raises `UnicodeEncodeError`, and only the type name is logged. A key holding U+0085 passes the check and is sent as byte `0x85`; nothing is logged. FR-01 limits the check to C0 and DEL as specified, and the type-only log keeps every such failure free of the key (O-09).
- **`HTTPError` for 3xx:** the response of a refused redirect is not read; only `exc.code` is used. No `Location` value is logged.
- **`MERGED_EVENTS` on a copy:** the merged entry's event is a new dict; the stored events and the session file are unchanged (E7's `json.dumps` comparison still passes). The field never reaches a request message, which is built from the message half of the entry.
- **`last_user` on a merged entry:** the copy keeps the first event's `role`, so `last_user` and the reduction loop see the entry as before (H5, X3).
- **`redact` parameter kept unused:** the change requires no interface change (`interface_changes: []`); the prompt permits the helpers to remain (O-03).
- **Proxies:** `build_opener` adds the environment's `ProxyHandler` as the default opener does; FR-02 requires no other handler change.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1), except where §9.0 recommends a task register entry.

- **O-01:** the DEBUG line `querying Models API: <url>` writes the full URL, including credentials that `base_url` may carry: userinfo (`http://user:pw@host/v1`) or a query token (`…/v1?token=…`) (P1). The engine's `setup_logging` writes the `engine` logger at DEBUG to the run log file. Elsewhere the GUI removes such credentials before display (`binding.endpoint`, change-b6ea5352 FR-04). The line was added by change-0ba10345 and kept by prompt-8e6618ed ("The DEBUG URL line stays (URL only)"); this round did not alter it. Whether an engine run reaches the query with such a `base_url` depends on readiness through the OpenAI SDK first; this was not tested.
- **O-02:** audit-0ba10345 §3.3 records K6 (an inner `\n` followed by text) as accepted by `http.client` as a folded line. With Python 3.13.18, `http.client` rejects `\n` not followed by a space or tab, so at `269f8fa` K6 logs the key like K4 and K5. F-01 therefore covered any key with CR or LF not followed by a space or tab. FR-01's check covers all of them (K6 at `f8074d1`).
- **O-03:** `query_models_api_context_window` keeps its `redact` parameter, and `live_context_window` still passes `redact=self.redact`; the function no longer uses it (report §6.0).
- **O-04:** the `_e3` helper records the handlers passed to `build_opener`, but no test asserts on them. H3 detects a wrong handler with real servers (N3, A4, A7 killed).
- **O-05:** `build`'s `summarised` counts history entries, not summary lines. With a merged entry the two differ (H4: `summarised == 2`, three lines). No module outside `context.py` reads the field.
- **O-06:** G1 still sends two Models API requests per cold `GET /api/chat/model` (audit-0ba10345 O-04; deferred to `dev/task.md`).
- **O-07:** C1 to C5 and C8 were not re-run. The code they mutate is unchanged since `3af5885`, and `dev/task.md` records them as deferred.
- **O-08:** branch `claude/charming-hopper-wtb96v` is no longer on `origin`; its commits are on `main` (CLAUDE.md §4.0: the operator deletes the branch after the merge). `origin/main` is `f54fcdc`, which is `f8074d1` plus the `dev/task.md` row for this round.
- **O-09:** FR-01's check refuses C0 controls and DEL only. C1 controls (U+0080 to U+009F) and non-latin-1 characters pass it; neither leads to a log record with the key (§6.5).
- **O-10:** P02.10.1 excludes exploratory mutations and probes of unaltered code. A1 to A7 and P1 were run beyond the request; the request named K1 to K6, G1 to G4, X1, M1, M3, R4, R6, E2 and N1 to N9.
- **O-11:** `ai/engine/config.template.yaml` has no Version History, so FR-04 is recorded only in the commit and the report (audit-0ba10345 O-09).
- **O-12:** this audit ran on Linux as root. The report's four environment skips also occur here.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-8e6618ed"
  title: "Verification audit — change-8e6618ed provider context window remediation"
  date: "2026-12-16"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/providers.py, ai/webui/src/chat/context.py, ai/engine/config.template.yaml lines 129 to 131, tests/engine/test_providers.py and tests/webui/test_webui_chat_services.py (H1 to H8 and the changed assertions) (269f8fa..f8074d1; change-8e6618ed)"
  criteria:
    - "change-8e6618ed rational.requirements FR-01 to FR-05; prompt-8e6618ed precisions, constraints, test cases H1 to H8 and success criteria"
    - "closure of audit-0ba10345 F-01 to F-05 (probes K1 to K6, G1 to G4, X1; mutations M1, M3, R4, R6, E2)"
    - "mutations N1 to N9 against the full offline suite"
    - "no key in any log record at any level, response or redirect target"
    - "regressions: full suite at 269f8fa and f8074d1; linter.py dev and protocol_checker.py dev"
    - "changed existing assertions against the prompt's constraints"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "defects introduced on lines changed by 269f8fa..f8074d1"
  exclusions:
    - "Live endpoints (oMLX, Mistral API)"
    - "Window-cache and worker-thread mutations C1 to C5, C8 (deferred to dev/task.md)"
    - "Pre-existing defects and lines this round did not alter (observations only)"
    - "Operator live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: the DEBUG URL line of the Models API query writes base_url credentials (userinfo, query token) to the engine's DEBUG run log; line from change-0ba10345, kept by the prompt, not altered by this round"
  - "O-02: audit-0ba10345 K6 does not reproduce as recorded; with Python 3.13.18 an inner LF followed by text is also logged at 269f8fa; FR-01 covers it"
  - "O-03: the redact parameter of query_models_api_context_window is kept and unused"
  - "O-04: the _e3 helper records the opener's handlers without an assertion; H3 covers the handler"
  - "O-05: build's summarised counts entries, not summary lines"
  - "O-06: a cold GET /api/chat/model still sends two Models API requests (audit-0ba10345 O-04, deferred)"
  - "O-07: C1 to C5 and C8 not re-run; code unchanged; deferred in dev/task.md"
  - "O-08: branch claude/charming-hopper-wtb96v deleted from origin after the merge; origin/main is f54fcdc"
  - "O-09: C1 controls and non-latin-1 characters pass the key check; no log exposure"
  - "O-10: A1 to A7 and P1 run beyond the request"
  - "O-11: config.template.yaml has no Version History"
  - "O-12: Linux, run as root: the report's four environment skips also skipped here"

metrics:
  items_audited: 22
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Close change-8e6618ed with issue-8e6618ed (P02.11 stop condition met)"
  - "Close change-0ba10345 with issue-0ba10345 after the operator's live check in solax-modbus; its remediation round is used and no audit-0ba10345 finding remains open in the round's scope"
  - "Enter O-01 (base_url credentials in the DEBUG run log) in the task register"

traceability:
  design_refs:
    - "design-14e05e35 v1.35 §4.2"
    - "design-7d400678 v1.14 §8.2"
  issue_refs:
    - "issue-8e6618ed"
    - "issue-0ba10345"
  related_audits:
    - { audit_ref: "audit-0ba10345", relationship: "format model; source of F-01 to F-05 remediated by this round" }

notes: "Suite offline on Linux (Python 3.13.18, run as root): 269f8fa 1341 passed, 4 skipped; f8074d1 1358 passed, 4 skipped. linter.py dev 0 errors, 4 warnings at both; protocol_checker.py dev 0 errors at both. N1 to N9 killed with the report's failing sets; M1, M3, R4, R6, E2 killed; A1 to A7 killed. Key probes at f8074d1: no key in any log record at DEBUG or above, in any response, or at a redirect target; at 269f8fa F-01 and F-02 reproduce."

version_history:
  - version: "1.0"
    date: "2026-12-16"
    changes: ["Initial verification audit of change-8e6618ed"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-8e6618ed:**
  - FR-01 to FR-05 are met (§3.1). H1 to H8 pass, and N1 to N9 each fail their tests (§3.2, §4.0).
  - There is no failure in the suite, the changed assertions are permitted, both checkers report 0 errors, and the scope is limited to the deliverable (§5.0).
  - There is no unmet acceptance criterion, no regression and no introduced defect. The change stop condition is met: change-8e6618ed can close with issue-8e6618ed.
- **P02.11 for change-0ba10345:**
  - Its remediation round (change-8e6618ed) is used. audit-0ba10345 F-01 (medium) and F-02 (security-relevant low) are closed, and so are F-03 and F-04 (§3.3).
  - F-05 is closed for M1, M3, R4, R6 and E2. C1 to C5 and C8 are in `dev/task.md` and do not hold the change open (P02.11, remediation rounds).
  - change-0ba10345 can close with issue-0ba10345 once the operator's live check in solax-modbus, named in both change records, is done.
- **Planner actions:**
  - Close change-8e6618ed and issue-8e6618ed. After the live check, close change-0ba10345 and issue-0ba10345 with their prompts, reports and both audits, and update the `dev/task.md` row for the model connections review.
  - Enter O-01 in the task register. If adopted as a finding, it is a security-relevant low on change-0ba10345's lines. Remedy: log the URL without userinfo and query (as `binding.endpoint` does), or drop the DEBUG line.
- **Operator check (solax-modbus):** as audit-0ba10345 §9.0, and in addition:
  - with a well-formed key, the GUI's terminal shows no `live context window query` line;
  - with Magistral in use, `max_context_window` is set in oMLX; the template's 131072 applies only when oMLX gives no value.
- **Change D (b5ecda1f):** the key handling and the template wording that audit-0ba10345 asked to settle first are settled.
- **Observations:** apart from O-01, the observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial verification audit of change-8e6618ed |

---

Copyright (c) 2026 William Watson. MIT License.
