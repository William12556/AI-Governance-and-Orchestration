# Provider Context Window Remediation: Implementation Report

Created: 2026 December 16

**Prompt:** `prompt-8e6618ed` (iteration 1)
**Change:** `change-8e6618ed`; issue `issue-8e6618ed`; remediation round of `change-0ba10345` (audit-0ba10345 F-01 to F-05)
**Outcome:** complete. FR-01 to FR-05 are met, H1 to H8 pass, N1 to N9 each fail their tests, and the prompt is closed.

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files changed](#20-files-changed)
- [3.0 Test results](#30-test-results)
- [4.0 Governance checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session branch and commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

- **FR-01:** `query_models_api_context_window` checks the key before it builds any header. A non-empty key with a character below U+0020 or U+007F gives `None` with the WARNING `live context window query skipped for <model>: the key contains a control character`, and no request is made. A failure is logged as `live context window query failed for <model>: <type name>`, plus ` (HTTP <code>)` for an `urllib.error.HTTPError`. No exception text, repr or header reaches any log record. The DEBUG line still logs the URL only.
- **FR-02:** the request is opened through `urllib.request.build_opener(_NoRedirect)`. `_NoRedirect.redirect_request` returns `None`, so a 3xx answer raises `HTTPError` and is logged under FR-01 with its status. No other handler is changed, so proxies behave as with the default opener.
- **FR-03:** `context._merged` gives a merged entry a copy of its first message's event with the field `_merged_events` (constant `MERGED_EVENTS`). The field lists the events of all merged messages, first first. In `build`, a summarised merged entry gives one `summary_line` per event, in order. The request content, `last_user` and the merge rules are unchanged. `_paired` and `summary_line` are unchanged.
- **FR-04:** `ai/engine/config.template.yaml` lines 129 to 131 carry the prescribed comments, and both Magistral-Small-2509 entries are 131072.
- **FR-05:** H1 to H8 are added, together with an extra case for three merged messages. Each of N1 to N9 fails at least its target test.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

| File | Change |
|---|---|
| `ai/core/src/providers.py` | FR-01, FR-02: `import urllib.error`; `_NoRedirect`; `_has_control_character`; key check, no-redirect opener and type-only failure log in `query_models_api_context_window`; the module docstring names change-8e6618ed. The `redact` parameter remains in the signature but is no longer used in the log path. |
| `ai/webui/src/chat/context.py` | FR-03: `MERGED_EVENTS`; `_merged` records the events; new `_entry_events`; `build` writes one summary line per event; the module docstring names change-8e6618ed. |
| `ai/engine/config.template.yaml` | FR-04: lines 129 to 131 only. |
| `tests/engine/test_providers.py` | H1 to H3, H7 and H8; the `debug_log` and `no_proxy` fixtures; local HTTP server helpers. The `_e3` helper now stubs `build_opener` instead of `urlopen`, and `urlopen` fails the test if it is called. |
| `tests/webui/test_webui_chat_services.py` | H4 (plus the three-message edge case), H5 and H6. |
| `dev/reports/report-8e6618ed-provider-context-window-remediation.md` | This report. |
| `dev/prompt/prompt-8e6618ed-provider-context-window-remediation.md` | Moved to `dev/prompt/closed/`. |

**Changed existing assertions** (as the prompt's constraints permit):

| File | Line (now; at origin/main) | Before | After | Reason |
|---|---|---|---|---|
| `tests/engine/test_providers.py` | 988–989; 980 | `assert _E3_KEY not in warning and P.REDACTED in warning` | `assert warning.endswith(("HTTPError (HTTP 401)", "TimeoutError"))` and `assert _E3_KEY not in warning` | E3 failure-log text: under FR-01 the line holds the type name and status, not the redacted exception text |
| `tests/webui/test_webui_chat_services.py` | 557–560; 556–558 | summary lines `Old one.`, `Old answer.` | `Old one.`, `Old two.`, `Old answer.` | E7 summary lines of a merged entry: FR-03 gives one line per merged message |

The `_e3` helper in `tests/engine/test_providers.py` (lines 937–956 now; at origin/main 937–949) changes how the request is stubbed, not what is asserted. FR-02 replaces `urlopen` with an opener, so the old stub would no longer intercept the request.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

Command: `python3 -m pytest tests/engine tests/webui tests/core -q` (Linux, Python 3, running as root).

| Run | Result |
|---|---|
| Baseline at `269f8fa` (before any edit) | 1341 passed, 4 skipped, 0 failed |
| Final | 1358 passed, 4 skipped, 0 failed (17 new tests) |

**New tests**

| Id | Test | Result |
|---|---|---|
| H1 | `test_h1_key_with_control_character_skipped` (keys ending `\r` and `\n`, containing `\x00` and `\x7f`; DEBUG) | 4 passed |
| H2 | `test_h2_failure_logs_type_only` (401 with the header echoed in the reason, timeout, URLError, non-JSON, ValueError; DEBUG) | 5 passed |
| H3 | `test_h3_redirect_refused` (302, 307; two local HTTP servers) | 2 passed |
| H4 | `test_h4_merged_entry_one_summary_line_per_message`; edge case `test_h4_three_merged_messages_three_summary_lines` | 2 passed |
| H5 | `test_h5_merged_last_operator_message_not_summarised` | passed |
| H6 | `test_h6_decision_prefix_of_merged_second_message` | passed |
| H7 | `test_h7_literal_key_bearer_and_no_key_at_debug` (`make_provider`, kind `openai_compatible`, local `base_url`, literal `api_key`) | passed |
| H8 | `test_h8_legacy_path_label` | passed |

In H1 to H3 and H7, no record at any level holds the key. H1 to H3 also check that no record holds the key's repr, `Bearer`, or the exception message.

**Mutations.** Each mutation was applied to its own copy of the working tree, and the full offline suite ran on each copy. No mutation was committed.

| Mutation | Change applied | Result | Failing tests |
|---|---|---|---|
| N1 | Key check removed (`if False:`) | 4 failed | H1 (all four keys) |
| N2 | `str(exc)` appended to the failure log | 9 failed | H2 (5), H3 (2), E3 `test_e3_failures_are_redacted` (2) |
| N3 | Default opener restored (`urllib.request.urlopen`) | 17 failed | H2 (5), H3 (2), E3 window (7), E3 failures (2), `test_e3_no_bearer_without_key` |
| N4 | One summary line per merged entry (first event only) | 3 failed | H4, H4 three-message case, E7 `test_e7_merged_message_is_last_user_and_one_summary_line` |
| N5 | Audit M1: `last_user` computed before the merge | 1 failed | H5 |
| N6 | Audit M3: second merged message taken from its event (decision prefix dropped) | 1 failed | H6 |
| N7 | Audit R4: DEBUG URL line also logs the headers | 8 failed | H7, H2 (5), H3 (2) |
| N8 | Audit R6: bearer from the provider's secret | 1 failed | H7 |
| N9 | Audit E2: legacy path without `kind = "omlx"` | 1 failed | H8 |

Every mutation fails its target test.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four linter warnings predate this change. Three are missing `metadata.schema_type` entries in designs 14e05e35, 7d400678 and eb782f83, and one is an anchor in design-eb782f83.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None. No stop condition was reached.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- `query_models_api_context_window` keeps its `redact` parameter so its interface is unchanged (change `interface_changes: []`). `live_context_window` still passes `redact=self.redact`, but the function no longer uses it.
- `REDACTED` and `OpenAICompatProvider.redact()` stay in use elsewhere (`await_ready`, the GUI). Only the Models API log path stopped using them.
- The merged entry's event is a copy with an added `_merged_events` field. The session events are not mutated, as the unchanged `json.dumps(events)` check in E7 shows.
- H3 and H7 need the `no_proxy` fixture. This container sets `HTTP(S)_PROXY`, and `build_opener` picks up the environment proxies, just as the default opener does.
- N2, N3 and N7 also kill tests beyond their targets. Under N7, H2 and H3 fail because the DEBUG record then holds `Bearer`.
- Audit O-05 is unchanged (out of scope). A summary line uses the event's own content, so a decision prefix on a summarised operator message is still not in the summary.
- The Magistral value of 131072 now agrees with the operations guide §6.5 (audit F-04). The guide itself was not changed.
- For the operator's live check in solax-modbus: if Magistral is used, set `max_context_window` in oMLX. The template's 131072 applies only when oMLX gives no value.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch and commits

**Branch:** `claude/charming-hopper-wtb96v` (pushed, not merged)
**Starting commit:** `269f8faf0e39c2e68142c71bd84b8ae1bd052fe8` (origin/main)

| Commit | Message |
|---|---|
| `c946534` | fix(core): Models API query skips control-character keys, logs type only, refuses redirects |
| `fbea08c` | fix(webui): one summary line per message of a merged operator entry |
| `8a785fc` | docs(engine): per-model context windows are fallbacks; Magistral 131072 |
| `475990b` | test(engine): H1 to H3, H7, H8 for the Models API query and legacy label |
| `c6c3ba8` | test(webui): H4 to H6 for merged operator messages |

The report and the prompt move follow `c6c3ba8` in one `docs(dev)` commit. That commit is not listed by hash, because a commit cannot contain its own hash (audit-0ba10345 O-01).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial report: FR-01 to FR-05, H1 to H8, N1 to N9, final suite and checks; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
