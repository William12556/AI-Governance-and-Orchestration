# Implementation Report: Core Move (prompt-3ea20c48)

Created: 2026 December 3

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files changed](#20-files-changed)
- [3.0 Test results](#30-test-results)
- [4.0 Governance checks](#40-governance-checks)
- [5.0 Deviations from this prompt](#50-deviations-from-this-prompt)
- [6.0 Observations](#60-observations)
- [7.0 Session branch, starting commit and commit hashes](#70-session-branch-starting-commit-and-commit-hashes)
- [Version History](#version-history)

---

## 1.0 Summary

The work was done in two sessions on branch `claude/inspiring-bardeen-2vjc04`.

- **Session 1** (starting commit `f8caf38`, report v1.0) stopped under the first stop condition: an unchanged `manifest.py` in `ai/core/src/` resolved recipes in `ai/core/recipes/`, which does not exist. It implemented FR-03, FR-04 and the tests T4 and T5.
- **Session 2** (starting commit `06d1ccd`, `origin/main` `51b94b8` merged; prompt amendment 1) implemented FR-01 with the two `manifest.py` lines that amendment 1 allows, FR-02, FR-05, the tests T1, T2, T3 and T6, and changed T4 to copy `stages.py` and `manifest.py` from `ai/core/src/`.

FR-01 to FR-06 are implemented. The full suite passes with 920 passed and 4 skipped, which is the session 2 baseline of 915 plus 5 new test cases. Both checkers report the same results on `dev/` as at the baseline. Mutations M1 to M6 each fail the suite. M5 fails at collection of T1's module rather than in T1 (see §3.0). The prompt is moved to `dev/prompt/closed/`.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

**Moves** (`git diff -M --summary f8caf38..HEAD -- ai/`):

| From | To | Similarity |
|---|---|---|
| `ai/engine/src/providers.py` | `ai/core/src/providers.py` | 100% |
| `ai/engine/src/mcp_client.py` | `ai/core/src/mcp_client.py` | 100% |
| `ai/engine/src/manifest.py` | `ai/core/src/manifest.py` | 98% (amendment 1: `ENGINE_DIR` line replaced by `AI_DIR` and `ENGINE_DIR` lines, plus one comment line) |
| `ai/engine/src/stages.py` | `ai/core/src/stages.py` | 100% |
| `ai/engine/src/parser.py` | `ai/core/src/parser.py` | 100% |
| `ai/engine/src/scope.py` | `ai/core/src/scope.py` | 100% |

**Edits:**

| File | Change | Functions | Session |
|---|---|---|---|
| `ai/engine/src/orchestrator.py` | FR-02: `ai/core/src` inserted at `sys.path[1]` after the existing insertion | module imports | 2 |
| `ai/engine/src/approve.py` | FR-02: as `orchestrator.py` | module imports | 2 |
| `ai/engine/mcp/server.py` | FR-03: `_STAGES_REL` replaced by `_STAGES_RELS = ("ai/core/src/stages.py", "ai/engine/src/stages.py")`; new helper `_stages_py(root)`; error text names the new path; `work_status` docstring updated | `_stages_py` (new), `_task_document_error`, `work_status` | 1 |
| `ai/core/requirements.txt` | FR-04: new; the openai, anthropic, mcp and pyyaml lines with their comments | — | 1 |
| `ai/engine/requirements.txt` | FR-04: `-r ../core/requirements.txt` followed by the rich line | — | 1 |
| `tests/engine/conftest.py` | FR-05: also inserts `ai/core/src` | — | 2 |
| `tests/engine/test_stages.py` | FR-05: the script test runs `ai/core/src/stages.py`; FR-06: T6 | `test_manifest_engine_dir_after_core_move` (new) | 2 |
| `tests/engine/test_engine_mcp.py` | FR-05: `proj` fixture links `ai/core`; FR-06: helper `_bare_project`, T3, T4, T5; T4 copies from `ai/core/src/` | — | 1, 2 |
| `tests/engine/test_runtime_hygiene.py` | FR-06: T1 and T2; `SRC` unchanged (it reads only `orchestrator.py`) | — | 2 |
| `tests/engine/test_orchestrator_edge_cases.py` | Path change required by FR-04: `test_d1_mcp_bounded_below_2` reads `ai/core/requirements.txt`; assertion unchanged | — | 1 |
| `dev/reports/report-3ea20c48-core-move.md` | This report | — | 1, 2 |
| `dev/prompt/prompt-3ea20c48-core-move.md` | Moved to `dev/prompt/closed/` | — | 2 |

`pip install -r ai/engine/requirements.txt --dry-run` resolves the nested file relative to the including file, both from the repository root and from an unrelated working directory (session 1). In session 2, `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` installed through the nested file.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

**Setup:** in both sessions the container lacked openai and had mcp 2.x installed, so the test modules failed at collection. `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest --break-system-packages` was run before the baseline.

| Run | Command | Result |
|---|---|---|
| Session 1 baseline (`f8caf38`) | `python3 -m pytest tests/engine tests/webui -q` | 913 passed, 4 skipped |
| Session 1 trial of FR-01 + FR-02 + conftest path (scratch copy, not committed) | same | 102 failed, 749 passed, 4 skipped, 62 errors |
| Session 1 final (`554345b`) | same | 915 passed, 4 skipped |
| Session 2 baseline (`06d1ccd`) | same | 915 passed, 4 skipped |
| Session 2 final | same | 920 passed, 4 skipped |

The four skips are the same before and after: case-sensitive file system and root permission skips in `test_stages.py`, `test_tracking_state_hygiene.py` and `test_overwatch.py`.

**New tests:**

| Test | Scenario | File |
|---|---|---|
| `test_core_imports_no_engine_or_webui_module` | T1 | `test_runtime_hygiene.py` |
| `test_engine_entry_scripts_import_core_modules[approve.py]`, `[orchestrator.py]` | T2 | `test_runtime_hygiene.py` |
| `test_proj_runs_core_stages_py` | T3 | `test_engine_mcp.py` |
| `test_work_status_falls_back_to_old_stages_path` | T4 | `test_engine_mcp.py` |
| `test_stages_py_missing_names_new_path` | T5 | `test_engine_mcp.py` |
| `test_manifest_engine_dir_after_core_move` | T6 | `test_stages.py` |

**Mutation checks** (session 2; scratch copies; full offline suite; not committed):

| Mutation | Suite result | Named test | First failing test |
|---|---|---|---|
| M1 `ai/core/src` insertion removed from `orchestrator.py` | 1 failed | T2 `[orchestrator.py]` fails | T2 `[orchestrator.py]` |
| M2 the same in `approve.py` | 2 failed | T2 `[approve.py]` fails | T2 `[approve.py]`; `test_approvals_in_a_project_nested_in_a_repository` also fails |
| M3 fallback removed (`_STAGES_RELS` = new path only) | 1 failed | T4 fails | T4 |
| M4 new path removed (`_STAGES_RELS` = old path only) | 8 failed | T3 fails | `test_tracked_prompt_starts_and_record_uses_state_dir`; T3, T4, T5 among the failures |
| M5 `import orchestrator` added to `ai/core/src/stages.py` | collection errors in `test_runtime_hygiene.py` and `test_stages.py` (circular import) | T1's module errors at collection; T1 run in isolation fails with `AssertionError` | collection error, `test_runtime_hygiene.py` |
| M6 `ENGINE_DIR` back to `os.path.join(os.path.dirname(__file__), "..")` | 105 failed, 62 errors | T6 fails | `test_audit_remediation.py::test_not_applicable_gates_are_listed_for_approval` |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Checker | Session 1 before (`f8caf38`) | Session 2 before (`06d1ccd`) | After code change | After prompt close |
|---|---|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 6 warnings | 0 errors, 6 warnings | 0 errors, 6 warnings (same findings) | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings | 0 errors, 0 warnings | 0 errors, 0 warnings |

Two of the six linter warnings concerned this prompt: the linter reads the `#10-summary` and `#table-of-contents` anchors in its deliverable text as links. Both warnings were pre-existing. They disappear once the prompt is in `dev/prompt/closed/`, because closed documents are not checked (change-8df7d823). The remaining four warnings are the same findings as at the baseline.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from this prompt

**Session 1:**

1. **FR-01 conflict (stop condition).** FR-01 was not implemented, because an unchanged `manifest.py` could not resolve `ai/engine/recipes/` (report v1.0 §1.0). Resolved by amendment 1.
2. FR-02 and FR-05 were not implemented, and T1, T2 and T3 were not added, because they presuppose FR-01. M1, M2 and M5 were not run, and M4 failed T5 rather than T3. All of these were completed in session 2.
3. Additional test path change: `tests/engine/test_orchestrator_edge_cases.py` `test_d1_mcp_bounded_below_2`. The prompt's test constraint allows it, and FR-04 requires it.

**Session 2:**

4. The amendment 1 comment in `manifest.py` is on a separate line above the two lines, so the file changes by three lines. A trailing comment would have exceeded the line length.
5. FR-02 inserts `ai/core/src` at `sys.path[1]`, so the entry script's own directory keeps precedence.
6. FR-05: `test_runtime_hygiene.py` needs no path change. Its `SRC` reads only `orchestrator.py`, which stays in `ai/engine/src/`. T1 and T2 were added to that file and T6 to `test_stages.py`; no new test modules were created.
7. T2 removes `PYTHONPATH` from the subprocess environment, so that only the script's own insertion can make the import work.
8. T4 still symlinks `ai/engine/recipes` and `ai/governance` into its temporary project. A project that has not been propagated has both.
9. M5 is detected as a collection error of T1's module (circular import through the test module's own `import stages`), not as a failure of T1 itself. T1 run in isolation against the mutation fails.
10. `test_approvals_in_a_project_nested_in_a_repository` (`test_stages.py`) also runs `ai/engine/src/approve.py` as a script and fails under M2. No change was needed.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

**Pre-existing observations (not fixed):**

- `manifest.ENGINE_DIR` is named for the engine but is also used to reach `ai/governance/` (`locate_manifest`). `AI_DIR` now exists and would be the clearer base for that use.
- `linter.py` reports the prompt's literal anchor examples (`#10-summary`, `#table-of-contents`) as broken links.
- The container's preinstalled mcp was 2.x, which `ai/engine/mcp/server.py` cannot import. The pin in the requirements file is correct, but an unpinned environment fails at collection.
- `core` now names a path of the `engine` component (`AI_DIR/engine/recipes`). `ai/core/README.md` §2.0 rule 2 forbids only imports from other components, so this is permitted, but the planner may wish to state it explicitly.

**Documents that still name the old paths** (planner, after review): `ai/core/README.md` (§1.0 "holds no source yet"; §2.0 layout), `ai/profiles/mistral_api.md`, `ai/profiles/mlx_devstral_magistral_heterogeneous.md`, `dev/design/design-ael-orchestrator.md`, `dev/design/design-7d400678-web-gui.md`. `dev/issue/issue-3ea20c48-core-move.md` and `dev/change/change-3ea20c48-core-move.md` name them as the subject of the move. `ai/engine/mcp/server.py` and `tests/engine/test_engine_mcp.py` name the old path deliberately, for the fallback.

**Open points for the planner:**

- Direct script calls of `ai/engine/src/stages.py` in projects that have been propagated will fail, because propagation relocates the old file. This is stated in change-3ea20c48 `interface_changes`. Check whether any operator documentation or profile instructs such calls.
- Remove the fallback in `server.py` once all projects have been propagated.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch, starting commit and commit hashes

| Item | Value |
|---|---|
| Session branch | `claude/inspiring-bardeen-2vjc04` |
| Starting commit, session 1 | `f8caf388a87d9c21d835e14860c290438b0dd6a8` (`f8caf38`) |
| `676c94f` | refactor(engine): engine-mcp finds stages.py in ai/core/src/ with fallback (FR-03) |
| `821347c` | refactor(core): ai/core/requirements.txt included by ai/engine/requirements.txt (FR-04) |
| `554345b` | test: stages.py lookup fallback and core requirements path (FR-06 T4, T5) |
| `cbe9286` | docs(dev): report-3ea20c48 v1.0 |
| Starting commit, session 2 | `06d1ccde1070c8d9717180023a42afd18bbbf282` (`06d1ccd`, merge of `origin/main` `51b94b8`) |
| `1681efa` | refactor(core): move shared engine modules to ai/core/src/ (FR-01, FR-02) |
| `f8a5f4a` | test: core move paths and tests T1, T2, T3, T6 (FR-05, FR-06) |
| This report v1.1 and prompt move | docs(dev) commit following `f8a5f4a` |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial report: stopped on FR-01 conflict; FR-03, FR-04, T4, T5 implemented |
| 1.1 | 2026-12-03 | Session 2 (amendment 1): FR-01, FR-02, FR-05, T1, T2, T3, T6 implemented; T4 copies from ai/core/src/; M1 to M6 run; deviations of both sessions; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
