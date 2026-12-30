Created: 2026 June 18

# Engine Orchestration Reference

---

## Table of Contents

- [1.0 Configuration](#10-configuration)
- [2.0 State Directory](#20-state-directory)
- [3.0 Invocation](#30-invocation)
- [4.0 Audit Loop](#40-audit-loop)
- [5.0 Web GUI](#50-web-gui)
- [6.0 engine-mcp](#60-engine-mcp)
- [Version History](#version-history)

---

## 1.0 Configuration

`ai/config.yaml` — project-specific; excluded from propagation. Verify `state_dir` after each downstream migration.

| Section | Purpose |
|---|---|
| `omlx` | Inference endpoint URL and default model |
| `mcp_servers` | MCP server command and argument definitions |
| `loop` | `max_iterations` (outer loop cycles), `phase_max_iterations` (inner tool-call iterations per phase), MCP error threshold, tool call cap |
| `context` | `model_context_windows` (per-model entries) and `context_window` (global value), used in that order when the provider gives no live context window, else 32,768 (change-0ba10345); warn/abort budget thresholds |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 State Directory

`ai/state/` — ephemeral, per-task. Created by the orchestrator at runtime.

| File | Signal |
|---|---|
| `task.md` | Task description loaded from T03 prompt |
| `iteration.txt` | Current loop cycle number |
| `work-summary.txt` | Worker phase output |
| `work-complete.txt` | Worker completion signal |
| `review-result.txt` | Cleared before each review phase; not read. The verdict is the reviewer's final response |
| `review-feedback.txt` | Feedback for the next worker iteration, from the reviewer's final response or a gate |
| `.complete` | Success marker |
| `BLOCKED.md` | Failure details; seeds T06 Issue |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Invocation

Run from project root after operator approval of the T03 prompt.

```bash
# Standard loop
python ai/engine/src/orchestrator.py --mode loop \
  --task ai/workspace/prompt/prompt-<uuid>-<n>.md

# With wall-clock time limit (hours)
python ai/engine/src/orchestrator.py --mode loop \
  --task ai/workspace/prompt/prompt-<uuid>-<n>.md \
  --duration 12
```

| Flag | Purpose |
|---|---|
| `--mode` | `worker` \| `reviewer` \| `loop` \| `reset` (default: `loop`) |
| `--task` | Task string or path to task file |
| `--model` | Model for all phases (overrides config default) |
| `--worker-model` | Model for work phase only (loop mode) |
| `--reviewer-model` | Model for review phase only (loop mode) |
| `--max-iterations` | Outer loop cycle limit override |
| `--duration` | Wall-clock time limit in hours (default: no limit) |
| `--config` | Path to config.yaml |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Audit Loop

A read-only codebase quality analysis mode. Uses dedicated recipes (`audit-work.yaml`, `audit-review.yaml`). The worker reads source files, records findings, and marks items in a traversal index. The reviewer checks finding quality and coverage. No source file is written.

State files pre-populated by the planner before launch:

| File | Purpose |
|---|---|
| `audit-index.md` | Ordered list of items to audit; worker marks each `[x]` on completion |
| `audit-report.md` | Append-only findings accumulator |
| `audit-uml.md` | Optional structural map of the target codebase |

Audit criteria assessed per item: style, complexity, error handling, security, conformance, dead code.

```bash
python ai/engine/src/orchestrator.py --mode loop \
  --task ai/workspace/prompt/<uuid>-audit.md \
  --duration 12
```

Without `--duration` the loop runs until all items in `audit-index.md` are marked complete or `max_iterations` is exhausted. High-severity findings are promoted to T06 issues post-run via the standard P03 workflow.

See `docs/guide-audit-loop.md` for an overview and `ai/governance/software-engineering/doc/guide-audit-loop.md` for operational detail.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Web GUI

The web GUI (`ai/webui/start`) is the operator console of a downstream project. Its Dashboard and Engine screens show the engine state, context budget, workflow phase and pending decisions that the former read-only monitor reported; the Work items screen groups documents by UUID. The former monitor and its `ai/dashboard-alerts.md` output are removed (change-9d647a8e). See `ai/webui/doc/guide-webui.md`.

The govwatch TUI is retired (change-5bcd46ad).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 engine-mcp

An MCP server that registers once in Claude Desktop and exposes four tools: `start_engine`, `engine_status`, `reset_engine` and the read-only `work_status` (stage of every work item). Enables the planner to launch and monitor the engine without operator terminal access. In loop and worker mode `start_engine` accepts only a T03 prompt inside `ai/workspace/`, so the pre-run check always applies.

At T03 handoff (P13.3), the operator selects the execution path:

| Option | Who launches the engine | Status notification |
|---|---|---|
| A — Operator executes (all profiles) | Operator runs terminal command | Operator notifies planner |
| B — engine-mcp (Claude Desktop profile only) | Planner calls `start_engine` | Planner calls `engine_status` on request |

Location: `ai/engine/mcp/server.py` (versioned with the engine; replaces the separate ael-mcp repository)
Setup instructions: P10.8 in `ai/governance/software-engineering/governance.md`

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-06-18 | Initial document; content relocated from README.md Orchestration section |
| 1.1 | 2026-09-25 | change-5bcd46ad: engine and governance paths; terms AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp; §5.0 govwatch replaced by overwatch |
| 1.2 | 2026-10-01 | engine-mcp: work_status; tracked prompt tasks only (change-793992ae) |
| 1.3 | 2026-10-01 | Terminology: Strategic Domain → planner, Tactical Domain → worker and reviewer (change-155cc014) |
| 1.4 | 2026-10-01 | Overwatch phase label: Loop execution (audit-14e05e35 M-03, change-82dbf16a) |
| 1.5 | 2026-10-01 | State files: review-result.txt not read (change-82dbf16a iteration 2, audit-14e05e35 follow-up, F-06) |
| 1.6 | 2026-10-23 | Overwatch command path: ai/src/overwatch.py → ai/webui/src/overwatch.py (change-14cf601f) |
| 1.7 | 2026-11-03 | Internal links changed from Obsidian anchor syntax to GitHub heading anchors; Table of Contents formatted as a bulleted list |
| 1.8 | 2026-11-14 | §1.0 `context` row: context-window configuration as built; model directory path and `config.json` removed (report-53b0e016 F-02; change-d42e64a9, change-86c958dd) |
| 1.9 | 2026-12-16 | §1.0 `context` row: the provider's live context window first (change-0ba10345) |
| 1.10 | 2026-12-21 | §5.0: the former read-only monitor removed; section now describes the web GUI (change-9d647a8e, FR-05) |
| 1.11 | 2026-12-30 | Terminology: "human" → "operator" (defined in governance P00.4) |

---

Copyright (c) 2026 William Watson. MIT License.
