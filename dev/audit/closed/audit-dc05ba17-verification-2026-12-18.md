# Verification Audit — Log URL for Every base_url Form, Strict Id Patterns, Archived Sessions Read-Only (change-dc05ba17)

Created: 2026 December 18

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Deviations](#40-deviations)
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

- **Subject:** change-dc05ba17, which makes three changes:
  - `_log_url` handles a base_url without `//` (FR-01);
  - `ID_PATTERN` and `UUID_PATTERN` end with `\Z` (FR-02);
  - an archived chat session is read-only (FR-03 to FR-05).

  The audited claims are in change-dc05ba17 v1.1, prompt-dc05ba17 (closed) and report-dc05ba17 v1.0. The merged code was read and run.
  - Range: `88ce779..a8b0c0b`, five commits from `986d139` to `a8b0c0b`. They were merged into `main` by fast-forward, so `main` is `a8b0c0b`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request asked for attention to three areas:
  - whether every public `ChatService` method that appends to a session file is refused for an archived session (report §1.0 list and report O-01);
  - report observations O-02, O-03 and O-04;
  - deviations D-01 to D-05.

  This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **Requirements:** FR-01 to FR-05 are met as written, with the prompt's precisions (§3.1).
  - **Suite:** `88ce779` gives 1431 passed and 4 skipped. `a8b0c0b` gives 1441 passed and 4 skipped. Both match report §3.1.
  - **Checkers:** at `a8b0c0b`, `linter.py dev` gives 0 errors and 4 warnings, and `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** M1 to M8 were re-run on the full suite. Each is killed, and each fails exactly the tests that report §3.3 names (§5.0).
  - **Deviations:** D-01 to D-05 are justified (§4.0).
- **Assessed items:**
  - **Writers of an archived session:** not every public method that appends to a session file is refused. The nine requests that FR-03 lists are refused. Three other paths still append to an archived session's file:
    - `open_review` appends a review event and returns 201 (report O-01, confirmed by probe);
    - `view` (GET) can then append a supersede event to that review;
    - `change_profile` rename and delete append a settings event.

    The design sentence that FR-05 added says that every write to an archived session is refused. This is F-01 (§6.1).
  - **Report O-02:** confirmed. The drawer's session saves are refused with a readable 409 text. Nothing is written (§6.2).
  - **Report O-03:** confirmed. A disabled composer text area looks the same as an enabled one. Chromium dims a disabled select slightly (§6.3).
  - **Report O-04:** confirmed. The docstring is stale; the test is correct (§6.4).
- **Findings:** one, F-01 (low, design and coverage, not security-relevant).
- **Observation of note:** O-01 (§9.0) concerns credentials that still reach a DEBUG line. A malformed base_url, whose userinfo holds an unencoded `/`, `?` or `#` or which follows a scheme with a single `/`, still logs its credential at DEBUG. The behaviour is pre-existing and was reduced by this change, not introduced by it. It is security-relevant, so the planner should dispose of it explicitly.
- **Recommendation:** the change stop condition (P02.11) is met. Close the change after the operator live check (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** session branch `claude/wizardly-turing-dspuar`, equal to `origin/main` (`a8b0c0b`) at the start. `986d139^` is `88ce779`, and the branch history is linear.
- **Documents read:**
  - governance P02.10 and P02.11; `dev/README.md` §7.0;
  - change-dc05ba17 v1.1, prompt-dc05ba17 (closed) and report-dc05ba17 v1.0;
  - audit-d94195f2-verification-2026-12-17, whose layout this audit follows.
- **Environment:** Linux container, Python 3.13.18. A virtual environment was built from `ai/engine/requirements.txt`, `ai/webui/requirements.txt` and pytest (`mcp` 1.30.0). Node Playwright was used with the pre-installed Chromium.
- **Test runs:**
  - `python3 -m pytest tests/engine tests/webui tests/core -q` at `a8b0c0b`, and in a `git archive` extract of `88ce779`;
  - `linter.py dev` and `protocol_checker.py dev` at `a8b0c0b`.
- **Code review:** `git diff 88ce779 a8b0c0b` was read line by line against FR-01 to FR-05 and the prompt's precisions. The following were read with it:
  - `query_omlx_context_window` and `query_models_api_context_window` (`providers.py`);
  - `SessionStore.create`, `update`, `replace_profile` and `remove` (`sessions.py`);
  - every public method of `ChatService` (`runner.py`), with `_begin`, `_act`, `_check_removable`, `_supersede`, `_supersede_changed` and `_run`;
  - `syncSend`, `renderNotices`, `renderEvents`, `drawKey` and `renderView` (`chat.js`);
  - the drawer's session saves and `act` (`chat-settings.js`), and the form control rules of `app.css`;
  - the existing assertions that D-01 to D-03 cite.
- **Mutations:** M1 to M8 were applied by script to fresh `git archive` extracts of `a8b0c0b`. Each replaced text occurred exactly once. The full offline suite ran on each copy, four at a time.
- **Probes:** these were not committed. They ran in an extract of `a8b0c0b`, as allowed for lines the change altered and for the coverage question the request asked:
  - P-A: `_log_url` on 13 base_url forms, and the DEBUG lines of both live queries for 3 malformed forms (§9.0 O-01);
  - P-B: an archived item session, then POST `/api/reviews`, then a change to the reviewed document, then GET `/api/chat/sessions/{id}` (§6.1);
  - P-C: an archived session using a project profile, then POST `/api/chat/profiles` rename (§6.1);
  - P-D: the computed styles of an enabled and a disabled composer text area, select and button under `app.css`, in headless Chromium (§6.3).
- **Not repeated:** the headless smoke S1 and S2. Its harness is not committed. FR-04 rests on Q6, the code reading and report §3.4.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Evidence at `a8b0c0b` | Status |
|---|---|---|
| FR-01 | The netloc branch is unchanged. When `parts.netloc` is empty, the code is the prompt's precision verbatim: cut at the first `#`, then at the first `?`; partition at the first `/`; keep the text after the last `@` of the head. `'<url>'` is still returned on any exception. The four Q1 examples and both live queries (Q2) give the specified outputs. A URL with a scheme but no `//` (`http:user:s3cret@127.0.0.1/v1` → `127.0.0.1/v1`) takes the same branch (P-A) | Met (residual for malformed forms: O-01) |
| FR-02 | `ID_PATTERN = ^(project\|item-[0-9a-f]{8}\|new-[0-9a-f]{8})\Z` and `UUID_PATTERN = ^[0-9a-f]{8}\Z`, as specified. The diff of `sessions.py` changes nothing else apart from comments, so the callers are unchanged | Met |
| FR-03 | `_check_writable(entry)` raises `RequestError(409, 'The session is archived; restore it first')` when `entry.get('archived') is True`. It is called right after `_check_idle` in `_begin`, `_act` and `settings`. `archive()` and `remove()` do not call it. Q4 shows that the nine listed requests each give 409 with that text, that the session folder is byte-identical, and that the provider is not called | Met as enumerated (coverage beyond the list: F-01) |
| FR-04 | `isArchived()` is the specified expression. `syncSend` disables Send, the text area and both pickers while archived; the text area is not disabled otherwise. `renderNotices` pushes the specified text first. `renderEvents` draws the proposal and review cards with `running \|\| archived`, and draws no Delete, Edit or Regenerate while archived (Copy stays). `drawKey` holds the whole `state.view`, so a Restore that reloads the view redraws it. `renderView` calls `syncSend` and `renderNotices` on every draw | Met (form: D-01 to D-04) |
| FR-05 | design-7d400678: the §8.0 and §9.1 sentences are verbatim, the Status line reads `v1.16 to v1.21`, and row 1.21 is as specified. No other design text changed | Met (accuracy of the §9.1 sentence: F-01) |

### 3.2 Prompt Test Cases and Success Criteria

| Criterion | Evidence | Status |
|---|---|---|
| Q1 to Q6 pass | All pass at `a8b0c0b`. Each covers the scenario the prompt names. Q3 adds `item-…`, and Q4 adds proposal edit and approvals (D-05) | Met |
| M1 to M8 each fail their tests | All eight were re-run and killed with the failing sets of report §3.3 (§5.0) | Met |
| Smoke S1 and S2 pass | Report §3.4 only; not repeated | Not re-verified |
| No failures beyond the baseline; both checkers 0 errors | 1431 → 1441 passed, 0 failed; 0 errors in both checkers | Met |
| Diff touches only `deliverable.files` and the prompt move | §7.2 | Met |
| Branch pushed, not merged by the session; report §7.0 lists the branch, the starting commit and the commits | Report §7.0 lists `claude/nice-hopper-frt5lk`, `88ce779` and four commits. `a8b0c0b` is the report commit itself, which cannot name its own hash. The operator merged by fast-forward, which CLAUDE.md §4.0 permits because `main` had not moved | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Deviations

- **D-01 (`syncSend`, `||=` after the existing statements):** justified.
  - `test_webui_interaction.py` asserts the existing `send.disabled = …` and `modelSel.disabled = …` statements verbatim (lines 331, 435 and 440).
  - Extending those statements would have changed an existing assertion, which the prompt forbids.
  - `x ||= archived` after `x = A` gives `A || archived`, so the effect is identical. M8 shows that Q6 pins the added statements.
- **D-02 (`renderEvents` reads `isArchived()` itself):** justified.
  - `test_webui_layout_display.py:201` locates the call `renderEvents(v.events, Boolean(v.reply));` by its exact text.
  - Reading the same state inside the function gives the same result, because `state.view` is the view being drawn.
  - Keeping Copy needs a separate condition for message actions, and the code has one.
- **D-03 (an archived user message returns before `const buttons = …`):** justified.
  - `test_webui_approval_gaps.py:505` asserts that line verbatim.
  - An ordinary user message never had Copy: its actions are Edit and Delete, plus Regenerate when it is last. The early return therefore removes exactly the actions FR-04 removes. A review request keeps its Copy, and the assistant groups keep theirs, so "Copy stays" holds.
- **D-04 (`drawKey` unchanged):** justified. `drawKey` serialises `view: state.view`, which holds `session.archived`. A Restore reloads the view, so the key differs and the view is redrawn. Q6 asserts `view: state.view`.
- **D-05 (Q4 covers more than the scenario):** justified. It tests every request that FR-03 lists. The added unit check pins the helper and shows that `remove()` still works on an archived session.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own extract of `a8b0c0b`, and the full offline suite was run on it (1441 tests, 4 skipped).

| Mutation | Change applied | Failed tests | Required | Result |
|---|---|---|---|---|
| M1 | the no-netloc branch of `_log_url` removed | Q1 (2 cases), Q2 (`user:s3cret@127.0.0.1/v1`) | Q1 or Q2 | Killed |
| M2 | `head.rsplit("@", 1)[-1]` replaced by `head` | Q1 (2 cases), Q2 (`user:s3cret@127.0.0.1/v1`) | Q1 | Killed |
| M3 | `ID_PATTERN` back to `$` | Q3 | Q3 | Killed |
| M4 | `UUID_PATTERN` back to `$` | Q3 | Q3 | Killed |
| M5 | `_check_writable` not called in `_begin` | Q4/Q5 | Q4 | Killed |
| M6 | not called in `_act` | Q4/Q5 | Q4 | Killed |
| M7 | not called in `settings` | Q4/Q5 | Q4 | Killed |
| M8 | the four archived statements removed from `syncSend` | Q6 | Q6 | Killed |

- **Comparison with the report:** the failing sets and the pass counts (1438 or 1440 passed, 4 skipped) equal those in report §3.3. Only `test_webui_hardening_archived.py` tests failed in any copy.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Assessed Items

### 6.1 Writers of an Archived Session

Every public `ChatService` method was checked for a path that appends to a session file (`SessionStore.append`, `_append_line` through `update` or `replace_profile`, `proposals.decide`, `reviews.record_review`, `reviews.supersede`).

| Public method (route) | Appends to the session file | Refused for an archived session |
|---|---|---|
| `start` (POST messages), `regenerate` | the message; a settings event for a changed choice; the reply (`_run`) | Yes, `_begin` |
| `delete_event`, `edit`, `accept`, `edit_proposal`, `approve` | delete, edit and decision events; uuid link | Yes, `_act` |
| `reject` | the decision, then the reply | Yes, the first `_act` |
| `settings` | a settings event | Yes, direct call |
| `archive`, `remove` | archived true or null; file removal | No, by design (FR-03) |
| `open_item`, `open_new` | none to an existing file; `create` returns an existing entry, and only its index title may change | Not applicable |
| `open_review` (POST `/api/reviews`) | a review event (`record_review`); a supersede event for a changed open review | **No** |
| `view` (GET session; also `approve`'s fresh view) | a supersede event through `_supersede_changed`, for an open review that no longer stands | **No** |
| `change_profile` (POST `/api/chat/profiles` rename, delete) | a settings event in every session that uses the profile (`replace_profile`) | **No** |
| all others (`models`, `window`, `context_use`, `model_info`, `tool_list`, role and model writes, `list_*`) | none; they write `ai/config.yaml` or nothing | Not applicable |

- **Probe P-B (`open_review`):**
  - Setup: an item session `item-f0f0f0f1` was archived directly in the store, with the change stage of its item needing approval. This is the state after a closed item's session is archived and the item is then reopened.
  - POST `/api/reviews` returned 201 with `error: "The session is archived; restore it first"` and no reply.
  - One `review` event was appended. The session stayed archived, and the provider was not called.
  - The reviewed document was then edited, and GET `/api/chat/sessions/item-f0f0f0f1` returned 200. It appended one `supersede` event.
- **Probe P-C (`change_profile`):** an archived session used the project profile `Alpha`. Renaming the profile to `Alpha 2` returned 200 and appended `{"type": "settings", "profile": "Alpha 2", …}` to the archived session's file.
- **Reachability:**
  - `open_review` needs an archived session that is linked to a work item whose stage needs approval. `_check_removable` refuses to archive a session of an open item. The state therefore arises in two cases:
    - the item is reopened after archive;
    - `item_status` returned `None` at archive time, which `_check_removable` treats as "not open".

    The change's risk note recognises the first case only for a closed item. This path is rare.
  - `view`'s supersede needs an open review in the archived session. Archive refuses a session with an open review, so the review must come from the `open_review` path above.
  - `change_profile` is reached by any rename or delete of a profile that an archived session uses. Here the write keeps the archived session's profile reference valid, which is arguably the intended behaviour. Refusing the rename instead would block a project-wide action because of a hidden session.
- **Conclusion:**
  - The nine requests that FR-03 enumerates are refused, as specified. The prompt limited the check to `_begin`, `_act` and `settings`, and report §1.0 and O-01 disclosed the `open_review` gap.
  - FR-03's opening clause ("every request that writes to an archived session") is broader than its list. The design sentence added by FR-05 ("Requests that write to an archived session are refused with 409") is unqualified, and it is false for the three paths above.
  - The design sentence is on a line the change altered, so this is F-01.
  - Confidence is high: probe output and code reading.

### 6.2 Report O-02: Settings Drawer While Archived

- **Confirmed.** The drawer's Custom Parameters Save and tool round limit Save stay enabled while the session is archived (`chat-settings.js:211`, `:498`). Both post to `/api/chat/sessions/{id}/settings`, which now gives 409. `act` writes `e.message` into the drawer's error element, so the operator sees "The session is archived; restore it first". Nothing is written (Q4 `settings`).
- **Scope:** FR-04 lists the composer, the pickers and the message and card actions, not the drawer. Design §8.0 v1.21 says the same. This is therefore not an unmet criterion. It is a usability gap: an operator can edit values that cannot be saved.
- **Related:** the drawer's project-level profile Save, Rename and Delete also stay enabled. They are not session writes, but Rename and Delete append to the archived session through `replace_profile` (§6.1).
- **Recommended disposition:** optional. Disable the two session-scoped Save buttons while archived the next time `chat-settings.js` changes, or accept the 409 text as sufficient.

### 6.3 Report O-03: No Disabled Style for the Composer Text Area and Pickers

- **Confirmed by code reading:** `app.css` styles `input,select` (line 68) and `.composer textarea` (line 148) with an explicit colour and background. It has no `:disabled` rule for either. Its `:disabled` rules cover `button.b`, `.cprompt`, `.cdrawer input` and `.mact button.b.p` (lines 153, 169, 197).
- **Probe P-D (headless Chromium, computed style under `app.css`):**

| Control | Colour | Background | Opacity | Cursor |
|---|---|---|---|---|
| text area enabled / disabled | rgb(29, 29, 31) / same | white / same | 1 / 1 | text / default |
| select enabled / disabled | same / same | white / same | 1 / 0.7 | default / default |
| `button.b` enabled / disabled | same / same | white / same | 1 / 0.5 | pointer / default |

- **Result:**
  - A disabled text area cannot be told from an enabled one, except for the cursor.
  - A disabled select is dimmed to 0.7 by the Chromium user-agent style alone. Other engines, such as WebKit on the macOS target, were not checked.
  - Send is dimmed by `button.b:disabled`.
  - The archived notice gives the textual cue. FR-04 requires no visual style, and `app.css` was outside the prompt's files.
- **Recommended disposition:** a later change, or the trivial change exemption (P04.12) if the planner judges it to qualify, can add one `app.css` rule for `.composer textarea:disabled` and `.ctool select:disabled` with the existing `opacity:.65`. It needs no audit finding.

### 6.4 Report O-04: Stale Docstring in `test_webui_load_error_log.py`

- **Confirmed.** The module docstring still says that for `user:s3cret@127.0.0.1/v1` "the existing DEBUG line (_log_url, change-fede76db FR-05) holds the userinfo". At `a8b0c0b`, that DEBUG line reads `querying oMLX admin API: 127.0.0.1/admin/api/models` (Q2), so the statement is false.
- **Test correctness:** the test still passes and remains correct. It checks only the WARNING records for that input (`SCHEMELESS_USERINFO`), which is a weaker check than now possible but not wrong.
- **Recommended disposition:** amend the docstring paragraph to say that the input was limited to WARNING records before change-dc05ba17. Optionally, also remove the exception so that all records are checked. A docstring edit in `tests/` is outside the CLAUDE.md §5.0 source paths (`ai/engine/`, `ai/webui/`, `bin/`). Removing the exception changes an assertion and needs the planner's decision.

### 6.5 Report Observations O-05 and O-06

- **O-05 (`||=`, ES2021):** agreed. Every engine that runs the ES modules and the other syntax already in `chat.js` supports logical assignment. No action is needed.
- **O-06 (Refresh models enabled while archived):** agreed. It writes no session file. No action is needed.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Commit | Suite | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `88ce779` | 1431 passed, 4 skipped, 0 failed | not re-run (report: 0 errors, 4 warnings) | not re-run (report: 0 errors) |
| `a8b0c0b` | 1441 passed, 4 skipped, 0 failed | 0 errors, 4 warnings | 0 errors, 0 warnings |

- **Counts:** both match report §3.1. The 10 added tests are Q1 (4 cases), Q2 (2 cases), Q3, Q4/Q5, the Q4 unit check and Q6. The 4 linter warnings are the pre-existing `[yaml]` and `[links]` warnings in three design documents that report §4.0 names.

### 7.2 Commit Scope

`git diff --name-status -M 88ce779 a8b0c0b` lists the following:

- `providers.py`, `runner.py`, `sessions.py`, `chat.js` and design-7d400678 (M);
- `tests/webui/test_webui_hardening_archived.py` and the report (A);
- the prompt move (R100).

These are the files in `deliverable.files` and the prompt move.

| Commit | Files | Matches its message |
|---|---|---|
| `986d139` fix(core) | `providers.py` | Yes (FR-01) |
| `87f21e5` fix(webui) | `runner.py`, `sessions.py`, `chat.js` | Yes (FR-02 to FR-04) |
| `3a8bd22` test(webui) | `test_webui_hardening_archived.py` | Yes |
| `ff3fa0e` docs(dev) | design-7d400678 | Yes (FR-05) |
| `a8b0c0b` docs(dev) | report added, prompt moved | Yes |

The commit types and their order follow `deliverable.format_requirements`. Each changed file's module docstring or header comment carries a change-dc05ba17 paragraph, and the changed lines name change-dc05ba17 and the FR id.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

### F-01 (low): design §9.1 states that every write to an archived session is refused, but three paths still append

- **Class:** defect introduced on a line the change altered (FR-05 §9.1 sentence), together with incomplete coverage of FR-03's opening clause. Low, design and behaviour mismatch, not security-relevant: every path concerned is an authenticated operator action or a system consistency write, and none discloses data.
- **Evidence:** §6.1, probes P-B and P-C.
  - `open_review` appends a review event to an archived session and returns 201.
  - `view` then appends a supersede event.
  - `change_profile` rename and delete append a settings event.

  Design §9.1 v1.21 says: "Requests that write to an archived session are refused with 409."
- **Impact:**
  - An archived session can change without being restored. This contradicts the change's stated benefit ("archived sessions do not change").
  - A review opened in an archived session is shown without actions until the session is restored. The operator receives only the `error` text of the 201 response.
  - Code paths of the listed requests are unaffected.
- **Confidence:** high. The design text is quoted, and the probes were run.
- **Recommended action (planner decision):**
  - (a) `open_review`: call `_check_writable` on the opened session before `record_review`, and refuse with 409. The operator then restores and retries. This also closes the `view` supersede path, because no open review can then enter an archived session.
  - (b) `change_profile`: keep the write as a deliberate exception, because it keeps the profile reference valid.
  - (c) Qualify the design §9.1 sentence, for example: "Requests that write to an archived session are refused with 409, except archive, restore and permanent delete and a rename or delete of its profile (change-dc05ba17)."

  Option (c) alone is a document-only amendment (P04.1 exception). Option (a) changes `runner.py` and needs a triple. Per P02.11 (other low), record F-01 in `dev/task.md` as deferred if it is not done at once.

No unmet acceptance criterion and no regression was found.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (security-relevant residual, pre-existing, reduced by this change):** `_log_url` still returns a credential in four cases, each confirmed by probe P-A:
  - userinfo with an unencoded `/`: `user:pa/ss@127.0.0.1/v1` gives `user:pa/ss@127.0.0.1/v1`;
  - userinfo with an unencoded `?`: `user:pa?ss@…` gives `user:pa`;
  - userinfo with an unencoded `#`: `user:pa#ss@…` gives `user:pa`;
  - a scheme with a single `/`: `http:/user:s3cret@127.0.0.1/v1` is returned unchanged.

  Both live queries then log these strings at DEBUG. The WARNING lines hold only `URLError`. Such a base_url is not valid under RFC 3986 §3.2.1, and urllib cannot open it, so no working configuration has this form. The output follows FR-01's specified algorithm exactly, and before the change these inputs logged the whole URL, so this is no finding under P02.10.1.

  Because `dev/README.md` §7.0 holds security-relevant items to a release gate, the planner should record an explicit disposition: accept it, or harden it. A minimal hardening returns `'<url>'` in the no-netloc branch whenever the string contains `@`.
- **O-02:** report O-01 is confirmed and widened to `view` and `change_profile`. It is raised as F-01 (§6.1).
- **O-03:** report O-02 is confirmed. The drawer's session saves are refused with a readable 409, and nothing is written (§6.2).
- **O-04:** report O-03 is confirmed. The disabled text area is indistinguishable, and Chromium dims a disabled select to 0.7 (§6.3).
- **O-05:** report O-04 is confirmed. The docstring is stale and the test is correct (§6.4).
- **O-06:** the smoke S1 and S2 was not repeated. Its results rest on report §3.4.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-dc05ba17"
  title: "Verification audit — change-dc05ba17 log URL for every base_url form, strict id patterns, archived sessions read-only"
  date: "2026-12-18"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/providers.py, ai/webui/src/chat/sessions.py, ai/webui/src/chat/runner.py, ai/webui/static/chat.js, tests/webui/test_webui_hardening_archived.py, design-7d400678 v1.21 (88ce779..a8b0c0b, fast-forward to main; change-dc05ba17)"
  criteria:
    - "change-dc05ba17 rational.requirements FR-01 to FR-05; prompt-dc05ba17 precisions, constraints, Q1 to Q6, M1 to M8 and success criteria"
    - "deviations D-01 to D-05"
    - "mutations M1 to M8 re-run on the full suite"
    - "regressions: full suite at 88ce779 and a8b0c0b; linter.py dev and protocol_checker.py dev at a8b0c0b"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "requested: every public ChatService method that appends to a session file refused for an archived session (report §1.0, O-01); report observations O-02, O-03, O-04"
  exclusions:
    - "Smoke S1 and S2 (not repeated)"
    - "Lines the change did not alter (observations only)"
    - "Operator live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01: design-7d400678 §9.1 says requests that write to an archived session are refused with 409; open_review, view (supersede) and change_profile (rename, delete) still append to an archived session's file"
  info: []

observations:
  - "O-01: security-relevant residual, pre-existing and reduced: _log_url keeps a credential for userinfo with unencoded '/', '?' or '#' and for 'scheme:/' (DEBUG only; such a base_url cannot be opened)"
  - "O-02: report O-01 confirmed and widened; raised as F-01"
  - "O-03: report O-02 confirmed; drawer session saves refused with a readable 409, nothing written"
  - "O-04: report O-03 confirmed; disabled text area indistinguishable, disabled select dimmed to 0.7 by Chromium only"
  - "O-05: report O-04 confirmed; docstring stale, test correct"
  - "O-06: smoke S1 and S2 not repeated"

metrics:
  items_audited: 33
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Close change-dc05ba17 after the operator live check"
  - "F-01: refuse open_review for an archived session (triple), keep the profile rename write as an exception, and qualify design §9.1; or record F-01 in dev/task.md as deferred (P02.11, other low)"
  - "O-01: record an explicit disposition of the security-relevant _log_url residual before release"
  - "O-03, O-04, O-05: optional follow-ups (drawer saves, app.css disabled rule, test docstring)"

traceability:
  design_refs:
    - "design-7d400678 v1.21 §8.0, §9.1"
  issue_refs:
    - "issue-dc05ba17"
  related_audits:
    - { audit_ref: "audit-e7d4d183", relationship: "source of FR-01 (O-01)" }
    - { audit_ref: "audit-d94195f2", relationship: "source of FR-02 to FR-05 (O-02, O-03)" }

notes: "Suite offline on Linux (Python 3.13.18, venv from the requirements files): 88ce779 1431 passed, 4 skipped; a8b0c0b 1441 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors at a8b0c0b. M1 to M8 killed with the report's failing sets. Probes P-A to P-D not committed."

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial verification audit of change-dc05ba17"]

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
  - Record this audit in `dev/task.md` against the change-dc05ba17 entry (row `7d400678`, R-07, and the audit-e7d4d183 O-01 chain).
  - F-01: decide among options (a) to (c), or record F-01 as `Deferred`.
  - O-01: record a disposition of the `_log_url` residual for malformed base_url forms. It is security-relevant under `dev/README.md` §7.0, so an open item would block a release.
  - O-03 to O-05: optional; record them only if an action is wanted.
- **Operator check (solax-modbus), with the combined live check:**
  - archive a session and open it from the Archived list: the composer, Send and both pickers are disabled, the notice is shown, and only Copy remains among the message actions;
  - Restore from the header: everything is enabled again, and a message is sent and answered;
  - with a scheme-less base_url holding a test credential, the DEBUG log shows no credential.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial verification audit of change-dc05ba17 |

---

Copyright (c) 2026 William Watson. MIT License.
