# Verification Audit — Core Move (change-3ea20c48)

Created: 2026 December 3

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Mutations](#40-mutations)
- [5.0 Regressions and Commit Scope](#50-regressions-and-commit-scope)
- [6.0 Findings](#60-findings)
- [7.0 Observations](#70-observations)
- [8.0 T08 Record](#80-t08-record)
- [9.0 Closure Recommendation](#90-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-3ea20c48 (issue-3ea20c48; prompt-3ea20c48 with amendment 1, closed; report-3ea20c48 v1.1).
  - Session 1: starting commit `f8caf38`; `676c94f` (FR-03), `821347c` (FR-04), `554345b` (T4, T5), `cbe9286` (report v1.0).
  - Session 2: `06d1ccd` (merge of `origin/main` `51b94b8`, amendment 1); `1681efa` (FR-01, FR-02), `f8a5f4a` (FR-05, FR-06), `c55dcf3` (report v1.1, prompt move).
  - `main` reached `c55dcf3` by fast-forward; planner path updates follow in `ad1e24e`, which changes documents only. Source and test line references below are to `c55dcf3`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). `dev/README.md` puts `dev/` in place of `ai/workspace/`. This session did not implement the change. It treated the issue, change, prompt and report as claims, and it edited no source, test, governance or other document.
- **Verdict:**
  - FR-01 to FR-06 are implemented as specified. Each of T1 to T6 has a test, and every one passes.
  - Five modules are 100% renames with identical blobs. `manifest.py` differs only by the amendment 1 lines and the comment that FR-01 requires.
  - Mutations M1 to M6, re-run against the full offline suite, are all killed by their named tests.
  - Suite: baseline `f8caf38` 913 passed, 4 skipped; `c55dcf3` 920 passed, 4 skipped. No regression.
  - Both checkers on `dev/`: 0 errors throughout. Linter warnings are identical to the baseline until the prompt closes, after which there are 2 fewer.
  - `git diff f8caf38..c55dcf3` touches only `deliverable.files`, the recorded path-only test change, the prompt move and the planner's amendment 1 documents.
  - Findings: none.
- **Recommendation:** close change-3ea20c48, because the P02.11 change stop condition is met.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Read governance P02.10 and P02.11, issue-3ea20c48, change-3ea20c48, prompt-3ea20c48 (closed, with amendment 1) and report-3ea20c48 v1.1.
- Created detached worktrees in the session scratchpad at `f8caf38` (baseline), `06d1ccd` (session 2 baseline), `f8a5f4a` (code complete, prompt still active) and `c55dcf3` (HEAD).
- Installed the dependencies with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` from the `c55dcf3` worktree (Python 3.13, Linux, root). The container lacked openai. pip resolved the nested `-r ../core/requirements.txt` and installed mcp 1.30.0 and openai 3.63.0.
- Ran the following at each worktree. The suite ran without `PYTHONPATH`.
  - `python3 -m pytest tests/engine tests/webui -q`
  - `python3 ai/engine/src/linter.py dev`
  - `python3 ai/engine/src/protocol_checker.py dev`
- Compared blob ids with `git diff -M --raw f8caf38 c55dcf3 -- ai/`. Read the remaining diff line by line against FR-01 to FR-06 and T1 to T6.
- Applied each of M1 to M6 to its own detached worktree at `c55dcf3`. Each mutation was an exact text substitution, asserted to match once. The full offline suite then ran on each worktree. M6 ran in two forms:
  - the prompt's literal form, without `abspath`;
  - the original pre-move line, with `abspath`.
- Searched `ai/`, `bin/` and `tests/` at `c55dcf3` for:
  - imports of the six modules;
  - `__file__`-relative paths in the moved modules and their importers;
  - script paths of the old locations.
- Ran `bin/propagate.sh --yes` from `c55dcf3` into a temporary project whose `ai/` was copied from `f8caf38`. rsync was installed in the container for this. Then ran `orchestrator.py --help`, `approve.py --help` and `ai/core/src/stages.py --json` in that project. This checks the change's deployment note that no script change is needed.
- Listed each implementation commit's files with `git show --name-status` and checked the ancestry of `main`.
- Examined only lines changed by `f8caf38..c55dcf3` for introduced defects. No exploratory mutation and no probe of unchanged code was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | `git mv` of the six modules to `ai/core/src/`; no content change except amendment 1 in `manifest.py`: `AI_DIR` from `../..`, `ENGINE_DIR = join(AI_DIR, "engine")`, comment; `resolve_recipe` and `locate_manifest` unchanged | `1681efa`: R100 with identical blob ids for `providers.py` (`c372e4f`), `mcp_client.py` (`f43e725`), `parser.py` (`8d924a7`), `scope.py` (`4867b69`) and `stages.py` (`3f5b77c`); R098 for `manifest.py`. Its diff is the one replaced line and three added lines at `ai/core/src/manifest.py:21-23`: the comment, `AI_DIR` and `ENGINE_DIR`. `resolve_recipe` (`:82`) and `locate_manifest` (`:91`) are unchanged. The value is the same: both forms yield the normalised `<ai>/engine`. `manifest.py` is the only moved module that uses `__file__` apart from the script entry in `stages.py` (`:524`) | Met |
| FR-02 | `orchestrator.py` and `approve.py`: directly after the existing insertion, insert the normalised absolute `ai/core/src` derived from the file's own location; comment | `ai/engine/src/orchestrator.py:61-64`, `ai/engine/src/approve.py:27-30`: `sys.path.insert(1, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "core", "src")))` with comment `change-3ea20c48`. `stages.py` is unchanged. Its script entry inserts its own directory, which holds `manifest.py` | Met |
| FR-03 | `_STAGES_RELS = (new, old)`; one helper returning the first file or None; used by `_task_document_error` and `work_status`; error names the new path; docstring; comment | `ai/engine/mcp/server.py:38-40` (`_STAGES_RELS`, comment); `_stages_py` at `:117-127`; `_task_document_error` at `:136-138`; `work_status` at `:349-351`, with the error text `stages.py not found: {root / _STAGES_RELS[0]}` in both; docstring at `:334-336`. No other function body changed | Met |
| FR-04 | `ai/core/requirements.txt` with the openai, anthropic, mcp and pyyaml lines and their comments; `ai/engine/requirements.txt` is `-r ../core/requirements.txt` followed by the rich line; pip resolves it | Both files match the specification line for line. pip resolved the nested file in this session (§2.0) | Met |
| FR-05 | Test paths: `conftest.py` also inserts `ai/core/src`; `test_stages.py` uses the new `stages.py` path; the `proj` fixture links `ai/core`; assertions unchanged | `tests/engine/conftest.py:12-15`; `tests/engine/test_stages.py:363`; `tests/engine/test_engine_mcp.py:24`. `test_runtime_hygiene.py` does not reference a moved module's path (`SRC` reads only `orchestrator.py`), so it needs no path change. The additional path change in `tests/engine/test_orchestrator_edge_cases.py:216`, which FR-04 requires, is recorded in report §5.0 item 3. No existing assertion changed | Met |
| FR-06 | T1 to T6 added; docstrings name change-3ea20c48 | §3.2; every new test docstring names change-3ea20c48 | Met |

### 3.2 Test Cases

| Test | Scenario (abridged) | Test (file:line) | Result |
|---|---|---|---|
| T1 | ast import scan of `ai/core/src/`: none names orchestrator, approve, gates, linter, protocol_checker, overwatch or server | `tests/engine/test_runtime_hygiene.py:368` (also asserts six files) | Met |
| T2 | `approve.py --help` and `orchestrator.py --help` from the repository root: exit 0, no import error | `tests/engine/test_runtime_hygiene.py:389`, parametrised over both scripts, with `PYTHONPATH` removed | Met |
| T3 | `work_status` and the task check on `proj` (linked `ai/core`): results as the existing tests; command line runs `ai/core/src/stages.py` | `tests/engine/test_engine_mcp.py:234` (records both `subprocess.run` calls and asserts `argv[1]` is the new path) | Met |
| T4 | Only `ai/engine/src/stages.py` and `manifest.py` (copied from `ai/core/src/`), no `ai/core/`: old path runs, same JSON shape as T3 | `tests/engine/test_engine_mcp.py:254` (compares top-level and work-item key sets with `proj`) | Met |
| T5 | Neither path: error `stages.py not found: <root>/ai/core/src/stages.py` | `tests/engine/test_engine_mcp.py:272` (both `work_status` and `_task_document_error`) | Met |
| T6 | `manifest.ENGINE_DIR` equals `<repository>/ai/engine`; both loop recipes resolve to files in `ai/engine/recipes/` | `tests/engine/test_stages.py:1067` (also asserts the module is imported from `ai/core/src/`) | Met |

### 3.3 Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| FR-01 to FR-06 implemented; all new tests present and passing | §3.1, §3.2 | Met |
| Six modules are renames without content change, except the two `manifest.py` lines of amendment 1 | §3.1 FR-01. The third changed line is the comment that FR-01 itself requires; report §5.0 item 4 records it | Met |
| M1 to M6 fail their named tests | §4.0 | Met |
| Full suite: baseline plus the new tests; no new failures | §5.1: 913 + 7 = 920 passed, 4 skipped at both ends | Met |
| Both checkers on `dev/` unchanged from the baseline | §5.1 | Met |
| `git diff <start>..HEAD` touches only `deliverable.files`, recorded path-only test changes and the prompt move | §5.2 | Met |
| Pushed to the session branch, not merged by the session; report §7.0 lists branch, starting commits, hashes | Report §7.0 lists `claude/inspiring-bardeen-2vjc04`, `f8caf38`, `06d1ccd` and six commit hashes. The seventh, `c55dcf3`, is given by reference. `main` contains `c55dcf3` by fast-forward (`ad1e24e` has the single parent `c55dcf3`). The session branch is no longer on `origin`, consistent with its deletion after merge under CLAUDE.md §4.0 | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to its own worktree at `c55dcf3`, and the full offline suite was run with `python3 -m pytest tests/engine tests/webui -q`. Unmutated: 920 passed, 4 skipped.

| ID | Mutation | Named test | Result | Failing tests |
|---|---|---|---|---|
| M1 | `ai/core/src` insertion (comment and statement) removed from `orchestrator.py` | T2 | Killed (1 failed) | `test_runtime_hygiene.py::test_engine_entry_scripts_import_core_modules[orchestrator.py]` |
| M2 | The same in `approve.py` | T2 | Killed (2 failed) | `test_runtime_hygiene.py::test_engine_entry_scripts_import_core_modules[approve.py]`, `test_stages.py::test_approvals_in_a_project_nested_in_a_repository` |
| M3 | `_STAGES_RELS = ("ai/core/src/stages.py",)` | T4 | Killed (1 failed) | `test_engine_mcp.py::test_work_status_falls_back_to_old_stages_path` |
| M4 | `_STAGES_RELS = ("ai/engine/src/stages.py",)` | T3 | Killed (8 failed) | first `test_engine_mcp.py::test_tracked_prompt_starts_and_record_uses_state_dir`; T3, T4 and T5 among them |
| M5 | `import orchestrator` added after `import os` (`:25`) in `ai/core/src/stages.py` | T1 | Killed (9 failed) | T1 fails directly with `AssertionError`; also `test_task_check_command_line`, T3, T4 and five existing engine-mcp tests |
| M6 | `ENGINE_DIR = os.path.join(os.path.dirname(__file__), "..")` (prompt's literal form) | T6 | Killed (105 failed, 62 errors) | first `test_audit_remediation.py::test_not_applicable_gates_are_listed_for_approval`; T6 fails (`ENGINE_DIR` is `…/ai/core/src/..`) |
| M6′ | `ENGINE_DIR` back to the original pre-move line (with `abspath`) | T6 | Killed (105 failed, 62 errors) | the same set of tests as M6 |

- All 6 named mutations are killed by their named tests.
- For M1 to M4 and M6, the counts and first failing tests agree with report-3ea20c48 §3.0.
- For M5 they differ; see O-01.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Regressions

| Check | Baseline `f8caf38` | Session 2 baseline `06d1ccd` | `f8a5f4a` (code complete) | HEAD `c55dcf3` |
|---|---|---|---|---|
| `python3 -m pytest tests/engine tests/webui -q` | 913 passed, 4 skipped | 915 passed, 4 skipped | — | 920 passed, 4 skipped |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 6 warnings | 0 errors, 6 warnings | 0 errors, 6 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings | 0 errors, 0 warnings | 0 errors, 0 warnings |

- Seven tests were added in total: T4 and T5 in session 1; T1, T2 (×2), T3 and T6 in session 2. No test fails at HEAD. The 4 skips occur at every commit.
- The linter output at `f8caf38`, `06d1ccd` and `f8a5f4a` is identical.
- At `c55dcf3` the output differs only by the two anchor warnings on the then-active prompt-3ea20c48. These disappear when the prompt moves to `closed/`. Exit code is 0 in every checker run.
- Importers checked:
  - No module outside `ai/engine/src/orchestrator.py`, `approve.py` and `ai/core/src/` imports the six modules.
  - `gates.py`, `linter.py`, `protocol_checker.py`, `ai/engine/mcp/server.py` and `ai/webui/` import none of them.
  - `bin/release.sh` archives all of `ai/`, so `ai/core/` ships.
- Propagation from the old layout (§2.0):
  - `bin/propagate.sh` relocated the six old `ai/engine/src/` modules to `ai-local/engine/src/` and copied `ai/core/src/`.
  - Afterwards `orchestrator.py --help` and `approve.py --help` exited 0, and `ai/core/src/stages.py --json` returned a report.

### 5.2 Commit Scope

| Commit | Files |
|---|---|
| `676c94f` | `ai/engine/mcp/server.py` |
| `821347c` | `ai/core/requirements.txt` (added), `ai/engine/requirements.txt` |
| `554345b` | `tests/engine/test_engine_mcp.py`, `tests/engine/test_orchestrator_edge_cases.py` |
| `cbe9286` | `dev/reports/report-3ea20c48-core-move.md` (added) |
| `1681efa` | six renames to `ai/core/src/`; `ai/engine/src/approve.py`, `ai/engine/src/orchestrator.py` |
| `f8a5f4a` | `tests/engine/conftest.py`, `test_engine_mcp.py`, `test_runtime_hygiene.py`, `test_stages.py` |
| `c55dcf3` | report updated; prompt renamed to `dev/prompt/closed/` (R100) |

- `git diff --stat f8caf38..c55dcf3` lists 19 paths:
  - 16 implementation paths;
  - the prompt move;
  - the planner's amendment 1 edits to the change and prompt (`51b94b8`, brought in by the merge `06d1ccd`). These are not implementation work.
- All 16 implementation paths are in `deliverable.files`, with one exception: `tests/engine/test_orchestrator_edge_cases.py`. That change is a path-only test change, which the prompt's test constraint permits and report §5.0 item 3 records.
- Commit types follow `deliverable.format_requirements`.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Findings

### 6.1 Critical

None.

### 6.2 High

None.

### 6.3 Medium

None.

### 6.4 Low

None.

### 6.5 Info

None.

Considered and not a finding:

- T4's `manifest.py` is copied into `ai/engine/src/`. There, `AI_DIR` (`../..`) is still `<project>/ai`, so `ENGINE_DIR` is `<project>/ai/engine`, as in the old layout. The amendment 1 lines are correct in either location.
- `_stages_py` returns `root / rel` without resolving symlinks. `is_file()` follows them, and the subprocess receives the unresolved path, as before the change.
- The error text names `_STAGES_RELS[0]` even when a project has neither path. This is the FR-03 wording.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §3.0 gives M5 as collection errors in `test_runtime_hygiene.py` and `test_stages.py`. Here, with the import placed after `import os`, there was no collection error, 9 tests failed, and T1 failed directly. The report does not say where its import was placed. The named test fails in both forms.
- **O-02:** FR-02 inserts `ai/core/src` at `sys.path[1]` (report §5.0 item 5), so a stale copy of a moved module in `ai/engine/src/` would shadow the `ai/core/src/` copy silently.
  - Under the supported install paths this cannot arise. `bootstrap.sh` refuses an existing `ai/`, and `propagate.sh` relocates the old copies, as verified in §5.1.
  - It could arise only after a manual copy without relocation.
- **O-03:** the report §6.0 observations on `ENGINE_DIR` naming and on the linter's anchor warnings for the prompt were confirmed and are not repeated. In this container the dependency gap was a missing openai rather than mcp 2.x.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-3ea20c48"
  title: "Verification audit — change-3ea20c48 core move"
  date: "2026-12-03"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not an implementing session)"

scope:
  target: "ai/core/src/ (six moved modules), ai/core/requirements.txt, ai/engine/src/orchestrator.py, ai/engine/src/approve.py, ai/engine/mcp/server.py, ai/engine/requirements.txt; tests/engine/conftest.py, test_engine_mcp.py, test_runtime_hygiene.py, test_stages.py, test_orchestrator_edge_cases.py. Baseline f8caf38; commits 676c94f, 821347c, 554345b, cbe9286, 1681efa, f8a5f4a, c55dcf3; main fast-forward to c55dcf3"
  criteria:
    - "prompt-3ea20c48 (amendment 1) FR-01 to FR-06, test cases T1 to T6 and success criteria"
    - "rename identity of the six modules (blob ids), manifest.py amendment 1 lines"
    - "mutations M1 to M6 against the full offline suite"
    - "regressions: full suite at f8caf38, 06d1ccd and c55dcf3; linter.py dev and protocol_checker.py dev at f8caf38, 06d1ccd, f8a5f4a and c55dcf3; importers of the six modules; propagation from the old layout"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by f8caf38..c55dcf3"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Planner path updates in ad1e24e, not part of the implementation"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: report §3.0 M5 collection errors depend on the import's placement; here (after import os) 9 failed and T1 failed directly; named test fails in both forms"
  - "O-02: sys.path[1] insertion lets a stale module copy in ai/engine/src/ shadow ai/core/src/; not reachable via bootstrap.sh or propagate.sh (relocation verified)"
  - "O-03: report §6.0 ENGINE_DIR naming and linter anchor observations confirmed; here the dependency gap was a missing openai, not mcp 2.x"

metrics:
  items_audited: 25
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Close change-3ea20c48 with issue-3ea20c48 and report-3ea20c48 (P02.11 change stop condition met)"

traceability:
  design_refs:
    - "design-7d400678 §13.0 (v1.1)"
  issue_refs:
    - "issue-3ea20c48"
  related_audits:
    - { audit_ref: "audit-8df7d823", relationship: "related" }

notes: "Suite offline: f8caf38 913 passed, 4 skipped; 06d1ccd 915 passed, 4 skipped; c55dcf3 920 passed, 4 skipped. linter.py dev 0 errors, 6 warnings (unchanged through f8a5f4a) → 4 at c55dcf3 after the prompt moved to closed/; protocol_checker.py dev 0 errors, 0 warnings throughout. Five renames with identical blobs; manifest.py R098 (three lines). M1 to M6 all killed by their named tests. Items audited: 6 FR, 6 test cases, 6 mutations, 7 success criteria."

version_history:
  - version: "1.0"
    date: "2026-12-03"
    changes: ["Initial verification audit"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- P02.11 change stop condition: there is no unmet acceptance criterion (§3.0), no regression (§5.1) and no introduced defect (§6.0). **change-3ea20c48 may close.**
- There is no finding, so no remediation round and no task-register entry are needed (P02.11).
- The observations in §7.0 create no work.
  - O-01 concerns how the report records a mutation.
  - O-02 may inform the planner if a non-propagation install path is ever supported.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial verification audit of change-3ea20c48 |

---

Copyright (c) 2026 William Watson. MIT License.
