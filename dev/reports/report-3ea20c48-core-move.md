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

Implementation stopped under the prompt's first stop condition. FR-01 conflicts with existing code: `manifest.py` resolves the engine recipe folder relative to its own location (`ENGINE_DIR = os.path.join(os.path.dirname(__file__), "..")`, `resolve_recipe` at `manifest.py:78-84`). Moved unchanged to `ai/core/src/`, it looks for recipes in `ai/core/recipes/`, which does not exist. The `loop` run type of the software-engineering model names `loop-work.yaml` and `loop-review.yaml`, which exist only in `ai/engine/recipes/`, so `load_manifest` raises `ManifestError: run_types.loop.worker: recipe 'loop-work.yaml' not found`. A trial of FR-01 with FR-02 and the conftest path, in a scratch copy, gave 102 failed, 749 passed, 4 skipped and 62 errors against a baseline of 913 passed. Resolving the conflict requires a content change to `manifest.py` or a move of `ai/engine/recipes/`; both are outside the prompt's scope.

Implemented, as the FRs unaffected by the conflict: FR-03 (engine-mcp `stages.py` lookup with fallback), FR-04 (`ai/core/requirements.txt`, included by `ai/engine/requirements.txt`), and the FR-06 tests T4 and T5. Not implemented: FR-01, FR-02, FR-05, and the tests T1, T2, T3, all of which presuppose the move. The full suite passes (915 passed, 4 skipped: baseline plus the two new tests). The prompt remains active in `dev/prompt/`, as it is not complete.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files changed

**Moves:** none (FR-01 not implemented).

**Edits:**

| File | Change | Functions |
|---|---|---|
| `ai/engine/mcp/server.py` | FR-03: `_STAGES_REL` replaced by `_STAGES_RELS = ("ai/core/src/stages.py", "ai/engine/src/stages.py")`; new helper `_stages_py(root)`; error text names the new path; `work_status` docstring updated | `_stages_py` (new), `_task_document_error`, `work_status` |
| `ai/core/requirements.txt` | FR-04: new; openai, anthropic, mcp and pyyaml lines with their comments | — |
| `ai/engine/requirements.txt` | FR-04: `-r ../core/requirements.txt` followed by the rich line | — |
| `tests/engine/test_engine_mcp.py` | FR-06: helper `_bare_project`; tests T4 and T5 | — |
| `tests/engine/test_orchestrator_edge_cases.py` | Path change required by FR-04: `test_d1_mcp_bounded_below_2` reads `ai/core/requirements.txt`; assertion unchanged | — |
| `dev/reports/report-3ea20c48-core-move.md` | This report | — |

`pip install -r ai/engine/requirements.txt --dry-run` resolves the nested file relative to the including file, from the repository root and from an unrelated working directory (all five requirements reported as satisfied, the four core ones from `ai/engine/../core/requirements.txt`).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test results

**Setup:** the container lacked openai and had mcp 2.x; `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest --break-system-packages` was run before the baseline.

| Run | Command | Result |
|---|---|---|
| Baseline (`f8caf38`) | `python3 -m pytest tests/engine tests/webui -q` | 913 passed, 4 skipped |
| Trial of FR-01 + FR-02 + conftest path (scratch copy, not committed) | same | 102 failed, 749 passed, 4 skipped, 62 errors |
| Final (`554345b`) | same | 915 passed, 4 skipped |

The four skips are the same before and after (case-sensitive file system and root permission skips in `test_stages.py`, `test_tracking_state_hygiene.py` and `test_overwatch.py`).

**New tests** (`tests/engine/test_engine_mcp.py`):

- `test_work_status_falls_back_to_old_stages_path` (T4)
- `test_stages_py_missing_names_new_path` (T5)

**Mutation checks** (scratch copies, full offline suite, not committed):

| Mutation | Result | First failing test |
|---|---|---|
| M1 | Not run: FR-02 not implemented | — |
| M2 | Not run: FR-02 not implemented | — |
| M3 fallback removed (`_STAGES_RELS` = new path only) | 6 failed | `test_tracked_prompt_starts_and_record_uses_state_dir`; T4 among the failures |
| M4 new path removed (`_STAGES_RELS` = old path only) | 1 failed | `test_stages_py_missing_names_new_path` (T5); T3, the named test, does not exist |
| M5 | Not run: FR-01 not implemented | — |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance checks

| Checker | Before (`f8caf38`) | After (`554345b`) |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 6 warnings | 0 errors, 6 warnings (same findings) |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

Two of the six linter warnings concern this prompt (`#10-summary` and `#table-of-contents` anchors in its deliverable text, which the linter reads as links). They are pre-existing.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from this prompt

1. **FR-01 conflict (stop condition).** FR-01 not implemented: an unchanged `manifest.py` in `ai/core/src/` cannot resolve `ai/engine/recipes/` (see §1.0).
2. FR-02 and FR-05 not implemented: both presuppose FR-01. FR-02 alone would insert a nonexistent directory and FR-05's `test_stages.py` path change would fail without the move.
3. FR-06: T1, T2 and T3 not added (they test FR-01 and FR-02). T4 copies `stages.py` and `manifest.py` from `ai/engine/src/`, not `ai/core/src/`, and symlinks `ai/engine/recipes` into the temporary project (required by the conflict in §1.0). T4 compares its JSON shape against `work_status` on the existing `proj` fixture, which runs the old path, instead of T3.
4. M1, M2 and M5 not run; M4 fails T5, not T3.
5. Additional test path change: `tests/engine/test_orchestrator_edge_cases.py` `test_d1_mcp_bounded_below_2` (allowed by the prompt's test constraint; required by FR-04).
6. `tests/engine/test_runtime_hygiene.py` needs no change even after a move: its `SRC` is used only to read `orchestrator.py` (`:123`), which stays in `ai/engine/src/`.
7. The prompt was not moved to `dev/prompt/closed/`, because it is not complete.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

**Conflict (open point for the planner):** `manifest.py:21` `ENGINE_DIR` is derived from the module's own location and used for both `ai/engine/recipes/` (`resolve_recipe`, `:80`) and `ai/governance/` (`locate_manifest`, `:89`). After a move to `ai/core/src/`, the governance path still resolves (`ai/core/../governance`), the recipe path does not. Options, for decision:

- (a) Amend FR-01 to allow one change in `manifest.py`: derive the `ai/` directory (`os.path.join(os.path.dirname(__file__), "..", "..")`) and resolve `ai/engine/recipes/` and `ai/governance/` from it. Smallest change; keeps recipes with the engine.
- (b) Move `ai/engine/recipes/` to `ai/core/recipes/`. No code change, but recipes are an engine concept and `manifest.yaml` and documents name `ai/engine/recipes/`.
- (c) Move the loop recipes into the governance model folder. Changes `manifest.yaml` and the model's layout.

Recommendation: (a). Note that `core` would then name a path of the `engine` component, which `ai/core/README.md` §2.0 rule 2 (no imports of other components) does not forbid but the planner may wish to state.

**Pre-existing observations (not fixed):**

- `manifest.ENGINE_DIR` is named for the engine but used to reach `ai/governance/`; the name becomes misleading after the move.
- `linter.py` reports the prompt's literal anchor examples (`#10-summary`, `#table-of-contents`) as broken links.
- The container's preinstalled mcp was 2.x, which `ai/engine/mcp/server.py` cannot import; the pin in the requirements file is correct, but an unpinned environment fails at collection.

**Documents that name the old paths** (planner, after the move is implemented): `ai/profiles/mistral_api.md`, `ai/profiles/mlx_devstral_magistral_heterogeneous.md`, `dev/design/design-ael-orchestrator.md`, `dev/design/design-7d400678-web-gui.md`, `ai/core/README.md` (§1.0 "holds no source yet"), `ai/governance/software-engineering/manifest.yaml` (comment on recipe resolution, if option (b) or (c) is chosen). `ai/engine/mcp/server.py` and `tests/engine/test_engine_mcp.py` name the old path deliberately (fallback); `tests/engine/test_stages.py:363` names it until FR-05 is implemented.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session branch, starting commit and commit hashes

| Item | Value |
|---|---|
| Session branch | `claude/inspiring-bardeen-2vjc04` |
| Starting commit | `f8caf388a87d9c21d835e14860c290438b0dd6a8` (`f8caf38`) |
| `676c94f` | refactor(engine): engine-mcp finds stages.py in ai/core/src/ with fallback (FR-03) |
| `821347c` | refactor(core): ai/core/requirements.txt included by ai/engine/requirements.txt (FR-04) |
| `554345b` | test: stages.py lookup fallback and core requirements path (FR-06 T4, T5) |
| This report | docs(dev) commit following `554345b` |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial report: stopped on FR-01 conflict; FR-03, FR-04, T4, T5 implemented |

---

Copyright (c) 2026 William Watson. MIT License.
