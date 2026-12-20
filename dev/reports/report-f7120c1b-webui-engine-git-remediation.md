# Implementation Report: Literal Git Pathspecs and Protected Stop Files (report-f7120c1b)

Created: 2026 December 20

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

Implementation of prompt-f7120c1b (change-f7120c1b, remediation round of change-4ada53af; audit-4ada53af F-01 and F-02).

- **FR-01:** `GIT_ENV` in `ai/webui/src/services/git.py` gains `GIT_LITERAL_PATHSPECS=1`. Every git command of the service treats a path as a literal file name; a selected path such as `:!zz`, `*.md` or `:(glob)x` names only that file in `add`, `commit`, `rm --cached`, `diff` and `diff --stat`.
- **FR-02:** `SIGNAL_FILES` in `ai/core/src/scope.py` gains `STOP` and `STOPPED.md`. A worker write, delete or move of either file, in any letter case, is refused as `engine signal file`. The engine and `engine_control` still write and remove both files.
- S1 to S4 pass; mutations P1 to P3 each fail their tests; the full suite has no failures; both checkers report 0 errors.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/services/git.py` | FR-01: `GIT_LITERAL_PATHSPECS: "1"` in `GIT_ENV`; module docstring and comment name change-f7120c1b FR-01 |
| `ai/core/src/scope.py` | FR-02: `"STOP"`, `"STOPPED.md"` in `SIGNAL_FILES`; module docstring and comment name change-f7120c1b FR-02 |
| `tests/webui/test_webui_git.py` | New tests S1, S2 and helpers `_seed_md`, `_committed`, `_unstaged_modified`; no existing test changed |
| `tests/engine/test_engine_stop.py` | New tests S3 (16 parametrised cases), S4 and the stub `_DeletingMCP`; no existing test changed |
| `dev/reports/report-f7120c1b-webui-engine-git-remediation.md` | This report |
| `dev/prompt/closed/prompt-f7120c1b-webui-engine-git-remediation.md` | Prompt closed (`git mv`) |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Result |
|---|---|
| Baseline (`22cb33b`) | 1598 passed, 4 skipped, 0 failed |
| Final | 1619 passed, 4 skipped, 0 failed |

The 21 added cases: S1 (1), S2 (1), S3 (16), S4 (1), and 2 new cases of the existing `tests/engine/test_audit_remediation.py::test_worker_cannot_write_signal_files`, which is parametrised over `SIGNAL_FILES` and now covers `STOP` and `STOPPED.md`. It passes without change.

| Test | Scenario | Result |
|---|---|---|
| S1 `test_s1_exclude_magic_path_commits_only_that_file` | `a.md`, `b.md` modified, untracked `:!zz`; `commit([':!zz'])` | Pass: the commit holds only `:!zz`; `a.md`, `b.md` stay modified and unstaged |
| S2 `test_s2_glob_paths_are_literal_in_commit_and_diff` | Untracked `*.md`, `:(glob)x`, modified `a.md`; `commit(['*.md'])`; diff of `:(glob)x` untracked; then both committed, modified and diffed as tracked files; `diff_stat(['*.md'])` | Pass: only `*.md` committed, `a.md` untouched; each diff and the stat show only the named file |
| S3 `test_s3_worker_cannot_write_or_delete_stop_files` | `scope.check` for `write_file`, `delete_file`, `move_file` (as source and as destination) on `STOP`, `STOPPED.md`, `stop`, `Stopped.MD` | Pass: each refused with reason `engine signal file`, the same reason as for `review-result.txt` |
| S4 `test_s4_worker_cannot_delete_operator_stop` | Stub loop: the operator writes `STOP` during the first model call; the worker calls `delete_file` on it | Pass: the call is not dispatched (`write rejected ... reason=engine signal file` in the log); the run stops at the check point after the tool call with rc 4; `STOPPED.md` names the operator |

S2 adds tracked-file diffs to the prompt's scenario: `diff` of an untracked file reads the file directly and does not call git, so only a tracked `*.md` and `:(glob)x` exercise FR-01 in `diff`.

Mutations (not committed), each in its own copy of the working tree, full offline suite:

| Mutation | Result |
|---|---|
| P1: `GIT_LITERAL_PATHSPECS` removed | 2 failed (S1, S2), 1617 passed |
| P2: `"STOP"` removed from `SIGNAL_FILES` | 10 failed: 8 S3 cases (`STOP`, `stop`), S4, and `tests/webui/test_webui_chat_routes.py::test_6f872f37_t2_reply_off_loop` (see §6.0); 1608 passed |
| P3: `"STOPPED.md"` removed from `SIGNAL_FILES` | 8 failed (S3 cases `STOPPED.md`, `Stopped.MD`), 1610 passed |

Edge case: V1 to V5 of change-4ada53af (`tests/engine/test_engine_stop.py`, engine STOP handling) pass unchanged.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four linter warnings predate this session.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

None from the prompt's requirements. The two required checks:

**FR-01 check (literal pathspecs and every git command of the service).** No command of the service passes a pattern; every path argument is a status entry validated by `check_paths`.

| Command | Pathspec use | With literal pathspecs |
|---|---|---|
| `status --porcelain=v1 -z --untracked-files=all` | none | unchanged (S1, S2, V16) |
| `diff -M HEAD -- <path> [<orig>]` | literal paths | works (S2, V16) |
| `diff --stat -M HEAD -- <paths>` | literal paths | works (S2, V16) |
| `diff --name-only --diff-filter=U` (`rebase_state`) | none | unchanged (V17) |
| `add -- <paths>` | literal paths | works (S1, S2, V16) |
| `commit --quiet -m ... -- <paths>` | literal paths | works (S1, S2, V16, V18) |
| `rm --cached --quiet -- <paths>` | literal paths | works (V18 failed-commit test) |
| `log ... HEAD [@{u}] --` | revisions only, empty pathspec | unchanged (V16) |
| `rev-list`, `rev-parse` | revisions only | unchanged |
| `fetch`, `push --porcelain`, `pull --rebase`, `rebase --continue`, `rebase --abort` | none | unchanged (V16, V17) |

**FR-02 check (engine's own writes do not pass through `scope.check`).** `scope.check` is called only for model tool calls: `ai/engine/src/orchestrator.py` tool dispatch in `run_phase` (with the worker phase's `_protected` set) and the helper `_validate_write_scope`. The engine's writes and removals use the file system directly:

- `stop_requested`, `_check_stop`: `os.path.getmtime`, `open` (read).
- `_remove_stale_stop`: `os.remove`.
- `_record_stop`: `write_state` (`_write_atomic`) and `_remove_state_path`.
- `reset_state`: `_remove_state_path` over the reset list, which names `STOP` and `STOPPED.md`.
- `ai/core/src/engine_control.py` `request_stop` (`atomic.write_atomic`), `force_stop`, `start`: the module imports no other framework component and does not import `scope`.

V1 to V5 and the engine_control tests pass, which confirms the paths still work.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Environment:** the container's preinstalled `mcp` package was version 2.x, in which `mcp.server.fastmcp` no longer exists; 7 test modules failed to collect. `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt` installed `mcp 1.30.0`, after which the baseline was taken. No repository file was changed for this.
2. **Timing-dependent test:** `tests/webui/test_webui_chat_routes.py::test_6f872f37_t2_reply_off_loop` failed once in the P2 run, while three full suites ran in parallel. It uses a 5 s request timeout against an unreachable endpoint and does not involve `scope.py`; it passed 3 of 3 times when run alone in the P2 copy, and passed in the baseline and final runs. The failure is attributed to load, not to the mutation.
3. **Hook environment (FR-01):** `GIT_LITERAL_PATHSPECS=1` is inherited by git hooks run by a commit of the Git screen. A project hook that itself calls git with a pathspec pattern (for example `git diff --cached -- '*.py'`) would match nothing literal when the commit comes from the webui. The framework ships no such hook; a downstream project may. Not changed here.
4. **Unused helper:** `_validate_write_scope` (`ai/engine/src/orchestrator.py`) calls `scope.check` without the `protected` set, so it would not refuse signal files. No dispatch path calls it (one comment refers to it); the dispatch calls `scope.check` directly with `_protected`. Candidate for removal or alignment in the hardening batch.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- **Branch:** `claude/brave-ride-8g6vh8`
- **Starting commit:** `22cb33b` (`origin/main`, "Merge remote-tracking branch 'origin/claude/great-cray-o0sf7q'")

| Commit | Message |
|---|---|
| `88e2ac0` | fix(webui): literal git pathspecs in the git service (change-f7120c1b FR-01) |
| `3d542e5` | fix(core): STOP and STOPPED.md as protected signal files (change-f7120c1b FR-02) |
| `8e012a2` | test: literal pathspecs and protected stop files (prompt-f7120c1b S1 to S4) |
| (this commit) | docs(dev): report-f7120c1b; close prompt-f7120c1b |

The hash of the commit that adds this report cannot appear in it; it is the branch head after `8e012a2`.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
