Created: 2026 June 18

# Installation Guide

---

## Table of Contents

- [1.0 Overview](#10-overview)
- [2.0 User Install](#20-user-install)
- [3.0 Developer Install](#30-developer-install)
- [Version History](#version-history)

---

## 1.0 Overview

Two installation paths are provided:

| Path | Use case |
|---|---|
| User install | Bootstrap a project without cloning the repository |
| Developer install | Develop or extend the framework |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 User Install

Bootstraps the `ai/` framework directory into an existing project. Does not require cloning the repository. Installs the latest full release or, with the second command in §2.2, a release candidate.

### 2.1 Prerequisites

- `curl`
- `bash`
- An existing project directory without an `ai/` directory; the script stops if `ai/` exists

### 2.2 Bootstrap

Choose one release. Replace `<project-path>` with the absolute or relative path to the target project root.

Stable release (latest full release):

```bash
curl -fsSL https://raw.githubusercontent.com/William12556/AI-Governance-and-Orchestration/main/bin/bootstrap.sh | bash -s -- <project-path>
```

Release candidate `v1.0.0-rc.1`:

```bash
curl -fsSL https://raw.githubusercontent.com/William12556/AI-Governance-and-Orchestration/main/bin/bootstrap.sh | sed 's|releases/latest|releases/tags/v1.0.0-rc.1|' | bash -s -- <project-path>
```

`bin/bootstrap.sh` has no version argument. In the second command, `sed` changes the release address in the downloaded script, so that it installs the named release candidate; the rest of the script is unchanged. For another release candidate, replace the tag.

### 2.3 Result

After bootstrap:

- `<project-path>/ai/` is created and populated with the framework
- `<project-path>/ai/config.yaml` is generated from the default template

Review `config.yaml` before first use. It contains project-specific settings that must be verified manually.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Developer Install

For developing or extending the AI-G&O framework.

### 3.1 Prerequisites

- `git`
- `gh` (GitHub CLI) — required for `bin/release.sh` only

### 3.2 Clone

```bash
git clone https://github.com/William12556/AI-Governance-and-Orchestration.git
```

### 3.3 Propagate to a Downstream Project

After making changes to `ai/`, push updates to a downstream project:

```bash
bin/propagate.sh <project-root>
```

Run from the repository root. The target project must already have an `ai/` directory. See `bin/propagate.sh` for excluded files.

The script writes only inside `ai/` and never deletes a file. Target files absent from the source (or of a different type) are moved to `ai/deprecated/` and logged in `ai/deprecated/RELOCATED.md`, labelled `retired framework file` (safe to delete) or `project content` (governance P10.6). Declared project files (`context.md`, `task.md`, `config.yaml`, `workspace/`, `state/`, `logs/`, `approvals.yaml`, `chat/`, `deprecated/`) are never overwritten; `context.md` and `task.md` are seeded from the templates only when absent. Use `--yes` for non-interactive runs; a major or unknown governance version additionally requires `--allow-major`. A framework file edited in the project is copied to `ai/deprecated/` (label `local modification`) before it is overwritten. Review `ai/deprecated/` after each run and delete what is not needed. The script refuses (exit 3, nothing applied) if `ai/` (outside `workspace/`, `state/` and `logs/`, whose contents are not checked) or an existing `ai-local/` changes while the confirmation prompt is open, if a directory cannot be listed, if `ai/deprecated` is a symlink or a file, if `ai/deprecated/RELOCATED.md` is not a regular file, if `context.md` or `task.md` is a symlink with no regular file behind it (a symlink to an existing file is preserved), or if a path differs from a declared path only by letter case. On case-insensitive file systems a framework directory with different case (e.g. `Templates/`) causes repeated relocation of its files; rename it to match.

`ai/deprecated/` holds a `.gitignore` of its own that keeps the whole folder out of git, so the project's `.gitignore` needs no entry. The script creates it when it is missing and never changes an existing one; if git still sees files in the folder after a run, the script prints a warning.

Earlier versions of the script used `<project-root>/ai-local/` instead. An `ai-local/` that propagation created (its `RELOCATED.md` starts with `# Relocated from ai/`) is moved with the next run, also when no framework file differs, and the preview shows it. Its content becomes the content of `ai/deprecated/`; if that folder already holds files, `ai-local/` becomes the subfolder `ai/deprecated/ai-local-<date>-<time>/`. When git tracks files of `ai-local/`, they stay on disk and the next commit removes them from the repository. An entry `ai-local/` in the project's `.gitignore` can be deleted by hand. An `ai-local/` of another origin stays where it is, with a note.

The script creates the `ai/workspace/` folders that the governance model's `manifest.yaml` declares and the target lacks. They are listed in the preview (`create       workspace/<folder>/`) and created after the confirmation, also when no framework file differs. `workspace_folders` is read as a block list or as a flow list on one line.

A project that used the former read-only monitor (removed with governance v12.19) deletes two leftovers by hand, because they lie outside `ai/`: the HTML page the monitor generated in the project root, named after the monitor, and the two `.gitignore` entries for that page and for `ai/dashboard-alerts.md`.

### 3.4 Migrate a Project from the Pre-5bcd46ad Layout

A downstream project still in the old layout (`ai/ael/`, `ai/governance.md`) is migrated once before propagation:

```bash
bin/migrate-layout.sh <project-root>            # dry run: prints the plan, changes nothing
bin/migrate-layout.sh --apply <project-root>
bin/propagate.sh --allow-major <project-root>
```

The script moves `ai/ael/config.yaml` to `ai/config.yaml` and relocates retired framework paths to `ai/deprecated/retired-5bcd46ad/` (logged in `ai/deprecated/RELOCATED.md`). It never deletes or overwrites, and it refuses uncommitted changes under `ai/` in a git work tree. It leaves an existing `ai-local/` for `bin/propagate.sh`, which moves it (§3.3). Afterwards, update old paths reported in `CLAUDE.md`, `AGENTS.md` or `.gitignore`.

### 3.5 Create a Release

```bash
bin/release.sh <version>    # e.g. v0.1.0
```

Archives `ai/`, creates a GitHub release, and attaches the tarball as a release asset. Requires `gh` authenticated to GitHub.

A release candidate, for example `v0.1.0-rc.1`, is published as a GitHub pre-release. `bin/bootstrap.sh` installs the latest full release, not a pre-release, unless its release address is changed as in §2.2. A project that already contains `ai/` receives a release candidate with `bin/propagate.sh` (§3.3).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 0.1 | 2026-06-18 | Initial document |
| 0.2 | 2026-09-23 | §3.3: propagate.sh mirroring, --yes and --allow-major |
| 0.3 | 2026-09-23 | §3.3: untracked files and ai/.propagate-keep entries are never deleted |
| 0.4 | 2026-09-23 | §3.3: project files relocated to ai-local/ instead of protected; .propagate-keep retired |
| 0.5 | 2026-09-23 | §3.3: propagate.sh never deletes; retired framework files relocated and labelled; logs/ declared |
| 0.6 | 2026-09-23 | §3.3: local modifications backed up |
| 0.7 | 2026-09-23 | §3.3: declared-file wording corrected; refusals and exit codes |
| 0.8 | 2026-09-23 | §3.3: symlinked context.md/task.md refusal listed (change-b170cf6a iteration 3, B4) |
| 0.9 | 2026-09-23 | §3.3: prompt guard excludes contents of workspace/, state/ and logs/ (change-b170cf6a B5) |
| 0.10 | 2026-09-25 | Project rename: LLM-G&O → AI-G&O (report-rename-ai-go-2026-09-25) |
| 0.11 | 2026-09-25 | change-5bcd46ad: layout and terminology migration (engine and governance paths; AEL → engine, Ralph Loop → loop, ael-mcp → engine-mcp) |
| 0.12 | 2026-09-29 | §3.4 added: bin/migrate-layout.sh (moved from README); release renumbered §3.5 and its version argument shown |
| 0.13 | 2026-11-03 | Internal links changed from Obsidian anchor syntax to GitHub heading anchors; Table of Contents formatted as a bulleted list |
| 0.14 | 2026-11-14 | §3.3: workspace folders listed in the preview and created after the confirmation; flow-style `workspace_folders` on one line (change-541f5c58) |
| 0.15 | 2026-12-21 | §3.3: `dashboard-alerts.md` no longer a declared project file; `approvals.yaml` and `chat/` listed (change-9d647a8e, FR-05) |
| 0.16 | 2026-12-22 | §3.3: leftovers of the former monitor outside `ai/` are deleted by hand (change-a4efecdd FR-07) |
| 0.17 | 2026-12-26 | §3.3, §3.4: `ai/deprecated/` with its own `.gitignore` replaces `ai-local/`; move of an existing `ai-local/`; §3.5: release candidates (change-69f29917, FR-05, FR-06, after change-a4efecdd) |
| 0.18 | 2026-12-30 | §2.0 to §2.2: user installation of a release candidate added, as in the README; existing `ai/` directory named as an obstacle; §3.5: release candidates in new and existing projects |

---

Copyright (c) 2026 William Watson. MIT License.
