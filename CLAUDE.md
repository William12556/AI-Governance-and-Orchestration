Created: 2026 July 02

# Project Context

## 1.0 Project

**Name:** AI-Governance-and-Orchestration
**Description:** Governance and orchestration framework for AI agents with frontier and open-weight models. Governance models are loadable packages; software engineering is the one currently provided.
**Technology stack:** Python 3.11+; OpenAI Python SDK, MCP Python SDK, PyYAML, Rich (engine, engine-mcp); Anthropic Python SDK (optional, `anthropic` provider kind); aiohttp, PyYAML (web GUI)
**Target platform:** macOS 14+ (Apple Silicon) required for the MLX/oMLX worker/reviewer profile; the framework tooling itself (`ai/webui/`, `ai/engine/`) is otherwise platform-agnostic Python.

This repository is the framework itself, not a project consuming it. This file governs Claude Code sessions editing `ai/engine/`, `ai/webui/`, or other framework source, invoked via a `dev/` T03 prompt.

## 2.0 Commands

| Action | Command |
|---|---|
| Install (engine) | `pip install -r ai/engine/requirements.txt` |
| Install (web GUI) | `pip install -r ai/webui/requirements.txt` |
| Install (tests) | `pip install pytest` |
| Test | `python3 -m pytest tests/engine tests/webui -v` in the engine environment. Also verify changes against the T03 prompt's success criteria and direct source review. |
| Governance checks | `python3 ai/engine/src/linter.py dev` and `python3 ai/engine/src/protocol_checker.py dev`; no code linter configured |
| Release | `bin/release.sh <version>` publishes the `ai/` tarball installed by `bin/bootstrap.sh`; not a Python package |

## 3.0 Code Style

- Python 3.11+, PEP 8
- Type hints on new functions
- Docstrings matching existing module convention (see `ai/webui/src/server.py`, `ai/engine/src/orchestrator.py`)

## 4.0 Repository Conventions

**Branches:** Claude Code cloud sessions commit to their session branch and push it; they do not merge into `main`. The operator merges into `main` after planner review, then deletes the branch.
**Commits:** Conventional Commits (`feat:`, `fix:`, `docs:`) with a descriptive body.
**Questions (operator decision 2026-12-26):** Cloud sessions ask no questions in the session. A question, an open decision or a choice between readings goes into the final report (implementation report or audit report), in a section "Questions for the planner", with the options, a recommendation and the reading that the session used. If a conflict prevents one part of the work, the session leaves this part out, completes the others, reports the conflict there, pushes and stops. The planner answers.

**Git workflow (operator decision 2026-12-17):**

- Other writers push to `main` (nightly scheduled reports, cloud sessions). Treat a local `main` as possibly stale.
- Before any merge or commit on `main`: `git fetch origin`, then `git pull --ff-only origin main`. Stop and report if this fails.
- Session branches are merged with `git merge --ff-only origin/<branch>`. If `main` has moved since the branch started, published commits whose hashes are cited in `dev/` documents are not rebased; `git merge --no-ff --no-edit origin/<branch>` is used instead, and the merge commit is reported.
- A rejected push: `git pull --no-rebase --no-edit origin main`, check `git log --oneline -5`, push again. `main` is never force-pushed.
- Planner edits are not committed to `main` while a cloud session implements, unless the edited files cannot conflict and a merge commit is acceptable.
- After a merge, the session branch is deleted on `origin` and locally (`git push origin --delete <branch>`; `git branch -d <branch>`); `-d`, not `-D`, so unmerged work is never deleted.
- Cloud sessions start from the latest `origin/main`, never rebase or force-push commits already pushed, and never push to `main`.

## 5.0 Governance

| Artifact | Location |
|---|---|
| Governance | `ai/governance/software-engineering/governance.md` |
| Primer | `ai/governance/software-engineering/primer.md` |
| Framework dev artefacts (issues, changes, prompts, design, requirements, proposals, reports) | `dev/` — this repository has no `ai/workspace/`; each downstream project keeps its own. Rules: `dev/README.md`; open work: `dev/task.md` |
| Templates | `ai/governance/software-engineering/templates/` |
| Layout | Framework-owned `ai/engine/`, `ai/core/`, `ai/webui/`, `ai/governance/<model>/`, `ai/profiles/`; see `dev/proposals/proposal-5bcd46ad-ai-go-pivot.md` §4.0–5.0 |

Source-code changes (`ai/engine/`, `ai/webui/`, `bin/`) require the standard T06 issue → T07 change → T03 prompt workflow (P04.1) unless they qualify for the trivial change exemption (P04.12). Read `ai/governance/software-engineering/governance.md` and `ai/governance/software-engineering/primer.md` before implementing any T03 prompt.

## Version History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-07-02 | Initial document |
| 0.2 | 2026-09-25 | Project rename: LLM-G&O → AI-G&O (report-rename-ai-go-2026-09-25) |
| 0.3 | 2026-09-25 | change-5bcd46ad: layout and terminology migration (engine and governance paths; AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp) |
| 0.4 | 2026-09-25 | Review corrections: description reflects the pivot; technology stack adds OpenAI SDK; target platform covers ai/engine/; pytest install, governance checks and release commands added; ai/workspace/ statement corrected; layout row added |
| 0.5 | 2026-10-01 | Terminology: Strategic Domain → planner, Tactical Domain → worker and reviewer (change-155cc014) |
| 0.6 | 2026-10-01 | Technology stack: optional Anthropic SDK (change-82dbf16a, audit-14e05e35 L-07) |
| 0.7 | 2026-10-15 | Branches: cloud sessions work on their session branch; operator merges fast-forward only after planner review |
| 0.8 | 2026-10-23 | §5.0: pointers to dev/README.md and dev/task.md |
| 0.9 | 2026-10-23 | Component layout: ai/src/ → ai/webui/, ai/core/ added to layout; overwatch install, test and docstring paths updated (change-14cf601f) |
| 0.10 | 2026-12-17 | §4.0: git workflow rules (fetch and pull before merging, merge commit when `main` has moved, no force-push, branch deletion with `-d`) after a rejected push caused by a nightly report commit (operator decision 2026-12-17) |
| 0.11 | 2026-12-21 | Technology stack, install row and docstring reference: the former read-only monitor removed; web GUI named instead (change-9d647a8e, FR-05) |
| 0.12 | 2026-12-26 | §4.0: cloud sessions ask no questions in the session; questions go into the final report for the planner (operator decision 2026-12-26) |

---

Copyright (c) 2026 William Watson. MIT License.
