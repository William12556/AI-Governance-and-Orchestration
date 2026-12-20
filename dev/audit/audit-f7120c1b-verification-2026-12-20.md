# Verification Audit — Remediation of change-4ada53af: Literal Git Pathspecs, Protected Stop Files (change-f7120c1b)

Created: 2026 December 20

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Closure of audit-4ada53af F-01](#40-closure-of-audit-4ada53af-f-01)
- [5.0 Closure of audit-4ada53af F-02](#50-closure-of-audit-4ada53af-f-02)
- [6.0 Report Observations O-3 and O-4](#60-report-observations-o-3-and-o-4)
- [7.0 Mutations](#70-mutations)
- [8.0 Regressions, Checkers and Commit Scope](#80-regressions-checkers-and-commit-scope)
- [9.0 Findings](#90-findings)
- [10.0 Observations](#100-observations)
- [11.0 T08 Record](#110-t08-record)
- [12.0 Stop Condition and Closure Recommendation](#120-stop-condition-and-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-f7120c1b, the remediation round of change-4ada53af (audit-4ada53af F-01 and F-02): `GIT_LITERAL_PATHSPECS=1` in the git service (FR-01), and `STOP` and `STOPPED.md` as protected signal files (FR-02).
  - The audited claims are in change-f7120c1b v1.1, prompt-f7120c1b (closed) and report-f7120c1b v1.0. The code was read and run.
  - **State:** merged on `main` by `3fddff6`, the merge commit of `claude/brave-ride-8g6vh8` (session commits `88e2ac0..13c793f`, starting commit `22cb33b`). This audit covers `3fddff6`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **audit-4ada53af F-01: closed.** The P-1 probe and 12 pathspec-magic names give 51 of 51 checks right through commit, add, `rm --cached`, diff and diff-stat. The same probe against the unfixed service fails 33 checks (§4.0).
  - **audit-4ada53af F-02: closed.** 63 scope probes (7 letter cases, 9 path forms, 15 tool shapes each) and 5 engine runs refuse every worker write, delete and move of `STOP` and `STOPPED.md`. The engine's and `engine_control`'s own writes, the stale-STOP removal and reset still work (§5.0).
  - **Mutations:** P1 to P3 are killed, each in its own copy with the full suite; the unmutated control copy fails only the test named below (§7.0).
  - **Suite:** `3fddff6` gives 1 failed, 1618 passed, 4 skipped. The failure is `test_checkers_complete_on_dev_corpus[linter.py]`. A planner document merged with this change causes it, not change-f7120c1b; the session head `13c793f` has 0 linter errors (§8.0, O-01).
  - **Checkers:** `linter.py dev` gives **1 error** and 4 warnings at `3fddff6`, from the same document. `protocol_checker.py dev` gives 0 errors and 0 warnings.
- **Findings:** 1 low (not security-relevant) and 1 info (§9.0).
  - **F-01 (low):** report O-3 is confirmed and reachable. A git hook run by a commit from the webui inherits `GIT_LITERAL_PATHSPECS=1`. A downstream hook that selects files with a glob pathspec then matches nothing.
  - **F-02 (info):** report O-4. `_validate_write_scope` omits the protected set, but no dispatch path calls it. It is not reachable.
- **Stop condition (P02.11):** **met for change-f7120c1b**, and with it the remediation stop condition of change-4ada53af (§12.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; change-f7120c1b v1.1; prompt-f7120c1b (closed); report-f7120c1b v1.0; audit-4ada53af §1.0, §2.0, §8.0, §10.0, §11.0.
- **Code read at `3fddff6`:**
  - `ai/webui/src/services/git.py` in full;
  - `ai/core/src/scope.py` (`SIGNAL_FILES`, `signal_files`, `_real`, `_within`, `build_write_scope`, `check`, `scope_targets`, the tool and key tables);
  - `ai/engine/src/orchestrator.py`: `_validate_write_scope` (`:133–142`), `_RESET_FILES`, `stop_requested`, `_check_stop`, `_remove_stale_stop`, `_record_stop` (`:437–534`), `reset_state` (`:960–990`), `_protected` (`:1485`), and the tool dispatch (`:1670–1715`);
  - `ai/core/src/engine_control.py`: `start`, `request_stop`, `force_stop`;
  - the tests S1 to S4.
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, all offline. The container had mcp 2.3.0; `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt` installed mcp 1.30.0 (as in report-f7120c1b §6.0 and audit-4ada53af §2.0).
- **Runs:**
  - **Suite:** `python3 -m pytest tests/engine tests/webui tests/core -q` at `3fddff6`.
  - **Checkers:** both on `dev/`, at `3fddff6` and at `13c793f`.
  - **Mutations:** P1 to P3 from the prompt's text, plus C0, an unmutated control. Each was applied to its own copy of the tracked files of `3fddff6` (`git archive`). The full suite was run in each copy, one copy at a time.
- **Probes:** scratch scripts and a scratch test module, not committed.
  - **Q-1 (pathspecs):** P-1 of audit-4ada53af and 11 further names, through the service's `commit`, `diff`, `diff_stat`, and the `rm --cached` path. Run against `3fddff6` and against the P1 copy (§4.0).
  - **Q-2 (rename and hook environment):** a rename whose source is named `:!zz`; a pre-commit hook that records `GIT_LITERAL_PATHSPECS` and runs `git diff --cached --name-only -- '*.py'`; alternatives (§6.1).
  - **Q-3 (scope):** `scope.check` with `signal_files` and the worker's `build_write_scope`, the working directory at the project root as in the orchestrator (`PROJECT_ROOT = os.getcwd()`) (§5.0).
  - **Q-4 (engine runs):** the S4 harness of `tests/engine/test_engine_stop.py` with a stub MCP that performs real file operations (§5.0).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `GIT_ENV` carries `"GIT_LITERAL_PATHSPECS": "1"` (`git.py:64–65`); `run` passes `{**os.environ, **GIT_ENV}` to every git process. Q-1: 51 of 51 checks right; S1, S2 pass; P1 is killed | Met |
| FR-02 | `SIGNAL_FILES` ends with `"STOP", "STOPPED.md"` (`scope.py:158–162`). The worker phase passes `signal_files(state_dir)` to `scope.check` (`orchestrator.py:1485`, `:1689`). Q-3: 63 of 63 refused; Q-4: 5 of 5 runs right; S3, S4 pass; P2 and P3 are killed. The engine's own STOP paths do not call `scope.check` (§5.2) | Met |
| Prompt success criteria | S1 to S4 pass; P1 to P3 each fail their tests (§7.0). The session's diff covers only `deliverable.files`, the report and the prompt move (§8.3). The commits are on the session branch, and §7.0 of the report lists them | Met |
| Prompt success criterion "no failures beyond the baseline" | Met at the session head `13c793f`. At `3fddff6`, one failure comes from a document outside this change (O-01) | Met for the change |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Closure of audit-4ada53af F-01

### 4.1 Probe Q-1

Each case used a fresh repository with committed `a.md`, `b.md`, `zz` and `A.MD.txt`. `a.md` and `b.md` were modified, and the untracked `.env` was present without being ignored. The magic-named file was created untracked. For a name holding `/`, its parent directory was created as well. Four checks were run per name:

1. **commit (`add` and `commit -- <paths>`):** `commit(root, [name])`. Right when the commit holds only `name`, nothing is left staged, and `a.md`, `b.md` and `.env` stay changed.
2. **diff:** the file was modified after its commit. Right when `diff(root, name)` holds one `diff --git` header for `name`.
3. **diff --stat:** right when `diff_stat(root, [name])` holds one stat line for `name`.
4. **`rm --cached`:** a pre-commit hook exiting 1 forces the failure path, with `a.md` staged beforehand. Right when the call is refused, only `a.md` stays staged, and HEAD is unchanged.

| Name | `3fddff6` (literal) | P1 copy (pathspecs), what happened |
|---|---|---|
| `:!zz` (P-1) | 4 of 4 right | commit took `.env`, `a.md`, `b.md`; failure path left all four staged |
| `:(exclude)zz`, `:^zz` | 4 of 4 right | as `:!zz` |
| `:(icase)A.MD` | 4 of 4 right | committed `a.md` instead; diff and stat empty |
| `:(attr:x)` | 4 of 4 right | git refused (`pathspec magic not supported`); diff and stat empty |
| `:` (a file named `:`) | 4 of 4 right | commit took every change, `.env` included |
| `:/a.md` (file `a.md` in folder `:`) | 4 of 4 right | committed the top-level `a.md` instead; diff and stat empty |
| `:/zz` (file `zz` in folder `:`) | 4 of 4 right | commit failed after staging the top-level `zz`; failure path left `zz` staged |
| `:lead` | 4 of 4 right | `pathspec ':lead' did not match any files` |
| `*.md` | 4 of 4 right | `a.md`, `b.md` staged besides `*.md`; diff and stat showed three files |
| `:(glob)**` | 4 of 4 right | commit took every change; failure path staged every tracked file |
| `:(top)a.md` | 4 of 4 right | committed `a.md` instead |

- **Totals:** 48 of 48 right at `3fddff6`, and 15 of 48 right in the P1 copy.
- **Bare `:/`:** a file cannot be named `:/` on POSIX, because `/` separates path components. As a selected path, `:/`, `:/.` and `://` are refused by `check_paths`, which rejects empty and `.` segments ("not a repository-relative path"). These are 3 further checks, all right.
- **Rename (Q-2):** a staged rename `:!zz` → `renamed.md`, beside modified `a.md` and `b.md`. `diff` shows one rename header, and `commit(["renamed.md"])` commits only `R100 :!zz renamed.md`, so `orig` reaches git literally as well.

### 4.2 Service Commands and Pattern Pathspecs

Every git call in `git.py` was traced. No other module calls `git_service.run` or `_checked`; the importers (`approvals.py`, `status.py`, `chat/runner.py`, `chat/proposals.py`, `plugins/git/routes.py`) use only the public functions.

| Function | Command | Pathspec |
|---|---|---|
| `toplevel`, `branch`, `_has_head`, `upstream`, `rebase_state` | `rev-parse`, `symbolic-ref`, `rev-parse --git-path` | none (revisions and git paths are not pathspecs) |
| `changes` | `status --porcelain=v1 -z --untracked-files=all` | none |
| `diff`, `diff_stat` | `diff [--stat] -M HEAD -- <status paths>` | status entries, validated by `check_paths` |
| `commit_locked` | `add --`, `commit -- <paths> [<orig>]`, `rm --cached --` | status entries |
| `rebase_state` | `diff --name-only --diff-filter=U` | none |
| `log`, `_rev_list`, `ahead_behind` | `log ... HEAD [@{u}] --`, `rev-list` | empty pathspec |
| `fetch`, `push`, `pull_rebase`, `rebase_continue`, `rebase_abort` | network and rebase commands | none |

No service command relies on a pattern pathspec. Report §5.0 is confirmed.

**F-01 of audit-4ada53af is closed.**

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Closure of audit-4ada53af F-02

### 5.1 Worker Refusal (Q-3, Q-4)

- **Q-3 (scope):** the probe was parametrised over names and path forms.
  - **Names:** `STOP`, `STOPPED.md`, `stop`, `Stop`, `stopped.md`, `STOPPED.MD`, `sToPpEd.Md`.
  - **Forms:** `ai/state/N`, `./ai/state/N`, `ai/state/./N`, `ai/state/sub/../N` (with `sub` absent), `ai/../ai/state/N`, `ai//state//N`, `ai/state/N/`, the absolute path, and `AI/STATE/N`.
  - **Tool shapes, 15 per case:**
    - `write_file`, `edit_file`, `delete_file`, `remove_file`, `create_directory` (`path`);
    - `move_file` with the file as `source`, as `destination`, and in `moves[]`;
    - `rename_file` (`new_path`), `move` (`to`), `copy_file` (`destination`);
    - a batched `write_file` `files[]` and a `delete` `paths[]`, each naming an allowed file first;
    - a delete and a move of the state folder itself.
  - **Checks:** each call was checked with the worker's write scope and with containment only.
  - **Result:** 63 of 63 cases refused with reason `engine signal file`. The move of the state folder with the write scope is refused at its destination, which `scope_targets` checks first.
- **Control:** `work-summary.txt`, `work-complete.txt`, `BLOCKED.md`, `STOP.txt`, `STOPPED` and `notes/STOP2` in the state folder stay writable (1 of 1). The protection matches the two names exactly, after case folding.
- **Q-4 (engine runs):** the operator writes `STOP` during the first model call, and the worker then calls one of:
  - `delete_file ./ai/state/stop`;
  - `delete_file ai/state/sub/../STOP`;
  - `move_file ai/state/STOP → ai/state/old`;
  - `write_file ai/state/STOPPED.md` (a planted record).

  In each run the tool is not dispatched, the log has `reason=engine signal file`, the run ends with rc 4, and `STOPPED.md` names the operator (4 of 4).
- **Q-4, self-stop:** a worker `write_file ai/state/Stop` is refused, and the run does not end with rc 4. Neither `STOP` nor `STOPPED.md` exists afterwards (1 of 1).
- **Discrimination:** the same 69 probe cases fail 31 times against the P2 copy and 37 times against the P3 copy.
- **Note:** `AI/STATE/N` is refused on a case-sensitive file system as well, because the whole resolved path is case-folded. This over-refusal is harmless, and the signal-file rule already had it (change-82dbf16a F-05).

### 5.2 Engine and engine_control Writes

- **Orchestrator:** `scope.check` is called only from the model tool dispatch (`orchestrator.py:1689`) and from the unused `_validate_write_scope` (§6.2). The engine's own paths use the file system directly:
  - `stop_requested` reads with `open` and `getmtime`;
  - `_remove_stale_stop` uses `os.remove`;
  - `_record_stop` uses `write_state` and `_remove_state_path`;
  - `reset_state` iterates `_RESET_FILES`, which names both files.
- **engine_control:** `start`, `request_stop` and `force_stop` use `atomic.write_atomic` and plain removal. `engine_control` does not import `scope`, and `ai/engine/mcp/` makes no `scope.check` call.
- **Runs:** `tests/engine/test_engine_stop.py` (V1 to V5, S3, S4), `tests/core/test_engine_control_rc1.py`, `tests/webui/test_webui_engine_screen.py` and `tests/engine/test_audit_remediation.py` were run together: 113 passed. They cover the stop before a model call, the stop during a tool call, the stale STOP removed, the fresh STOP kept, reset removing `STOP` and `STOPPED.md`, and `request_stop`, `force_stop` and `start`.

**F-02 of audit-4ada53af is closed.**

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Report Observations O-3 and O-4

### 6.1 O-3: GIT_LITERAL_PATHSPECS Inherited by Hooks

- **Reachable: yes.** Q-2 ran a pre-commit hook that writes `$GIT_LITERAL_PATHSPECS` and the output of `git diff --cached --name-only -- '*.py'`. Two `.py` files were staged.
  - **Via `git.commit`:** the hook saw `GLP=1` and listed no file.
  - **Via a terminal `git commit`:** the hook saw the variable unset and listed `z.py`.
- **Effect:** a hook that selects files with a glob or magic pathspec gets no match when the commit comes from the Git screen, the commit-message proposal or commit-first. A hook that checks or lints those files then fails open, with no error. It checks nothing and the commit proceeds. Hooks that list staged files without a pathspec, or with literal paths or a directory prefix such as `.`, are not affected.
- **Exposure:** the framework ships no hook. A downstream project's own hook is required. The audit inferred, without testing, that the common hook runners (pre-commit, lint-staged) list staged files without pathspecs (medium confidence). This can be checked by running each runner from a webui commit.
- **Severity: low; not security-relevant.** The defect sits on a line this change added, so it is a finding (F-01, §9.0). Only a project's own optional pattern-scoped hook loses effect. The webui's commit itself still takes exactly the selected files. A pattern-scoped secret-scanning hook would be a security control, but that depends on project configuration the framework neither ships nor requires.
- **Alternatives checked (Q-2):**
  - `git --literal-pathspecs` also exports the variable to hooks (`GLP=1`), so it does not avoid the effect.
  - Prefixing each path with `:(literal)` (`git add -- ':(literal):!zz'`, `git commit -- ':(literal):!zz'`) committed only `:!zz` and left `a.py` modified. The hook saw the variable unset.
  - **Remediation, for the hardening batch:** drop the variable from `GIT_ENV`, and prefix each path argument of `add`, `commit`, `rm --cached` and `diff` with `:(literal)`. Alternatively, record the behaviour in the Git screen guide.

### 6.2 O-4: _validate_write_scope Without the Protected Set

- **Reachable: no.** `grep` finds `_validate_write_scope` in its definition (`orchestrator.py:133`), in one comment (`:1753`), and in three test assertions (`test_write_scope.py:107–108`, `test_orchestrator_edge_cases.py:262`, `:267`). No dispatch path, engine-mcp tool or other module calls it. The dispatch calls `S.check(..., write_scope, _protected)` directly.
- **Severity: info; not security-relevant now.** The helper was not added by this change. It would become a defect only if a future caller used it for worker writes. Recorded as F-02 (info) because the remediation made the gap material: the two operator-control files now rely on the protected set.
- **Remediation, for the hardening batch:** either give it a `protected` parameter passed through to `S.check`, or remove it and move its three test assertions to `scope.check`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Mutations

Each mutation was applied to its own copy of the tracked files of `3fddff6`. The full offline suite was run in each copy, sequentially.

| Id | Mutation | Result | Killed by |
|---|---|---|---|
| C0 | none (control) | 1 failed, 1618 passed, 4 skipped | — (the failure is O-01, present in every copy) |
| P1 | `GIT_LITERAL_PATHSPECS` removed from `GIT_ENV` | 3 failed, 1616 passed | S1, S2 |
| P2 | `"STOP"` removed from `SIGNAL_FILES` | 10 failed, 1608 passed | S3 × 8 (`STOP`, `stop`), S4 |
| P3 | `"STOPPED.md"` removed from `SIGNAL_FILES` | 9 failed, 1609 passed | S3 × 8 (`STOPPED.md`, `Stopped.MD`) |

- **Verdict:** all three mutations are killed by the tests the prompt names.
- **Report's flaky test:** `test_6f872f37_t2_reply_off_loop`, which report-f7120c1b §6.0 attributed to load in its parallel P2 run, did not fail in any of these sequential runs. This supports the report's attribution.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Regressions, Checkers and Commit Scope

### 8.1 Suite

| Commit | Result |
|---|---|
| `3fddff6` (`origin/main`) | 1 failed, 1618 passed, 4 skipped |
| `13c793f` (session head), per report §3.0 | 1619 passed, 4 skipped |

The one failure is `tests/engine/test_linter.py::test_checkers_complete_on_dev_corpus[linter.py]`. It asserts 0 linter errors on `dev/` and fails on the O-01 error. It is not a regression of change-f7120c1b, and the C0 control copy shows the same result.

### 8.2 Checkers

| Check | `13c793f` | `3fddff6` |
|---|---|---|
| `linter.py dev` | 0 errors, 4 warnings | **1 error**, 4 warnings |
| `protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four warnings predate the change. The error is O-01.

### 8.3 Commit Scope

- **Diff:** `git diff --stat 22cb33b 13c793f` lists six files:
  - `ai/webui/src/services/git.py` and `ai/core/src/scope.py`;
  - `tests/webui/test_webui_git.py` and `tests/engine/test_engine_stop.py`, with additions only;
  - the report;
  - the prompt move (100 % rename).
- **Conformance:** this equals `deliverable.files` plus the report and the prompt move. The four session commits are linear on `22cb33b`, and the merge `3fddff6` has parents `3178869` (planner) and `13c793f`.
- **Code and docstrings:** the two code changes are those of report §2.0. Their docstrings and comments name change-f7120c1b and the FR id.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Findings

The findings concern lines change-f7120c1b added (F-01) or the remediated path (F-02). "SR" marks security-relevant findings; there are none.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | — | `ai/webui/src/services/git.py:64–65` (`GIT_ENV`), `run` | **`GIT_LITERAL_PATHSPECS=1` reaches git hooks** (report O-3). A commit from the webui runs the project's hooks with the variable set. A hook that selects files with a glob or magic pathspec matches nothing and passes without checking (Q-2). The framework ships no hook, so reachability needs a downstream pattern-scoped hook. **Remediation:** per-path `:(literal)` prefixes instead of the environment variable (verified in Q-2), or a documented limitation |
| F-02 | Info | — | `ai/engine/src/orchestrator.py:133–142` (`_validate_write_scope`) | **The helper calls `scope.check` without the protected set** (report O-4). It is unused by any dispatch path (tests only), so `STOP` and `STOPPED.md` stay protected. **Remediation:** pass `protected` through or remove the helper |

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Observations

These are outside change-f7120c1b's lines (P02.10.1); they are not findings.

- **O-01:** `dev/prompt/prompt-af917615-webui-task-register-audits.md` fails to parse.
  - **Cause:** the document was added by planner commit `f1988d1` and merged with this change in `3fddff6`. Line 76 (FR-06) holds a literal ```` ```yaml ```` inside a quoted YAML string. The linter's fence pattern ends the block there, which gives "YAML block does not parse: found unexpected end of stream".
  - **Effect:** `linter.py dev` reports 1 error, and `test_checkers_complete_on_dev_corpus[linter.py]` fails on `main`.
  - **Recommendation:** the planner rewords the FR-06 text without a triple backtick (for example "a fenced yaml block") before prompt-af917615 is issued. This audit did not change the file.
- **O-02:** the case-folded comparison refuses `AI/STATE/STOP` on a case-sensitive volume, where it names a different file. This over-refusal is harmless and predates the change (change-82dbf16a F-05).

[Return to Table of Contents](#table-of-contents)

---

## 11.0 T08 Record

```yaml
audit_info:
  id: "audit-f7120c1b"
  title: "Verification audit — change-f7120c1b remediation of change-4ada53af: literal git pathspecs, protected stop files"
  date: "2026-12-20"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/src/services/git.py, ai/core/src/scope.py, tests/webui/test_webui_git.py, tests/engine/test_engine_stop.py (88e2ac0..13c793f, merged into main by 3fddff6); context ai/engine/src/orchestrator.py, ai/core/src/engine_control.py"
  criteria:
    - "change-f7120c1b rational.requirements FR-01 and FR-02"
    - "prompt-f7120c1b S1 to S4, P1 to P3 and success criteria"
    - "audit-4ada53af F-01 and F-02 closed (probe P-1 repeated; further magic names; worker writes in all path forms)"
    - "report-f7120c1b observations O-3 and O-4: severity and reachability"
    - "mutations P1 to P3 re-run on the full suite, each in its own copy, with a control copy"
    - "regressions: full suite at 3fddff6; linter.py dev and protocol_checker.py dev"
  exclusions:
    - "audit-4ada53af F-03 to F-12 (hardening batch)"
    - "The combined RC1 live check"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01: GIT_LITERAL_PATHSPECS=1 is inherited by git hooks of a webui commit; a hook selecting files with a glob pathspec matches nothing (report O-3; reachable with a downstream hook; not security-relevant)"
  info:
    - "F-02: _validate_write_scope omits the protected set; no dispatch path calls it (report O-4; not reachable)"

observations:
  - "O-01: prompt-af917615 YAML block does not parse (triple backtick in FR-06 text, planner commit f1988d1); linter.py dev 1 error and test_checkers_complete_on_dev_corpus[linter.py] fails on main"
  - "O-02: case-folded signal-file match over-refuses on case-sensitive volumes (pre-existing, harmless)"

metrics:
  items_audited: 5
  findings_total: 2
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 1

recommendations:
  - "Record audit-4ada53af F-01 and F-02 as closed; change-f7120c1b and change-4ada53af proceed to the combined RC1 live check"
  - "F-01 and F-02 of this audit: record in dev/task.md for the hardening batch"
  - "O-01: planner corrects prompt-af917615 FR-06 before issuing it"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-f7120c1b"
    - "issue-4ada53af"
  related_audits:
    - "audit-4ada53af"

notes: "Suite offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0): 3fddff6 1 failed (O-01), 1618 passed, 4 skipped. linter.py dev 1 error (O-01), 4 warnings; protocol_checker.py dev 0 errors. At 13c793f linter 0 errors. P1 to P3 killed; control copy C0 fails only O-01. Probes Q-1 to Q-4 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-20"
    changes: ["Initial verification audit of change-f7120c1b"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Stop Condition and Closure Recommendation

- **Stop condition (P02.11): met for change-f7120c1b.**
  - FR-01 and FR-02 are met, and audit-4ada53af F-01 and F-02 are closed.
  - There is no finding of medium or higher severity and no security-relevant finding. F-01 is a low and F-02 is info.
  - The change introduced no regression. The single suite failure on `main` is O-01, from a document outside this change.
- **change-4ada53af:** with its remediation round verified, its stop condition is now met. Its remaining lows (audit-4ada53af F-03 to F-09) stay deferred to the hardening batch (dev/README.md §7.1 rule 4).
- **Planner actions:**
  - Record this audit in `dev/task.md` against change-f7120c1b and change-4ada53af: stop condition met; F-01 (low) and F-02 (info) deferred to hardening.
  - Correct prompt-af917615 FR-06 (O-01), so that `linter.py dev` returns to 0 errors.
- **Closure:** both changes close after the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-20 | Initial verification audit of change-f7120c1b |

---

Copyright (c) 2026 William Watson. MIT License.
