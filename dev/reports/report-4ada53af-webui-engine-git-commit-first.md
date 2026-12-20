# Web GUI Engine, Git and Commit-First — Implementation Report (report-4ada53af)

Created: 2026 December 19

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

This report covers prompt-4ada53af (change-4ada53af, RC1 wave 1 batch A). FR-01 to FR-09 are implemented in the prescribed order, with one commit or more per step:

- FR-01: the engine stops on request through a `STOP` marker file. It writes `STOPPED.md`, records `stopped: requested` in run.json and exits with code 4. The run log gains model override lines.
- FR-02: `engine_control` holds start, stop, forced stop, reset, run history and gate parsing. engine-mcp uses it and gains `stop_engine`.
- FR-03: Engine screen and routes.
- FR-04: git service, Git screen and routes.
- FR-05: commit proposals (`propose_commit_message`) with a planner trailer on accept.
- FR-06: commit-first approval under one hold of `writer.LOCK`, and the NFR-06 fallback.
- FR-07: the approval-flow findings of change-81d5b289.
- FR-08: the Dashboard cards open their screens, and Waiting for you gains stopped and git entries.
- FR-09: plugin README rows.

Test results:

- V1 to V24 pass.
- M1 to M14 each make the full suite fail (M11 after a test correction, D-33).
- Smoke S1 to S8 pass in headless Chromium.
- The final suite has 1545 passed and 4 skipped, against a baseline of 1460 passed and 4 skipped.
- Both checkers report 0 errors.

There were three stops on conflicts with existing tests. The operator decided all three on 2026-12-19 by extending the assertions; see D-09.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/engine/src/orchestrator.py` | FR-01: `stop_requested`, `StopRequested`, check points (before each model call, after each tool result, at the start of each iteration, after the gates, before the reviewer), stale STOP removal, `STOPPED.md`, rc 4; `_RESET_FILES` gains `STOP` and `STOPPED.md`; override and `engine task=` log lines |
| `ai/engine/doc/guide-engine-operations.md` | §2.1 rows `STOP` and `STOPPED.md`; §5.0 exit 4; Version History 1.38 |
| `ai/core/src/engine_control.py` | FR-02: `STATE_FILES`, `task_error` (moved checks), `start`, `request_stop`, `force_stop`, `reset`, `parse_gates`, `runs`, `run_log`, stopped status in `engine_state` |
| `ai/engine/mcp/server.py` | FR-02: `start_engine` and `reset_engine` through `engine_control`; new `stop_engine` |
| `ai/webui/src/plugins/engine/plugin.yaml`, `routes.py`, `screen.js` | FR-03 (new) |
| `ai/webui/src/services/git.py` | FR-04 (new) |
| `ai/webui/src/plugins/git/plugin.yaml`, `routes.py`, `screen.js` | FR-04 (new) |
| `ai/webui/src/chat/proposals.py` | FR-05: `validate_commit`, commit kind in `record`, `decide(hash=)`, `annotate`, `context_line`; commit proposals left out of `pending_all` |
| `ai/webui/src/chat/tools.py` | FR-05: `propose_commit_message` |
| `ai/webui/src/chat/runner.py` | FR-05 to FR-07: commit accept and edit, the commit-first request, commit and approve, the lock-aware supersede checks, a single scan per view, the O-06 text |
| `ai/webui/src/services/approvals.py` | FR-06: `approve(commit_first=...)` |
| `ai/webui/src/server.py` | FR-06: `POST /api/reviews/commit-first` (D-20) |
| `ai/webui/src/services/status.py` | FR-08: `rc1_entries`, `with_rc1_entries` (new functions), called from `dashboard` and `cached_dashboard` |
| `ai/webui/src/plugins/dashboard/screen.js` | FR-08: clickable Engine and Git cards; stopped and git entries |
| `ai/webui/src/plugins/README.md` | FR-09: §4.0 rows engine and git; Version History 1.3 |
| `ai/webui/static/chat.js` | FR-03/FR-05: `openItem(null, {send})`; FR-05: commit proposal card; FR-06: review card actions |
| `ai/webui/static/app.css` | Sections `/* engine */` (and the Dashboard card rule, D-10) and `/* git */` |
| `tests/engine/test_engine_stop.py` | V1 to V5 (new) |
| `tests/core/test_engine_control_rc1.py` | V6 to V12 (new) |
| `tests/webui/test_webui_engine_screen.py` | V13 to V15, V24 engine (new) |
| `tests/webui/test_webui_git.py` | V16 to V19, FR-08 entries, V24 git and dashboard (new) |
| `tests/webui/test_webui_commit_first.py` | V20 to V23 (new) |
| `tests/webui/test_webui_screens.py`, `test_webui_chat_services.py`, `test_webui_chat_routes.py`, `test_webui_chat_settings.py` | One expected list extended each (D-09, operator decisions 2026-12-19) |
| `dev/reports/report-4ada53af-webui-engine-git-commit-first.md` | This report |
| `dev/prompt/closed/prompt-4ada53af-webui-engine-git-commit-first.md` | Moved from `dev/prompt/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Suite** (`python3 -m pytest tests/engine tests/webui tests/core`, Python 3.13):

| Run | Result |
|---|---|
| Baseline at d55bb18 | 1460 passed, 4 skipped |
| Final at 4632ae6 | 1545 passed, 4 skipped |

**V1 to V24** (85 tests, all pass):

| Check | Tests |
|---|---|
| V1 | `test_v1_loop_stop_before_second_model_call`, `test_v1_worker_mode_stop_before_first_model_call`, `test_v1_reviewer_mode_honours_stop` |
| V2 | `test_v2_stop_during_tool_call_lets_the_call_finish` |
| V3 | `test_v3_stale_stop_removed_and_ignored`, `test_v3_fresh_stop_is_kept` |
| V4 | `test_v4_reset_removes_stop_and_stopped`, `test_v4_reset_mode_through_main` |
| V5 | `test_v5_model_override_lines`, `test_v5_no_override_no_line` |
| V6, V7 | `test_v6_*` (running, untracked task with the old message, task document error, pending stop, invalid mode), `test_v7_*` |
| V8, V9 | `test_v8_force_stop_*`, `test_v9_*`, `test_request_stop_writes_requester_and_time` |
| V10, V11 | `test_v10_parse_gates`, `test_v11_runs`, `test_v11_current_log_of_live_run_is_running` |
| V12 | `test_v12_*` (engine-mcp keys unchanged, error format, `stop_engine`) |
| V13 | `test_v13_routes`, `test_v13_start_refuses_while_run_json_running`, `test_v13_bad_bodies`, `test_v13_runs_and_run_view` |
| V14 | `test_v14_forced_fallback`, `test_v14_no_force_when_the_run_ended` |
| V15 | `test_v15_log_lines_published_once`, `test_v15_follower_runs_with_the_app` |
| V16 | `test_v16_status_diff_commit`, `test_v16_rename_and_delete`, `test_v16_markers_approval_and_remote`, `test_v16_environment_and_timeouts` (GIT_TERMINAL_PROMPT, GIT_EDITOR, timeouts, stdin), `test_v16_timeout_fails`, `test_v16_routes`, `test_v16_route_outside_repository` |
| V17 | `test_v17_rejected_push_conflict_abort_then_rebase_and_push`, `test_v17_rebase_continue`, `test_v17_no_upstream` |
| V18 | `test_v18_refused_paths` (9 cases), `test_v18_directory_path_refused`, `test_v18_failed_commit_unstages_added_paths`, `test_v18_diff_refuses_paths` |
| V19 | `test_v19_post_routes_refused` (9 POST routes; no token 403, no cookie 401, foreign Origin 403) |
| V20 | `test_v20_validation` |
| V21 | `test_v21_accept_commit_proposal`, `test_v21_git_screen_commit_has_no_trailer`, `test_v21_accept_refused_when_no_longer_valid` |
| V22 | `test_v22_commit_first`, `test_v22_failing_commit_approves_nothing`, `test_v22_commit_and_approve_without_planner`, `test_v22_commit_first_refused_when_committed`, `test_v22_chat_js_static` |
| V23 | `test_v23_no_supersede_while_the_lock_is_held`, `test_v23_approved_wins_over_superseded` (both orders), `test_v23_closed_proposed_change_of_an_open_item`, `test_v23_not_needed_409_text`, `test_v23_view_scans_once` |
| V24 | `test_v24_engine_screen_static`, `test_v24_git_screen_static`, `test_v24_dashboard_cards_static` |
| FR-08 | `test_fr08_push_rejected_and_rebase_entries`, `test_fr08_stopped_entry_and_placement` |

**Mutations** (each applied in its own copy of the working tree; full suite; not committed). An unmutated control copy passed all 1545 tests.

| Mutation | Result | Failing tests |
|---|---|---|
| M1 stop check before model calls removed | killed (2) | `test_v1_worker_mode_stop_before_first_model_call`, `test_v1_reviewer_mode_honours_stop` |
| M2 STOP not removed on stop | killed (2) | `test_v1_loop_stop_before_second_model_call`, `test_v1_worker_mode_stop_before_first_model_call` |
| M3 stale STOP rule removed | killed (1) | `test_v3_stale_stop_removed_and_ignored` |
| M4 reset keeps STOPPED.md | killed (2) | `test_v4_reset_removes_stop_and_stopped`, `test_v4_reset_mode_through_main` |
| M5 start ignores task_error | killed (14) | `test_v6_*` (4), `test_v12_start_engine_errors_keep_format`, 9 existing engine-mcp tests |
| M6 force_stop does not record forced | killed (1) | `test_v8_force_stop_ends_the_process_group` |
| M7 engine_state ignores stopped | killed (3) | `test_v9_stopped_status`, `test_v8_force_stop_ends_the_process_group`, `test_fr08_stopped_entry_and_placement` |
| M8 parse_gates drops malformed lines | killed (1) | `test_v10_parse_gates` |
| M9 runs() without deduplication | killed (2) | `test_v11_runs`, `test_v13_runs_and_run_view` |
| M10 commit without the status check | killed (4) | `test_v20_validation`, `test_v21_accept_refused_when_no_longer_valid`, `test_v18_directory_path_refused`, `test_v18_diff_refuses_paths` |
| M11 GIT_TERMINAL_PROMPT not set | survived at first, killed after 4632ae6 (D-33) | `test_v16_environment_and_timeouts` |
| M12 accept without the trailer | killed (2) | `test_v21_accept_commit_proposal`, `test_v22_commit_first` |
| M13 commit-first approves after a failed commit | killed (1) | `test_v22_failing_commit_approves_nothing` |
| M14 supersede during the lock | killed (1) | `test_v23_no_supersede_while_the_lock_is_held` |

**Smoke** (headless Chromium, 1440x900). The fixture project uses a stub planner, whose reply to a commit request calls `propose_commit_message`, and a stub orchestrator script that writes engine log lines and honours `STOP`:

| Step | Result |
|---|---|
| S1 | Pass. The Engine screen lists `bbbbbbb2 · Beta title` as ready. Start with the worker override `other-model` gives the status running, and the status card marks the worker 'override' |
| S2 | Pass. The log streams (`worker step` lines appear while the run is live). The Gates filter shows only the two gate lines of iteration 1 |
| S3 | Pass. After Stop, with the confirm accepted, the status is stopped and the card shows the STOPPED.md text with `Requested by: webui`. `STOPPED.md` is on disk |
| S4 | Pass. Reset (confirm accepted) gives the status idle and removes `run.json` and `STOPPED.md` |
| S5 | Pass. Run history lists the run. Selecting it shows its gate table with syntax PASS and pytest FAIL |
| S6 | Pass. On the Git screen, a selected `notes/smoke.txt` shows its diff (`+smoke line`). With the message typed, 'Commit 1 file(s)' creates `docs: smoke notes` without a trailer, and History lists it |
| S7 | Pass. 'Draft message with planner' for `notes/draft.txt` produces a commit card in the chat. Accept commits `docs: smoke draft` with `Co-Authored-By: planner (local:planner-model)`, and the card shows the hash |
| S8 | Pass. Work items → Review and approve on `f0f0f0f1` (uncommitted change) → 'Commit documents, then approve' → the planner's commit-first card → Accept. The review shows approved. HEAD is `approve: f0f0f0f1 change` and HEAD~1 is `docs(f0f0f0f1): change documents` with the trailer |

Browser console: the two confirm dialogs (Stop, Reset) and no other message, error or page error.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (the same: three `metadata.schema_type` warnings and one anchor in design documents) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

| ID | Item |
|---|---|
| D-01 | V1 has worker-mode and reviewer-mode variants. M1 removes only the check before model calls; in loop mode the other check points would still stop the run, so a mode with a single phase is what makes M1 observable |
| D-02 | The orchestrator logs `engine task=<first line of the task, at most 300 characters>` after its start lines. No existing start line holds the task, and `runs()` needs it (FR-02) |
| D-03 | `engine_state` adds `stopped_detail` and `stopped` only when the status is stopped, because an existing test asserts the exact result dict of other states |
| D-04 | `engine_control.start` also refuses while the pid it launched (`mcp-run.json`) is alive and run.json does not name it yet. Without this, two starts within that window would launch two engines |
| D-05 | The Engine screen's override pickers list only the models of the role's provider. `--worker-model` and `--reviewer-model` take a model name, and the provider stays the role's; the prototype lists every provider |
| D-06 | `engine.log` events carry `from`, the index of their first line, besides `{run, lines}`; `GET /runs/{id}` also returns `from`. The screen joins the snapshot and the stream without duplicates or gaps |
| D-07 | `runs()`: outcome `rc=null` for a log without an end line that is not the live run's; a `run_type` field (loop or audit, from the recipe line) is added |
| D-08 | `chat.js` `openItem(uuid, focus)`: a null uuid opens the Project session, and `focus.send` sends an operator message (`sendText`). FR-03 ('Ask planner', 'Return to stage') and FR-05 ('Draft message with planner') need it. The change was made in step 3, while deliverable.files names chat.js for FR-05 and FR-06 |
| D-09 | Existing assertions extended by operator decisions of 2026-12-19, one item each. `test_webui_screens.py::test_t10_routes` gains `("engine", "Engine", 50)` and `("git", "Git", 90)`. `test_webui_chat_services.py::test_t8_offered_tools_and_call_time_refusal`, `test_webui_chat_routes.py::test_t9_message_reply_with_tool_round` and `test_webui_chat_settings.py::test_t8_tool_list` gain `propose_commit_message`. `GUI_TOOL_NAMES` places the tool before `assess_approval`, so the approvals tests stay unchanged |
| D-10 | CSS rules are scoped under `.engine-screen` and `.git-screen`. The Dashboard rule `.card.dash-open` (pointer cursor for FR-08) is in the `/* engine */` section, because only the two sections may be added. The header comment of app.css is unchanged; each section's heading comment names change-4ada53af |
| D-11 | In worker and reviewer modes, `STOPPED.md` records `Iteration: 1` |
| D-12 | Log filter markers (FR-03). A message `phase start phase=WORKER` starts the worker part and `phase start phase=REVIEWER` the reviewer part. `work phase rc=`, `review phase rc=` and `loop iteration` end them. Lines without the log's time prefix belong to the line before. Gates are the messages that start with `gate=` |
| D-13 | `GET /api/git/diff-stat?path=…` was added: the Draft request sends `git diff --stat`, which none of the FR-04 routes give |
| D-14 | Git status code `U` for unmerged paths, besides M, A, D, R and ??. A rename entry carries `orig`, and a commit of a renamed path includes the old path, so the deletion is committed with it |
| D-15 | Git commands run from the repository's top level, and paths are repository-relative as `git status` prints them. Commit-first converts the project-relative stage documents with the git prefix |
| D-16 | `pull_rebase`, `rebase_continue` and `rebase_abort` hold `writer.LOCK`, because they change the working tree; fetch and push do not. The git POST routes also hold the plugin context's write lock, so GUI git writes run one at a time |
| D-17 | When a commit fails after `git add` of untracked paths, `git rm --cached` takes those paths out of the index, so they stay untracked and no reset command runs |
| D-18 | `log()` lists HEAD and its upstream (`git log HEAD @{u}`), so commits from the remote can carry the remote chip. Without an upstream, every commit is `not_pushed` |
| D-19 | A push without an upstream answers 409 'the branch has no upstream; push it once from a terminal'. The screen disables Push in that case |
| D-20 | `server.py` gains `POST /api/reviews/commit-first`. Reviews and replies belong to the chat service of `_add_chat_routes`, which a plugin cannot reach. `POST /api/approvals` gains an optional `commit_message` for the NFR-06 path |
| D-21 | The model in the commit trailer is the model of the reply that recorded the proposal (the last event before it that names a model), else the session's model |
| D-22 | The review card offers the NFR-06 message field with 'Commit and approve' when the review has no planner (`planner: false`) or the session's model is unavailable. Otherwise it offers 'Commit documents, then approve' |
| D-23 | Commit-first order under one hold of `writer.LOCK`: review check, re-scan, commit, status write, approve.py. The accepted decision (with the hash) is appended as soon as the commit exists. If approve.py then fails, the proposal stays accepted, a failed approval event is recorded and the review stays open |
| D-24 | Commit proposals are left out of `proposals.pending_all`: the Documents screen and the Dashboard list document proposals by kind and target. A commit proposal is decided on its chat card |
| D-25 | A commit proposal supersedes the earlier pending commit proposals of the same path set, as document proposals do for the same op, uuid, doc and group |
| D-26 | `chat/reviews.py` is unchanged. The FR-06 and FR-07 logic lives in `runner.py` and `approvals.py`, where the checks run |
| D-27 | FR-07 F-01 uses a non-blocking acquire of `writer.LOCK`, and the supersede check then runs while holding the lock, so an approval cannot start in the middle of it |
| D-28 | FR-07 O-07: with an open review, a view's status comes from the same report (`items.approval_stages`, `items._next_action`), so the view scans once whether fresh or not |
| D-29 | FR-08: the 'Push rejected' entry is derived from a diverged branch (ahead and behind after the last fetch), the state in which a push is rejected, because no push result is stored. The stopped and git entries are computed on each call, like the session entries |
| D-30 | V18 has a directory case: a commit of `ai`, `ai/` or `ai/workspace` is refused. git would commit every change under a directory, and the case makes M10 observable |
| D-31 | V20 to V23 are in `test_webui_commit_first.py`; the FR-08 entry tests and V24 for git and the dashboard are in `test_webui_git.py` |
| D-32 | The forced fallback of `POST /api/engine/stop` runs `force_stop` only if the same pid is still live after `FORCE_DELAY` |
| D-33 | M11 first survived: the container sets `GIT_TERMINAL_PROMPT=0` in its own environment, which `run()` merges. `test_v16_environment_and_timeouts` now sets conflicting values first (commit 4632ae6). Rerunning M11 against the changed test fails it |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- `guide-engine-operations.md` §2.3 says that audit files are preserved, but `_RESET_FILES` removes `audit-index.md` and `audit-report.md` (pre-existing).
- `scope.signal_files` does not protect `STOP` and `STOPPED.md` from worker writes.
- `ai/core/README.md` does not describe the new `engine_control` functions (not a deliverable).
- A `STOP` written within the file system's timestamp granularity of a run's start could be judged stale and removed.
- `GIT_SSH_COMMAND` is not set: an ssh passphrase prompt on a terminal is ended by the timeout, not refused at once.
- Batch C1 (change-c33c9452) may also add rows and a Version History 1.3 to `plugins/README.md`, which would give a merge conflict.
- A review card's committed flags are those of the review's opening. After a commit outside the GUI the card still offers commit-first, which then answers 409 '…committed; use Approve'.
- `runner.py` now uses two private helpers of `services/items.py` (`_git_prefix` already, `_next_action` new).
- An untracked file does not refresh the Git screen until another state event (LC3-03, pre-existing).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- Branch: `claude/exciting-sagan-609v45`
- Starting commit: `d55bb18` (origin/main)

| Commit | Step |
|---|---|
| `aedfefd` | 1 feat(engine): engine Stop (FR-01) |
| `ef87057` | 2 feat(core): engine control (FR-02) |
| `3ecedf4` | 3 feat(webui): Engine screen (FR-03) |
| `902d4ea` | 4 feat(webui): git service and Git screen (FR-04) |
| `b49d97b` | 5 feat(webui): commit proposals and commit-first (FR-05, FR-06) |
| `d8907a6` | 6 feat(webui): approval-flow findings (FR-07) |
| `f93812a` | 7 feat(webui): dashboard cards, plugin docs (FR-08, FR-09) |
| `4f1ba9e` | test(webui): V18 directory case |
| `4632ae6` | test(webui): V16 environment check independent of the host environment |
| (this commit) | docs(dev): this report |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-19 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
