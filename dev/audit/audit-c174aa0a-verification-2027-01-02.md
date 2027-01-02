# Verification Audit — Provider Boundary for Sampling Values and Content Chunks (change-c174aa0a)

Created: 2027 January 02

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations and Observations](#40-report-deviations-and-observations)
- [5.0 Assessment of the Requested Items](#50-assessment-of-the-requested-items)
- [6.0 Mutations, Suite and Checkers](#60-mutations-suite-and-checkers)
- [7.0 Findings](#70-findings)
- [8.0 Observations](#80-observations)
- [9.0 T08 Record](#90-t08-record)
- [10.0 Stop Condition and Release Gate](#100-stop-condition-and-release-gate)
- [11.0 Questions for the Planner](#110-questions-for-the-planner)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-c174aa0a, no default sampling values, one conversion of message content, original content replayed (FR-01 to FR-05).
- **State audited:** `origin/main` at `da3d52d17eb0ead5ecef7f930cfbcbd74423114c`. Commits `ebf1c84` to `3c39037` (13 commits); base `fde32a6`; merge `da3d52d`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no source code, test or existing document.
- **Verdict:**
  - FR-01 to FR-05 are met.
  - M1 to M14 are killed, in every variant that the report names.
  - Suite, one command: 3283 passed, 5 skipped, 0 failed. Both checkers: 0 errors.
- **Findings:** 2 info, neither security-relevant. No critical, high, medium or low finding, and no regression.
  - **F-01 (info):** when a provider refuses a request and quotes it, the error text can now hold the planner's reasoning. With an older OpenAI SDK it reaches the log, the chat and the trace.
  - **F-02 (info):** the JSON check of `native` accepts two values that the browser or the session file cannot handle.
- **Stop condition (P02.11): met** (§10.0).
- **Release gate, findings part (dev/README.md §7.0 item 2): met** for this change.
- **Version of the change document:** the audit request names v1.2; `origin/main` holds v1.1. This audit used v1.1 (Q-01).
- **Not verified:** no provider was called. §5.9 lists what only the live check can confirm.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** issue, change (v1.1), closed prompt and report (v1.2) of c174aa0a; CLAUDE.md; dev/README.md; governance P02; T08; row `c174aa0a` of `dev/task.md`.
- **Code read:** the diff `fde32a6..da3d52d`; `content_parts` to `native_content`, `stream` and `normalise` in `providers.py`; the history part of `context.py`; `_build`, `context_use`, `_run`, `_stream`, `edit`, `regenerate` and `render_sessions` in `runner.py`; `sessions.py`; `trace.py`; `run_phase`, `estimate_tokens` and `_completion_with_retry` in `orchestrator.py`.
- **Environment:** Linux, root; Python 3.13.18; OpenAI SDK 3.77.0, and 2.8.0 for one comparison.
- **Mutations:** each in its own clone of `da3d52d`, against the three new and the two changed test files of the chat (91 tests), with one unmutated clone as control.
- **Probes** (scratch, not committed):
  - the same generated inputs on clones of `fde32a6` and `da3d52d`, outputs compared;
  - the conditional `target` of D-07 against `target` on every call;
  - the real SDK against a local stub server that replies with chunks, for the chat and for `run_phase`;
  - the life of a session file with `native`.
- **Not done:** exploratory mutations (excluded by the request); the suite on macOS; a run with Python 3.11; a browser run; a call to a provider.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `planner-profile.yaml:4` states the reason; the file has no `sampling` block. `profiles.py` is unchanged and still accepts one. The stub server received none of the `SAMPLING_KEYS`. C11; M12 killed | **Met** |
| FR-02 | `providers.py:221` `content_parts`, used by `stream` (`:645`) and `normalise` (`:688`). Mappings and objects, `thinking` as string or list, order kept. `_warn_not_shown` (`:252`) logs the type only, once per reply and type. Plain-text tool calls are parsed from the joined text only. C1 to C4; M1, M2, M5 killed | **Met** |
| FR-03 | `native` on `Completion` (`:144`) and `StreamEvent` (`:170`), set on the done event only; `native_content` (`:286`) joins adjacent chunks. C1, C3 to C5; M3, M4, M14 killed. `None` for a list that assembles to nothing follows the approved answer to Q-01 of the report (`9fa8eda`) | **Met** |
| FR-04 engine | `orchestrator.py:1784` to `:1800`, both branches. Panels, log, `work-summary.txt`, return value and marker checks use the text. C9; M9, M10 killed | **Met** |
| FR-04 chat | `context.py:312` `_native`, `:355`; `runner.py:811`, `:833`, `:2481`, `:2493`. The four conditions of the prompt are checked; `NO_REPLY` is kept. C6 to C8; M6, M7, M8, M13 killed | **Met** |
| FR-05 | `context.py:185`; `orchestrator.py:1217`. Both use `content_parts`. String results are unchanged (§5.1). C10; M11 killed | **Met** |

**Commit scope: met.**

- The implementation (`ebf1c84` to `a04620d`) touches only the files of `deliverable.files` and the prompt move. Only the four named assertions changed.
- The first follow-up (`9fa8eda`, `ff46d83`, `26e956f`) holds Q-01 and Q-02: `providers.py`, its tests, `manifest.yaml`, two version tests, the report.
- The second follow-up (`7fa3c4b`, `9198b62`, `3c39037`) holds Q-04 and Q-05: two version tests, both designs, the report.
- The merge adds only `report-2ffcef36`, which was on `main`.
- The removed version comparisons leave no gap: `test_a4_manifest_version_tracks_governance` compares the manifest with `governance.md`.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations and Observations

| Item of report-c174aa0a | Assessment |
|---|---|
| D-01 Suite in four processes | **Accept.** The single command passes at `da3d52d` with the same totals (§6.0) |
| D-02 Objects inside thinking; D-03 Conversion errors; D-04 Single thinking chunk; D-05 Type name of a dict | **Accept.** Each agrees with FR-02 and FR-03 |
| D-06 Requirements reference | **Accept** |
| D-07 Target only when needed | **Accept.** Equivalent (§5.3) |
| D-08 to D-10 | **Accept.** Closed by the second follow-up |
| O-01, O-03 Version tests | **Closed.** All these tests pass |
| O-02 Engine estimate | **Confirmed**, with one addition (§5.4) |
| O-04 Change document without the exception | **Confirmed** for v1.1 (Q-01) |
| O-05 `main` has moved | **Closed** by the merge commit `da3d52d` |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Assessment of the Requested Items

### 5.1 Plain Text and reasoning_content (a)

**No difference beyond the two intended ones.** The same inputs ran on `fde32a6` and `da3d52d`:

| Input | Compared |
|---|---|
| 1500 generated streams and 1500 complete replies: strings, `None`, empty strings, `reasoning_content`, tool calls | Events, `Completion`, statistics, request arguments |
| 1500 generated histories without `native` | Request messages, both estimates, cut |
| A chat with a tool round, reasoning and a reply without text; a profile with a temperature | Requests, stored events, `chat.*` events, context estimate |
| `run_phase` with string replies and `reasoning_content` | Requests, return value, `work-summary.txt` |

The outputs differ in one line of the context block: `software-engineering 12.20` became `12.21`, from the first follow-up. `native` was `None` everywhere. In addition, FR-01 removes `temperature` and `top_p` from requests with the shipped planner profile, for oMLX models too. This is the purpose of the change.

### 5.2 Same Provider and Model Only (b)

**Confirmed**, by C7 and through the real SDK.

- After a change of the model, the request holds the text of the earlier replies. After the change back, it holds their original content again, and only the text of the other model's replies, also when those came as a list.
- Another provider with the same model name gets the text.
- `context_use` passes the provider and model whose window it uses, so the estimate counts the thinking only for a model that receives it (C6; M13 for `context_use` alone is killed).
- The comparison uses the configured names. A provider entry that keeps its name but gets another `base_url` counts as the same provider, as FR-04 is written.

### 5.3 Deviation D-07 (c)

**Equivalent.** In `context.py`, `target` is used only in `_native`, which returns `None` for an event without a usable `native`. `_build` tests the same list of events that it passes to `build`. For 6000 generated histories, with and without valid and invalid `native` values, the conditional call and the call with `target` gave equal results; 191 of the requests carried original content. The stored events were not modified.

### 5.4 Observation O-02 (d)

**No caller sends such a block.** `estimate_tokens` has two callers, `orchestrator.py:1713` and `:3403`. Their messages are built at `:1670`, `:1791`, `:1800`, `:2048`, `:2104` and `:3404`, and every content is a string, except for `native` at `:1791` and `:1800`.

Addition to O-02: `native` can hold a chunk of another type, and this chunk is sent but not counted. FR-05 asks for text and thinking only, so this is as specified. The estimate is then too low by the size of such chunks.

### 5.5 Tool Calls, Limits and Replies Without Text (e)

| Case | Result |
|---|---|
| `native` with tool calls | Both are sent; `tool_calls` are unchanged (C6, C9, SDK probe) |
| Round limit, tool call refused, reply with text | Stored without `tool_calls`; the next request carries `native` |
| Round limit, tool call refused, reply without text | Error event as before; `NO_REPLY` in the next request |
| Round limit note | Added to the last tool result, which is always a string |
| Tool call cap of the engine | `tool_calls` shortened, `native` unchanged (C9) |
| Thinking only, chat | With tool calls `native`; without them the error event and `NO_REPLY` (C8) |
| Thinking only, engine | With tool calls `native`; without them the phase ends, so the message is never sent |

The two round limit cases with `native` were checked by a probe; no committed test covers them.

### 5.6 Log Lines, Error Texts and Chat Events (f)

- **New log lines:** two. One holds the type of a chunk, cut to 40 characters, or a Python type name; the other holds an exception type name. Neither holds content. The type is a string of the provider and is not passed through `redact()`, as FR-02 implies.
- **Chat events:** `chat.delta` and `chat.message` have the same keys as before; `native` is not published. The view of a session includes `native`; `chat.js` does not use it.
- **Engine log:** the thinking of a list reply is written at DEBUG, as `reasoning_content` already is.
- **Error texts:** the path is unchanged, but a request can now hold reasoning (F-01).
- **Keys:** the configured key is replaced in the error text in all cases tried. No new way for a key was found.

### 5.7 Session Files with native (g)

| Action | Result |
|---|---|
| Archive, restore | Work; earlier lines unchanged |
| Rebuild of `index.json` | Correct message count |
| Regenerate | The request carries the `native` of the earlier replies |
| Edit | The group is deleted; the next request is correct. Only operator messages can be edited, so text and `native` of a reply cannot diverge |
| Delete | The `native` of the deleted group is no longer sent |
| Start new, permanent delete | Work; the conversation keeps `native` |
| Trace | Text and tool calls only; neither thinking nor the key `native`; a configured key is replaced |

The trace left the reasoning out in this test. F-01 describes the one exception.

### 5.8 Designs and Requirements (h)

design-7d400678 v1.37 (§8.1, §8.2, §9.1, §10.4), design-14e05e35 v1.37 (§4.1, §4.2) and requirements-7d400678 v1.6 (DEP-05, OQ-02) agree with the code. One wording is less precise than the code: §8.1 says that a chunk of another type is logged once per reply; the code logs once per reply and type, as the prompt asks.

### 5.9 What Only the Live Check Can Confirm

1. The real chunk form of `mistral-5-flash`, and whether further chunk types occur.
2. That the API accepts the replayed content: the joined thinking chunk, its additional keys, and thinking beside `tool_calls` or without text.
3. That the API accepts a request without sampling values, and that the replies of `mistral-medium-3.5` and of an oMLX model remain usable without temperature 0.3.
4. That the API accepts text in place of the original content after a change of the model and back.
5. The reasoning display in the browser.
6. Whether the API quotes the request when it refuses it (F-01).
7. An engine run with such a model. Without it, the engine part rests on unit tests and the stub server.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Mutations, Suite and Checkers

| Id | Mutation | Failed tests | Killed by |
|---|---|---|---|
| M1 | `stream` yields the list as text | 15 | C1, C4, Q-01 tests |
| M2 | Thinking added to the text: complete reply; stream | 5; 3 | C3; C1 |
| M3 | `native` also for string content | 7 | C2, C4, assembling |
| M4 | Adjacent chunks not joined | 4 | C1, C3, C5, assembling |
| M5 | Warning includes the chunk | 9 | C4 |
| M6 | Model not compared | 2 | C6, C7 |
| M7 | Provider not compared | 1 | C7 |
| M8 | `native` for a blank reply without tool calls | 1 | C8 |
| M9 | `run_phase` appends the text: both branches; tool calls; final | 3; 2; 1 | C9 |
| M10 | `work-summary.txt` written from `native` | 1 | C9 |
| M11 | Thinking not counted: chat; engine | 3; 1 | C6, C10; C10 |
| M12 | Sampling block restored | 3 | C11, `test_t3_repository_planner_profile`, `test_t9_message_reply_with_tool_round` |
| M13 | No target from the callers: both; `_run`; `context_use` | 3; 3; 1 | C6, C7, C8; the same; C6 |
| M14 | `native_content` returns the empty list | 3 | Q-01 tests |
| Control | No mutation | 0 | 91 passed |

The killing tests are those that the report names. M1 fails one test more, because the Q-01 tests were added after that run.

| Run at `da3d52d` | Result |
|---|---|
| `python3 -m pytest tests/core tests/engine tests/webui -q`, one process, Python 3.13.18 | 3283 passed, 5 skipped, 0 failed (312 s) |
| `linter.py dev` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` | 0 errors, 0 warnings |

Both checkers give the same result with this report included.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Findings

No remediation is drafted. Neither finding is security-relevant. Origin: *plan* means that the code follows the change and the prompt.

| Id | Severity | Origin | Introduced | Location | Finding |
|---|---|---|---|---|---|
| F-01 | Info | Plan | Yes, `f707deb`, `7b0057b` | `ai/webui/src/chat/runner.py:2516`; `ai/engine/src/orchestrator.py:716`; `ai/webui/src/services/trace.py:221` | **An error text that quotes the refused request can hold the planner's reasoning.** Requests did not hold reasoning before this change. Evidence, with a stub server that refuses a request with 422 and quotes it: with SDK 2.8.0 the thinking was in the error event, in the log and, after rendering, in the trace, whose header says that the reasoning is left out; with SDK 3.77.0 it was not, because that version shows only a string `message`. For the engine log this follows from the same error text and the code. `ai/core/requirements.txt` permits both (`openai>=1.0.0`), and the error in the issue shows the older form. Whether the Mistral API quotes a request is not known. Info, because the path is older than this change and could already show operator messages and tool results, the key is replaced, and it needs such a provider together with an older SDK |
| F-02 | Info | Plan | Yes, `ebf1c84` | `ai/core/src/providers.py:318` | **`json.dumps(native)` accepts two values that later steps cannot handle.** (1) `NaN` in a chunk field is stored as `NaN`; `JSON.parse` in a browser refuses it, so the session could not be shown. (2) An unpaired surrogate in a field that is not shown makes the session store raise `UnicodeEncodeError`; the reply then ends with an error event. Evidence: both reproduced with the store; the effect of (1) on the screen is inferred from `JSON.parse`. Info, because a provider would have to send invalid JSON or broken text |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Observations

These create no work by themselves (P02.10.1).

- **O-01:** pre-existing: an error text that quotes the request can show operator messages and tool results in the log and the trace (see F-01).
- **O-02:** pre-existing: `NaN` in the arguments of a tool call passes the same way as in F-02 (1) (from the code, not tested).
- **O-03:** pre-existing: design-7d400678 §8.1 names Anthropic for `stream()`; `AnthropicProvider.stream` raises `ProviderError`.
- **O-04:** pre-existing: `ai/webui/src/chat/runner.py:192` imports `json` and does not use it.
- **O-05:** design-7d400678 §16.0 DP-05 still reads "confirmed in the RC1 live check"; requirements OQ-02 now records a rejected field.
- **O-06:** row `c174aa0a` of `dev/task.md` still names the implementation as the next step and the prompt at its path before the move to `closed/`.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 T08 Record

```yaml
audit_info:
  id: "audit-c174aa0a"
  title: "Verification audit — change-c174aa0a provider boundary for sampling values and content chunks"
  date: "2027-01-02"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main da3d52d; change-c174aa0a commits ebf1c84 to 3c39037 (base fde32a6, merge da3d52d)"
  criteria:
    - "change-c174aa0a v1.1 rational.requirements FR-01 to FR-05; scope.out_of_scope is binding"
    - "prompt-c174aa0a C1 to C11, M1 to M13, deliverable.files"
    - "report-c174aa0a v1.2 sections 3.3, 5.0 and 6.0, with M14 and the answers to Q-01 to Q-05"
    - "items a to h of the audit request"
    - "release gate dev/README.md section 7.0 item 2, findings part"
  exclusions:
    - "The out_of_scope list of change-c174aa0a"
    - "Exploratory mutations"
    - "The suite on macOS, a browser run and the live check in solax-modbus"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - location: "ai/webui/src/chat/runner.py:2516; ai/engine/src/orchestrator.py:716; ai/webui/src/services/trace.py:221"
      id: "F-01"
      description: "Not security-relevant, introduced by f707deb and 7b0057b, origin plan: an error text that quotes the refused request can hold the planner's reasoning in the log, the chat and the trace, with an older OpenAI SDK"
    - location: "ai/core/src/providers.py:318 native_content"
      id: "F-02"
      description: "Not security-relevant, introduced by ebf1c84, origin plan: the JSON check of native accepts NaN and unpaired surrogates, which the browser or the session file cannot handle"

observations:
  - "O-01 (pre-existing): an error text that quotes the request can show operator messages and tool results in the log and the trace"
  - "O-02 (pre-existing): NaN in the arguments of a tool call passes into the session file (from the code)"
  - "O-03 (pre-existing): design-7d400678 section 8.1 names Anthropic for stream(), which that provider does not support"
  - "O-04 (pre-existing): unused import of json in ai/webui/src/chat/runner.py"
  - "O-05: design-7d400678 section 16.0 DP-05 still states the confirmation in the RC1 live check"
  - "O-06: row c174aa0a of dev/task.md names the implementation as the next step and the former path of the prompt"

metrics:
  items_audited: 5
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 2

recommendations:
  - "F-01: check in the live check whether the API quotes a refused request; record in dev/task.md with the next change of the error path"
  - "F-02: no action required; with the next change of native_content"
  - "O-05 and O-06: correct with the next edit of these documents"

traceability:
  design_refs:
    - "design-7d400678"
    - "design-14e05e35"
  issue_refs:
    - "issue-c174aa0a"
  related_audits:
    - audit_ref: "audit-e534ddb0"
      relationship: "related"
    - audit_ref: "audit-3da86f31"
      relationship: "related"

notes: "Linux; the suite as one command with Python 3.13.18: 3283 passed, 5 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M14 killed. Probes not committed. No provider was called."

version_history:
  - version: "1.0"
    date: "2027-01-02"
    changes: ["Initial verification audit of change-c174aa0a"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Stop Condition and Release Gate

| Question | change-c174aa0a |
|---|---|
| Unmet acceptance criterion? | No |
| Regression? | No |
| Introduced defect of medium severity or higher? | No; F-01 and F-02 are info |
| **Stop condition (P02.11)** | **Met** |

The change needs no remediation round. It can close after the propagation to solax-modbus and the operator live check, which the change names as further steps. The change states that a difference found there is a defect of this change, so a failure of items 1 to 4 of §5.9 would reopen the question.

**Release gate, dev/README.md §7.0 item 2, findings part: met** for this change. No critical, high or medium finding and no security-relevant low finding is open. Both checkers report 0 errors. The suite on macOS is not part of this audit.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Questions for the Planner

- **Q-01: Which version of the change document applies?** The audit request names v1.2. `origin/main` holds v1.1, and no other version is in the repository.
  - Option A: v1.2 exists locally and is pushed; the planner checks that FR-01 to FR-05 differ from v1.1 at most by the exception for an empty list (report Q-01).
  - Option B: v1.2 does not exist; v1.1 applies, together with the answers in the report. The exception is added to FR-03 when the change is closed.
  - Recommendation: option A if the file exists, else option B. In both cases the closed change should name the exception.
  - Reading used: FR-01 to FR-05 of v1.1, with the approved answers to Q-01 to Q-05 of the report.
- **Q-02: What happens with F-01?**
  - Option A: no code change now; item 6 of §5.9 is checked in the live check, and a row in `dev/task.md` defers the rest to the next change of the error path.
  - Option B: a small change limits the error text to the status and a string `message`, as the current SDK does, or raises the minimum SDK version.
  - Option C: accept it without a row.
  - Recommendation: option A. The trace is a committed file, so the point should stay recorded, but no case with a real provider is known.
  - Reading used: info; it holds neither the change nor the release open.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2027-01-02 | Initial verification audit of change-c174aa0a |

---

Copyright (c) 2026 William Watson. MIT License.
