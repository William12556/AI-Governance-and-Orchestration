Created: 2026 December 26

```yaml
prompt_info:
  id: "prompt-69f29917"
  task_type: "code_generation"
  source_ref: "change-69f29917"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-26"
  iteration: 1
  coupled_docs:
    change_ref: "change-69f29917"
    change_iteration: 1

context:
  purpose: >
    Keep every file that AI-G&O writes into a project inside ai/, and let
    release.sh publish a release candidate.
  integration: >
    Base: a new session branch from origin/main with change-78bead3c merged;
    run git fetch origin first. No other session changes code. Read first:
    bin/propagate.sh completely; the change record; governance P10.2 and
    P10.6; tests/engine/test_bin_scripts.py.
  knowledge_references:
    - "dev/change/change-69f29917-quarantine-in-ai-deprecated.md (rational.requirements FR-01 to FR-06 are normative; scope.out_of_scope is binding)"
    - "dev/issue/issue-69f29917-quarantine-in-ai-deprecated.md"
    - "CLAUDE.md"
  constraints:
    - "RC1 rules (dev/README.md §7.1): work on your own; commit and push after each FR; record judgement calls in report §5.0; stop only on a conflict with the design, the requirements or existing tests."
    - "The scripts run on macOS: bash 3.2 and the BSD forms of find, sort, stat, mv, mktemp and tar. No associative arrays, no mapfile, no ${var,,}. Keep set -euo pipefail safe with empty arrays."
    - "Never delete or overwrite a file of a project. Every refusal comes before the first change."
    - "Files: only those in deliverable.files. No refactoring beside the lines that the requirements need."
    - "Existing tests: only these may change, and only the folder name or the governance version in them: tests/engine/test_propagate_merge_blobs.py, tests/engine/test_overwatch_removed.py, tests/engine/test_bin_scripts.py, tests/webui/test_webui_rc1_gate.py. Name any other conflict in report §5.0 and stop at that FR; go on with the others."
    - "Tests use temporary folders only; no test publishes a release or needs the network."
    - "Comments name change-69f29917 and the FR id."
    - "Git (CLAUDE.md §4.0): record the starting commit; no merge into main, pull request, force-push or history rewrite."

specification:
  description: >
    FR-01 to FR-06 of change-69f29917 with the precisions below; then
    mutations and report.
  requirements:
    functional:
      - "FR-01 names: LOCAL_DIR becomes ai/deprecated, LOCAL_ROOT follows. The messages, the preview, the log header and the script header use the new name. The log rows name the destination as ai/deprecated/<path>."
      - "FR-01 declared: deprecated and deprecated/* in EXCLUDES (anchored) and in is_declared; pruned in list0 for source and target. A path that differs from it only by letter case is refused like the other declared paths. A folder deprecated deeper in ai/ is not concerned."
      - "FR-01 snapshot: the content of ai/deprecated/ stays part of the check of changes during the prompt, as the content of ai-local/ is now; ai-local/ is part of it too while it exists."
      - "FR-01 refusals (exit 3, nothing applied): ai/deprecated is a link or no folder; ai/deprecated/RELOCATED.md exists and is no regular file. As now for ai-local."
      - "FR-01 enumeration: the step that removes empty folders after the relocation never enters ai/deprecated/."
      - "FR-02: ai/deprecated/.gitignore with a comment line and the line '*'. Created before the first file is moved into the folder, and in any run that applies something while the folder exists without it. An existing .gitignore is not changed. When git does not ignore the folder after the run, the present warning is given. A run that relocates nothing does not create the folder."
      - "FR-03 recognition: <project-root>/ai-local is a real folder and holds a regular file RELOCATED.md whose first line is '# Relocated from ai/'. Otherwise, when a name ai-local exists, it stays, with one line 'note: ai-local/ was not created by propagation; left in place'."
      - "FR-03 move: (a) ai/deprecated does not exist, or holds nothing but .gitignore and .DS_Store: the entries of ai-local/ move into ai/deprecated/ and the empty ai-local/ is removed with rmdir; a .gitignore or .DS_Store of ai-local/ that meets one in ai/deprecated/ gets a free name. (b) otherwise ai-local/ moves as a whole to ai/deprecated/ai-local-<stamp>, with a free name. In both cases one row is added to ai/deprecated/RELOCATED.md: from ai-local, to the destination, label 'quarantine folder', note 'rows before this one name the former folder' in case (a) and an empty note in case (b). The rows from before are not changed."
      - "FR-03 order and plan: the move comes before the relocations of the same run. The destination names of the relocations are computed against the content the folder will have after the move, so a name of ai-local/ is never taken twice. A move that fails is logged and ends the run with exit 3 before the copy."
      - "FR-03 preview: 'move         ai-local/ -> ai/deprecated/ (quarantine folder)'. The move counts as a change, so the run is not 'up to date'. When git tracks files of ai-local/: 'note: git tracks <n> file(s) in ai-local/; they stay on disk, and your next commit removes them from the repository'. When the project's .gitignore names ai-local: 'note: the entry ai-local/ in .gitignore is no longer needed'."
      - "FR-04 migrate-layout.sh: the same folder, log header, .gitignore and refusals. An existing ai-local/ stays for propagate.sh; a destination that exists in ai-local/retired-5bcd46ad/ is no error any more. The check for uncommitted changes under ai/ stays first."
      - "FR-04 migrate-terms.py: the folder deprecated directly below ai/ is left out in both lists; ai-local stays in them. release.sh: --exclude='ai/deprecated'."
      - "FR-05: governance.md P10.2, P10.6 and layout, version row 12.20 (non-breaking), manifest.yaml version 12.20. The sentence of P10.6 that other project files belong outside ai/ stays true: they are moved to ai/deprecated/ for review. The older version rows are not changed. docs/guide-install.md and docs/guide-getting-started.md with version rows. The framework's own .gitignore: ai/deprecated/ in place of ai-local/."
      - "FR-06 release.sh: '^v[0-9]+\\.[0-9]+\\.[0-9]+(-rc\\.[1-9][0-9]*)?$'. For a release candidate gh release create gets --prerelease; the asset name holds the whole version. The error text names both forms."
    technical:
      language: "Bash; Python; Markdown; YAML"
      version: "bash 3.2; Python 3.11+"
      standards: ["Existing style of the changed files"]

design:
  architecture: "The present flow of propagate.sh with another quarantine folder and one more planned step, the move of ai-local/, before the relocations."
  components:
    - name: "quarantine"
      type: "Section (bin/propagate.sh)"
      purpose: "ai/deprecated/ as declared folder with its own .gitignore (FR-01, FR-02)"
      interface:
        inputs: [{ name: "PROJECT_ROOT", type: "path", description: "the project" }]
        outputs: { type: "folder", description: "ai/deprecated/ with RELOCATED.md and .gitignore" }
      logic: ["declared, so never relocated or copied", "refusals before the first change", ".gitignore before the first move"]
    - name: "move of ai-local/"
      type: "Section (bin/propagate.sh)"
      purpose: "One-time move of the former quarantine (FR-03)"
      interface:
        inputs: [{ name: "ai-local/", type: "folder", description: "recognised by its log" }]
        outputs: { type: "folder", description: "content in ai/deprecated/, one log row" }
      logic: ["recognise", "plan (a) or (b)", "preview", "move", "log"]
  dependencies:
    internal: []
    external: []

testing:
  unit_tests:
    - { scenario: "Q1 (FR-01): relocation of a retired framework file, of project content and backup of an edited framework file; a second run; files in ai/deprecated/ before the run, among them names of framework files; ai/deprecated in the framework copy; Deprecated in another letter case; ai/deprecated as link, as file; RELOCATED.md as folder; a change in ai/deprecated/ during the prompt (pseudo-terminal, as the present tests do it or by calling the function)", expected: "files in ai/deprecated/, log rows, nothing beside ai/ in the project changed; the second run is up to date; refusals with exit 3 and an unchanged project" }
    - { scenario: "Q2 (FR-02): in a git project without any entry in .gitignore; with an own .gitignore in ai/deprecated/ that ignores nothing; a project without git", expected: "git status shows nothing of ai/deprecated/; the own file unchanged and the warning given; no error without git" }
    - { scenario: "Q3 (FR-03): ai-local/ with log and content and no ai/deprecated; with an empty one; with a used one; with names that the same run relocates; tracked by git; named in .gitignore; without a log; with a foreign first line; as link; as file; with file names that hold blanks, a line feed and a leading dash; nothing else to do", expected: "every file is there once with the same checksum; ai-local/ gone or left with the note; one log row; the notes of the preview; nothing lost and nothing overwritten" }
    - { scenario: "Q3, failure: a destination that cannot be written (skip as root)", expected: "exit 3 before the copy; every file still exists" }
    - { scenario: "Q4 (FR-04): migrate-layout.sh with and without ai-local/, then propagate.sh; migrate-terms.py with files in ai/deprecated/ and in a folder deprecated elsewhere; the tar list of release.sh", expected: "retired files in ai/deprecated/retired-5bcd46ad/; only ai/deprecated/ left out; not packed" }
    - { scenario: "Q5 (FR-05): the template and the layout of governance.md, the manifest, the guides, the scripts", expected: "no ai-local outside version rows, the move and its description; version 12.20 in both files" }
    - { scenario: "Q6 (FR-06): release.sh with stub gh and git: v1.0.0, v1.0.0-rc.1, v1.0.0-rc.0, v1.0.0-rc, v1.0.0-beta.1, 1.0.0-rc.1", expected: "the first two accepted, the second with --prerelease, the first without; the others refused before any call" }
  edge_cases:
    - "A project that the present script propagated with ai-local/ in .gitignore: after one run git status shows only framework files."
  validation:
    - "Baseline and final run: pytest tests/core tests/engine tests/webui -q with python3.11 and with the newest Python, without other load; both checkers; bash -n and, if available, shellcheck on the changed scripts and a run with bash 3.2; record counts, skips and what was not available."
    - "Mutations (not committed), each in its own copy: (X1) deprecated missing in is_declared; (X2) missing in EXCLUDES; (X3) .gitignore not created; (X4) .gitignore overwritten; (X5) recognition without the first line; (X6) case (a) also when ai/deprecated/ is used; (X7) destination names computed without the content of ai-local/; (X8) the move not counted as a change; (X9) ai/deprecated/ left out of the snapshot; (X10) --prerelease always. Each fails its tests. Record results."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Close this prompt with git mv dev/prompt/prompt-69f29917-quarantine-in-ai-deprecated.md dev/prompt/closed/ when done; leave the issue and change documents active"
    - "Then push and stop"
  files:
    - { path: "bin/propagate.sh", content: "modified (FR-01 to FR-03)" }
    - { path: "bin/migrate-layout.sh", content: "modified (FR-04)" }
    - { path: "bin/migrate-terms.py", content: "modified (FR-04)" }
    - { path: "bin/release.sh", content: "modified (FR-04, FR-06)" }
    - { path: ".gitignore", content: "modified (FR-05)" }
    - { path: "ai/governance/software-engineering/governance.md", content: "modified (FR-05)" }
    - { path: "ai/governance/software-engineering/manifest.yaml", content: "modified (version 12.20)" }
    - { path: "docs/guide-install.md", content: "modified (FR-05)" }
    - { path: "docs/guide-getting-started.md", content: "modified (FR-05)" }
    - { path: "tests/engine/test_quarantine_deprecated.py", content: "new (Q1 to Q5)" }
    - { path: "tests/engine/test_release_script.py", content: "new (Q4 tar list, Q6)" }
    - { path: "tests/engine/test_propagate_merge_blobs.py", content: "folder name only" }
    - { path: "tests/engine/test_overwatch_removed.py", content: "folder name and governance version only" }
    - { path: "tests/engine/test_bin_scripts.py", content: "folder name only" }
    - { path: "tests/webui/test_webui_rc1_gate.py", content: "governance version only" }
    - path: "dev/reports/report-69f29917-quarantine-in-ai-deprecated.md"
      content: >
        New report in the README.md layout. Sections: 1.0 Summary; 2.0 Files
        changed; 3.0 Test results (baseline and final per Python version, Q1
        to Q6, X1 to X10); 4.0 Governance checks; 5.0 Deviations and
        judgement calls; 6.0 Observations; 7.0 Session branch, starting
        commit and all commit hashes. Version History row 1.0.

success_criteria:
  - "FR-01 to FR-06 met; Q1 to Q6 pass; X1 to X10 each fail their tests"
  - "Full suite: no failures with Python 3.11 and with the newest version; both checkers 0 errors on dev/"
  - "The commits touch only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged into main"

notes: "Part of RC1 by operator decision of 2026-12-26. The operator runs the suite on macOS after the merge; another session audits this change together with change-78bead3c."
```

Copyright (c) 2026 William Watson. MIT License.
