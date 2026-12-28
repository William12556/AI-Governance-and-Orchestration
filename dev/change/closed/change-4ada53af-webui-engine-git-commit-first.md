Created: 2026 December 19

```yaml
change_info:
  id: "change-4ada53af"
  title: "RC1 batch A: engine Stop, Engine screen, Git screen, commit-first approvals"
  date: "2026-12-19"
  status: "verified"
  priority: "high"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-4ada53af"
    issue_iteration: 1
    prompt_ref: "prompt-4ada53af"

source:
  type: "issue"
  reference: "issue-4ada53af"
  description: "RC1 batch A, wave 1 (design-7d400678 v1.24 §14.1); runs in parallel with change-c33c9452 (batch C1) under §14.2 and dev/README.md §7.1."

scope:
  summary: >
    The engine gains a Stop that ends a run and keeps its state (DEP-01,
    design §12.0). ai/core/src/engine_control.py gains start, stop, reset,
    run history and gate parsing, and engine-mcp uses it and gains a
    stop_engine tool. Two new plugins, engine and git, provide the Engine
    and Git screens of FR-09 and FR-12 after the prototype views vEngine and
    vGit (design §7.13). The planner can propose commit messages (a new
    proposal kind). Review cards offer "Commit documents, then approve"
    (FR-07-03). The approval-flow findings deferred from change-81d5b289 are
    resolved.
  affected_components:
    - { name: "engine", file_path: "ai/engine/src/orchestrator.py", change_type: "modify" }
    - { name: "engine-mcp", file_path: "ai/engine/mcp/server.py", change_type: "modify" }
    - { name: "engine control", file_path: "ai/core/src/engine_control.py", change_type: "modify" }
    - { name: "git service", file_path: "ai/webui/src/services/git.py", change_type: "add" }
    - { name: "approvals", file_path: "ai/webui/src/services/approvals.py", change_type: "modify" }
    - { name: "chat proposals, tools, reviews, runner", file_path: "ai/webui/src/chat/", change_type: "modify" }
    - { name: "dashboard status", file_path: "ai/webui/src/services/status.py", change_type: "modify" }
    - { name: "engine plugin", file_path: "ai/webui/src/plugins/engine/", change_type: "add" }
    - { name: "git plugin", file_path: "ai/webui/src/plugins/git/", change_type: "add" }
    - { name: "front end", file_path: "ai/webui/static/chat.js, ai/webui/static/app.css, ai/webui/src/plugins/dashboard/screen.js", change_type: "modify" }
    - { name: "guides", file_path: "ai/engine/doc/guide-engine-operations.md, ai/webui/src/plugins/README.md", change_type: "modify" }
    - { name: "tests", file_path: "tests/", change_type: "add" }
  affected_designs:
    - { design_ref: "design-7d400678 v1.24", sections: ["§5.2", "§7.4", "§7.5", "§7.7", "§7.13", "§8.3", "§8.4", "§12.0"] }
  out_of_scope:
    - "Task register, pause state and the refusal of runs for paused items (batch B)"
    - "Audit screen and ad-hoc audit start (batch B); audit runs started elsewhere are listed in the run history"
    - "Tests and Logs screens (batch C1, parallel)"
    - "Branch commands, conflict resolution in the GUI (requirements §8.0)"
    - "Changes to design-7d400678 or requirements-7d400678 (planner only)"

rational:
  problem_statement: "See issue-4ada53af."
  proposed_solution: "FR-01 to FR-09 below; precisions in prompt-4ada53af."
  requirements:
    - id: "FR-01"
      finding: "DEP-01, FR-09-03, design §12.0"
      text: >
        Engine Stop. The orchestrator checks for <state_dir>/STOP before each
        model call and between tool calls, phases and iterations. On STOP it
        lets the current tool call finish, writes STOPPED.md (time, iteration,
        phase, requester from STOP), records stopped: "requested" in run.json,
        removes STOP and ends with exit code 4. All other state files stay.
        A STOP older than the run's start is removed with a log warning and
        ignored. --mode reset also removes STOP and STOPPED.md. Exit code 4
        and both files are documented in guide-engine-operations.md.
    - id: "FR-02"
      finding: "design §7.5, §13.0"
      text: >
        engine_control.py gains start (the checks and detached launch now in
        engine-mcp's start_engine, plus worker and reviewer model overrides),
        request_stop, force_stop (SIGTERM to the process group; the GUI then
        records stopped: "forced"), reset, run history and gate parsing.
        engine_state reports a stopped status. engine-mcp calls these
        functions with unchanged tool output and gains a stop_engine tool.
    - id: "FR-03"
      finding: "FR-09, prototype vEngine"
      text: >
        Engine screen (plugin engine, order 50): status card; start card for
        an item that is ready to run, with the run type and one-run model
        overrides marked as overrides; Stop (with the 60-second forced
        fallback) and Reset (confirmed); SHIP leads to the acceptance review;
        BLOCKED shows BLOCKED.md and offers Return to stage; the current or
        selected run with a gate table per iteration and the log filtered to
        All, Worker, Reviewer or Gates, streamed while running; run history
        including stopped and audit runs; "Ask planner about this run".
    - id: "FR-04"
      finding: "FR-12, prototype vGit, design §7.7"
      text: >
        Git service and screen (plugin git, order 90): changes grouped by work
        item with Other, selectable per group and file; diff of a selected
        file; commit of the selected files; history with approval, not-pushed
        and remote markers; fetch with ahead and behind counts; push; a
        rejected push offers Pull (rebase), then push; a stopped rebase lists
        the conflicting files and offers continue or abort. No branch
        commands; the current branch is shown.
    - id: "FR-05"
      finding: "FR-04-06, FR-12-02, design §8.3, §8.4"
      text: >
        Commit-message proposals: a proposal tool propose_commit_message
        (kind commit) and "Draft message with planner" in the Git screen.
        Accept commits the proposal's paths with a Co-Authored-By trailer
        naming the planner model; edit and reject work as for documents. A
        message written by the operator carries no trailer.
    - id: "FR-06"
      finding: "FR-07-03, design §7.4"
      text: >
        A review card whose stage documents are uncommitted offers "Commit
        documents, then approve" next to approval without commit. It obtains
        a commit-message proposal for exactly those documents; accepting it
        commits them and then approves under the writer lock. With no usable
        model, an editable default message is offered (NFR-06). A failed
        commit approves nothing.
    - id: "FR-07"
      finding: "audit-81d5b289 F-01, F-02; report-81d5b289 O-06, O-07"
      text: >
        The supersede checks in the session view and in open_review are
        skipped while writer.LOCK is held; tests cover approved winning over
        superseded in both event orders and a closed proposed change of an
        open item; the 409 text for a stage that no longer needs approval
        does not suggest Review and approve; a session view runs stages.scan
        once.
    - id: "FR-08"
      finding: "FR-08-02, FR-14-01"
      text: >
        Dashboard: the Engine and Git cards open their screens; Waiting for
        you gains entries for a stopped run and for a rejected push or a
        stopped rebase, if not already present, added in separate functions
        (design §14.2).
    - id: "FR-09"
      finding: "plugins README"
      text: >
        ai/webui/src/plugins/README.md §4.0 gains rows for engine and git
        (rows only; batch C1 adds its own rows).
  alternatives_considered:
    - "A machine-readable gate record written by the engine: rejected (DP-03, operator decision 2026-12-18)"
    - "Splitting batch A into two sessions: rejected (operator decision 2026-12-19: one session with checkpoints)"
  benefits:
    - "Engine runs, stops and commits are done in the GUI; FR-07, FR-09 and FR-12 are complete"
  risks:
    - "Size: the session may run out of context; mitigated by the fixed step order with a commit per step and a continuation session on the same branch"
    - "Git operations depend on the operator's credentials; prompts are disabled so a missing credential fails instead of hanging"

technical_details:
  current_behavior: "See issue-4ada53af behavior.actual."
  proposed_behavior: "FR-01 to FR-09 above; precisions in prompt-4ada53af."
  implementation_approach: "Claude Code cloud session per prompt-4ada53af on a session branch, in parallel with change-c33c9452; planner review; operator merge (CLAUDE.md §4.0); one verification audit (P02.10.1); the combined live check after hardening (dev/README.md §7.1)."
  code_changes:
    - { component: "engine", file: "ai/engine/src/orchestrator.py", change_summary: "FR-01", functions_affected: ["stop checks", "main_async end record", "reset_state"] }
    - { component: "engine control", file: "ai/core/src/engine_control.py", change_summary: "FR-02", functions_affected: ["start", "request_stop", "force_stop", "reset", "runs", "parse_gates", "engine_state"] }
    - { component: "engine-mcp", file: "ai/engine/mcp/server.py", change_summary: "FR-02", functions_affected: ["start_engine", "reset_engine", "stop_engine (new)"] }
    - { component: "plugins", file: "ai/webui/src/plugins/engine/, ai/webui/src/plugins/git/", change_summary: "FR-03, FR-04", functions_affected: ["new"] }
    - { component: "chat and approvals", file: "ai/webui/src/chat/, ai/webui/src/services/approvals.py", change_summary: "FR-05 to FR-07", functions_affected: ["proposal kinds", "tools", "reviews", "approve"] }
  interface_changes:
    - "Engine exit code 4 (stopped); state files STOP and STOPPED.md; run.json field stopped"
    - "engine-mcp tool stop_engine"
    - "Routes under /api/engine/ and /api/git/; proposal kind commit; chat tool propose_commit_message"

dependencies:
  external: []

testing_requirements:
  test_approach: "Unit tests per FR, route tests through the security middleware, a temporary git repository with a bare remote for the git service, the existing orchestrator test harness for Stop, static front-end checks, mutations (not committed) and a headless Chromium smoke."
  test_cases:
    - "See prompt-4ada53af testing.unit_tests V1 to V24 and smoke S1 to S8"
  regression_scope: ["tests/engine", "tests/webui", "tests/core"]
  validation_criteria:
    - "Full suite passes; both checkers 0 errors on dev/; the prompt's mutations killed; smoke steps pass"

implementation:
  effort_estimate: "two to three days of session work"
  implementation_steps:
    - "Baseline; step 1 engine Stop; step 2 engine control and engine-mcp; step 3 Engine screen; step 4 git service and Git screen; step 5 commit proposals and commit-first; step 6 approval-flow findings; step 7 dashboard and docs; mutations; smoke; report. One commit per step at least."
  rollback_procedure: "Revert the implementation commits; the engine without the stop checks ignores STOP files."
  deployment_notes: "Propagate to solax-modbus for the combined live check after hardening."

traceability:
  related_changes: ["change-c33c9452", "change-81d5b289", "change-6e97d1c0"]
  related_issues: ["issue-4ada53af"]

notes: "RC1 batch A (design-7d400678 v1.24 §14.1). RC1 rules of dev/README.md §7.1 apply."

version_history:
  - version: "1.0"
    date: "2026-12-19"
    changes: ["Initial change record"]
  - version: "1.1"
    date: "2026-12-19"
    changes: ["Status approved by the operator; runs in parallel with change-c33c9452 (wave 1)"]
  - version: "1.2"
    date: "2026-12-28"
    changes: ["Status verified: audit-4ada53af-verification-2026-12-20, findings closed by change-f7120c1b; RC1 live check passed (test-7d400678-live-check-rc1 sections 12.0 and 13.0)"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "change"
```

Copyright (c) 2026 William Watson. MIT License.
