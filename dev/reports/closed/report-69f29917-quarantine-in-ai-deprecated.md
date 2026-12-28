Created: 2026 December 26

# Implementation Report: Quarantine in ai/deprecated/, Release Candidates

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations and Judgement Calls](#50-deviations-and-judgement-calls)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-69f29917 (change-69f29917) is implemented completely.

| Requirement | State |
|---|---|
| FR-01 Quarantine in `ai/deprecated/`, declared, refusals | Met |
| FR-02 Own `.gitignore` of the folder | Met |
| FR-03 Move of an existing `ai-local/` | Met |
| FR-04 `migrate-layout.sh`, `migrate-terms.py`, `release.sh` | Met |
| FR-05 Governance 12.20, guides, `.gitignore` | Met |
| FR-06 Release candidates | Met |

**Result:** full suite 3217 passed, 5 skipped, 0 failed with Python 3.11.18 and with 3.13.18. Q1 to Q6 pass, also with bash 3.2.33. X1 to X10 are each detected. Both checkers report 0 errors.

**Not verified here:** macOS (BSD tools, case-insensitive file system) and a real release on GitHub.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `bin/propagate.sh` | Folder, declaration, refusals, snapshot (FR-01); `make_quarantine`, reserved names, warning (FR-02); recognition, plan, preview and move of `ai-local/` (FR-03) |
| `bin/migrate-layout.sh` | `ai/deprecated/retired-5bcd46ad/`, log header, `.gitignore`, refusals (FR-04) |
| `bin/migrate-terms.py` | `ai/deprecated/` left out in both lists (FR-04) |
| `bin/release.sh` | `--exclude='ai/deprecated'` (FR-04); release candidates (FR-06) |
| `.gitignore` | `ai/deprecated/` in place of `ai-local/` (FR-05) |
| `ai/governance/software-engineering/governance.md` | P10.2, P10.6, layout, version row 12.20 (FR-05) |
| `ai/governance/software-engineering/manifest.yaml` | Version 12.20 |
| `docs/guide-install.md` | §3.3, §3.4 (FR-05), §3.5 (FR-06); version 0.17 |
| `docs/guide-getting-started.md` | §3.2 (FR-05); version 1.18 |
| `tests/engine/test_quarantine_deprecated.py` | New: Q1 to Q5 (64 tests) |
| `tests/engine/test_release_script.py` | New: tar list of Q4, Q6 (15 tests) |
| `tests/engine/test_propagate_merge_blobs.py`, `tests/engine/test_bin_scripts.py` | Folder name only |
| `tests/engine/test_overwatch_removed.py` | Folder name and governance version only |
| `tests/webui/test_webui_rc1_gate.py` | Governance version only |
| `dev/reports/report-69f29917-quarantine-in-ai-deprecated.md` | This report |
| `dev/prompt/closed/prompt-69f29917-quarantine-in-ai-deprecated.md` | Moved from `dev/prompt/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Full suite** (`pytest tests/core tests/engine tests/webui -q`, Linux, pytest 9.2.0, clean clones, one version after the other):

| Python | Start `a6482d4` | End `a2b42d7` |
|---|---|---|
| 3.11.18 | 3141 passed, 2 skipped, 0 failed, 1 warning | 3217 passed, 5 skipped, 0 failed, 1 warning |
| 3.13.18 | 3141 passed, 2 skipped, 0 failed | 3217 passed, 5 skipped, 0 failed |

- The new tests are 79; three of them are skipped for root, the user of this environment. They passed in a user namespace without root rights (below).
- **Load:** the final runs had no other test load. During the baseline I ran single test files of this work at the same time.
- **First final run, at `3e34878`:** 1 failure per Python version, `test_webui_hardening_screens.py::test_p12_layout_and_anchors[docs-guide-install.md]`, caused by the new version row of the guide (§5.0, item 1). `a2b42d7` corrects the row; no test was changed for it.
- **Installed for the tests:** rsync, shellcheck, and the Python packages of the two requirements files in virtual environments outside the repository.

**Scenarios:**

| Id | Result |
|---|---|
| Q1 (FR-01) | Pass; the change during the prompt is tested with a pseudo-terminal |
| Q2 (FR-02) | Pass |
| Q3 (FR-03) | Pass |
| Q3, failure | Pass: a failing `mv` (also as root) and three folders without write permission (without root rights) |
| Q4 (FR-04) | Pass |
| Q5 (FR-05) | Pass |
| Q6 (FR-06) | Pass |

**Other runs:**

| Run | Result |
|---|---|
| Q1 to Q5 with bash 3.2.33 without root rights | 64 passed |
| Q6 and the existing tests of the scripts with bash 3.2.33 | 66 passed |
| Q1 to Q5 without rsync (stand-in of the test file) | 61 passed, 3 skipped (root) |
| `bash -n` on the three changed shell scripts | No message |
| `shellcheck -S warning` on the same scripts | One warning, SC2034 for `AI_SRC` in `release.sh`; it is there at the starting commit too |
| The real framework into a project with an `ai-local/` that the former script had created and git tracks, bash 3.2.33 | Same checksums in `ai/deprecated/`, one new log row, git shows only the removed `ai-local/` files and the two governance files; the second run is up to date |

bash 3.2.33 is the Linux build of Ubuntu 8.04; the bash of macOS is 3.2.57.

**Mutations** (each in its own copy, not committed; the two new test files were run, 79 tests):

| Id | Mutation | Failing tests |
|---|---|---|
| X1 | `deprecated` missing in `is_declared` | Q1: 1 |
| X2 | Missing in `EXCLUDES` | Q1: 2 |
| X3 | `.gitignore` not created | Q2: 4, Q3: 7 |
| X4 | `.gitignore` overwritten | Q1: 1, Q2: 3, Q3: 1 |
| X5 | Recognition without the first line | Q3: 3 |
| X6 | Case (a) also when `ai/deprecated/` is used | Q3: 5, Q4: 1 |
| X7 | Destination names without the content of `ai-local/` | Q3: 1 |
| X8 | The move not counted as a change | Q3: 11 |
| X9 | `ai/deprecated/` left out of the snapshot | Q1: 1 |
| X10 | `--prerelease` always | Q6: 1 |

X1 is detected by the refusal of another letter case only: the enumeration leaves the folder out as well, so its content stays protected without the entry in `is_declared`.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Start | End (both Python versions) |
|---|---|---|
| `linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations and Judgement Calls

**Deviations:** none.

**Judgement calls:**

1. **Version row of `guide-install.md`.** An existing test expects the name `change-a4efecdd` in the last version row of five documents. It is not among the tests that may change. The row therefore ends with "after change-a4efecdd", as the rows of the other documents under this test do. The name has no meaning for this change; see §6.0, item 1.
2. **Refusals on an up-to-date target (FR-01).** As for `ai-local/` before, a link or a file at `ai/deprecated` is refused in every run that would apply something. A target without anything to apply is still reported as up to date.
3. **Reserved names (FR-02).** A project file `ai/.gitignore` would take the place of the folder's own rule. `.gitignore` is therefore reserved like `RELOCATED.md`, in every letter case; such a file gets a free name. A folder `ai/.gitignore/` or `ai/RELOCATED.md/` with files in it is refused before the first change.
4. **Warning (FR-02).** The present warning names one file that was ignored before its relocation; it is unchanged. A second one with the same wording names the folder: "WARNING: ai/deprecated/ is not ignored now. Check before committing." It appears when git sees untracked files in the folder other than the `.gitignore` itself, so that the usual pair `*` and `!.gitignore` gives no warning.
5. **Preview of the `.gitignore` (FR-02).** Its creation is not listed in the preview, as the creation of `RELOCATED.md` is not.
6. **Order of the move (FR-03, case (a)).** The log of `ai-local/` moves last, and its row is added after the move. If a move fails before that, `ai-local/` still has its log, the failure is logged in a new `ai/deprecated/RELOCATED.md`, and the next run moves the rest as case (b). Nothing is written to `ai-local/`.
7. **Preview of case (b) (FR-03).** The line that the prompt gives names `ai/deprecated/` in both cases. In case (b) a second line names the real destination: "note: ai/deprecated/ is in use; ai-local/ becomes ai/deprecated/ai-local-\<stamp\>/".
8. **Notes about git (FR-03).** Both appear only in a run that moves `ai-local/`. The note about a foreign `ai-local/` appears in every run, also when the target is up to date.
9. **`migrate-layout.sh` (FR-04).** It also refuses a link at `ai/deprecated/retired-5bcd46ad` and at its folder `src`, because the moves would leave `ai/` through it.
10. **Log header.** It is the same text in both scripts and explains the two labels that were missing. The first line is unchanged.
11. **`guide-install.md` §3.5.** Two sentences about release candidates, with the hint that `bin/bootstrap.sh` does not install a pre-release (risk in change-69f29917).
12. **bash 3.2 in the tests.** The variable `AIGO_TEST_BASH` names another bash for the two new test files. On macOS the bash found first in `PATH` is used without it; `AIGO_TEST_BASH=/bin/bash` selects the one of the system.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

1. **Test of the version rows.** `test_p12_layout_and_anchors` makes every later version row of five documents name `change-a4efecdd`. The test could look for the name in any row instead.
2. **File names that end with a line feed.** `propagate.sh` drops a line feed at the end of the name of a relocated file. With two files that differ only in that, the run stops with exit 3 after the first relocation; nothing is lost. The script at the starting commit does the same. The move of `ai-local/` is not affected.
3. **rsync and equal files.** rsync compares size and time only. A framework file that was edited to the same size, and has the same time stamp in seconds, is backed up but not overwritten. I met this in a test, where the files are written within one second; the options of rsync are unchanged.
4. **Case-insensitive file systems.** The refusal "exists in another letter case" for an empty `ai/Deprecated/` cannot be met on Linux and has no test here.
5. **`dev/smoke/config-mistral.reference.yaml`.** A comment still names `ai-local/`. It is no deliverable file and is unchanged.
6. **`ai-local/` in the framework repository.** The framework's `.gitignore` no longer names it. A `dev/smoke/ai-local/` on the operator's Mac would become visible to git until the next propagation to `dev/smoke/`.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch `claude/vibrant-darwin-ipxvro`, starting commit `a6482d4e61383cc6c924d84469002da34af32ce9` (`origin/main`). Not merged; no pull request.

| Commit | Content |
|---|---|
| `a6c95a1` | FR-01 with Q1; folder name in three existing tests |
| `5d2a365` | FR-02 with Q2 |
| `112774d` | FR-03 with Q3 |
| `2018793` | FR-04 with Q4 |
| `c2f22e0` | FR-05 with Q5; governance version in two existing tests |
| `3e34878` | FR-06 with Q6 |
| `a2b42d7` | FR-05: version row of `guide-install.md` |
| The commit of this report | Report 1.0; prompt closed |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-26 | Initial report (prompt-69f29917) |

---

Copyright (c) 2026 William Watson. MIT License.
