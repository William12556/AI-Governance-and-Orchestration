Created: 2026 December 22

# Implementation Report: Web GUI RC1 Completion

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [8.0 Requirements Comparison](#80-requirements-comparison)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-3a3db5d6 (change-3a3db5d6) is implemented. Of the 109 functional requirements, 105 are met, 2 were closed in this change and 2 have an open part. Both open parts need a decision of the operator.

**Open gaps:**

1. **FR-05-01, Table of Contents.** A document the GUI creates has the Created line, one YAML block and the copyright line, but no Table of Contents; a prompt also has no Version History, because its template has none. This is the form that prompt-22173e83 (FR-04 and amendment 1) approved, while FR-05-01 and design §7.2 name a Table of Contents. Decision needed: amend the requirement and the design (a document of one YAML block has no sections to list), or define the form of the Table of Contents.
2. **FR-17-01, keywords.** The explanations of the task register's keywords come from the GUI's help catalogue (`register.status-*`), not from the governance model. The manifest's `help:` block accepts only `stages`, `statuses` and `documents`. Decision needed: add `help.keywords` to `ai/core/src/manifest.py` and the manifest (outside `ai/webui/`), or accept the texts of the catalogue.

**Closed under FR-09:** the notice for an incomplete document status (FR-08-04), the compliance findings on the Dashboard (FR-14-01) and 22 missing texts of status chips (part of FR-17-01).

| Requirement | State |
|---|---|
| FR-01 Project summary | Met |
| FR-02 Activity | Met |
| FR-03 Load state of the bound models | Met |
| FR-04 Waiting for you, buttons, badges | Met |
| FR-05 A new proposal opens in Documents | Met |
| FR-06 Next steps and related documents | Met |
| FR-07 Tips in the title bar and the chat | Met |
| FR-08 Guide | Met |
| FR-09 Requirements comparison | Met; two gaps are open for a decision |

**Result:** full suite 2643 passed, 2 skipped, 0 failed with Python 3.11.18 and with 3.13.18. G1 to G14 pass. Y1 to Y18 each fail their tests. Smoke G-S1 to G-S4 pass in both layouts. Both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/services/activity.py` | New: the texts of the recorded requests, the recorder and the middleware (FR-02) |
| `ai/webui/src/services/status.py` | `project_summary` (FR-01); card and audit entries (FR-04); `incomplete_statuses`, `compliance` (FR-09) |
| `ai/webui/src/services/items.py`, `documents.py` | `related`, `related_text` (FR-06) |
| `ai/webui/src/chat/runner.py`, `sessions.py`, `context.py` | `summarise` and its place in the request (FR-01); `bound_models` (FR-03) |
| `ai/webui/src/chat/proposals.py` | `pending_cards` (FR-04) |
| `ai/webui/src/server.py`, `plugins.py` | Routes `POST /api/chat/summary`, `GET /api/chat/bound`; the activity middleware |
| `ai/webui/src/plugins/dashboard/routes.py`, `screen.js` | FR-01 to FR-04; `GET /api/dashboard/compliance` (FR-09) |
| `ai/webui/src/plugins/items/routes.py`, `screen.js`, `docs/routes.py`, `screen.js` | FR-04, FR-06; chip texts of Documents (FR-09) |
| `ai/webui/src/plugins/engine/screen.js`, `tests/screen.js`, `git/screen.js` | Badges, item selection (FR-04); chip texts of Engine and Git (FR-09) |
| `ai/webui/src/plugins/audits/screen.js`, `settings/screen.js` | Chip texts (FR-09; not in `deliverable.files`, allowed for a gap closed under FR-09) |
| `ai/webui/static/app.js`, `chat.js`, `chat-settings.js`, `index.html`, `app.css` | FR-01, FR-04, FR-05, FR-07; chip texts of the cards (FR-09) |
| `ai/webui/src/help-catalogue.yaml` | Texts of the new controls, the title bar, the chat and the chips |
| `ai/webui/doc/guide-webui.md` | Version 1.4 (FR-08) |
| `ai/webui/src/plugins/README.md` | `badge(api)`, new routes, version 1.7 |
| `tests/webui/test_webui_rc1_completion.py` | New: G1 to G6, G12 (services and routes) |
| `tests/webui/test_webui_rc1_completion_screens.py`, `_shell.py` | New: G1, G4, G5, G7 to G13 (screens, title bar, chat) |
| `tests/webui/test_webui_rc1_completion_guide.py` | New: G14 |
| `tests/webui/test_webui_rc1_completion_comparison.py` | New: the gaps closed under FR-09 |
| `tests/webui/test_webui_services.py`, `test_webui_interaction.py` | One assertion each (§5.0) |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

| Run | Python 3.11.18 | Python 3.13.18 |
|---|---|---|
| Baseline (`f5f1740`) | 2409 passed, 2 skipped | 2409 passed, 2 skipped |
| Final (`959eafd`) | 2643 passed, 2 skipped | 2643 passed, 2 skipped |

After `959eafd` only this report and the closed prompt were committed. The 3.11 run shows one warning of `test_r3_exception_before_the_process_starts` (a transport of the standard library closed late); that test is unchanged.

**G1 to G14:** all pass. G1 to G6 and G12 are in `test_webui_rc1_completion.py`; G1, G4, G5, G7, G11 and G12 in `_screens.py`; G8 to G11 and G13 in `_shell.py`; G14 in `_guide.py`. Each test name starts with its number.

**Mutations** (each in its own clone, not committed; Python 3.13):

| Id | Failing tests |
|---|---|
| Y1 | G2 `g2_the_request_and_an_index_rebuild`, and five of G1 |
| Y2 | G1 `g1_refused_while_the_project_session_is_busy` |
| Y3 | G3 `g3_every_post_route_has_an_entry` |
| Y4 | G4 `g4_one_request_per_recorded_action` |
| Y5 | G4 `g4_refused_and_failing_requests_record_nothing` |
| Y6 | G5, four tests |
| Y7 | G5, three tests |
| Y8 | G6 `g6_cards_and_audits` |
| Y9 | G6 `g6_cards_and_audits` |
| Y10 | G7 `g7_the_button_of_each_entry_kind` |
| Y11 | G8 `g8_events_share_one_round` |
| Y12 | G9, in two forms: a reply that ends in another session opens its proposal (two tests), and the change of session keeps the earlier state (one test) |
| Y13 | G9, three tests |
| Y14 | G10, three tests |
| Y15 | G11 `g11_what_the_actions_do` |
| Y16 | G12 `g12_related_documents_of_an_item` |
| Y17 | G12 `g12_the_text_route_refuses_everything_else` |
| Y18 | G13 `g13_the_switch_acts_at_once` |

Y13 passed its tests at first. The helper of the shell tests emptied the record of opened screens after the page load, so the test could not fail. The product was correct. `959eafd` repairs the helper and adds a test for another session and for the first view after a change of session.

**Smoke** (headless Chromium, stub oMLX provider with load, unload and streamed tool calls, stub orchestrator), in Over/under and in Side by side:

| Id | Result |
|---|---|
| G-S1 | Summary posted and shown in the Project session; activity line shown; "loaded", after unload "not loaded" with its notice, then "loaded" again; a pending task entry opened from Waiting for you |
| G-S2 | "Write with planner" led to the proposal opened in Documents; Accept wrote the file; the details then had Open and Review and approve; the related document showed its text |
| G-S3 | Badges of Dashboard, Documents, Git and Engine changed (pending proposal, changed files, run in progress, run shipped); Start run selected the item and started nothing |
| G-S4 | With tips on, every visible control of the chat and the title bar had a text; with tips off, only the full titles of the session list stayed; all 11 screens loaded; no chip without a text |

No console error and no failed response in either layout. In a first run the fixture's issue did not pass the linter and the stub orchestrator had no reset, which gave a 422 and a 500; both were faults of the smoke set-up. A second browser run checked the layout requirements FR-01-01 and FR-01-03 to FR-01-10 except FR-01-07 (in §8.0: "browser"): header, both layouts, 60 % chat, dragged divider, hide and show, the list with the add field at two window heights, the open drawer, and the light and dark appearance.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Start | End |
|---|---|---|
| `linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four warnings concern documents this change does not touch.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

**Changed assertions of existing tests** (both extended by FR-04, none weakened):

| Test | Old | New |
|---|---|---|
| `test_webui_services.py`, `test_b572aa29_t2_reopened_item_waiting_and_notices` | `{"kind": "approval", "uuid": E, "text": …} in d["waiting"]` | The same entry with `"stage": "change"` |
| `test_webui_interaction.py`, `test_t10_waiting_without_sessions` | `set(w) <= {"kind", "uuid", "text"}` | `set(w) <= {"kind", "uuid", "stage", "text"}` |

**Judgement calls:**

1. **FR-09, compliance (FR-14-01).** The Dashboard shows the findings of the governance linter on open documents, not the rules of the removed monitor. The linter is the model's own check and runs without a model call. It runs again only after a file of the workspace changed, one process at a time; at most 10 findings are shown, errors first. Existing projects with older documents may now see findings there.
2. **FR-09, phase (FR-14-01).** The monitor named one phase for the project. The GUI names the stage and the next action of each work item and the counts per stage; this counts as its equivalent.
3. **FR-09, incomplete status (FR-08-04).** The notice is left out while the stage waits for approval, because Waiting for you lists that case. A paused item is still named.
4. **FR-09, "records the change for git" (FR-04-03)** is met by the changed file on the Git screen, as design §7.3 says; Accept commits nothing.
5. **FR-02.** The disposition "issue" is recorded; the requests that only ask the planner (`/api/audits/task`, `/api/audits/ask`) are not, nor is a save without a difference or a rendering without a result. A path in a text may contain words of a document's title.
6. **FR-03.** The kept answer is also discarded when `ai/config.yaml` changes. Until the models are listed, the card says "Asking for the planner model…".
7. **FR-04.** Approval entries carry `stage`, so that the button opens the right review. Audit entries show the id without the prefix `audit-`. The badges of Dashboard, Work items, Engine and Git share one request. The first round of badges runs at once, later rounds 500 ms after an event.
8. **FR-05.** "Show in Documents" is also shown while a reply runs and in archived sessions. A field that a redraw replaced still counts as typed when a field with the same text exists.
9. **FR-06.** `/api/items/stages` also names the document kind of a stage. Reports the Audits screen lists are not repeated under Related. "Start run" and "Open engine" may both appear for a blocked run that can run again.
10. **FR-07.** Static texts that were set in the code became entries of the catalogue. A reason a control sets itself, such as why it is disabled, stays. The buttons of the session list keep the full title.
11. **FR-08.** The guide named two buttons of Waiting for you ("Open", "Show") and an "Edit" button of the proposal card that do not exist; corrected. The headings "Status" and "Gate table" now have the names of the screen, "Current run" and "Gates".

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Task register note.** The note below the table says that Defer, Park and Drop record the reason. The reason of Drop is required but not kept, because the row is removed; its tip says so. Low; not changed.
2. **Requirement FR-11-02** still says "strongest available model". The operator decided on the reviewer role's model (2026-12-20, design §7.9). The requirement could be aligned when the document is next revised.
3. **macOS.** The suite and the smoke ran on Linux. The run on macOS follows after the merge, as the prompt's notes say.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/magical-pasteur-hcpbnu` (pushed again under its earlier name), starting commit `f5f174021c9f0ec80b0114c18be9d87ee0f81782` (`origin/main`). Not merged; no pull request.

| Commit | Content |
|---|---|
| `2b52c5c` | FR-01 |
| `d66298a` | FR-02 |
| `f5615c2` | FR-03 |
| `68f7474` | FR-04 |
| `116d7c4` | FR-05 |
| `980fd77` | FR-06 |
| `5c7443f` | FR-07 |
| `977c426` | FR-09 |
| `fbd3562` | FR-08 |
| `959eafd` | FR-05, tests (Y12, Y13) |
| The commit of this report | Report; prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Requirements Comparison

Each id of requirements-7d400678 §4.0 was compared with the code. A script confirmed that the table has the 109 ids in order and that every named file, function or text and every test exists; whether they meet the requirement is my judgement from reading them.

- **Code:** paths without a folder are below `ai/webui/src/`, `ai/webui/src/plugins/` or `ai/webui/static/`.
- **Test:** `server`: t7_api_shell stands for `tests/webui/test_webui_server.py::test_t7_api_shell`; `core/…` and `engine/…` are files below `tests/`. "browser" is the run of §3.0.

| Id | Code | Test | State |
|---|---|---|---|
| FR-01-01 | `index.html`: brand, project, layoutSeg; `server.py`: shell | `server`: t7_api_shell; browser | met |
| FR-01-02 | `plugins.py`: load_plugin; `app.js`: renderNav, askBadges, markNav | `plugins`: t10_plugin_static_files; `rc1_completion_shell`: g8_the_values_of_each_screen | met |
| FR-01-03 | `app.js`: applyLayout, layoutSeg | browser | met |
| FR-01-04 | `app.css`: --chf; `app.js`: pointerdown | `screens`: 866_t1_context_panel_minimum; browser | met |
| FR-01-05 | `app.css`: aside; `app.js`: applyLayout | browser | met |
| FR-01-06 | `app.js`: chatToggle, showChat | browser | met |
| FR-01-07 | `chat.js`: noteProposals, showDocument; `app.js`: typed | `rc1_completion_shell`: g9_what_a_reply_opens | met (FR-05) |
| FR-01-08 | `app.css`: .tscroll, .fill; `static/split.js`: split; `tasks/screen.js`: tscroll grow | `rc1_completion_comparison`: the_growing_lists_scroll_within_the_panel; `screens`: 7517_t2_screens_use_split; browser | met |
| FR-01-09 | `app.css`: light-dark, color-scheme | browser | met |
| FR-01-10 | `app.css`: .carea; `chat.js`: carea | `hardening_screens`: p1_the_drawer_is_placed_in_the_message_area; browser | met |
| FR-02-01 | `ai/webui/start`; `server.py`: main, webbrowser | `server`: t15_start_syntax_and_mode, t6_no_browser | met |
| FR-02-02 | `server.py`: read_port, choose_port | `server`: t6_port_selection_skips_taken_ports | met |
| FR-02-03 | `ai/core/src/engine_control.py`: start_new_session, engine_state; `engine/routes.py`: status | `core/test_engine_control_rc1`: v7_start_with_overrides; `engine_screen`: v13_routes | met |
| FR-03-01 | `chat/binding.py`: make_provider; `chat/runner.py`: ChatService; `ai/core/src/mcp_client.py` | `chat_routes`: t9_message_reply_with_tool_round | met |
| FR-03-02 | `chat/binding.py`: models, anthropic | `chat_services`: t4_bindings, t4_models | met; Anthropic excluded by §8.0 |
| FR-03-03 | `chat/sessions.py`: create, list, archived, remove; `chat.js`: renderList | `session_archive`: v1_archive_hides_the_session, v3_remove, v8_routes | met |
| FR-03-04 | `chat/runner.py`: item_status; `chat.js`: next_action | `chat_routes`: t10_item_sessions | met |
| FR-03-05 | `chat.js`: modelSel, profileSel, ctxUse | `rc1_completion_shell`: g13_every_control_has_a_tip; `chat_services`: t4_models | met; reasoning level excluded by §8.0 |
| FR-03-06 | `chat.js`: reasoning, statsLine; `chat/runner.py`: delete_event, edit, regenerate | `chat_actions`: t3_delete_route, t4_edit_route, t5_regenerate_route | met |
| FR-03-07 | `chat-settings.js`: 'profile', 'model', 'chat' | `screens`: b6e_t11_settings_drawer | met |
| FR-03-08 | `chat/profiles.py`: planner_profile, change_project_profiles, custom_profile; `chat-settings.js`: profileTab | `chat_settings`: t1_project_profiles_listed_after_planner, t3_accepted_fields, t4_session_settings | met |
| FR-03-09 | `chat/runner.py`: model_info, load_model, set_role; `chat-settings.js`: modelTab | `chat_settings`: t5_model_information, t6_load_and_unload; `model_tab_roles`: g9_post_roles, g11_settings_model_tab | met |
| FR-03-10 | `chat/runner.py`: max_rounds; `chat-settings.js`: chatTab | `chat_settings`: t4_max_rounds_limits_tool_rounds, t8_tool_list | met |
| FR-03-11 | `chat/runner.py`: defaults | `chat_settings`: t9_new_session_titles; `model_tab_roles`: g10_planner_default_and_windows | met |
| FR-03-12 | `chat/profiles.py`: profiles.yaml; `chat/sessions.py`: sessions; `ai/governance/software-engineering/governance.md`: ai/chat/sessions/ | `chat_settings`: t2_profile_operations; `chat_services`: t6_ids_and_create | met |
| FR-04-01 | `chat/tools.py`: propose_document; `chat/proposals.py`: validate, record; `docs/screen.js`: drawProposed | `proposals`: t1_valid_and_invalid_proposals, t2_tool_offer; `documents_proposals`: t2_pending_listing | met |
| FR-04-02 | `chat/runner.py`: accept, edit_proposal, reject | `documents_proposals`: t3_edit_then_accept, t14_rejection_request | met |
| FR-04-03 | `services/writer.py`: apply, run_linter | `proposals`: t7_linter_error_undoes_every_write, t7_other_errors_ignored_and_warnings_recorded | met: "records for git" is the changed file on the Git screen (design §7.3) |
| FR-04-04 | `chat/proposals.py`: OPS; `services/writer.py`: _create, _revise | `proposals`: t4_create_each_kind, t5_group_revision | met |
| FR-04-05 | `services/writer.py`: status_reset | `proposals`: t8_status_reset | met |
| FR-04-06 | `chat/proposals.py`: validate_commit, validate_task, validate_dispositions, validate_audit_index | `commit_first`: v20_validation; `tasks`: t8_validate_task; `audits`: t14_validation, t16_index_validation | met |
| FR-05-01 | `services/writer.py`: _create | `proposals`: t4_create_each_kind | **open**: no Table of Contents is generated (§1.0 item 1) |
| FR-05-02 | `services/documents.py`: list_documents, view; `docs/screen.js`: generated | `documents`: b82_t6_list_documents, b82_t7_view_change | met |
| FR-05-03 | `docs/screen.js`: drawProposed, revisionPair | `documents_proposals`: t11_docs_screen_static; `rc1_completion_shell`: g9_what_a_reply_opens | met |
| FR-05-04 | `docs/screen.js`: Ask planner to revise | `documents_proposals`: t11_docs_screen_static | met |
| FR-05-05 | `services/writer.py`: edit_direct; `docs/screen.js`: Edit directly | `documents_proposals`: t8_direct_edits, t8_linter_error_undone | met |
| FR-06-01 | `items/screen.js`: New work item; `services/writer.py`: choose_uuid | `proposals`: t9_accept_new_work_item_links_session | met |
| FR-06-02 | `services/items.py`: items, _next_action; `items/screen.js`: drawRows | `services`: t5_items_titles_chips_next_actions_closed | met |
| FR-06-03 | `services/items.py`: INACTIVE_DAYS, last_activity; `items/screen.js`: visible, stale | `services`: t6_last_activity_commit_time_then_file_time | met |
| FR-06-04 | `items/screen.js`: drawDetails, activityCards, relatedList; `services/items.py`: related | `rc1_completion_screens`: g12_the_related_list; `parity`: h9_item_activity | met (FR-06) |
| FR-06-05 | `items/screen.js`: stageActions | `rc1_completion_screens`: g11_the_actions_of_each_stage_state, g11_what_the_actions_do | met (FR-06) |
| FR-07-01 | `chat/runner.py`: open_review, approve; `services/approvals.py`: approve, run_approve | `approvals`: t2_open_review, t2_review_findings_from_the_linter, t3_assess_approval | met |
| FR-07-02 | `services/approvals.py`: approve; `services/writer.py`: complete_status_locked | `approvals`: t5_approve_a_proposed_change, t6_failing_approval_is_undone | met |
| FR-07-03 | `chat.js`: Commit documents, then approve; `chat/runner.py`: commit_first_request | `commit_first`: v22_commit_first, v22_commit_and_approve_without_planner | met |
| FR-07-04 | `ai/engine/src/approve.py`: approve:; `services/approvals.py`: run_approve | `approvals`: t5_approve_a_proposed_change | met |
| FR-07-05 | `engine/screen.js`: Review and accept; `services/approvals.py`: approve | `approvals`: t9_acceptance_after_ship | met |
| FR-08-01 | `dashboard/screen.js`: noticesCard, Planner; `chat/runner.py`: bound_models | `services`: t7_dashboard_waiting_git_pipeline; `rc1_completion_screens`: g5_the_planner_card_and_the_notices, g1_summarise_the_project | met (FR-01, FR-03) |
| FR-08-02 | `services/status.py`: session_entries, audit_entries, rc1_entries; `dashboard/screen.js`: entryAction | `rc1_completion`: g6_cards_and_audits; `rc1_completion_screens`: g7_the_button_of_each_entry_kind; `git`: fr08_push_rejected_and_rebase_entries | met (FR-04) |
| FR-08-03 | `services/status.py`: pipeline; `dashboard/screen.js`: pipelineCard | `services`: t7_dashboard_waiting_git_pipeline | met |
| FR-08-04 | `services/status.py`: incomplete_statuses; `chat/runner.py`: bound_models | `rc1_completion_comparison`: an_incomplete_document_status_is_a_notice; `services`: t8_notices; `rc1_completion`: g5_the_states_of_three_roles_on_one_provider | closed here: the notice for an incomplete document status was missing |
| FR-08-05 | `services/activity.py`: Recorder, middleware; `dashboard/screen.js`: activityCard | `rc1_completion`: g4_one_request_per_recorded_action; `rc1_completion_screens`: g4_dashboard_activity | met (FR-02) |
| FR-08-06 | `services/status.py`: project_summary; `chat/runner.py`: summarise | `rc1_completion`: g1_summary_of_the_fixture_project, g2_the_summary_travels_with_the_next_operator_message | met (FR-01) |
| FR-09-01 | `engine/routes.py`: _ready_items; `engine/screen.js`: startCard | `engine_screen`: v13_routes; `tasks`: t6_paused_item | met |
| FR-09-02 | `ai/core/src/engine_control.py`: start; `ai/engine/src/orchestrator.py`: model override | `engine/test_engine_stop`: v5_model_override_lines; `core/test_engine_control_rc1`: v7_start_with_overrides | met |
| FR-09-03 | `ai/core/src/engine_control.py`: request_stop, force_stop, reset | `engine/test_engine_stop`: v1_loop_stop_before_second_model_call, v4_reset_removes_stop_and_stopped; `engine_screen`: v14_forced_fallback | met |
| FR-09-04 | `engine/routes.py`: LogFollower; `engine/screen.js`: filterLines | `engine_screen`: v15_log_lines_published_once | met |
| FR-09-05 | `engine/screen.js`: gateTable, gateColumns; `ai/core/src/engine_control.py`: parse_gates | `parity`: h12_gate_column_order, h12_gate_table_uses_gate_columns_and_status_has_loop_gates | met |
| FR-09-06 | `engine/screen.js`: outcomeCard, Return to stage; `ai/core/src/engine_control.py`: BLOCKED.md | `engine_screen`: v24_engine_screen_static, v13_runs_and_run_view | met |
| FR-09-07 | `engine/screen.js`: askText, Ask planner about this run | `engine_screen`: v24_engine_screen_static | met |
| FR-09-08 | `ai/core/src/engine_control.py`: runs; `engine/screen.js`: historyCard | `core/test_engine_control_rc1`: v11_runs; `engine_screen`: v13_runs_and_run_view | met |
| FR-10-01 | `services/tasks.py`: register, parse; `tasks/screen.js`: Actions | `tasks`: t2_parse_rows_and_notes | met |
| FR-10-02 | `services/tasks.py`: _apply_facts | `tasks`: t5_automatic_facts | met |
| FR-10-03 | `services/tasks.py`: allowed_actions, act | `tasks`: t3_each_action_from_each_status, t4_resume_restores_previous | met |
| FR-10-04 | `services/tasks.py`: act | `tasks`: t3_reason_required | met |
| FR-10-05 | `services/tasks.py`: paused_map; `services/status.py`: without_paused | `tasks`: t6_paused_item, t6_ready_entry_left_out_by_wrapper_alone | met |
| FR-10-06 | `services/tasks.py`: start_row, link_locked | `tasks`: t7_start_links_row_on_first_document | met |
| FR-10-07 | `services/tasks.py`: add; `chat/proposals.py`: validate_task | `tasks`: t8_propose_and_accept_task_entry | met |
| FR-10-08 | `services/tasks.py`: references; `tasks/screen.js`: items | `tasks`: t5_automatic_facts; `hardening_screens`: p4_task_register | met |
| FR-11-01 | `chat/runner.py`: audit_start; `ai/core/src/engine_control.py`: audit | `audits`: t15_start_refusals, t16_accept_writes_and_starts, t17_engine_control_audit | met |
| FR-11-02 | `audits/routes.py`: reviewer | `audits`: t16_accept_with_model_for_item | met: the default is the reviewer role's model by operator decision 2026-12-20 (design §7.9) |
| FR-11-03 | `services/audits.py`: reports; `audits/screen.js`: counts | `audits`: t9_engine_report, t9_t08_document | met |
| FR-11-04 | `services/audits.py`: dispose; `chat/runner.py`: audit_issue, audit_task | `audits`: t10_dispose_none, t11_issue_opens_session_and_resolves, t12_task_disposition | met |
| FR-11-05 | `services/audits.py`: close | `audits`: t13_close_refused_with_open_findings, t13_close_tracked | met |
| FR-11-06 | `chat/runner.py`: audit_ask; `chat/proposals.py`: validate_dispositions | `audits`: t14_accept_mixed_set | met |
| FR-11-07 | `audits/screen.js`: autonomy | `audits`: t9_t08_document | met |
| FR-12-01 | `services/git.py`: status, diff; `git/screen.js`: groups | `git`: v16_status_diff_commit | met |
| FR-12-02 | `git/screen.js`: Draft message with planner; `chat/proposals.py`: COMMIT_TRAILER | `commit_first`: v21_accept_commit_proposal, v21_git_screen_commit_has_no_trailer | met |
| FR-12-03 | `services/git.py`: log, show; `git/screen.js`: from remote | `git`: v16_markers_approval_and_remote; `hardening_services`: h13_show | met |
| FR-12-04 | `services/git.py`: fetch, ahead_behind, push | `git`: v17_rejected_push_conflict_abort_then_rebase_and_push | met |
| FR-12-05 | `services/git.py`: pull_rebase, rebase_continue, rebase_abort | `git`: v17_rejected_push_conflict_abort_then_rebase_and_push, v17_rebase_continue | met |
| FR-12-06 | `services/git.py`: branch | `git`: v16_routes, v24_git_screen_static | met: no command that creates or switches a branch |
| FR-13-01 | `settings/screen.js`: TABS | `settings`: t16_tabs | met |
| FR-13-02 | `settings/screen.js`: draft; `services/settings.py`: validate, changes; `services/config_writer.py`: write | `settings`: t7_every_error_is_listed, t16_draft_survives_tabs_and_screens_and_is_saved_once; `config_writer_settings`: t4_every_refusal_is_reported | met |
| FR-13-03 | `services/settings.py`: ROLES; `chat-settings.js`: planner-default | `settings`: t9_roles, t16_roles; `model_tab_roles`: g9_post_roles | met |
| FR-13-04 | `services/settings.py`: validate | `settings`: t8_limits, t9_roles, t8_log_patterns_follow_the_drafts_paths, t10_port_absent_and_equal_values | met |
| FR-13-05 | `services/trace.py`: render; `settings/screen.js`: Render to trace | `trace`: data_route, t13_all_with_one_refusal | met |
| FR-13-06 | `services/release.py`: check; `settings/screen.js`: Check for release | `settings`: t15_states, t15_no_subprocess_and_no_network | met |
| FR-13-07 | `settings/screen.js`: 'screens' | `settings`: t16_tabs | met |
| FR-13-08 | `settings/screen.js`: setTips, log_patterns | `settings`: t16_release_tips_and_no_request_before_the_check, t16_test_targets | met |
| FR-14-01 | `services/status.py`: compliance, engine_state; `dashboard/routes.py`: compliance; `engine/routes.py`: status | `rc1_completion_comparison`: compliance_lists_errors_first_and_no_closed_document, the_compliance_route_runs_the_governance_linter; `services`: t7_dashboard_waiting_git_pipeline | closed here: compliance findings were missing; the phase is the pipeline with the next action of each item |
| FR-14-02 | `dev/requirements/requirements-7d400678-web-gui.md`: ## 10.0 | none (a document) | met |
| FR-14-03 | `ai/webui/src/overwatch.py` is absent | `engine/test_overwatch_removed`: h1_module_and_test_file_absent, h1_route_is_404 | met |
| FR-15-01 | `tests/screen.js`: steps; `services/tests.py`: steps | `tests_screen`: v11_steps | met |
| FR-15-02 | `tests/screen.js`: Write test plan with planner | `tests_screen`: v16_tests_screen_static; `proposals`: t4_create_each_kind | met |
| FR-15-03 | `ai/governance/software-engineering/manifest.yaml`: tests | `engine/test_write_scope` | met |
| FR-15-04 | `services/tests.py`: targets; `services/settings.py`: test_targets | `tests_service`: v1_configured_list_replaces_builtin; `settings`: t16_test_targets | met |
| FR-15-05 | `services/tests.py`: TARGETED, INTEGRATION, FULL; `tests/screen.js`: Next level | `tests_service`: v2_pass_runs_all_steps_in_order, v2_output_events_are_batched; `tests_screen`: v11_prefill_per_level | met |
| FR-15-06 | `services/tests.py`: engine_running | `tests_service`: v5_engine_state_running_refuses; `rc1_remediation`: r13_never_both | met |
| FR-15-07 | `tests/screen.js`: Propose result document, Create issue with planner | `tests_screen`: v16_tests_screen_static | met |
| FR-15-08 | `services/tests.py`: runs; `services/status.py`: test_line | `parity`: h10_review_test_line, h9_item_activity | met |
| FR-16-01 | `services/logs.py`: files | `logs`: v12_files | met |
| FR-16-02 | `logs/screen.js`: Filter lines, Follow; `services/logs.py`: read | `logs`: v13_read_offsets, v16_logs_screen_static | met |
| FR-16-03 | `logs/routes.py`: collect | `logs`: v14_collect | met |
| FR-16-04 | `logs/screen.js`: Ask planner about these lines | `logs`: v16_logs_screen_static | met |
| FR-17-01 | `app.js`: applyTips, tipText; `help-catalogue.yaml`: controls; `ai/core/src/manifest.py`: HELP_SECTIONS | `rc1_completion_shell`: g13_every_control_has_a_tip; `rc1_completion_comparison`: no_chip_is_made_without_a_help_text | **open** for the keywords of the task register (§1.0 item 2); closed here: 22 chip texts were missing |
| FR-17-02 | `app.js`: setTips; `help/screen.js`: Show mouse-over tips | `rc1_completion_shell`: g13_the_switch_acts_at_once | met (FR-07) |
| FR-17-03 | `services/help.py`: guide; `help/screen.js`: renderMarkdown | `help`: h4_help_texts_and_guides, h6_guide_files_find_the_new_guides | met |
| FR-17-04 | `app.js`: helpButton | `help`: h5_every_screen_has_a_catalogue_entry; browser | met |
| FR-17-05 | `chat/tools.py`: read_guide | `help`: h4_read_guide_service_refuses_paths; `c2_remediation`: r1_guide_route_and_read_guide_refuse_links | met |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-22 | Initial report (prompt-3a3db5d6) |

---

Copyright (c) 2026 William Watson. MIT License.
