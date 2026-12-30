Created: 2026 June 02

# Profile Selection Guide

---

## Table of Contents

- [1.0 Overview](#10-overview)
- [2.0 Decision Criteria](#20-decision-criteria)
- [3.0 Profile Reference](#30-profile-reference)
- [4.0 Trade-offs](#40-trade-offs)
- [Version History](#version-history)

---

## 1.0 Overview

An implementation profile maps the abstract framework roles — planner, worker and reviewer — to concrete tooling. The profile determines the inference backend, execution model, and worker/reviewer context file.

The complete list of profiles is in [ai/profiles/README.md](../ai/profiles/README.md#40-available-profiles). This guide compares three of them; the Mistral API, heterogeneous MLX and Mistral Vibe profiles are not covered here:

| Profile file | Worker and reviewer | Execution |
|---|---|---|
| `mlx_devstral_small_2_2512_6bit.md` | Engine + Devstral (local, MLX) | Automated loop |
| `claude-code.md` | Claude Code (Anthropic API) | Manual, operator-directed |
| `claude-omlx.md` | Claude Code CLI + Devstral (local, MLX) | Manual, operator-directed |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Decision Criteria

Work through the following questions in order:

**Do you have Apple Silicon with at least 24 GB unified memory?**
No → use `claude-code.md` (Claude Code). Apple Silicon is required for local MLX inference.

**Do you want automated worker/reviewer cycles without manual terminal invocations?**
Yes → use `mlx_devstral_small_2_2512_6bit.md` (engine). The orchestrator runs the full loop autonomously.
No → use `claude-omlx.md` if you have Apple Silicon, or `claude-code.md` if you have an Anthropic API key.

**Do you have an Anthropic API key?**
Yes → `claude-code.md` is available regardless of hardware.
No → you must use an MLX profile.

**Summary:**

| Situation | Profile |
|---|---|
| Apple Silicon 24 GB+, want automation | `mlx_devstral_small_2_2512_6bit.md` |
| Apple Silicon 24 GB+, prefer manual control | `claude-omlx.md` |
| Anthropic API key available, no Apple Silicon | `claude-code.md` |
| Anthropic API key available, Apple Silicon | `claude-code.md` or either MLX profile |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Profile Reference

### 3.1 Engine — Automated Execution Loop

**Profile file:** `ai/profiles/mlx_devstral_small_2_2512_6bit.md`

The primary profile. The orchestrator (`orchestrator.py`) runs a worker/reviewer loop autonomously. The planner authors a T03 prompt and issues an engine command; the loop runs to SHIP or BLOCKED without further operator involvement per iteration.

**Prerequisites:**

| Item | Requirement |
|---|---|
| Hardware | Apple M-series, 24 GB+ unified memory |
| Inference server | oMLX running on `http://127.0.0.1:8000` |
| Model | Devstral Small 2 (2512) — download via HuggingFace |
| Python deps | `pip install -r ai/engine/requirements.txt` |
| MCP servers | Filesystem and mcp-ripgrep configured in Claude Desktop |

**Setup:** See [setup-apple-silicon-mlx.md](setup-apple-silicon-mlx.md) for oMLX and model installation.

**Worker/reviewer context file:** `config.yaml` (at `ai/config.yaml`)

**State directory:** `ai/state/`

**Invocation:**
```bash
python ai/engine/src/orchestrator.py --mode loop \
  --task ai/workspace/prompt/prompt-<uuid>-<n>.md
```

[Return to Table of Contents](#table-of-contents)

---

### 3.2 Claude Code

**Profile file:** `ai/profiles/claude-code.md`

Manual profile using Claude Code as the worker and reviewer. The planner authors a T03 prompt; the operator pastes it into Claude Code and directs execution. No automated loop — each iteration is operator-initiated.

**Prerequisites:**

| Item | Requirement |
|---|---|
| Hardware | Any — no GPU required |
| Anthropic API | Valid API key configured |
| Claude Code | `npm install -g @anthropic-ai/claude-code` |
| MCP servers | Filesystem and mcp-ripgrep configured in Claude Desktop |

**Worker/reviewer context file:** `CLAUDE.md` (at project root)

**State directory:** `.claude/`

**Invocation:** Operator pastes T03 prompt into Claude Code session.

[Return to Table of Contents](#table-of-contents)

---

### 3.3 claude-omlx

**Profile file:** `ai/profiles/claude-omlx.md`

Manual profile using the Claude Code CLI pointed at a local oMLX endpoint. Combines the Claude Code interface with local Devstral inference — no Anthropic API calls are made. Execution is operator-directed as with the Claude Code profile.

**Prerequisites:**

| Item | Requirement |
|---|---|
| Hardware | Apple M-series, 24 GB+ unified memory |
| Inference server | oMLX running on `http://127.0.0.1:8000` |
| Model | Devstral Small 2 (2512) |
| Claude Code | `npm install -g @anthropic-ai/claude-code` |
| MCP servers | Filesystem and mcp-ripgrep configured in Claude Desktop |

**Worker/reviewer context file:** `CLAUDE.md` (at project root)

**Invocation:** Operator pastes T03 prompt into Claude Code session configured to use the local oMLX endpoint.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Trade-offs

| Aspect | Engine | Claude Code | claude-omlx |
|---|---|---|---|
| Automation | Full — loop runs autonomously | None — operator-directed | None — operator-directed |
| Inference cost | Zero — local model | Anthropic API billing | Zero — local model |
| Hardware requirement | Apple Silicon 24 GB+ | None | Apple Silicon 24 GB+ |
| Loop control | `orchestrator.py` config | Operator | Operator |
| Audit capability | Yes — `--duration` flag | No | No |
| Setup complexity | Higher | Lower | Medium |
| Iteration speed | Model-dependent (~local throughput) | Claude API speed | Model-dependent |

The engine profile is the only profile that supports the automated audit loop (`audit-work.yaml`, `audit-review.yaml`). See [guide-audit-loop.md](guide-audit-loop.md).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-06-02 | Initial document |
| 1.1 | 2026-06-14 | Relocated paths under ai/: state → ai/state/ralph/, workspace/ → ai/workspace/ |
| 1.2 | 2026-06-16 | Updated profile filename references: mlx_devstral_small_2_2512_Q8.md → mlx_devstral_small_2_2512_6bit.md |
| 1.3 | 2026-07-16 | mcp-grep → mcp-ripgrep in §3.1, §3.2, §3.3 prerequisites tables |
| 1.4 | 2026-09-25 | change-5bcd46ad: layout and terminology migration (engine and governance paths; AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp) |
| 1.5 | 2026-09-29 | Profile file name corrected: claude.md → claude-code.md |
| 1.6 | 2026-10-01 | Terminology: Strategic Domain → planner, Tactical Domain → worker and reviewer (change-155cc014) |
| 1.7 | 2026-10-01 | Terminology: worker/reviewer context file (audit-14e05e35 M-03, change-82dbf16a) |
| 1.8 | 2026-11-03 | Internal links changed from Obsidian anchor syntax to GitHub heading anchors; Table of Contents formatted as a bulleted list |
| 1.9 | 2026-11-14 | Layout conformance with README.md v4.5: Table of Contents lists the H2 sections only (dev/task.md work item 7a) |
| 1.10 | 2026-11-25 | §1.0: refers to ai/profiles/README.md §4.0 as the complete profile list (report-b80f9e6e F-02) |
| 1.11 | 2026-12-30 | Terminology: "human" → "operator" (defined in governance P00.4) |

---

Copyright (c) 2026 William Watson. MIT License.
