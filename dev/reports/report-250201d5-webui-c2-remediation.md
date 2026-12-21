# Implementation Report: Web GUI C2 Remediation (report-250201d5)

Created: 2026 December 21

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

This report records the implementation of prompt-250201d5 (change-250201d5, the remediation round of change-9d647a8e for audit-9d647a8e F-01, F-02 and O-01). The three requirements were done in the prompt's order, each with its own commit:

1. FR-02: `tools.guide_files` lists a guide only when it is a `.md` regular file, not a symlink, and its resolved path lies inside the resolved guide folder. A linked guide folder is still searched. Skipped entries are not listed, `GET /api/help/guide` answers 404 and `read_guide` reports them unknown.
2. FR-01: `GET /api/items/activity?uuid=` adds `test_line` (`status.test_line`, imported only). The chat fetches it once per session load for each distinct valid uuid of a review with `review.engine` set. The review card shows the line below the engine line in every review state, or `Tests: not available (<message>)` when the fetch fails.
3. FR-03: `chat.js` `openItem(x, focus)` opens an existing session when `x` is a session id (`project`, `item-<8 hex>`, `new-<8 hex>`) and sends `focus.send` in it. `api.openSession` in `app.js` passes the id on unchanged.

The final offline suite has no failures (1623 passed, 2 skipped; baseline 1613 passed, 2 skipped). Mutations N1, N3 and N4 (run on 9fe319a) were caught by their R tests; N2 survived, as the prompt anticipated (§3.3). Smoke tests S1 to S3 passed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/tools.py` | `guide_files`: symlink, regular-file and resolved-containment checks (FR-02) |
| `ai/webui/src/plugins/items/routes.py` | `/activity` adds `test_line` from `status.test_line` (FR-01) |
| `ai/webui/static/chat.js` | `UUID_RE`, `state.testLines`, `loadTestLines`, the test line in `reviewCard`, `testLines` in `drawKey`, reset in `openSession` (FR-01); `SESSION_RE`, the session-id branch in `openItem`, `openExisting` (FR-03) |
| `ai/webui/static/app.js` | Header and `api.openSession` comments only (FR-03; see D-01) |
| `tests/webui/test_webui_c2_remediation.py` | New: R1 to R7, with a node harness that runs `chat.js` against a stub DOM |
| `dev/reports/report-250201d5-webui-c2-remediation.md` | This report |
| `dev/prompt/prompt-250201d5-webui-c2-remediation.md` | Moved to `dev/prompt/closed/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Baseline and Final

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Commit | Result |
|---|---|---|
| Baseline | ea4b4f3 (starting commit) | 1613 passed, 2 skipped |
| Final | the report commit (including the D-02 refinement) | 1623 passed, 2 skipped |

The ten new tests account for the difference. No existing test was changed.

### 3.2 R1 to R7

All tests are in `tests/webui/test_webui_c2_remediation.py`. The node tests load `chat.js` with its imports redirected to stub `busy.js` and `chat-settings.js` modules and a stub DOM. They also use stub `get` and `post` functions that record requests.

| Id | Test | Result |
|---|---|---|
| R1 | `test_r1_guide_files_skip_links`, `test_r1_guide_route_and_read_guide_refuse_links`. `ai/webui/doc/` holds a regular guide and links to a file outside the project, to a project file, to a guide of the same folder and to a folder; `ai/engine/doc/` is itself a link to a real folder. | Pass: only `guide-real.md` and the linked folder's guide are listed; each link gets a 404 from the route, `HelpError` 404 from `help.read_guide` and "unknown guide" from `read_guide` |
| R2 | `test_r2_activity_route_has_test_line` | Pass: `Tests: 5 passed, 1 failed (2026-12-20)` with a run and `Tests: none recorded` without one, equal to `status.test_line` |
| R3, R4 | `test_r3_r4_review_card_test_line`. Five reviews: two of B2 with an engine result (open, approved), one of A1 (superseded, fetch fails), one with documents and no engine, one with an engine result and uuid `XYZ`. | Pass: two activity requests (A1, B2); the line follows the engine line on the open and the approved card; `Tests: not available (activity of aaaaaaa1 failed)` on A1; no line on the card with documents or on the card with the invalid uuid |
| R5 | `test_r5_open_session_by_id`: the `api.openSession` method taken from `app.js`, bound to the harness chat | Pass: `item-1a2b3c4d` and `new-5e6f7a8b` open without a POST to create a session and resolve to `{id}` (not listed) and to the list entry with its title (listed); `x` is sent to `/api/chat/sessions/new-5e6f7a8b/messages`; `project` loads the Project session; `new` posts `{kind: new}`; `1a2b3c4d` posts `{kind: item}` and opens `item-1a2b3c4d` |
| R6 | `test_r6_invalid_session_ids_keep_existing_paths`, `test_r6_session_pattern_matches_sessions_id_pattern` | Pass: `item-XYZ`, `new-` and `../x` take the work item path (POST `{kind: item}`) as before; `SESSION_RE` equals `sessions.ID_PATTERN` apart from `$` and `\Z` |
| R7 | `test_r7_init_chat_returns_open_item_only`, `test_r7_no_inner_html_inline_style_or_script` (`chat.js`, `app.js`) | Pass: `Object.keys(initChat(...))` is `["openItem"]`; none of the banned constructs of the H14 list appear |

### 3.3 Mutations

Each mutation was made in its own copy of the repository, and the full offline suite was run there. No mutation was committed.

| Id | Mutation | Result |
|---|---|---|
| N1 | `entry.is_symlink()` check removed | Caught: both R1 tests fail (`alias.md`, a link to a guide of the same folder, is listed); 2 failed, 1621 passed |
| N2 | Containment check removed, `is_symlink` kept | Survived: 1623 passed. Once symlink entries are skipped, every remaining entry is a direct child of the folder and resolves inside its resolved path. The linked-folder case of R1 passes with or without the check. The check is defence in depth (see O-01). |
| N3 | Test line not appended in `reviewCard` | Caught: R3/R4 fails; 1 failed, 1622 passed |
| N4 | Session-id branch removed from `openItem` | Caught: R5 fails (`item-1a2b3c4d` posts `{kind: item, uuid: item-1a2b3c4d}`); 1 failed, 1622 passed |

### 3.4 Smoke

The smoke tests ran in headless Chromium against the fixture project of `tests/webui/test_webui_approvals.py` (`build`, `make_app` with `StubProvider`). The project was seeded with an ended SHIP run of bbbbbbb2, a test run record of bbbbbbb2 (5 passed, 1 failed, 2026-12-20), and an open accept review of bbbbbbb2 opened through `POST /api/reviews`. It also has `ai/webui/doc/guide-smoke-real.md` and a symlink `guide-smoke-link.md` to a file outside the project. S2 reaches the shell api from the page through a test-only route that adds `window.__aigoApi = api` to the served `app.js`.

| Id | Steps | Result |
|---|---|---|
| S1 | Open `item-bbbbbbb2`; open `item-aaaaaaa1`, whose session holds an accept review event of aaaaaaa1 (D-03) | Pass: the open review r-0251163b (and the earlier superseded one) show `Engine: ship · rc 0` then `Tests: 5 passed, 1 failed (2026-12-20)`; the aaaaaaa1 card shows `Tests: none recorded` |
| S2 | `window.__aigoApi.openSession('new-d26d19e6', {send: 'smoke text S2'})`; `new-d26d19e6` was created beforehand | Pass: resolves to `{id: 'new-d26d19e6'}` (the smoke ran before the D-02 refinement, which R5 covers); that session is shown with the operator message and the stub reply; the session list still has one new session (none created) |
| S3 | Help screen | Pass: `guide-smoke-real.md` listed, `guide-smoke-link.md` absent |

There were no console errors. Screenshots were not committed.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same: three missing `metadata.schema_type` in design documents, one anchor in design-eb782f83) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

| Id | Deviation | Reason |
|---|---|---|
| D-01 | `app.js` `api.openSession` code is unchanged; only its comments name change-250201d5 FR-03. | The existing test `test_h11_app_exposes_open_session` asserts the exact line `chat.openItem(id === 'project' ? null : id, focus)`. Session ids other than `project` already reach `chat.openItem` unchanged, so the session-id branch lives in `openItem`, as the prompt's FR-03 text for `chat.js` describes. Changing the line would have broken an existing assertion. |
| D-02 | `openItem` with a session id resolves to the session's entry of the session list (`{id, title, ...}`), or to `{id}` when the session is not listed, rather than the create response that the other paths return. | An existing session has no create response. The list entry carries `id` and `title`, which is what the callers read (the Tests screen reads `title`), without an extra request. |
| D-03 | S1's second item (aaaaaaa1) cannot reach the accept stage in the fixture (`POST /api/reviews` answers 400: the stage does not need approval). Its session was given a copy of bbbbbbb2's accept review event with uuid aaaaaaa1, which the server shows as superseded. | This is the only way to show a card of another item with no test run. The line is required in every review state, so the superseded state does not weaken the check. |
| D-04 | `state.testLines` is reset when another session is opened, and a response that arrives after a session switch is dropped. | This keeps the map to the lines of the open session's loads, so lines from a previous session are not part of the drawn data. |
| D-05 | An activity response without a string `test_line` shows `Tests: not available (no test line)`. | This guards against an older server; it is not reached with this change's route. |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- O-01: The FR-02 containment check cannot reject an entry once symlinks are skipped, because a non-link direct child always resolves inside the resolved folder (N2 survived). It remains as defence in depth, as FR-02 requires.
- O-02: `loadSession` runs on each relevant state event, so the chat sends one activity request per acceptance item per load. This is acceptable for the expected one or two acceptance reviews per session; a cache keyed on a test-run event would reduce it.
- O-03: Invalid ids such as `item-XYZ` or `../x` passed to `api.openSession` still take the work item path, and the server refuses them with 400 (existing behaviour, R6).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch: `claude/funny-fermat-dmwvm6`. Starting commit: `ea4b4f3` (origin/main, "docs(dev): change-250201d5 remediation triple, approved").

| Step | Commit | Message |
|---|---|---|
| FR-02 | 0f5fac3 | fix(webui): guide discovery skips symlinks and entries outside the folder |
| FR-01 | 12d5ac0 | fix(webui): acceptance review card states the latest test run |
| FR-03 | 9fe319a | feat(webui): api.openSession opens an existing session by its id |
| FR-03 (D-02), report | (this commit) | docs(dev): report-250201d5; prompt-250201d5 closed; openSession resolves to the list entry |

Nothing was merged; no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial report: FR-01 to FR-03 done; R1 to R7, N1 to N4 and S1 to S3 recorded |

---

Copyright (c) 2026 William Watson. MIT License.
