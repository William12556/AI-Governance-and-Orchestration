# Verification Audit — RC1 Batch C2: Help and Tips, Guides, Overwatch Removal, Screen Parity (change-9d647a8e)

Created: 2026 December 21

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Report Deviations](#40-report-deviations)
- [5.0 Security](#50-security)
- [6.0 Overwatch Removal and Propagation](#60-overwatch-removal-and-propagation)
- [7.0 FR-15-08 Test Line](#70-fr-15-08-test-line)
- [8.0 Guides](#80-guides)
- [9.0 Mutations, Suite and Checkers](#90-mutations-suite-and-checkers)
- [10.0 Findings](#100-findings)
- [11.0 Observations](#110-observations)
- [12.0 T08 Record](#120-t08-record)
- [13.0 Stop Condition and Recommendation](#130-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-9d647a8e (RC1 batch C2): help texts, tips and the Help screen; the web GUI and testing guides; removal of Overwatch; parity of Dashboard, Work items and Documents; work item activity; `api.openSession`; manifest gate columns.
  - Claims audited: change-9d647a8e v1.1, prompt-9d647a8e (closed), report-9d647a8e v1.0. The code was read and run.
- **State audited:** the request named `origin/main` after the merge of `claude/admiring-albattani-tr883x`. At audit time `origin/main` (`f2a5e93`) did not contain the branch (`cd13666`). With the operator's agreement, this audit covers a local trial merge `git merge --no-ff origin/claude/admiring-albattani-tr883x` into `f2a5e93` (`3bf6569`, not pushed). The merge was clean. `main` gained only `dev/` documents since the branch base `3fddff6`, so the code and tests audited equal the branch tip.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than this audit.
- **Verdict:**
  - FR-01, FR-03, FR-04, FR-05, FR-06, FR-08, FR-09 met; FR-02 and FR-07 partly met (§3.0).
  - Report §5.0: 12 of 16 items accepted; items 3, 7, 13 and 15 lead to findings (§4.0).
  - Mutations M1 to M8 each killed, each in its own copy with the full offline suite; the control copy passes (§9.0).
  - Suite at `3bf6569`: 1613 passed, 2 skipped, 0 failed. `linter.py dev` 0 errors, 4 warnings; `protocol_checker.py dev` 0 errors, 0 warnings.
- **Findings:** 1 medium, 4 low (1 security-relevant), 3 info (1 security-relevant), §10.0.
  - **F-01 (medium):** the latest test result is not on the chat's acceptance review card; FR-15-08 is not met.
  - **F-02 (low, security-relevant):** the help routes serve the target of a symlinked guide, including a file outside the project.
- **Stop condition (P02.11): not met.** F-01 is medium and F-02 is security-relevant; both fall in the remediation round of dev/README.md §7.1 rule 3 (§13.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.1; change-9d647a8e v1.1; prompt-9d647a8e (closed); report-9d647a8e v1.0; requirements-7d400678 FR-06-04, FR-07-05, FR-14, FR-15-08, FR-17, DEP-08 to DEP-11; design-7d400678 v1.26 §7.4, §7.6, §7.9, §7.11, §7.12, §7.13, §10.3, §14.1, §14.2; prompt-af917615 (the parallel batch B1) for the shared touch points.
- **Code read:** `services/help.py`, `plugins/help/` (routes, plugin.yaml, screen.js), `help-catalogue.yaml`, `chat/tools.py` (`guide_files`, `read_guide`), `static/app.js` and `chat.js` (diffs), `services/items.py` (`item_activity`, `_audits`), `services/status.py` (`test_line`, `with_test_lines`), the items, dashboard, engine, tests and logs plugin diffs, `core/manifest.py` (`_load_help`, `known_statuses`), `security.py`, `bin/propagate.sh`, `bin/release.sh`, `bin/migrate-layout.sh`, both guides, and every changed or new test.
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, mcp 1.30.0, git 2.43.0, Node 22.23.5, rsync 3.2.8 (installed for §6.0); offline.
- **Runs:**
  - Full suite `python3 -m pytest tests/engine tests/webui tests/core -q` at `3bf6569`.
  - Both checkers on `dev/` at `3bf6569`.
  - Mutations M1 to M8 and a control C0, each in its own copy of the tracked files of `3bf6569` (`git archive`), full suite per copy, three copies at a time.
- **Probes (scratch, not committed):**
  - **Q-1:** help routes through `server.create_app` with 14 guide names (encoded, traversal, NUL, case, trailing characters, duplicate parameter) and three symlinks in `ai/webui/doc/` (to a file outside the project, to a file inside it, to a folder).
  - **Q-2:** `/api/items/activity` with 9 uuid forms, without cookie, and with a foreign Origin on GET.
  - **Q-3:** `renderMarkdown` of the Help screen in Node with a stub DOM, fed raw HTML, script blocks and 13 link schemes and encodings.
  - **Q-4:** `bin/propagate.sh --yes` on two downstream copies of `3fddff6`'s `ai/` (git repositories) holding `ai/webui/src/overwatch.py` (identical, and locally modified) and `ai/dashboard-alerts.md`.
  - **Q-5:** GFM slug resolution of every link in both guides; `rg --hidden --no-ignore` for Overwatch mentions.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `manifest.yaml` `help:` with stages, statuses, documents; `_load_help` refuses unknown sections and keys and empty texts (H3; M2 killed); `help-catalogue.yaml` validated by `load_catalogue`; `GET /api/help/` returns `{manifest, gui, guides, paths}`; `GET /api/help/guide?name=` 404 for any name outside the discovered list (Q-1; M3 killed). DEP-10 "keywords" has no section: the task-register keywords are statuses and are valid `help.statuses` keys once B1 adds `task_register` (O-06) | Met |
| FR-02 | `app.js` fills `title` from the catalogue (data-tip, then derived ids), switch `tips` in `localStorage` within try/catch, default on; help button `?` in each screen's h1 opens Help at the screen's anchor (S4). Stage help is used for the Dashboard pipeline and the details' stage names, status help for the Documents status chip. Stage chips in the Work items list, the details' state chips and the engine state chips carry no tip (F-04) | Partly met |
| FR-03 | Plugin help (id help, order 110); guide list, renderer, search, tips switch, Ask the planner through `api.openSession('project', {send})`; `guide_files` includes `ai/webui/doc/` (H6; M5 killed); `read_guide` description directs help answers to the guides. Symlinked guides are served (F-02) | Met (F-02) |
| FR-04 | Both guides exist with the required sections; H7, H8 pass; all links resolve (§8.0) | Met |
| FR-05 | Module and tests deleted; no import, route or start-up (H1; M1 killed); `dashboard-alerts.md` undeclared in `propagate.sh`, `release.sh` and governance P10.6; governance 12.19 and manifest `model.version` 12.19; downstream behaviour per §6.0. Historic version rows rewritten (F-03); `.gitignore` still names the monitor (F-06) | Met (F-03, F-06) |
| FR-06 | Parity elements implemented where data exists; omissions listed in report §5.0 item 16 with reasons. Visual parity is left to the combined live check (V-10) | Met, subject to V-10 |
| FR-07 | `item_activity` and `/api/items/activity` (H9; M6 killed); details list runs, audits, test runs. Engine run links do not select the run (F-05). The test line is on the Dashboard's review entry, not on the review card (F-01) | Partly met |
| FR-08 | `api.openSession(id, focus)` for 'project', 'new' and a uuid; Tests and Logs use it (H11). Session ids are not accepted, which the B1 prompt relies on (O-01) | Met (O-01) |
| FR-09 | `loop_gates` in `GET /api/engine/`; `gateColumns` manifest order, then log-only gates (H12; M8 killed); plugins README help row | Met |
| Success criteria | H1 to H14 pass; M1 to M8 killed; suite and checkers clean at `3bf6569`; `git diff 3fddff6 cd13666` touches only `deliverable.files`, the report and the prompt move | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Report Deviations

| Item | Subject | Assessment |
|---|---|---|
| 1 | Downstream `ai/dashboard-alerts.md` relocated to `ai-local/` | **Accept.** Contrary to the prompt's "left untouched" (FR-05, H1), but in line with DEP-11 ("Downstream copies are relocated by propagation, which never deletes"). Content is kept (Q-4, §6.0) |
| 2 | `model.version` 12.19 | **Accept.** It tracks governance.md; a propagated copy shows 12.19 in both (Q-4) |
| 3 | Historic version-history rows reworded | **Finding F-03** |
| 4 | Unknown `documents` and `statuses` help keys dropped without a `documents:` block | **Accept.** Keeps a manifest without `documents:` loadable (change-b82c3087 FR-02); stage keys are always validated |
| 5 | Tip ids derived in `app.js` for screens that could not be edited | **Accept.** Chips are not covered (F-04) |
| 6 | Routes `/api/help/`, `{name, text}`, `paths` | **Accept.** `/api/help` without the slash is 404, as for `/api/dashboard` (Q-1) |
| 7 | GET with a foreign Origin is not refused | **Finding F-07** (info, pre-existing) |
| 8 | `'new'` through `chat.openItem('new')` | **Accept** |
| 9 | Tests and Logs now open the session in the chat region | **Accept** (O-05) |
| 10 | `plugins/README.md` without a version row | **Accept** for the parallel-merge reason; the row is due at hardening |
| 11 | Catalogue entries of B1 and B2 screens added by those batches | **Accept**, but no batch is assigned the work (O-02) |
| 12 | Commit `04b6146` with a failing test, fixed by `7ff986a` | **Accept**; the final state passes |
| 13 | Engine run link without run selection; test run link with `{uuid, run}`, of which only uuid is read | **Finding F-05** |
| 14 | `GET /api/items/stages` and the Git card's branch from `/api/git/` | **Accept** |
| 15 | Test line on the Dashboard entry only | **Finding F-01** |
| 16 | Parity elements left out | **Accept.** Each omission has no data source or would need a scope this batch lacks; the combined live check (V-10) confirms the rest |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Security

### 5.1 Help Routes (Q-1)

- **Names:** `read_guide` looks the name up in the discovered dict; no path is built from the request. Each of `../secret.md`, `%2e%2e%2fguide-a.md`, `guide-a.md%00.txt`, `guide-a.md%2F`, `%2Fetc%2Fpasswd`, `ai%2Fwebui%2Fdoc%2Fguide-a.md`, `GUIDE-A.MD`, `guide-a.md ` and the double-encoded `%252e%252e%252fx` gives 404. A second `name` parameter is ignored (the first wins). A symlink to a folder is not listed (`is_file()` is false).
- **Symlinked guide (F-02):** `guide_files` keeps any entry for which `Path.is_file()` is true, which follows symlinks. A link `ai/webui/doc/linked-out.md` to a file outside the project is listed in `GET /api/help/` and `GET /api/help/guide?name=linked-out.md` returns its content (200); a link to a file inside the project elsewhere (`ai/config-secret.md`) likewise. This contradicts the prompt's constraint "no file outside the guide folders is served by the help routes".
  - The same lookup feeds the planner's `read_guide` tool, which predates this change; there the content goes to the planner's provider.
  - **Reachability:** a symlink must exist in `ai/governance/<model>/doc/`, `ai/engine/doc/` or `ai/webui/doc/`. These are framework-owned; propagation relocates an unknown entry there to `ai-local/`, but a link committed downstream between propagations, or created by any local process, is served. The routes need the session cookie.
  - **Severity: low, security-relevant.**
- **Middleware:** both routes are under the security middleware: no cookie 401, foreign Host 403, POST without token or with a foreign Origin 403 (H13).

### 5.2 Markdown Renderer (Q-3)

- The renderer creates only `h2`–`h6`, `p`, `ul`, `ol`, `li`, `table`, `tr`, `th`, `td`, `pre`, `code`, `strong`, `hr` and text nodes; text is set by `textContent` or `createTextNode`. Raw `<script>`, `<img onerror>`, `<a href="javascript:">` and HTML in table cells and code blocks stay text. No attribute is set from the document except `id` (`g-` plus the slug), `dataset.anchor`, and for links `href`.
- Links: only `href` matching `^https?://` (case-insensitive) becomes an `<a>` with `target=_blank` and `rel="noopener noreferrer"`, assigned as a property. `javascript:`, `JAVASCRIPT:`, `data:`, `vbscript:`, `//host`, `http:javascript:`, `%6Aavascript:` and `java&#115;cript:` are not http(s) URLs; they become a `<span>` with the href as its `title` (set by property), or a button that opens a discovered guide when the last path segment names one. No `javascript:` or `data:` link can be created.
- The anchor lookup uses `CSS.escape`. **Result: no finding.**

### 5.3 Tips

- `applyTips` writes catalogue and manifest text only to `node.title`; the Help screen writes all text with `textContent`. A repository-wide search finds no `innerHTML`, `outerHTML`, `insertAdjacentHTML`, `eval` or inline style in `ai/webui/static/` or the plugins (H14). **No finding.**

### 5.4 Work Item Activity (Q-2)

- `/api/items/activity` accepts only `re.fullmatch(r"[0-9a-f]{8}", uuid)`: upper case, 7 or 9 digits, `../`, a trailing newline, an embedded `/` and an empty value give 400; `%61aaaaaaa` decodes to a valid uuid (200).
- `item_activity` reads `engine_control.runs` (engine logs in the state folder and `loop.log_archive_dir`), `services/tests.runs` (records in `<state_dir>/tests/`) and the names of `ai/workspace/audit/` and `closed/`. It reads no audit content and builds no path from the uuid. The state folder and the log archive come from `ai/config.yaml`, as for the Engine and Tests screens before this change; the containment of a configured archive outside the project is audit-6a770fc6 F-01, not this change.
- Matching is by substring (`uuid in task`, `uuid in file name`); a run or report whose name contains the 8 digits inside a longer token is listed under that item (F-08, info).

### 5.5 GET With a Foreign Origin (report item 7)

- `security.py` checks the token header and Origin only for methods other than GET and HEAD (design §6.0 v1.2). Q-2: GET `/api/items/activity` and `/api/help/` with `Origin: http://evil.example` and the cookie give 200.
- **Pre-existing:** unchanged since change-12dc7ae4; the new routes follow it.
- **Exposure:** a cross-site page gets no cookie (`SameSite=Strict`), a DNS-rebinding page fails the Host check, and no response carries CORS headers, so a foreign page cannot read the response. A same-site page on another localhost port sends the cookie but cannot read the response either. The GET routes have no side effects.
- **Severity: info, security-relevant, pre-existing (F-07).** The prompt's H13 expectation (refusal of a foreign Origin on every route) did not match design §6.0.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Overwatch Removal and Propagation

### 6.1 Downstream Run (Q-4)

Each downstream copy held `3fddff6`'s `ai/` as a committed git repository, `ai/dashboard-alerts.md` (uncommitted, content `# alerts / local note`) and `ai/webui/src/overwatch.py`. `bin/propagate.sh --yes` from the trial merge returned 0 for both.

| Downstream file | Identical copy | Locally modified copy |
|---|---|---|
| `ai/webui/src/overwatch.py` | moved to `ai-local/webui/src/overwatch.py`, label **retired framework file** | moved, label **project content**; the local edit is kept |
| `ai/dashboard-alerts.md` | moved to `ai-local/dashboard-alerts.md`, label **project content**; content kept | the same |
| `ai/webui/src/plugins/README.md`, `ai/webui/static/app.css` | copied as **local modification** (O-04) | the same |
| `ai/governance/software-engineering/manifest.yaml` | `model.version` 12.19 | 12.19 |

- Nothing was deleted; the labels follow the documented rules. A locally modified retired module is not a framework version and is correctly called project content.
- A first run without `rsync` installed relocated the files, then stopped with exit 4 and the documented message; this is the script's existing behaviour, not a defect of the change.
- Not reached by propagation: `overwatch.html` at the downstream project root and downstream `.gitignore` entries (FR-14-03 names the generated `overwatch.html`). No guide tells the operator to delete them (O-03).

### 6.2 Governance and Mentions

- governance.md: P10.6 declared files, the layout tree and the `.gitignore` template drop `dashboard-alerts.md`; row 12.19 states the relocation. `manifest.yaml` `model.version` 12.19.
- `rg -i --hidden --no-ignore overwatch` outside `dev/` and `.git/`: `tests/engine/test_overwatch_removed.py` and **`.gitignore`** (lines 72–73: `overwatch.html`, `ai/dashboard-alerts.md`). The report's `rg` (which skips hidden files) missed `.gitignore`; report §6.0 lists it as an observation but §4.0 states that no other file mentions the monitor (F-06).
- Eleven historic version-history rows in six documents were reworded to drop the name, governance.md rows 11.0 and 12.5 included (F-03).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 FR-15-08 Test Line

- **Requirement:** FR-15-08 "The acceptance review card states the latest test result (FR-07-05)". FR-07-05: acceptance "goes through the same review card", the card opened by Review and approve in the item's planner session, on which Approve is the only approval path (design §7.4).
- **Implementation:** `status.with_test_lines` adds `tests` to the Dashboard's Waiting for you review entries of an acceptance stage; the Dashboard renders "Tests: n passed, m failed (date)". The chat review card is unchanged (report §5.0 item 15).
- **Cause:** prompt-9d647a8e restricted `chat/` to `tools.py`, and FR-07 of the prompt named "the docs or dashboard card"; design §14.2 allows C2 "the review card line (FR-15-08)" in `chat/`.
- **Assessment: not met.** The operator approves acceptance on the chat card, which does not show the test result; the Dashboard entry is a pointer to the card, and the line is absent when the review is opened from Work items or the Engine screen without looking at the Dashboard. **F-01 (medium, not security-relevant).**
- **Remediation:** carry the test line in the review event (or compute it when the card is rendered) and show it on the chat review card for an acceptance stage; keep the Dashboard line.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Guides

- **Layout:** both guides open with the Created line, then the H1, the flat TOC, numbered H2 sections each ending with a Return to Table of Contents link, Version History and the copyright line last. The Created-before-H1 order matches every existing guide in `docs/` and `ai/*/doc/`. No References section; no external source is cited.
- **Links (Q-5):** an independent GFM slug resolver checked every internal and cross-guide link of both guides: 0 unresolved (20 and 10 anchors). The catalogue's screen anchors (`40-dashboard` … `140-help`) all exist in `guide-webui.md` (H5).
- **Task register (§7.0):** columns, automatic facts (initial `Open — not raised`, `Active` when linked and in progress, removal on acceptance), the six actions with reasons for Defer, Park, Drop, paused items not runnable, Add and Ask planner: consistent with design §7.6 and §10.2 and prompt-af917615 FR-02 to FR-05.
- **Audits (§10.0):** report list, one disposition per finding (issue, task, none with reason), Ask planner with dispositions applied together, Close when every finding has a disposition, Start audit with target and auditor model through a proposed index: consistent with design §7.9. It says Close moves "the report"; the design moves the report and its index (O-07).
- **Settings (§13.0):** the ten tabs of FR-13-01, the draft with one validated write, Access, Testing, Web GUI, Stored data and Release contents: consistent with design §7.11. It omits that the tips switch applies at once and is not part of the draft (FR-13-08) and the Release tab's comparison with `webui.framework_path` (O-07).
- Each of the three sections states that it describes the screen as designed and names its batch. **Result: consistent; two omissions recorded as O-07.**

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Mutations, Suite and Checkers

### 9.1 Mutations

Each mutation was applied to its own copy of the tracked files of `3bf6569`; the full offline suite was run in each copy.

| Id | Mutation | Result | Killed by |
|---|---|---|---|
| C0 | none (control) | 1613 passed, 2 skipped | — |
| M1 | `overwatch.py` restored from `3fddff6` | 3 failed | `test_h1_module_and_test_file_absent`, `test_h1_import_fails`, `test_h1_no_start_up_or_route_in_the_gui_source` |
| M2 | unknown help key accepted (`raise` → `continue`) | 3 failed | `test_h3_unknown_key_is_an_error_naming_it` (stages, statuses, documents) |
| M3 | guide name not validated (path built under `ai/webui/doc/`) | 2 failed | `test_h4_guide_route` (500 instead of 404), `test_h4_read_guide_service_refuses_paths` |
| M4 | `dashboard.waiting` removed from the catalogue | 1 failed | `test_h5_every_data_tip_id_is_in_the_catalogue` |
| M5 | `ai/webui/doc/` not searched | 3 failed | `test_h6_guide_files_find_the_new_guides`, `test_h4_help_texts_and_guides`, `test_h4_guide_route` |
| M6 | `item_activity` not filtered by uuid | 1 failed | `test_h9_item_activity` |
| M7 | `with_test_lines` returns its input | 1 failed | `test_h10_review_test_line` |
| M8 | gate columns from the log only | 1 failed | `test_h12_gate_column_order` |

All eight are killed by the tests the prompt names; the results equal report §3.4.

### 9.2 Suite and Checkers

| Run | Result |
|---|---|
| Suite at `3bf6569` | 1613 passed, 2 skipped, 0 failed |
| Report §3.1 at `d3f9220` | 1 failed (prompt-af917615 YAML, since corrected on `main` by `7678990`), 1612 passed, 2 skipped |
| `linter.py dev` at `3bf6569` | 0 errors, 4 warnings (pre-existing) |
| `protocol_checker.py dev` at `3bf6569` | 0 errors, 0 warnings |

- Totals agree with the report: 1623 at baseline, 81 removed, 73 added, 1615 collected.
- Changes to existing tests are limited to the Overwatch removals named in report §3.2 and the screen list of `test_t10_routes`. `test_t1_engine_state_cases` keeps the expected status per case; the field-by-field comparison with the monitor is dropped with it.
- Commit scope: `git diff --stat 3fddff6 cd13666` lists 54 files, all in `deliverable.files`, plus the report and the prompt move.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Findings

"SR" marks security-relevant findings.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Medium | — | `ai/webui/src/services/status.py:269` (`with_test_lines`); the chat review card (`static/chat.js`) | **The acceptance review card does not state the latest test result** (FR-15-08, FR-07-05; report item 15). Only the Dashboard entry carries the line. Cause: prompt-9d647a8e narrowed design §14.2. **Remediation:** show the test line on the chat review card for an acceptance stage (§7.0) |
| F-02 | Low | SR | `ai/webui/src/chat/tools.py:194` (`guide_files`), served by `services/help.py:97` | **A symlinked guide is served, whatever its target** (Q-1): a link in a guide folder to a file outside the project is listed and returned by `GET /api/help/guide`. Also feeds `read_guide` (pre-existing). **Remediation:** skip symlinks, or accept a file only when its resolved path lies within the resolved guide folder (the folder itself may be a link); add a test with an outside link |
| F-03 | Low | — | governance.md rows 11.0, 12.5; CLAUDE.md 0.9; README.md 4.1; docs/guide-orchestration.md 1.1, 1.4, 1.6; docs/claude/primer.md and the model primer.md 0.15, 0.20 | **Historic version-history rows rewritten** to drop the name (report item 3), against governance.md's version-history rule ("rewriting them would falsify the record"). Cause: prompt H2 required no mention in the FR-05 files. **Remediation:** restore the historic rows; limit the H2 check to text outside version histories |
| F-04 | Low | — | `plugins/items/screen.js:73–77` (`chips`), `:374`; `plugins/dashboard/screen.js:66`; engine screen chips | **Chips carry no tips** (FR-17-01, FR-02): stage chips in the Work items list, the details' state chips and the engine state chips have no `data-tip`, and `applyTips` covers only `[data-tip]` and controls. Stage and status help appear on the Dashboard pipeline, the details' stage names and the Documents status chip only |
| F-05 | Low | — | `plugins/items/screen.js:148`, `:167` | **Activity links do not reach the run** (FR-07, report item 13): an engine run opens the Engine screen without selecting the run, and a test run opens the Tests screen at the item only, because those screens read no `run` parameter |
| F-06 | Info | — | `.gitignore:72–73`; report-9d647a8e §4.0 | **Remaining mention**: `.gitignore` lists `overwatch.html` and `ai/dashboard-alerts.md`; the report's check skipped hidden files, so its §4.0 statement is inaccurate (its §6.0 notes the file) |
| F-07 | Info | SR | `ai/webui/src/security.py:84–88` | **GET with a foreign Origin is accepted** (report item 7). Pre-existing design (§6.0 v1.2); mitigated by the `SameSite=Strict` cookie, the Host check and the absence of CORS headers; GET routes have no side effects (§5.5) |
| F-08 | Info | — | `ai/webui/src/services/items.py:357`, `_audits` | **Substring matching of the uuid** in run task paths and audit file names can list another item's run or report when its name contains the 8 digits inside a longer token |

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Observations

Outside the lines of change-9d647a8e, or planner actions; not findings.

- **O-01 (B1 interface, planner action before B1 is merged):** prompt-af917615 has B1's routes create the session server-side and return `{session: id}`; its screens then call `api.openSession(id)` "when it exists". C2's `api.openSession` accepts `'project'`, `'new'` or a work item uuid and passes anything else to `chat.openItem` as a uuid, which posts `{kind: item, uuid: <id>}`. A session id such as `item-1a2b3c4d` or `new-5e6f7a8b` is therefore not opened (the route refuses the uuid). Since `api.openSession` exists after the merge, B1's fallback is never used. If left, Start work item, Raise issue and the audit actions of B1 open no session (medium functional impact, not security-relevant). **Recommendation:** in the C2 remediation round (`app.js` and `chat.js` are C2-only, design §14.2), let `api.openSession` accept an existing session id (`project`, `item-<uuid>`, `new-<hex>`) and open it, sending `focus.send` if given; or amend prompt-af917615 before it is issued.
- **O-02 (tips and help for B1 and B2 screens unassigned):** `help-catalogue.yaml` has no screen entries for tasks, audits and settings, and prompt-af917615 assigns no catalogue work. The help button of those screens then opens `guide-webui.md` at its top, and their controls get tips only where a derived id happens to exist. Design §14.1 assigns help and tips "for all screens" to C2. **Recommendation:** assign the catalogue entries (anchors `70-task-register`, `100-audits`, `130-settings` and control texts) to B2 or the hardening batch.
- **O-03:** propagation does not reach a downstream `overwatch.html` at the project root or downstream `.gitignore` entries; no guide or release note tells the operator to delete them.
- **O-04 (pre-existing):** `propagate.sh` derives "retired framework file" blobs from `git log --raw`, which omits merge commits; a file whose last framework version was created by a merge resolution (here `app.css` and `plugins/README.md` at `3fddff6`) is backed up as "local modification" although unmodified. Harmless (an extra copy in `ai-local/`), but misleading.
- **O-05:** Logs' and Tests' Ask the planner now open the session in the chat region (report item 9); the prompt asked for unchanged behaviour. The change is visible to the operator and is accepted.
- **O-06:** DEP-10 and design §10.3 mention "keywords"; the manifest `help:` has stages, statuses and documents. Task-register keywords are its statuses, already valid `help.statuses` keys through `known_statuses`.
- **O-07:** guide-webui.md §10.0 omits that Close audit also moves the index; §13.0 omits that the tips switch applies at once outside the draft (FR-13-08) and the Release tab's comparison with `webui.framework_path`.
- **O-08:** at audit time the branch was not merged into `origin/main`; this audit covers the trial merge `3bf6569`. If the operator's merge differs (a later `main` commit touching the same files), the suite and checkers should be re-run on the actual merge.

[Return to Table of Contents](#table-of-contents)

---

## 12.0 T08 Record

```yaml
audit_info:
  id: "audit-9d647a8e"
  title: "Verification audit — change-9d647a8e RC1 batch C2: help and tips, guides, Overwatch removal, screen parity"
  date: "2026-12-21"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "claude/admiring-albattani-tr883x (56a3fe5..cd13666, base 3fddff6), audited as the trial merge 3bf6569 of cd13666 into origin/main f2a5e93"
  criteria:
    - "change-9d647a8e rational.requirements FR-01 to FR-09"
    - "prompt-9d647a8e H1 to H14, M1 to M8 and success criteria"
    - "report-9d647a8e §5.0 items 1 to 16"
    - "requirements-7d400678 FR-06-04, FR-14-03, FR-15-08, FR-17, DEP-08 to DEP-11; design-7d400678 v1.26 §7.12, §7.13, §10.3, §14.2"
    - "security: help route names and symlinks, Markdown renderer, tips, item activity, GET Origin"
    - "propagate.sh on downstream copies with overwatch.py (identical and modified) and dashboard-alerts.md"
    - "mutations M1 to M8 re-run, each in its own copy with the full suite, with a control copy; full suite and both checkers on dev/"
  exclusions:
    - "Smoke S1 to S6 (not re-run; report §3.5)"
    - "Visual parity with the prototype (combined RC1 live check, V-10)"
    - "Batch B1 (change-af917615) and B2 code"

findings:
  critical: []
  high: []
  medium:
    - "F-01: the acceptance review card in the chat does not state the latest test result; only the Dashboard entry does (FR-15-08, FR-07-05; report item 15)"
  low:
    - "F-02 (security-relevant): the help routes serve a symlinked guide whatever its target, including files outside the project (chat/tools.py guide_files)"
    - "F-03: 11 historic version-history rows rewritten in six documents, against governance.md's version-history rule (prompt H2)"
    - "F-04: chips carry no tips (Work items stage chips, details state chips, engine state chips) (FR-17-01)"
    - "F-05: engine and test run links of the work item details do not select the run (FR-07; report item 13)"
  info:
    - "F-06: .gitignore still names overwatch.html and ai/dashboard-alerts.md; report §4.0 rg check skipped hidden files"
    - "F-07 (security-relevant, pre-existing): GET with a foreign Origin accepted by design §6.0; no exposure found"
    - "F-08: item activity matches the uuid as a substring of task paths and audit file names"

observations:
  - "O-01: prompt-af917615 calls api.openSession with session ids; C2's openSession accepts 'project', 'new' or a uuid only"
  - "O-02: tips and help anchors for Task register, Audits and Settings assigned to no batch"
  - "O-03: downstream overwatch.html and .gitignore entries not handled; no deletion note"
  - "O-04: propagate.sh misses merge-created blobs as framework versions (pre-existing)"
  - "O-05: Logs and Tests Ask the planner now open the session (accepted)"
  - "O-06: DEP-10 keywords covered as task-register statuses"
  - "O-07: guide-webui.md §10.0 and §13.0 minor omissions"
  - "O-08: audit covers the trial merge 3bf6569; re-run suite and checkers if the actual merge differs"

metrics:
  items_audited: 9
  findings_total: 8
  findings_by_severity:
    critical: 0
    high: 0
    medium: 1
    low: 4
    info: 3

recommendations:
  - "Remediation round (dev/README.md §7.1 rule 3): F-01 and F-02; O-01 in the same round, since app.js and chat.js are C2-only"
  - "Hardening batch: F-03 to F-08, O-03, O-04, O-07, and the plugins/README.md version row"
  - "Planner: assign O-02 to B2 or hardening; resolve O-01 before change-af917615 is merged"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-9d647a8e"
  related_audits:
    - "audit-f7120c1b"
    - "audit-6a770fc6"

notes: "Offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, Node 22.23.5). Trial merge 3bf6569: 1613 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M8 killed; control C0 passes. Probes Q-1 to Q-5 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-21"
    changes: ["Initial verification audit of change-9d647a8e"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 13.0 Stop Condition and Recommendation

- **Stop condition (P02.11): not met for change-9d647a8e.**
  - F-01 is medium: FR-15-08's second sentence is not met.
  - F-02 is security-relevant (low).
  - No regression: the suite and both checkers are clean at the trial merge, and all mutations are killed.
- **Remediation round** (one round, dev/README.md §7.1 rule 3): F-01 and F-02. O-01 is recommended for the same round: B1's session opening depends on `api.openSession`, which only C2 may change.
- **Deferred to hardening** (§7.1 rule 4): F-03 to F-08, O-03, O-04, O-07 and the `plugins/README.md` version row.
- **Planner actions:**
  - Merge `claude/admiring-albattani-tr883x` with `--no-ff` (O-08) and record this audit in `dev/task.md`.
  - Raise the remediation triple for F-01, F-02 and O-01.
  - Assign O-02 (catalogue entries for the B1 and B2 screens) to B2 or hardening.
- **Closure:** change-9d647a8e closes after its remediation round is verified and the combined RC1 live check (§7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial verification audit of change-9d647a8e |

---

Copyright (c) 2026 William Watson. MIT License.
