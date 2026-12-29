# Markdown Conflict Review — 2026-12-30 (report-71a26114)

Created: 2026 December 30

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Method](#20-method)
- [3.0 Changed Documents](#30-changed-documents)
- [4.0 Finding F-01: Installation of a Release Candidate](#40-finding-f-01-installation-of-a-release-candidate)
- [5.0 Finding F-02: Filesystem MCP Entry in ai/config.yaml](#50-finding-f-02-filesystem-mcp-entry-in-aiconfigyaml)
- [6.0 Recommendations](#60-recommendations)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Purpose

This review checks the Markdown documents that changed in the 24 hours before the run for statements that conflict with other documents of the project.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Window: 2026-12-29 00:54 +0100 to 2026-12-30 00:54 +0100 (Europe/Berlin).
- Commit range: `2f96afa..40da48e` (base is the parent of `a83909a`, the oldest commit in the window; `40da48e` is HEAD of `main`).
- Uncommitted changes: checked; the working tree held no modified or untracked Markdown files.
- Excluded: the scheduled report `report-66138183-scheduled-daily-2026-12-29.md`.
- Searched: 607 Markdown files outside `.git/`, `.obsidian/`, `.pytest_cache/` and `node_modules/`. Documents under `closed/`, audit records, Version History tables and dated reports were treated as historical.
- Checked: internal links and heading anchors of all changed documents (none broken); referenced paths (`ai/webui/start`, `ai/webui/requirements.txt`, `docs/images/webui-prototype.png`); the latest release tag (`v0.3.0`, GitHub API); the behaviour of `bin/bootstrap.sh` and `bin/propagate.sh`; the version numbers, requirement texts and section references that the triple 41d4378e names in `requirements-7d400678`, `design-7d400678` and `guide-webui.md`.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Changed Documents

| Path | Change type | Commits |
|---|---|---|
| `README.md` | Modified | `f1fded1` |
| `docs/guide-getting-started.md` | Modified | `f1fded1` |
| `dev/task.md` | Modified | `40da48e` |
| `dev/change/change-41d4378e-webui-project-session-start-new.md` | Added, modified | `7eacfc6`, `40da48e` |
| `dev/issue/issue-41d4378e-webui-project-session-start-new.md` | Added | `7eacfc6` |
| `dev/prompt/prompt-41d4378e-webui-project-session-start-new.md` | Added | `7eacfc6` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Finding F-01: Installation of a Release Candidate

`README.md` and `docs/guide-getting-started.md` now install a release candidate with `bin/bootstrap.sh`, modified by `sed`:

> `README.md:106`: `curl -fsSL https://raw.githubusercontent.com/William12556/AI-Governance-and-Orchestration/main/bin/bootstrap.sh | sed 's|releases/latest|releases/tags/v1.0.0-rc.1|' | bash -s -- <project-path>`

> `README.md:109`: "The second command runs the same installation script; `sed` makes it select the release candidate instead of the latest full release."

> `docs/guide-getting-started.md:84`: the same command with `.` as the project path.

`docs/guide-install.md` states a different procedure:

> `docs/guide-install.md:31`: "Bootstraps the `ai/` framework directory into an existing project. Does not require cloning the repository. Always installs the latest release."

> `docs/guide-install.md:115`: "`bin/bootstrap.sh` (§2.0) installs the latest full release, not a pre-release; a release candidate reaches a project with `bin/propagate.sh`."

`docs/guide-getting-started.md:58` now presents `bin/propagate.sh` as the developer route that stops when the project has no `ai/`, so a reader of `guide-install.md` and a reader of the getting-started guide receive two different procedures for the same task.

- Classification: Confirmed.
- Severity: Low. Both procedures can work; a reader following `guide-install.md` clones the repository unnecessarily.
- Resolution: `docs/guide-install.md` §2.0 and §3.5 should change to describe the `sed` variant of `bin/bootstrap.sh` for a release candidate, or to name both routes.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Finding F-02: Filesystem MCP Entry in ai/config.yaml

`docs/guide-getting-started.md` §5.1 now pins the filesystem MCP server and fixes its root:

> `docs/guide-getting-started.md:153`: `- "@j0hanz/filesystem-mcp@2.5.0"        # pinned: tool names are version-specific`

> `docs/guide-getting-started.md:154`: `- "{PROJECT_ROOT}"                    # keep as is; confines access to the project root`

The setup guide to which the getting-started guide sends the reader (`docs/guide-getting-started.md:51`) configures the same key of `ai/config.yaml` differently:

> `docs/setup-apple-silicon-mlx.md:218`: `args: ["-y", "@j0hanz/filesystem-mcp@latest", "<allowed-path>"]`

> `docs/setup-apple-silicon-mlx.md:227`: "Replace `<allowed-path>` with the project root path."

`docs/setup-apple-silicon-mlx-north-mini-code.md:162` and `:171` contain the same unpinned entry and instruction. `ai/engine/config.template.yaml:71` pins `@2.5.0` with the comment "tool names/arguments are version-specific (change-c37198be)", and `ai/engine/README.md:119` and `ai/engine/doc/guide-engine-operations.md:100` agree with the pin.

- Classification: Confirmed.
- Severity: Medium. A reader who copies the setup guide's block replaces the pinned version with `@latest`, which the template marks as a source of tool-name mismatches, and replaces `{PROJECT_ROOT}` with a literal path.
- Resolution: `docs/setup-apple-silicon-mlx.md` §Configure engine and `docs/setup-apple-silicon-mlx-north-mini-code.md` should change to `@j0hanz/filesystem-mcp@2.5.0` and `{PROJECT_ROOT}`, or refer to `docs/guide-getting-started.md` §5.1 for the `mcp_servers` block.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Recommendations

1. Correct the two setup guides (F-02) first; the getting-started guide directs new users to them.
2. Align `docs/guide-install.md` §2.0 and §3.5 with the release-candidate command of `README.md` §4.1 (F-01).
3. No conflict was found in the triple 41d4378e or in `dev/task.md`: the versions it names (requirements v1.4, design v1.33, guide v1.7), the quoted sentence of FR-03-03, the §7.3 parenthesis and the `change-a4efecdd` version-row convention match the current documents.

[Return to Table of Contents](#table-of-contents)

---

## References

- `README.md` v5.0
- `docs/guide-getting-started.md` v1.19
- `docs/guide-install.md` v0.17
- `docs/setup-apple-silicon-mlx.md`
- `docs/setup-apple-silicon-mlx-north-mini-code.md`
- `ai/engine/config.template.yaml`
- `bin/bootstrap.sh`

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-30 | Initial review |

---

Copyright (c) 2026 William Watson. MIT License.
