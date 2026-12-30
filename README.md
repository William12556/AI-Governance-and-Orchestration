# AI Governance and Orchestration

AI Governance and Orchestration (AI-G&O) lets you plan, approve and check the work of AI agents, using frontier or open-weight models. Its web GUI brings the planner chat, documents, approvals and agent runs of one project together on your own computer.

![Web GUI: Dashboard above the planner chat](docs/images/webui-dashboard.png)

*Dashboard and planner chat of the project solax-modbus. The web GUI is part of the [release candidate](#41-user-installation), not yet of the stable release.*

---

## Table of Contents

- [1.0 Overview](#10-overview)
- [2.0 Web GUI](#20-web-gui)
- [3.0 Requirements](#30-requirements)
- [4.0 Installation](#40-installation)
- [5.0 First Use](#50-first-use)
- [6.0 Models and Providers](#60-models-and-providers)
- [7.0 Documentation](#70-documentation)
- [8.0 Important Notice](#80-important-notice)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Overview

AI agents can produce work faster than one person can check it, and without defined steps it is hard to tell what was planned, approved or tested. AI Governance and Orchestration (AI-G&O) addresses this by running AI agents under a governance model. A governance model defines how work proceeds: stages, document templates, and gates that must pass before work continues. One governance model is loaded per project.

AI-G&O governs how agent work proceeds; it does not address organisational compliance. It is single-user and local-first.

A piece of work passes through these steps:

**Plan → approve → worker and reviewer loop → test → accept**

Work is divided among three roles:

| Role | Function |
|---|---|
| Planner | Plans work, authors governance documents and task briefs, validates results. Runs in an MCP-capable chat client (currently Claude Desktop) or in the web GUI (see [2.0](#20-web-gui) and [6.0](#60-models-and-providers)). |
| Worker | Executes an approved task brief. |
| Reviewer | Checks the worker's output and returns a verdict. |

The engine runs the worker and reviewer in a loop until the reviewer accepts the result (`SHIP`) or the task cannot proceed (`BLOCKED`) [1]. The operator, the human in charge of the project, must approve at defined gates.

The main objective is choice: each role can be assigned a frontier model or an open-weight model. Anthropic and Mistral AI are treated equally; neither is preferred. oMLX is the preferred local inference server.

For an example of AI-G&O in use, see [GTach](https://github.com/William12556/GTach), a Raspberry Pi OBD-II tachometer developed under the software engineering governance model.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Web GUI

The web GUI is the operator console of one project. It runs on the local machine, opens in the browser and covers the planner chat, documents and approvals, engine runs, tests, audits, logs, Git and settings. The planner proposes; a proposal changes no file until you accept it.

After installing the release candidate ([4.1](#41-user-installation)) and the dependencies ([5.0](#50-first-use)), start it from the project root:

```bash
ai/webui/start
```

See the [web GUI guide](ai/webui/doc/guide-webui.md).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Requirements

| Item | Requirement |
|---|---|
| Hardware | Apple Silicon Mac (M1 or later); 24 GB unified memory minimum, 48 GB+ recommended for separate worker and reviewer models |
| Operating system | macOS 14 (Sonoma) or later |
| Python | 3.11+ |
| Git | Any recent version |
| Planner | Claude Desktop with the `Filesystem` and `mcp-ripgrep` MCP servers, or the web GUI (release candidate) with oMLX or the Mistral API |
| Inference | oMLX with a supported model for local roles; a Mistral or Anthropic API key for API roles ([Mistral API profile](ai/profiles/mistral_api.md)) |
| Node.js | Required for `npx`, which runs the engine's filesystem MCP server |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Installation

| Installation | Use case |
|---|---|
| [User installation](#41-user-installation) | Use AI-G&O in your own project. The repository is not cloned. |
| [Developer installation](#42-developer-installation) | Develop or extend AI-G&O itself. |

### 4.1 User Installation

The project directory must exist and must not contain an `ai/` directory yet. Replace `<project-path>` with its path and choose one release.

**Stable release** (latest full release, currently `v0.3.0`; without the web GUI):

```bash
curl -fsSL https://raw.githubusercontent.com/William12556/AI-Governance-and-Orchestration/main/bin/bootstrap.sh | bash -s -- <project-path>
```

**Release candidate** (`v1.0.0-rc.1`; with the web GUI, for testing before the full release):

```bash
curl -fsSL https://raw.githubusercontent.com/William12556/AI-Governance-and-Orchestration/main/bin/bootstrap.sh | sed 's|releases/latest|releases/tags/v1.0.0-rc.1|' | bash -s -- <project-path>
```

The second command runs the same installation script; `sed` makes it select the release candidate instead of the latest full release.

Both create `<project-path>/ai/` with the engine and the software engineering governance model. Review `ai/config.yaml` and `ai/context.md` before first use, then continue with [5.0](#50-first-use).

### 4.2 Developer Installation

Clone the repository and install the dependencies in a virtual environment:

```bash
git clone https://github.com/William12556/AI-Governance-and-Orchestration.git
cd AI-Governance-and-Orchestration
python3 -m venv venv
source venv/bin/activate
pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest
```

Copy changes from the clone to a project that already contains `ai/`:

```bash
bin/propagate.sh <project-path>
```

The script shows a preview and asks for confirmation. Propagation, migration and releases are described in [docs/guide-install.md](docs/guide-install.md#30-developer-install).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 First Use

1. Select a profile: [docs/guide-profile-selection.md](docs/guide-profile-selection.md)
2. Set up local inference: [docs/setup-apple-silicon-mlx.md](docs/setup-apple-silicon-mlx.md)
3. Install the dependencies in a virtual environment: `pip install -r ai/engine/requirements.txt`; for the web GUI also `pip install -r ai/webui/requirements.txt`
4. Edit `ai/config.yaml` for your models and MCP servers
5. Start the planner: open Claude Desktop, or run `ai/webui/start` from the project root (release candidate)
6. Ask the planner to read `ai/governance/software-engineering/governance.md` and initialise the project (P10 Project Initialization)

Full walkthrough: [docs/guide-getting-started.md](docs/guide-getting-started.md)

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Models and Providers

Items marked *Planned* do not yet exist.

### 6.1 Governance Models

| Model | Status |
|---|---|
| Software engineering | Available |
| User-defined models | *Planned* |

### 6.2 Model Choice per Role

| Role                         | Anthropic                 | Mistral AI               | Open-weight (local)                                           |
| ---------------------------- | ------------------------- | ------------------------ | ------------------------------------------------------------- |
| Planner                      | Claude Desktop            | Mistral API in the web GUI; Mistral Vibe (*Planned*) | oMLX in the web GUI            |
| Worker and reviewer (engine) | Anthropic API (live check pending) | Mistral API              | oMLX; LM Studio or other OpenAI-compatible server (*Planned*) |
| Worker (manual)              | Claude Code               | Mistral Vibe ([profile](ai/profiles/mistral-vibe.md); not tested) | Claude Code with oMLX                                         |

The engine's worker and reviewer are each bound to a provider and a model in `ai/config.yaml` (`providers:` and `roles:`; [operations guide](ai/engine/doc/guide-engine-operations.md) §3.0), so the two roles may use different providers. The Anthropic API provider has been exercised only against a local Anthropic-compatible endpoint so far. Assigning a role to a frontier provider sends task content to that provider.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Documentation

| Topic | Document |
|---|---|
| Getting started | [docs/guide-getting-started.md](docs/guide-getting-started.md) |
| Installation | [docs/guide-install.md](docs/guide-install.md) |
| Profile selection | [docs/guide-profile-selection.md](docs/guide-profile-selection.md) |
| Local inference setup | [Devstral](docs/setup-apple-silicon-mlx.md), [Magistral reviewer](docs/setup-apple-silicon-mlx-magistral.md), [North Mini Code](docs/setup-apple-silicon-mlx-north-mini-code.md) |
| Engine orchestration | [docs/guide-orchestration.md](docs/guide-orchestration.md) |
| Starting the engine from the planner (engine-mcp) | [docs/guide-orchestration.md](docs/guide-orchestration.md) §6.0 |
| Web GUI | [ai/webui/doc/guide-webui.md](ai/webui/doc/guide-webui.md) |
| Monitoring (web GUI) | [docs/guide-orchestration.md](docs/guide-orchestration.md) §5.0 |
| Software engineering governance | [ai/governance/software-engineering/governance.md](ai/governance/software-engineering/governance.md) |
| Developers | [docs/guide-install.md](docs/guide-install.md) §3.0 (developer install, propagation, migration, release); [CLAUDE.md](CLAUDE.md); `dev/` |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Important Notice

**Actual fitness for purpose is not guaranteed.**

[Return to Table of Contents](#table-of-contents)

---

## References

[1] HUNTLEY, G., 2026. *Everything is a loop* [online]. Available from: https://ghuntley.com/loop/ [Accessed 4 March 2026].

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-03-04 | Initial README; repository restructured to framework/ and skel/ |
| 1.1 | 2026-03-04 | Added Ralph Loop / Geoffrey Huntley attribution to Overview, AEL description, and References section |
| 1.2 | 2026-03-04 | Renamed ai/implementation-profiles/ → ai/profiles/; renamed profile-*.md files to claude-desktop.md, claude.md, ollama.md |
| 1.3 | 2026-03-05 | Expanded Repository Structure to reflect actual directory contents; removed duplicate Ralph Loop attribution from Overview; added framework/ai/doc/examples/ entry |
| 1.4 | 2026-03-05 | Added Requirements section; created docs/ directory with setup guides for Goose, Apple Silicon + MLX, and OLLama + LM Studio |
| 1.5 | 2026-03-05 | Added omlx as optional Apple Silicon + MLX requirement for TTL-based memory management |
| 1.6 | 2026-03-06 | Added mlx.md to Implementation Profiles table |
| 1.7 | 2026-03-06 | Promoted oMLX to required inference server; updated mlx_lm to dependency role |
| 1.8 | 2026-03-11 | Replaced Goose with Python AEL orchestrator; updated repository structure, requirements, and implementation profiles table |
| 1.9 | 2026-03-11 | Narrowed scope to Apple Silicon + MLX; deprecated Goose, OLLama, and LM Studio docs and profiles; moved to deprecated/ |
| 2.0 | 2026-03-12 | Added Devstral Small 2 (2512) as supported model in Requirements |
| 2.1 | 2026-03-20 | Added motivation paragraph to Purpose; added references [1] and [2] |
| 2.2 | 2026-03-20 | Extended motivation paragraph with workflow rationale |
| 2.3 | 2026-03-26 | Revised Repository Structure: removed stale framework/ai/doc/examples/ and framework/ai/knowledge/ entries; added dev/, dev/requirements/, dev/design/, docs/claude/; updated skel/ description; added docs/ subdirectory entries |
| 2.4 | 2026-03-27 | Replaced Overview and Key Characteristics with Governance and Orchestration sections; Orchestration covers AEL/Ralph Loop, orchestrator.py modes, config.yaml, state directory, and invocation |
| 2.5 | 2026-03-31 | Added Devstral model rationale note to Apple Silicon + MLX Requirements |
| 2.6 | 2026-03-31 | Updated Implementation Profiles table; deprecated mlx_devstral_small_2507_Q8.md; reinstated claude.md as optional Claude Code profile; updated model-agnostic architecture bullet |
| 2.7 | 2026-04-28 | Added ael-mcp: Orchestration subsection (Option A/B launch table) and Requirements row |
| 2.8 | 2026-05-20 | Added agent characterisation to Orchestration; added bounded autonomy rationale to Purpose; corrected copyright year |
| 2.9 | 2026-05-20 | Added link to RATIONALE.md in Purpose section |
| 3.0 | 2026-06-02 | Added Audit Loop subsection; added `--duration` flag and CLI flags table to Orchestration; updated Repository Structure with new guide documents |
| 3.1 | 2026-06-10 | Added govwatch subsection; added govwatch entries to Repository Structure and Requirements |
| 3.2 | 2026-06-16 | Updated for unified ai/ model: Repository Structure, state dir, invocation paths, govwatch paths, Getting Started |
| 3.3 | 2026-06-16 | Second-pass alignment: ai/dashboard-alerts.md prefix; model spec Q8 → 6bit |
| 3.4 | 2026-06-16 | Updated Implementation Profiles table: mlx_devstral_small_2_2512_Q8.md → mlx_devstral_small_2_2512_6bit.md |
| 3.5 | 2026-06-18 | Added Installation section (user and developer paths); updated Getting Started; updated Repository Structure with bootstrap.sh, release.sh, guide-install.md |
| 3.6 | 2026-06-18 | Condensed Orchestration section (detail moved to docs/guide-orchestration.md); removed Repository Structure section; removed Devstral rationale paragraph |
| 3.7 | 2026-07-16 | mcp-grep → mcp-ripgrep (Requirements, Getting Started); Requirements Model row now notes 6bit/8bit and the optional Magistral reviewer; added heterogeneous profile to Implementation Profiles table |
| 3.8 | 2026-09-25 | Project rename: LLM-G&O → AI-G&O (report-rename-ai-go-2026-09-25) |
| 3.9 | 2026-09-25 | change-5bcd46ad: layout and terminology migration (engine and governance paths; AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp) |
| 4.0 | 2026-09-29 | Simplified to user content; reframed for AI-G&O pivot (governance models, planner/worker/reviewer roles, provider choice per D-16); Status section marks planned items; developer content moved to docs/guide-install.md §3.0; RATIONALE.md link and motivation paragraph removed; profile table and requirements condensed |
| 4.1 | 2026-09-29 | Review corrections: leading blank line removed; scope sentence (D-01, D-02); planner client wording matches §2.2; Node.js requirement; web interface wording; engine-mcp and overwatch documentation rows |
| 4.2 | 2026-10-14 | §2.2: Mistral API engine roles available, Anthropic API live check pending, per-role provider binding replaces the single-oMLX statement; §3.0: inference row covers API roles |
| 4.3 | 2026-10-31 | §1.0: added GTach as an example project |
| 4.4 | 2026-11-03 | Internal links changed from Obsidian anchor syntax to GitHub heading anchors |
| 4.5 | 2026-11-03 | Table of Contents formatted as a bulleted list |
| 4.6 | 2026-11-14 | §2.2: manual worker with Mistral Vibe has a profile (documented, not tested) |
| 4.7 | 2026-12-08 | §2.3: web interface prototype image, marked *Planned* |
| 4.8 | 2026-12-21 | §6.0: monitoring row points to the web GUI; the former read-only monitor is removed (change-9d647a8e, FR-05) |
| 4.9 | 2026-12-28 | §1.0, §2.2, §2.3: web interface in the release candidate v1.0.0-rc.1; §2.1: document authoring removed, withdrawn by D-17 of proposal-5bcd46ad (report-7aca6ac1 F-03) |
| 5.0 | 2026-12-29 | Reordered for first-time readers: web GUI image above the Table of Contents, web GUI as §2.0, models and providers moved to §6.0; §1.0: purpose and work steps added; §3.0: web GUI as planner; §4.0: user installation (stable release, release candidate) and developer installation; §8.0: experimental notice removed; "web interface" renamed to "web GUI" |
| 5.1 | 2026-12-30 | Web GUI image: screenshot of the running web GUI replaces the prototype image; caption and §2.0 adapted |
| 5.2 | 2026-12-30 | Approval gates: "human" → "operator", with a short definition of the operator (governance P00.4) |

---

Copyright (c) 2026 William Watson. MIT License.
