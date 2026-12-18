# Verification Audit — _log_url with '@' in a No-Netloc Query or Fragment (change-ad2cccfe)

Created: 2026 December 18

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 Deviations](#40-deviations)
- [5.0 Mutations](#50-mutations)
- [6.0 Assessed Items](#60-assessed-items)
- [7.0 Regressions and Commit Scope](#70-regressions-and-commit-scope)
- [8.0 Findings](#80-findings)
- [9.0 Observations](#90-observations)
- [10.0 T08 Record](#100-t08-record)
- [11.0 Closure Recommendation](#110-closure-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-ad2cccfe, the remediation round (P02.11) of change-ed2e387d for audit-ed2e387d F-01. Its single requirement FR-01 adds a guard to `_log_url`'s no-netloc branch: `'<url>'` when the first `?` or `#` precedes the last `@`; otherwise the change-ed2e387d body. FR-02 covers the tests and mutations.
  - The audited claims are in change-ad2cccfe v1.1, prompt-ad2cccfe (closed) and report-ad2cccfe v1.0. The merged code was read and run.
  - Range: `5b8edf0..555cb5a`, three commits (`951fd1b`, `a07def0`, `555cb5a`), merged into `main` by fast-forward. `origin/main` is `555cb5a`.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). The request asked for:
  - FR-01, the suite, both checkers and mutations M1 to M3;
  - confirmation that the permitted R2 change is the only changed assertion;
  - the closure state of audit-ed2e387d F-01 and the stop condition for change-ed2e387d and change-ad2cccfe;
  - a repeat of the audit-ed2e387d §6.3 probe of `_log_url`.

  This session did not implement the change. It changed no source, test or governance file.
- **Verdict:**
  - **FR-01:** met as written; all nine outputs in change-ad2cccfe `technical_details.proposed_behavior` hold (§3.1).
  - **Suite:** `5b8edf0` gives 1450 passed and 4 skipped; `555cb5a` gives 1460 passed and 4 skipped. Both match report §3.1.
  - **Checkers:** `linter.py dev` gives 0 errors and 4 warnings; `protocol_checker.py dev` gives 0 errors and 0 warnings.
  - **Mutations:** M1 to M3 are killed, with exactly the failing sets in report §3.3 (§5.0).
  - **Assertions:** the R2 expectations for `user:pa?ss@127.0.0.1/v1` and `user:pa#ss@127.0.0.1/v1` are the only changed assertions (§6.1).
- **Probe:** no no-netloc form in the audit-ed2e387d §6.3 set yields a credential any more: 22 named forms, 9,420 generated userinfo cases and 425 generated `@`-in-query or fragment cases, 0 leaks (§6.2). Credentials in `;` parameters and in the path are still logged. Both are pre-existing, outside FR-01 and recorded as observations (O-01).
- **audit-ed2e387d F-01:** closed.
- **Findings:** none.
- **Stop condition (P02.11):** met for change-ad2cccfe and for change-ed2e387d. Closure of both still waits for the combined operator live check (§11.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:**
  - change-ad2cccfe v1.1, prompt-ad2cccfe (closed), report-ad2cccfe v1.0;
  - audit-ed2e387d §6.3, §8.0 and §11.0;
  - `git diff 5b8edf0..555cb5a` in full;
  - `_log_url` and both live context-window queries in `ai/core/src/providers.py`;
  - `dev/test/test-7d400678-live-check-five-changes.md` v1.1, C1 to C3.
- **Runs:** Linux, Python 3.13.18, dependencies from `ai/engine/requirements.txt` and `ai/webui/requirements.txt`, all offline. Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.
  - The suite was run at `5b8edf0` (baseline, from `git archive`) and at `555cb5a`.
  - Both checkers were run at `555cb5a`.
- **Mutations:** M1 to M3 as the prompt specifies. Each was applied to its own `git archive` copy of `555cb5a`, and the full suite was run there.
- **Probe P-D (repeat of audit-ed2e387d §6.3; scratch, not committed):**
  - **Named no-netloc forms (22):** userinfo with `/`, `?`, `#`, `@`, `%40`, `\`, a port and a leading space; schemes `http:/` and `http:///`; credentials in query, fragment and `;` parameters; `@` inside the query or fragment; `%40` and U+FF20 in place of `@`.
  - **Generated userinfo set:** userinfo `user:S3<1–3 chars of a/?#:;\%&=. >X9@127.0.0.1/v1`, with prefixes `""`, `http:`, `http:/`, `http:///` and `u:`, keeping only inputs for which `urlsplit` gives no netloc (9,420 cases). A leak is `S3` or `X9` in the output.
  - **Generated `@`-in-query or fragment set (new):** prefixes as above × userinfo `""`, `user:pw@`, `user:pa?ss@`, `user:pa#ss@`, `user:pa/ss@` × 17 tails on `omlx.local/v1`, among them `?u=a@b&token=…`, `#a@b&token=…`, `?token=Zq7@Kw9`, `?a=1#b@c&token=…`, `#f?u=a@b&token=…`, `?x@y#token=…`, `?token=…&u=a@b`, `?u=a@b@c&token=…` and `/x?u=a@b&token=…` (425 cases, all no-netloc). A leak is `token=` or any three-character substring of the credential `Zq7Kw9` in the output.
  - **Live queries:** both queries at DEBUG, all loggers, for the four F-01 inputs and `user:pa?ss@127.0.0.1/v1`.
  - **Further forms:** `@` in `;` parameters and in the path, with neither `?` nor `#`; the change-dc05ba17 body on the same inputs for comparison; the two C1 values of the live-check checklist; the generated userinfo set with `http://` (netloc branch, 1,884 cases).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `providers.py:194–198` (comment and guard): `at = url.rfind("@")`; `cuts = [i for i in (url.find("?"), url.find("#")) if i != -1]`; `if at != -1 and cuts and min(cuts) < at: return "<url>"`, placed first inside `if not parts.netloc:`. The change-ed2e387d body follows unchanged; the netloc branch and the `except` fallback are unchanged. The six `'<url>'` outputs and the three kept outputs of `proposed_behavior` hold (T1, T2, R2 and probe P-D) | Met |
| FR-02 | T1 to T4 present and passing; M1 to M3 killed (§5.0) | Met |

### 3.2 Prompt Test Cases and Success Criteria

| Item | Result |
|---|---|
| T1 (four `'<url>'` inputs) | Pass |
| T2 (four kept outputs, plus the prompt's edge case `omlx.local/v@1` → `1`) | Pass |
| T3 (both live queries, DEBUG capture of all loggers, no `s3cret` or `token=`) | Pass; the test also asserts that both `querying …` lines were emitted, so it is not vacuous |
| T4 (R2 with the two permitted expectations; Q1, Q2, R3 unchanged) | Pass; unchanged confirmed in §6.1 |
| M1 to M3 each fail their tests | Yes (§5.0) |
| Full suite no failures beyond baseline; both checkers 0 errors | Yes (§7.1) |
| `git diff` against main touches only `deliverable.files` and the prompt move | Yes (§7.2) |
| Pushed to the session branch, not merged by the session; report §7.0 lists branch, starting commit and hashes | Yes; `555cb5a` is the report commit, which report §7.0 leaves to the session's final message |
| Docstrings and comments name change-ad2cccfe and FR-01; module docstring paragraph in `providers.py` | Yes: module docstring, function docstring and the guard's comment; the test module docstring adds a T1 to T4 paragraph |
| Commit types `fix(core)`, `test(webui)`, `docs(dev)` | Yes |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Deviations

Report §5.0 states none. The audit found none.

- R2 was converted to `(url, expected)` parameters to carry the two `'<url>'` expectations (report §6.0). This is the form of the permitted change, not a further assertion change: the other two cases keep `127.0.0.1/v1` (§6.1).
- T2 has a fifth parameter for the prompt's edge case. The prompt lists the edge case without a test id; adding it to T2 is within scope.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Mutations

Each mutation was applied to its own copy of `555cb5a`, and the full offline suite was run there. Nothing was committed.

| Id | Mutation | Failing tests (audit run) | Report §3.3 | Result |
|---|---|---|---|---|
| M1 | Guard removed | T1 ×4, T3, R2 `pa?ss`, R2 `pa#ss` (7 failed, 1453 passed) | Same | Killed |
| M2 | `url.find("@")` instead of `url.rfind("@")` | T1 `user:s3cret@omlx.local/v1?u=a@b&token=s3cret` (1 failed, 1459 passed) | Same | Killed |
| M3 | `cuts` from `url.find("?")` only | T1 `omlx.local/v1#a@b&token=s3cret`, R2 `pa#ss` (2 failed, 1458 passed) | Same | Killed |

Each mutation fails the test the prompt names for it.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Assessed Items

### 6.1 Changed Assertions

`git diff --name-status 5b8edf0..555cb5a` lists one changed test file, `tests/webui/test_webui_archived_review.py`. `tests/webui/test_webui_hardening_archived.py` (Q1, Q2) is not changed.

In `test_webui_archived_review.py`:

- **R2:** the only edited test. `@pytest.mark.parametrize("url", […])` with `assert … == "127.0.0.1/v1"` becomes `("url, expected", […])` with `assert … == expected`. The four inputs are unchanged. `user:pa/ss@…` and `http:/user:s3cret@…` keep `127.0.0.1/v1`; `user:pa?ss@…` and `user:pa#ss@…` now expect `'<url>'`. This is exactly the change the prompt permits.
- **R1, R1 edge, R3, R4:** not touched by the diff.
- **T1, T2, T3:** added; no existing line removed.
- The module docstring gains a paragraph; no other line changed.

**Confirmed:** the permitted R2 change is the only changed assertion.

### 6.2 `_log_url` Probe (Repeat of audit-ed2e387d §6.3)

- **Named forms (22):**

  | Input | Output | Credential |
  |---|---|---|
  | `user:s3cret@127.0.0.1/v1`, `user:pa/ss@…`, `user:pa@ss@…`, `user:pa%40ss@…`, `user:pa\ss@…`, ` user:s3cret@…`, `http:/user:s3cret@…`, `http:///user:s3cret@…` | `127.0.0.1/v1` | None |
  | `user:s3cret@127.0.0.1:8080/v1` | `127.0.0.1:8080/v1` | None |
  | `user:s3cret@127.0.0.1/v1/models/m1` | `127.0.0.1/v1/models/m1` | None |
  | `user:pa?ss@127.0.0.1/v1`, `user:pa#ss@127.0.0.1/v1` | `<url>` | None |
  | `omlx.local/v1?token=s3cret`, `…#token=s3cret`, `…?token=s3cret#f` | `omlx.local/v1` | None |
  | `omlx.local/v1?u=a@b&token=s3cret`, `omlx.local/v1#a@b&token=s3cret`, `omlx.local/v1?token=s3c@ret`, `user:s3cret@omlx.local/v1?u=a@b&token=s3cret` (the F-01 inputs) | `<url>` | None |
  | `user:s3cret%40omlx.local/v1`, `user:s3cret＠omlx.local/v1` (U+FF20) | input unchanged | Not a credential: no `@` delimiter, as in audit-ed2e387d |
  | `omlx.local/v1;token=s3cret` | input unchanged | Yes; pre-existing, outside FR-01 (O-01) |

- **Generated userinfo set:** 9,420 cases, 0 leaks (as in audit-ed2e387d).
- **Generated `@`-in-query or fragment set:** 425 cases, 0 leaks. Every case with `?` or `#` before the last `@` gives `'<url>'`. Every case with the last `@` before the first `?` or `#` (for example `user:pw@omlx.local/v1?token=…`) gives `omlx.local/v1`.
- **Live queries:** for the four F-01 inputs and `user:pa?ss@127.0.0.1/v1`, each pair of queries gives four records (two DEBUG `querying …: <url>` lines and two WARNING lines with `ValueError`). None holds the credential, `token=` or the userinfo.
- **Forms that still yield a credential:** only forms with no `?` and no `#` before the last `@`, where the credential is outside the userinfo, query and fragment:

  | Input | change-dc05ba17 body | Current output |
  |---|---|---|
  | `omlx.local/v1;token=s3cret` | `omlx.local/v1;token=s3cret` | `omlx.local/v1;token=s3cret` |
  | `user:s3cret@omlx.local/v1;token=s3cret` | `omlx.local/v1;token=s3cret` | `omlx.local/v1;token=s3cret` |
  | `omlx.local/v1;u=a@b;token=s3cret` | `omlx.local/v1;u=a@b;token=s3cret` | `b;token=s3cret` |
  | `omlx.local/v1/token=s3c@ret` | `omlx.local/v1/token=s3c@ret` | `ret` |

  - Each of these logged the same credential, or more of it, under the change-dc05ba17 body, so none was introduced by change-ed2e387d or change-ad2cccfe.
  - `;` parameters are excluded by change-ad2cccfe `out_of_scope`, and audit-ed2e387d §6.3 recorded them as pre-existing. `urlsplit` treats them as path, and the netloc branch keeps them too.
  - A credential in a path segment is logged by design: change-fede76db FR-05 keeps the path.
  - All need a base_url without `//`, which urllib cannot open, so no working configuration has these forms.
- **Netloc branch (for completeness, outside FR-01):** the generated userinfo set with `http://` gives 0 leaks in 1,884 cases. `http://u:/s3cret@host/v1` logs `http://u/s3cret@host/v1`; by RFC 3986 the authority there is `u:` and `/s3cret@host/v1` is path, so no client sends `s3cret` as a password.

**Result:** no no-netloc form in the audit-ed2e387d §6.3 set, or in the new `@`-in-query or fragment set, yields a credential. The remaining forms are pre-existing `;` or path credentials (O-01).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Regressions and Commit Scope

### 7.1 Suite and Checkers

| Run | Result |
|---|---|
| Suite at `5b8edf0` (baseline) | 1450 passed, 4 skipped, 0 failed |
| Suite at `555cb5a` | 1460 passed, 4 skipped, 0 failed (+10: T1 ×4, T2 ×5, T3) |
| `linter.py dev` at `555cb5a` | 0 errors, 4 warnings (the same `[yaml]` and `[links]` warnings in three design documents as in audit-ed2e387d) |
| `protocol_checker.py dev` at `555cb5a` | 0 errors, 0 warnings |

No regression.

### 7.2 Commit Scope

`git diff --name-status 5b8edf0..555cb5a` lists:

- `M ai/core/src/providers.py`;
- `M tests/webui/test_webui_archived_review.py`;
- `A dev/reports/report-ad2cccfe-log-url-at-in-query.md`;
- `R100 dev/prompt/prompt-ad2cccfe-log-url-at-in-query.md → dev/prompt/closed/…`, a rename with 0 lines changed.

These are `deliverable.files` plus the prompt move. No governance, template, checker or README file was changed.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Findings

None.

- No unmet acceptance criterion, no test regression and no introduced defect.
- **audit-ed2e387d F-01: closed.** All four F-01 inputs give `'<url>'`, and both live queries log no credential for them (T1, T3, probe P-D). The generated set of 425 `@`-in-query or fragment cases gives no leak. M1 shows that removing the guard reopens it.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Observations

- **O-01 (pre-existing, security-relevant, not introduced):** a no-netloc base_url with a credential in a `;` parameter or a path segment is still logged at DEBUG (§6.2). The forms are outside FR-01 and outside change-fede76db FR-05's userinfo, query and fragment scope, and each logged the same credential before change-ed2e387d. They need a base_url without `//`. If the planner wants them covered, the simplest rule is `'<url>'` for every no-netloc URL. change-ad2cccfe rejected that rule as an alternative because it changes the outputs pinned by Q1 and R2. Otherwise record as `Deferred`.
- **O-02 (live-check checklist text):** `dev/test/test-7d400678-live-check-five-changes.md` C3 says the DEBUG lines show `127.0.0.1:8000/…` only. After change-ad2cccfe, both C1 values (`user:LIVE?TEST@127.0.0.1:8000/v1` and `127.0.0.1:8000/v1?u=a@b&token=LIVETEST`) give `querying …: <url>` (checked in probe P-D). The `grep -c "LIVE"` check and its expected `0` remain correct. The C3 description should say that the DEBUG lines show `<url>` for both values, so that the operator does not read the correct output as a failure.
- **O-03:** report §6.0's observation on M1 is confirmed. Without the guard, the DEBUG line holds `b&token=s3cret/…`, and the WARNING lines carry only `ValueError`.
- **O-04:** audit-ed2e387d O-03 (time-of-check window between `open_review` and `archive`) is unaffected by this change and remains `Deferred` in `dev/task.md`.

[Return to Table of Contents](#table-of-contents)

---

## 10.0 T08 Record

```yaml
audit_info:
  id: "audit-ad2cccfe"
  title: "Verification audit — change-ad2cccfe _log_url with '@' in a no-netloc query or fragment"
  date: "2026-12-18"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/core/src/providers.py (_log_url), tests/webui/test_webui_archived_review.py (5b8edf0..555cb5a, fast-forward to main; change-ad2cccfe)"
  criteria:
    - "change-ad2cccfe rational.requirements FR-01 and FR-02, technical_details.proposed_behavior"
    - "prompt-ad2cccfe constraints, T1 to T4, M1 to M3 and success criteria"
    - "only the permitted R2 expectations changed among existing assertions"
    - "mutations M1 to M3 re-run on the full suite"
    - "regressions: full suite at 5b8edf0 and 555cb5a; linter.py dev and protocol_checker.py dev at 555cb5a"
    - "commit scope against deliverable.files, the report and the prompt move"
    - "requested: closure of audit-ed2e387d F-01; stop condition for change-ed2e387d and change-ad2cccfe"
    - "requested: repeat of the audit-ed2e387d §6.3 probe of _log_url"
  exclusions:
    - "The netloc branch and ';' parameters (change-ad2cccfe out_of_scope; observations only)"
    - "Operator live check"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info: []

observations:
  - "O-01: pre-existing, security-relevant: a no-netloc base_url with a credential in a ';' parameter or path segment is still logged at DEBUG; not introduced, outside FR-01"
  - "O-02: live-check checklist C3 says DEBUG lines show 127.0.0.1:8000/… only; both C1 values now give '<url>'"
  - "O-03: report §6.0 M1 observation confirmed"
  - "O-04: audit-ed2e387d O-03 unaffected, remains deferred"

metrics:
  items_audited: 16
  findings_total: 0
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 0

recommendations:
  - "Record audit-ed2e387d F-01 as closed by change-ad2cccfe"
  - "Close change-ed2e387d and change-ad2cccfe after the combined operator live check"
  - "O-01: record as Deferred in dev/task.md, or decide on '<url>' for every no-netloc URL"
  - "O-02: update the C3 description of the live-check checklist before the live check"

traceability:
  design_refs: []
  issue_refs:
    - "issue-ad2cccfe"
  related_audits:
    - { audit_ref: "audit-ed2e387d", relationship: "source of change-ad2cccfe (F-01); this audit closes the remediation round" }

notes: "Suite offline on Linux (Python 3.13.18): 5b8edf0 1450 passed, 4 skipped; 555cb5a 1460 passed, 4 skipped. linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. M1 to M3 killed with the report's failing sets. Probe P-D: 22 named forms, 9,420 generated userinfo cases and 425 generated '@'-in-query or fragment cases, 0 leaks in scope; not committed."

version_history:
  - version: "1.0"
    date: "2026-12-18"
    changes: ["Initial verification audit of change-ad2cccfe"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Closure Recommendation

- **audit-ed2e387d F-01: closed** by change-ad2cccfe (§8.0).
- **Stop condition (P02.11):**
  - **change-ad2cccfe: met.** No unmet acceptance criterion, no regression, no introduced defect.
  - **change-ed2e387d: met.** audit-ed2e387d reported no unmet criterion and no regression, and its only introduced defect, F-01, is now closed. The one remediation round allowed by P02.11 is used. Remaining items (audit-ed2e387d O-03, this audit's O-01) do not hold the change open.
- **Planner actions:**
  - Record this audit in `dev/task.md` against the change-ed2e387d entry, with F-01 closed and the stop condition met for both changes.
  - O-01: record as `Deferred`, or decide on a broader rule.
  - O-02: correct the C3 description in `dev/test/test-7d400678-live-check-five-changes.md` before the live check.
- **Closure:** both changes close after the combined operator live check in solax-modbus. Its C1 second value covers F-01; the expected result is `grep -c "LIVE"` = `0` and `querying …: <url>` lines.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-18 | Initial verification audit of change-ad2cccfe |

---

Copyright (c) 2026 William Watson. MIT License.
