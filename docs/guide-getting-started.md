Created: 2026 June 02

# Getting Started

---

## Table of Contents

- [1.0 Overview](#10-overview)
- [2.0 Prerequisites](#20-prerequisites)
- [3.0 Clone and Initialise](#30-clone-and-initialise)
- [4.0 Select a Profile](#40-select-a-profile)
- [5.0 Configure engine](#50-configure-engine)
- [6.0 First Run](#60-first-run)
- [7.0 Next Steps](#70-next-steps)
- [Version History](#version-history)

---

## 1.0 Overview

This guide covers the steps from cloning the repository to running the first engine loop in a downstream project. It assumes Apple Silicon hardware and the engine profile. For other profiles see [guide-profile-selection.md](guide-profile-selection.md).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Prerequisites

### 2.1 Hardware

| Item | Minimum | Recommended |
|---|---|---|
| Chip | Apple M1 | Apple M3 / M4 |
| Unified memory | 24 GB | 64 GB |
| Storage | 30 GB free | 60 GB free |
| macOS | 14.0 (Sonoma) | Latest stable |

### 2.2 Software

| Item | Requirement |
|---|---|
| Python | 3.11+ |
| Git | Any recent version |
| Node.js | 18+ (for Filesystem MCP server) |
| Claude Desktop | Current release — planner |
| oMLX | Current release — worker/reviewer inference server |
| MCP servers | `Filesystem` (`@j0hanz/filesystem-mcp`) and `mcp-ripgrep` configured in Claude Desktop |

Install oMLX and download Devstral before proceeding. See [setup-apple-silicon-mlx.md](setup-apple-silicon-mlx.md).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Clone and Initialise

### 3.1 Clone the framework repository

```bash
git clone https://github.com/William12556/AI-Governance-and-Orchestration.git
cd AI-Governance-and-Orchestration
```

### 3.2 Initialise a downstream project

```bash
cd /path/to/AI-Governance-and-Orchestration
bin/propagate.sh /path/to/your/projects/<project-name>
cd /path/to/your/projects/<project-name>
```

`bin/propagate.sh` copies the `ai/` directory into the downstream project, skipping project-local files (`config.yaml`, `context.md`, `task.md`, `workspace/`, `state/`, `logs/`, `approvals.yaml`, `chat/`, `deprecated/`). Other target files absent from the source are moved to `ai/deprecated/` and labelled as retired framework files or project content; the script never deletes, and locally edited framework files are backed up to `ai/deprecated/` before being overwritten. That folder has its own `.gitignore`, so it does not reach the project's repository. An `ai-local/` that an earlier version of the script created moves into `ai/deprecated/`. The preview lists each relocation, backup and move before confirmation. Run from the framework repository root.

### 3.3 Create a Python virtual environment

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r ai/engine/requirements.txt
```

### 3.4 Initialise git

```bash
git init
git add .
git commit -m "init: project from framework ai/"
```

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Select a Profile

Three implementation profiles are available. For a full comparison see [guide-profile-selection.md](guide-profile-selection.md).

| Profile | Worker and reviewer | Best for |
|---|---|---|
| `mlx_devstral_small_2_2512_6bit.md` | Engine + Devstral (local) | Automated loops on Apple Silicon |
| `mlx_devstral_magistral_heterogeneous.md` | Engine + Devstral (worker) / Magistral (reviewer), local | Automated loops with a distinct reviewer model |
| `claude-code.md` | Claude Code (Anthropic API) | Manual execution, no local GPU required |
| `claude-omlx.md` | Claude Code CLI + Devstral (local) | Manual execution on Apple Silicon |

Profile documents are in `ai/profiles/`. Read the selected profile before proceeding.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Configure engine

### 5.1 Edit config.yaml

Open `ai/config.yaml` and update:

```yaml
omlx:
  base_url: "http://127.0.0.1:8000/v1"
  api_key: "local"                          # match your oMLX API key
  default_model: "<worker-model-id>"        # worker model ID as reported by oMLX /v1/models
  reviewer_model: "<reviewer-model-id>"     # optional; falls back to default_model

mcp_servers:
  filesystem:
    command: "/usr/local/bin/npx"
    args:
      - "-y"
      - "@j0hanz/filesystem-mcp@latest"
      - "/path/to/your/projects"            # allowed root path for MCP filesystem access
    env:
      PATH: "/opt/homebrew/opt/node@24/bin:/usr/local/bin:/usr/bin:/bin"

  mcp-ripgrep:
    command: "/path/to/mcp-ripgrep/venv/bin/mcp-ripgrep"

context:
  model_context_windows:                    # per-model entries; used when the provider gives no live value
    "<worker-model-id>": 262144
    "<reviewer-model-id>": 131072
```

To find the model ID, query oMLX with your configured API key:

```bash
curl -s http://localhost:8000/v1/models -H "Authorization: Bearer local"
```

### 5.2 Context budget report

`context-budget.md` is written automatically by the orchestrator at every startup — no separate step is required. Read `ai/state/context-budget.md` after the first run (and after any model change) before authoring T03 prompts.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 First Run

### 6.1 Verify connectivity

```bash
# Confirm oMLX is responding
curl -s http://localhost:8000/v1/models -H "Authorization: Bearer local"

# Confirm engine can reach the model
python ai/engine/src/orchestrator.py --mode worker --task "Reply with the single word: OK"
```

A response of `OK` confirms end-to-end connectivity.

### 6.2 Read governance.md

Ask the planner (Claude Desktop) to read `ai/governance/software-engineering/governance.md` and initialise the project per P10 (P10 Project Initialization). The planner will guide the workflow from that point.

### 6.3 Follow the workflow

The framework workflow is defined in `ai/governance/software-engineering/workflow.md` and governed by `ai/governance/software-engineering/governance.md`. The sequence is:

```
P11 Requirements → P12 Design → P13 T03 Prompt → engine → P15 Test → P00 Close
```

The planner coordinates each step. Human approval gates are required before requirements baseline, design tier transitions, and code generation.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Next Steps

- [guide-profile-selection.md](guide-profile-selection.md) — compare profiles in detail
- [guide-audit-loop.md](guide-audit-loop.md) — run a codebase quality audit
- [setup-apple-silicon-mlx.md](setup-apple-silicon-mlx.md) — oMLX and Devstral setup
- `ai/governance/software-engineering/governance.md` — authoritative protocol reference
- `ai/governance/software-engineering/workflow.md` — workflow flowchart

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-06-02 | Initial document |
| 1.1 | 2026-06-14 | Updated budget output path to ai/state/ralph/context-budget.md |
| 1.2 | 2026-06-16 | Updated §3.2: replaced skel/ copy workflow with bin/propagate.sh |
| 1.3 | 2026-06-16 | Updated §4.0 profile filename reference: mlx_devstral_small_2_2512_Q8.md → mlx_devstral_small_2_2512_6bit.md |
| 1.4 | 2026-07-16 | §2.2 and §5.1: mcp-grep → mcp-ripgrep; §5.1: added reviewer_model and model_context_windows, removed retired models_dir. §5.2: removed standalone budget.py step (context-budget.md is now written automatically). §4.0: added heterogeneous profile |
| 1.5 | 2026-09-23 | §3.2: propagate.sh mirrors ai/ with deletion; exclude list corrected |
| 1.6 | 2026-09-23 | §3.2: untracked files and ai/.propagate-keep entries are kept |
| 1.7 | 2026-09-23 | §3.2: project files relocated to ai-local/ |
| 1.8 | 2026-09-23 | §3.2: propagate.sh never deletes |
| 1.9 | 2026-09-23 | §3.2: local modifications backed up |
| 1.10 | 2026-09-25 | Project rename: LLM-G&O → AI-G&O (report-rename-ai-go-2026-09-25) |
| 1.11 | 2026-09-25 | change-5bcd46ad: layout and terminology migration (engine and governance paths; AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp) |
| 1.12 | 2026-09-29 | Profile file name corrected: claude.md → claude-code.md |
| 1.13 | 2026-10-01 | Terminology: Strategic Domain → planner, Tactical Domain → worker and reviewer (change-155cc014) |
| 1.14 | 2026-11-03 | Internal links changed from Obsidian anchor syntax to GitHub heading anchors; Table of Contents formatted as a bulleted list |
| 1.15 | 2026-11-06 | §5.1: model_context_windows used before the live oMLX query (change-86c958dd) |
| 1.16 | 2026-12-16 | §5.1: model_context_windows used when the provider gives no live value (change-0ba10345) |
| 1.17 | 2026-12-21 | §3.2: `dashboard-alerts.md` no longer a project-local file; `approvals.yaml` and `chat/` listed (change-9d647a8e, FR-05) |
| 1.18 | 2026-12-26 | §3.2: `ai/deprecated/` replaces `ai-local/` (change-69f29917, FR-05) |

---

Copyright (c) 2026 William Watson. MIT License.
