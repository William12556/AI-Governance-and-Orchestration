# Implementation Report: Web GUI Help, Guides, Monitor Removal and Screen Parity (report-9d647a8e)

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

This report records the implementation of prompt-9d647a8e (change-9d647a8e, RC1 batch C2). All six steps of the prompt were done in order, each with at least one commit:

1. FR-05: the read-only monitor module (`ai/webui/src/overwatch.py`) and its test file are deleted; `dashboard-alerts.md` is no longer a declared project file; the mentions in the listed documents, scripts and comments are removed or restated; governance.md is version 12.19.
2. FR-01: the manifest has a `help:` block (stages, statuses, documents) validated by `ai/core/src/manifest.py`; the GUI help catalogue `ai/webui/src/help-catalogue.yaml` names a purpose, guide anchor and control tips per screen; `GET /api/help/` and `GET /api/help/guide?name=` serve them.
3. FR-02, FR-03: mouse-over tips (`data-tip`, switch stored in `localStorage` key `tips`), a help button (`?`) in each screen's heading, and the Help screen (id `help`, label Help, order 110) with guide list, Markdown renderer, search, tips switch and Ask the planner.
4. FR-04: `ai/webui/doc/guide-webui.md` and `ai/governance/software-engineering/doc/guide-testing.md`.
5. FR-08, FR-09: `api.openSession(id, {send})` in the shell, used by the Tests and Logs screens; the Engine gate table takes its column order from the manifest's loop gates.
6. FR-06, FR-07: Dashboard, Work items and Documents parity with the prototype; `item_activity` and `GET /api/items/activity?uuid=`; Engine runs, Audit reports and Test runs in the work item details; the test line on the Dashboard's acceptance review entry.

The final offline suite has the one baseline failure only. All eight mutations were caught by their H test; smoke S1 to S6 passed.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/overwatch.py`, `tests/webui/test_overwatch.py` | Deleted (FR-05) |
| `bin/propagate.sh`, `bin/release.sh`, `bin/migrate-layout.sh` | `dashboard-alerts.md` exclusion and declaration removed; mentions restated (FR-05) |
| `ai/core/src/engine_control.py` | Comments only (FR-05) |
| `CLAUDE.md`, `README.md`, `docs/guide-orchestration.md`, `docs/guide-getting-started.md`, `docs/guide-install.md`, `docs/claude/primer.md`, `ai/governance/software-engineering/primer.md`, `ai/engine/doc/guide-engine-operations.md` | Monitor mentions removed or restated; version-history rows (FR-05) |
| `ai/governance/software-engineering/governance.md` | FR-05 edits; version 12.19 with row |
| `ai/governance/software-engineering/manifest.yaml` | `help:` block (FR-01); `model.version` 12.19 (see §5.0) |
| `ai/core/src/manifest.py` | `Manifest.help`, `_load_help`, `known_statuses` (FR-01) |
| `ai/webui/src/help-catalogue.yaml`, `ai/webui/src/services/help.py` | New (FR-01) |
| `ai/webui/src/chat/tools.py` | `guide_files` searches `ai/webui/doc/`; `read_guide` description names help questions (FR-03) |
| `ai/webui/src/plugins/help/plugin.yaml`, `routes.py`, `screen.js` | New (FR-01, FR-03) |
| `ai/webui/src/plugins/README.md` | §4.0 help row only |
| `ai/webui/static/app.js`, `chat.js`, `app.css` | Tips, help button, `api.openSession`, `openItem('new')`; CSS in `/* help */`, `/* tips */` and the existing dashboard and items section (FR-02, FR-06, FR-08) |
| `ai/webui/src/plugins/tests/screen.js`, `logs/screen.js` | Ask the planner through `api.openSession` (FR-08) |
| `ai/webui/src/plugins/engine/routes.py`, `screen.js` | `loop_gates` in the status; `gateColumns` (FR-09) |
| `ai/webui/src/services/items.py` | `item_activity`, `_audits` (FR-07, new functions) |
| `ai/webui/src/services/status.py` | `test_line`, `acceptance_stages`, `with_test_lines` (FR-07, new functions) |
| `ai/webui/src/plugins/dashboard/routes.py`, `screen.js` | Test line; parity (FR-06, FR-07) |
| `ai/webui/src/plugins/items/routes.py`, `screen.js` | `/activity`, `/stages` routes; parity and details (FR-06, FR-07) |
| `ai/webui/src/plugins/docs/screen.js` | Status chips with tips; list note (FR-06) |
| `ai/webui/doc/guide-webui.md`, `ai/governance/software-engineering/doc/guide-testing.md` | New (FR-04) |
| `tests/engine/test_overwatch_removed.py`, `tests/webui/test_webui_help.py`, `tests/webui/test_webui_parity.py` | New (H1 to H14) |
| `tests/webui/test_webui_screens.py` | Screen list of `test_t10_routes` extended by help |
| `tests/webui/test_webui_services.py`, `tests/engine/test_coverage_gaps.py`, `test_runtime_hygiene.py`, `test_tracking_state_hygiene.py`, `test_bin_scripts.py`, `test_engine_mcp.py`, `tests/core/test_paths.py`, `test_engine_control.py` | Monitor cases and mentions removed (§3.2) |
| `dev/reports/report-9d647a8e-webui-help-guides-overwatch-parity.md` | This report |
| `dev/prompt/closed/prompt-9d647a8e-webui-help-guides-overwatch-parity.md` | Moved from `dev/prompt/` |

`ai/webui/src/server.py` is unchanged: the monitor was not wired there.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

### 3.1 Baseline and Final

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Commit | Result |
|---|---|---|
| Baseline | 3fddff6 | 1 failed, 1618 passed, 4 skipped |
| Final | d3f9220 | 1 failed, 1612 passed, 2 skipped |

The failure is the same in both runs: `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[linter.py]`, caused by the YAML parse error in `dev/prompt/prompt-af917615-webui-task-register-audits.md` (parallel batch B1). It was not fixed (stop condition). The totals: 1623 baseline − 81 removed + 73 new = 1615 final. The two skipped tests fewer are two skipped cases of the deleted monitor tests.

### 3.2 Removed Tests

- `tests/webui/test_overwatch.py`, deleted whole (80 collected cases: render, write, scan, engine-status precedence O1 to O6, B1 to B3, C, D, F68 and T2 cases of the monitor).
- `tests/engine/test_engine_mcp.py::test_overwatch_reads_configured_state_dir`.
- `tests/webui/test_webui_services.py::test_t1_engine_state_matches_overwatch`: converted to `test_t1_engine_state_cases`, which keeps the 12 engine-state cases and asserts `engine_control` alone (the comparison with the monitor is removed).
- Monitor entries removed, no test deleted: `test_runtime_hygiene.py` (`_NOT_CORE`), `tests/core/test_paths.py` and `test_engine_control.py` (forbidden-module sets, docstrings), `test_bin_scripts.py` (`dashboard-alerts.md` in the stage cleanup list), `test_coverage_gaps.py` and `test_tracking_state_hygiene.py` (docstrings).

### 3.3 H1 to H14

| Id | Tests | Result |
|---|---|---|
| H1 | `test_overwatch_removed.py::test_h1_*` (6) | Pass |
| H2 | `test_h2_governance_version_12_19`, `test_h2_no_mention_in_fr05_files` (21 files) | Pass |
| H3 | `test_webui_help.py::test_h3_*` | Pass |
| H4 | `test_h4_*` | Pass |
| H5 | `test_h5_*` | Pass |
| H6 | `test_h6_guide_files_find_the_new_guides` | Pass |
| H7 | `test_h7_guide_layout` (2) | Pass |
| H8 | `test_h8_*` | Pass |
| H9 | `test_webui_parity.py::test_h9_item_activity`, `test_h9_activity_route` | Pass |
| H10 | `test_h10_review_test_line`, `test_h10_dashboard_shows_test_line` | Pass |
| H11 | `test_h11_*` | Pass |
| H12 | `test_h12_*` (node evaluates `gateColumns`) | Pass |
| H13 | `test_h13_*` (no cookie 401, wrong cookie 401, foreign Host 403, foreign Origin 403, POST without token 403; help plugin listed) | Pass |
| H14 | `test_h14_*` (no `innerHTML`, inline style or script in the changed scripts; renderer uses `createElement` and `textContent`) | Pass |

### 3.4 Mutations

Each mutation was applied to its own copy of the repository and the full offline suite was run there; nothing was committed. Every run also shows the baseline failure.

| Id | Mutation | Failing tests besides the baseline failure |
|---|---|---|
| M1 | `overwatch.py` restored from 3fddff6 | `test_h1_module_and_test_file_absent`, `test_h1_import_fails`, `test_h1_no_start_up_or_route_in_the_gui_source` |
| M2 | unknown help key accepted | `test_h3_unknown_key_is_an_error_naming_it` (3 cases) |
| M3 | guide name not validated | `test_h4_guide_route` (500 instead of 404), `test_h4_read_guide_service_refuses_paths` |
| M4 | `dashboard.waiting` removed from the catalogue | `test_h5_every_data_tip_id_is_in_the_catalogue` |
| M5 | `ai/webui/doc/` not searched | `test_h6_guide_files_find_the_new_guides`, `test_h4_help_texts_and_guides`, `test_h4_guide_route` (the guide is not found) |
| M6 | `item_activity` not filtered by uuid | `test_h9_item_activity` |
| M7 | review line omitted (`with_test_lines` returns its input) | `test_h10_review_test_line` |
| M8 | gate columns from the log only | `test_h12_gate_column_order` |

### 3.5 Smoke

Headless Chromium against the fixture project with the stub planner provider (`chat_support.CONFIG`, `StubProvider`), seeded with three engine logs (two of bbbbbbb2), an open and a closed audit report of bbbbbbb2, one test run record and an open accept review in the item's session.

| Id | Steps | Result |
|---|---|---|
| S1 | Help lists `guide-audit-loop.md`, `guide-testing.md`, `guide-engine-operations.md`, `guide-webui.md`; open `guide-webui.md`; select the TOC link "1.0 Overview" | Pass: the heading `g-10-overview` is marked and scrolled to |
| S2 | Search "Accept" | Pass: 13 matching sections listed across the four guides |
| S3 | Tip of "Open engine" on the Dashboard; tips off on Help; reload | Pass: title "Opens the Engine screen." before; empty after reload; `localStorage.tips` = `off` |
| S4 | Help button of Work items | Pass: Help opens with section `g-50-work-items` "5.0 Work Items" marked |
| S5 | Ask the planner with "How do I accept a proposal?" | Pass: note "Sent to the Project session."; the chat region shows the Project session with the question and the stub reply |
| S6 | Work items details of bbbbbbb2; Dashboard | Pass: Engine runs (BLOCKED, SHIPPED), Audit reports (open, closed), Test runs (5 passed, 1 failed); Dashboard entry "Review open: accept of bbbbbbb2 Beta title" with "Tests: 5 passed, 1 failed (2026-12-20)" |

Screenshots (not committed): the Dashboard shows four cards (Engine with Open engine, budget, "Git (main)" with Open git, Planner), a Waiting for you table with right-aligned action buttons and the pipeline as "stage n" buttons with `›`; Work items shows the Planner session column, stage filter counts, New work item and the stage table with Owner and "gates: syntax, pytest, reviewer · on BLOCKED → prompt". No console errors in S1 to S6.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Result |
|---|---|
| `python3 ai/engine/src/linter.py dev` | 1 error, 4 warnings, as baseline (the prompt-af917615 YAML parse error) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings |

`rg -i overwatch --glob '!dev/**' -l .` returns one file:

```
./tests/engine/test_overwatch_removed.py
```

This test names the removed module to assert its absence (H1); no other file outside `dev/` mentions it. `rg -n -i overwatch bin/propagate.sh` returns no hits (exit 1): propagate.sh has no explicit mapping; it recognises the module as a retired framework file from framework history, which H1 asserts.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

Judgement calls (RC1 rule: recorded, not escalated):

1. Downstream `ai/dashboard-alerts.md`: with the declaration and exclusions removed, propagate.sh treats it as undeclared project content and relocates it to `ai-local/` with its content preserved; it is not left in place under `ai/`. Keeping it in place would need a new keep list, which FR-05 removes. H1 asserts the relocation and the preserved content.
2. `manifest.yaml` `model.version` set to 12.19: it tracks governance.md, and an existing check compares them.
3. Historic version-history rows mentioning the monitor by name were reworded ("the former monitor"), so H2 and the `rg` check hold.
4. Manifest `help:`: without a `documents:` block, unknown `documents` and `statuses` keys are dropped rather than refused, so the existing test of a manifest without `documents:` still loads. `help.statuses` covers document statuses and `task_register` statuses; the latter appear with batch B1.
5. Tips: `git`, `engine`, `tests` and `logs` screen scripts may not be edited for tips, so `app.js` derives a tip id from the screen and the control's label slug or kind when an element has no `data-tip`. The chat region's controls have no tips.
6. Help routes are `/api/help/` and `/api/help/guide?name=` (trailing slash as other plugin roots); the guide response is `{name, text}`; `/api/help/` also returns `paths` (project-relative guide paths) for the guide list.
7. H13: a GET with a foreign Origin is not refused by the existing middleware, so the Origin and token checks are tested with POST.
8. `api.openSession('new')` goes through `chat.openItem('new')` (new `openNew`), because an existing test requires `chat.js` to return exactly `{ openItem }`.
9. Tests and Logs: Ask the planner now opens the session in the chat region through `api.openSession` instead of posting directly.
10. `plugins/README.md`: the help row only; no version row, to avoid a conflict with batch B1.
11. Screens added by B1 and B2 (Task register, Audits, Settings) add their catalogue entries with those batches; `guide-webui.md` §7.0, §10.0 and §13.0 describe them as designed.
12. Commit 04b6146 contained one failing existing test (a piped exit status hid it); 7ff986a fixed it.
13. Work item details: an engine run opens the Engine screen without selecting the run, as `plugins/engine/screen.js` may change for FR-09 only and reads no run parameter; a test run opens the Tests screen with `{uuid, run}`, of which the Tests screen uses `uuid`.
14. The Git card's branch comes from `GET /api/git/`, and the stage owner and gates from a new `GET /api/items/stages`: adding them to `/api/dashboard/` or `/api/items/` would change responses that `test_t10_routes` compares exactly.
15. The test line is added by the Dashboard route (`status.with_test_lines`) to review entries of an acceptance stage (approval, no evidence, no gates), as `status.py` allows new functions only; the chat region's review card has no test line, as `chat/` may change in `tools.py` only.
16. Parity elements left out:
    - Dashboard Activity: no service records an activity log.
    - Dashboard "Summarise the project": it needs a planner request kind; `chat/` may not gain one.
    - Planner card "loaded / not loaded" for oMLX: `/api/chat/models` does not report the load state; the card names the planner model or the notice.
    - Budget "warn 80% · abort 95%": the thresholds are not in the budget data.
    - Work items stage-table actions "Write with planner" / "Open", "Start run" and "Open engine": these are actions, not data; Documents, the Engine screen and the chat region offer them.
    - Work items "Related" list: the work items service has no related-document data.
    - Engine runs as a table with an Iterations column: `item_activity` returns id, date and result as FR-07 specifies.
    - Documents: the prototype's single State column is not followed; kind, title and path stay, as the list holds every document kind. The document and proposal detail views are unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- `.gitignore` (not in the deliverable files) still lists `overwatch.html` and `ai/dashboard-alerts.md`.
- The baseline failure comes from the YAML block of `dev/prompt/prompt-af917615-webui-task-register-audits.md` (batch B1).
- The Engine screen reads no `{run}` parameter, so no screen can open it at a given run.
- The Tests screen reads `{uuid}` only, not `{run}`.
- The chat region's review card shows no test line.
- An open accept review does not appear in Work items' stage table as a pending review.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch: `claude/admiring-albattani-tr883x`. Starting commit: `3fddff675982fd3ca435d301d3db1d5a5ab63601` (`origin/main`).

| Step | Commit | Message |
|---|---|---|
| 1 (FR-05) | 56a3fe5 | refactor(webui): remove the read-only monitor; governance 12.19 |
| 2 (FR-01) | 32af662 | feat(webui): manifest help texts, help catalogue and help routes |
| 3 (FR-02, FR-03) | 04b6146 | feat(webui): mouse-over tips, help buttons and the Help screen |
| 3 (fix) | 7ff986a | fix(webui): openSession through chat.js openItem |
| 4 (FR-04) | 80f29de | docs(webui): web GUI operator guide and operator testing guide |
| 5 (FR-08, FR-09) | 954bd69 | feat(webui): api.openSession in Tests and Logs; manifest gate columns |
| 6 (FR-06, FR-07) | d3f9220 | feat(webui): work item activity, review test line and screen parity |
| Report | (this commit) | docs(dev): report-9d647a8e; prompt-9d647a8e closed |

Nothing was merged; no pull request was opened.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial report: steps 1 to 6 done, H1 to H14, M1 to M8 and S1 to S6 recorded |

---

Copyright (c) 2026 William Watson. MIT License.
