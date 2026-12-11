# Verification Audit — Context Panel Minimum Height in Over/under (change-866fc4ca)

Created: 2026 December 9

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

- **Subject:** change-866fc4ca, the remediation round (P02.11) of change-b93e1a9b, raised from the operator's live check in Safari. The claims audited are issue-866fc4ca v1.0, change-866fc4ca v1.0, prompt-866fc4ca (closed) and report-866fc4ca v1.0.
  - Planner commit: `b1e4426` (the issue, change and prompt).
  - Implementing session (branch `claude/loving-ritchie-t66rgy`): `cc69ee1` (fix(webui)), `848d78a` (test(webui)), `6683eb6` (report v1.0 and the prompt move).
  - Range requested: `b1e4426..6683eb6` on `main`. `b1e4426` is the session's starting commit (report §7.0).
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). This session did not implement the change. It treated the four documents as claims and changed no source, test or governance file.
- **Verdict:**
  - **FR-01:** `:root` defines `--ctxmin:260px`; the `body.stack aside` height is `max(0px, min(share height, 100vh - header - ctxmin))`. `app.js` and the stored share are unchanged (§3.1).
  - **FR-02:** at chat share 0.85, 24 of 24 cells hold after the change (3 windows × 2 screens × with and without a selection × light and dark) and 0 of 24 before (§3.2).
  - **Unchanged layouts:** 96 further cells (Over/under at chat 0.15 and 0.45, Side by side at 1280 × 600, each at list shares 0.15, 0.45 and 0.85) give identical values before and after (§3.3).
  - **Tests:** T1 and T2 are present and pass (§3.5). M1, and two further mutations of the altered lines, are each killed by T1 only (§4.0).
  - **Suite:** `b1e4426` 1249 passed; `6683eb6` 1251 passed; 4 skipped each. Both checkers report 0 errors at both commits (§5.1).
  - **Commit scope:** the implementation touches only `app.css`, `test_webui_screens.py`, the report and the prompt move. No existing test line changed (§5.2).
  - **Findings:** one info finding, F-01. Below a viewport height of 306 CSS px the chat region is 0 px high and its Hide/Chat control is out of view. This is the behaviour FR-01 specifies ("never below 0") (§6.5).
- **Recommendation:** no unmet acceptance criterion, no regression and no introduced defect of low severity or higher. change-866fc4ca can close, and with it the remediation round of change-b93e1a9b, after the operator's Safari check is recorded (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Repository and branch:** `origin` is `https://github.com/William12556/AI-Governance-and-Orchestration`. Session branch `claude/peaceful-curie-imh7af` was at `6683eb6` (= `origin/main`) when the audit started.
- **Documents read:**
  - governance P02.8.2, P02.10 and P02.11;
  - the four claim documents;
  - audit-b93e1a9b and report-b93e1a9b §3.3 (layout matrix method);
  - audit-6e97d1c0 (layout).
- **Setup:** dependencies installed with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest`. Environment: Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0, Linux.
- **Test runs:** `python3 -m pytest tests/engine tests/webui tests/core -q` in detached worktrees at `b1e4426` and `6683eb6`. `linter.py dev` and `protocol_checker.py dev` were run at both.
- **Code review:** `git diff b1e4426 6683eb6` was read against FR-01, FR-02, T1 and T2, together with what it depends on:
  - `app.css` `:root`, the `body` and `body.stack` grid rules, `body.stack aside.collapsed`, the fill screen rules (`.fill`, `.fill.split`, `main:has(> .fill)`, the container query);
  - `app.js` `loadPrefs`, `applyLayout`, the `#split` pointer handler and the chat toggle.
- **Mutations:** M1 (the prompt's) and M2, M3 (on the two other altered parts of the rule) were applied by script to their own detached worktrees at `6683eb6`. The full offline suite was run on each, in parallel. The worktrees were then removed (§4.0).
- **Browser measurement:** headless Chromium 158.0.8127.88 (Playwright 1.63.0, driven from Node), device scale 1, light and dark (`colorScheme`), a fresh context per cell.
  - Two servers ran in separate Python processes, one from a worktree at `b1e4426` and one at `6683eb6`, so before and after differ only in `app.css`.
  - The fixture was `proposal_support.project` (the services fixture with `ai/config.yaml` and `ai/engine/` linked) plus 40 committed issues, with a stub provider: more than 40 work items and more than 40 documents.
  - Layout, chat share and list share were set through `localStorage['aigo.shell']` and `localStorage['aigo.split.<key>']`, followed by a reload. A selection is a click on the first row.
  - Checks per cell (report §3.1 definitions):
    - content bottom = bottom of `main` minus its bottom padding;
    - head: the first child of `.fill` lies within `main` and ends at or above the content bottom;
    - header: the `thead` lies inside the list's visible area;
    - row: a `tbody` row lies wholly below the `thead` and inside the list's visible area, and `elementFromPoint` at its centre is inside it;
    - details heading: with a selection, `.dhead` lies inside the details area's visible area;
    - overrun: the largest amount by which a visible child of `.fill` ends below the content bottom.
  - The FR-13 scrolling check of report-b93e1a9b was not repeated; §3.3 compares every measured value before and after instead.
  - Two additional checks on the altered rule: the collapsed chat at 1280 × 600 and 1280 × 900, and windows of 1280 × 300 and 1280 × 250 with the chat open (§3.4).
- **Scope limits (P02.10.1):** no exploratory mutation was made. The low-window check of §3.4 exercises the altered rule's own `max(0px, …)` branch, which FR-01 names.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence at `6683eb6` | Result |
|---|---|---|---|
| FR-01 | In Over/under the chat region's height is the smaller of (100vh − header) × share and (100vh − header − CONTEXT_MIN), never below 0; `--ctxmin:260px` in `:root`; stored share unchanged; nothing changes when collapsed; comment naming the change | `app.css` line 11 `--hdr:46px;--chf:.6;--ctxmin:260px`; line 44 `height:max(0px,min(calc((100vh - var(--hdr)) * var(--chf)),calc(100vh - var(--hdr) - var(--ctxmin))))`; comment on line 43. `app.js` unchanged (`git diff` empty), so the share is still clamped to 0.15 to 0.85 and stored as dragged. `body.stack aside.collapsed{height:auto}` follows and is more specific. T1, T2, M1 to M3; §3.2, §3.4 | Met |
| FR-02 | Chat divider at its highest, 1440 × 900, 1280 × 600, 1280 × 500, Over/under, Work items and Documents, with and without a selection: head visible; list header and one full clickable row; details heading with a selection; FR-13 of change-b93e1a9b holds; Side by side unchanged | §3.2: 24 of 24 cells hold, overrun 0 in each. §3.3: Side by side identical before and after | Met |

### 3.2 FR-02 Matrix (Over/under, Chat Share 0.85, List Share 0.45)

"Panel" is the height of `main`, "chat" the height of `aside`, in px. The flags are head, header, row, details heading. Light and dark gave identical values in every cell.

| Window | Screen | Selection | Before: panel / chat | Before: flags | Before: overrun | After: panel / chat | After: flags | After: overrun |
|---|---|---|---|---|---|---|---|---|
| 1440 × 900 | Work items | no | 128.11 / 725.89 | yes, yes, **no**, – | 0 | 260 / 594 | yes, yes, yes, – | 0 |
| 1440 × 900 | Work items | yes | 128.11 / 725.89 | yes, **no**, **no**, **no** | 0 | 260 / 594 | yes, yes, yes, yes | 0 |
| 1440 × 900 | Documents | no | 128.11 / 725.89 | yes, yes, **no**, – | 0 | 260 / 594 | yes, yes, yes, – | 0 |
| 1440 × 900 | Documents | yes | 128.11 / 725.89 | yes, **no**, **no**, **no** | 0 | 260 / 594 | yes, yes, yes, yes | 0 |
| 1280 × 600 | Work items | no | 83.11 / 470.89 | yes, **no**, **no**, – | 0 | 260 / 294 | yes, yes, yes, – | 0 |
| 1280 × 600 | Work items | yes | 83.11 / 470.89 | yes, **no**, **no**, **no** | 0 | 260 / 294 | yes, yes, yes, yes | 0 |
| 1280 × 600 | Documents | no | 83.11 / 470.89 | yes, **no**, **no**, – | 0 | 260 / 294 | yes, yes, yes, – | 0 |
| 1280 × 600 | Documents | yes | 83.11 / 470.89 | yes, **no**, **no**, **no** | 0 | 260 / 294 | yes, yes, yes, yes | 0 |
| 1280 × 500 | Work items | no | 68.11 / 385.89 | **no**, **no**, **no**, – | 4.19 | 260 / 194 | yes, yes, yes, – | 0 |
| 1280 × 500 | Work items | yes | 68.11 / 385.89 | **no**, **no**, **no**, **no** | 12.19 | 260 / 194 | yes, yes, yes, yes | 0 |
| 1280 × 500 | Documents | no | 68.11 / 385.89 | **no**, **no**, **no**, – | 4.19 | 260 / 194 | yes, yes, yes, – | 0 |
| 1280 × 500 | Documents | yes | 68.11 / 385.89 | **no**, **no**, **no**, **no** | 12.19 | 260 / 194 | yes, yes, yes, yes | 0 |

- Before: 0 of 24 cells hold. After: 24 of 24.
- The flags and heights agree with report §3.2. The before overrun with a selection at 1280 × 500 is 12.19 px here and 14.19 px in the report (O-04); it does not change the before result.
- After the change the context panel is exactly 260 px in every cell, and the chat region takes the rest of `100vh − 46px − 260px`.

### 3.3 Unchanged Layouts

Each block has 12 cells per scheme: list share 0.15, 0.45 and 0.85 × 2 screens × with and without a selection. 96 cells were measured, light and dark.

| Block | Panel / chat (px), before and after | All values identical before and after |
|---|---|---|
| Over/under 1440 × 900, chat 0.15 | 725.91 / 128.09 | 24 of 24 |
| Over/under 1440 × 900, chat 0.45 | 469.7 / 384.3 | 24 of 24 |
| Over/under 1280 × 600, chat 0.15 | 470.91 / 83.09 | 24 of 24 |
| Over/under 1280 × 600, chat 0.45 | 304.7 / 249.3 | 24 of 24 |
| Side by side 1280 × 600 | 554 / 554 | 24 of 24 |

- Every value (heights, overrun, the four flags) is identical before and after. The largest overrun is 0.00 px.
- The FR-02 flags do not all hold at list share 0.15 with a selection, and at 1280 × 600 chat 0.45 list share 0.85 with a selection (details heading). These cells are outside FR-02's matrix and are the same before and after (O-05).

### 3.4 Collapsed Chat and Low Windows

| Window, chat | Before: chat / panel (px) | After: chat / panel (px) | Hide/Chat control in view |
|---|---|---|---|
| 1280 × 600, collapsed | 34.39 / 519.61 | 34.39 / 519.61 | before and after |
| 1280 × 900, collapsed | 34.39 / 819.61 | 34.39 / 819.61 | before and after |
| 1280 × 300, open, share 0.85 | 215.89 / 58 | 1 / 253 | before only |
| 1280 × 250, open, share 0.85 | 173.39 / 58 | 1 / 203 | before only |

- Collapsed: unchanged, as FR-01 requires.
- Below 306 px (46 px header + 260 px) the chat region is its 1 px border, as FR-01's "never below 0" specifies, and the context panel takes the rest of the viewport. The layout buttons in the title bar stay in view. See F-01.

### 3.5 Test Cases

| Test | Test function in `tests/webui/test_webui_screens.py` | Result |
|---|---|---|
| T1 | `test_866_t1_context_panel_minimum`: `--ctxmin:260px` in `:root`; the height starts with `max(0px,min(` and contains both `calc` terms; the collapsed rule still present | Present, pass |
| T2 | `test_866_t2_app_js_custom_properties_only`: the only `.style` uses in `app.js` are two `setProperty('--chf'`; the 0.15 to 0.85 clamps present | Present, pass |

- The two cases match 1251 − 1249.
- T1 covers each part of the FR-01 expression (§4.0). T2 checks unchanged code, as the prompt permits ("unchanged, or …"); the existing check at line 248 also still passes.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to a fresh worktree at `6683eb6`. The full offline suite was run on each.

| Mutation | Change applied to `app.css` | Result | Failing test | Report §3.5 |
|---|---|---|---|---|
| M1 | `body.stack aside` height back to `calc((100vh - var(--hdr)) * var(--chf))` | 1 failed, 1250 passed | T1 | same |
| M2 | the `max(0px, …)` wrapper removed (`height:min(…)`) | 1 failed, 1250 passed | T1 | – |
| M3 | `--ctxmin:200px` | 1 failed, 1250 passed | T1 | – |

- All three mutations are killed by T1. No mutation survives.
- M2 and M3 are on lines the change altered and test parts of FR-01 the prompt names; they are not exploratory.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Suite and Checkers

| Commit | `pytest tests/engine tests/webui tests/core -q` | `linter.py dev` | `protocol_checker.py dev` |
|---|---|---|---|
| `b1e4426` (baseline) | 1249 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |
| `6683eb6` (after) | 1251 passed, 4 skipped | 0 errors, 4 warnings | 0 errors, 0 warnings |

- The counts agree with report §3.4 and §4.0.
- The four linter warnings are the baseline's.
- The two additional passes are T1 and T2.

### 5.2 Commit Scope

| Commit | Paths |
|---|---|
| `b1e4426` docs(dev), planner | `dev/issue/issue-866fc4ca-…`, `dev/change/change-866fc4ca-…`, `dev/prompt/prompt-866fc4ca-…` (all new) |
| `cc69ee1` fix(webui) | `ai/webui/static/app.css` (3 lines added, 2 removed) |
| `848d78a` test(webui) | `tests/webui/test_webui_screens.py` (25 lines added) |
| `6683eb6` docs(dev) | `dev/reports/report-866fc4ca-context-panel-minimum.md` (new, v1.0); prompt renamed to `dev/prompt/closed/` (100 % similarity) |

- `git diff b1e4426 6683eb6` touches four paths, all in `deliverable.files` or the prompt move. `app.js`, permitted "only if needed", is unchanged.
- No existing line in `tests/` was removed or changed; T1 and T2 are appended.
- No forbidden file was touched: Side by side, the list share divider (`split.js`) and the screens are unchanged, as are governance documents, the issue and the change.
- The commit types follow the deliverable: fix(webui), test(webui), docs(dev).
- The issue and change documents were left active, as the deliverable requires.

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

- **F-01: Below a viewport height of 306 CSS px the open chat region and its Hide/Chat control are out of view.**
  - **Location:** `ai/webui/static/app.css` line 44, `body.stack aside` height, the `max(0px, …)` branch.
  - **Behaviour:** at 1280 × 300 and 1280 × 250 with the chat open, the chat region is 1 px (its top border); the Hide control lies below the viewport. Before the change the chat region took its share and the control was in view (§3.4).
  - **Effect:** in Over/under the chat cannot be used or collapsed until the window is taller or Side by side is chosen; the layout buttons stay in the title bar. A 306 CSS px viewport is reachable with page zoom, for example a 600 px Safari window at 200 %.
  - **Criterion affected:** none. FR-01 specifies the bound "never below 0", and change-866fc4ca's scope states that the context panel keeps its minimum and the chat gets the rest. Report §6.0 records the 0 px height but not that the control is out of view.
  - **Remedy (for the planner, optional):** bound the chat region from below by its collapsed bar height (about 34 px) instead of 0, so the control stays in view.
  - **Disposition (P02.11):** info; no work required for closure.

**Considered and not a finding**

- **Divider above the bound (report §6.0):** the `#split` handler is unchanged; it stores `below / total` clamped to 0.15 to 0.85 and sets `--chf`, while the CSS bound limits the displayed height. Dragging above the bound therefore raises the stored share without moving the divider. FR-01 requires the stored share to stay as it is.
- **Specificity of the collapsed rule:** `body.stack aside.collapsed{height:auto}` has one more class than `body.stack aside` and follows it; §3.4 shows the collapsed height unchanged.
- **Side by side:** the altered rule is under `body.stack` only; §3.3 shows identical values.
- **The context panel is 253 px, not 260 px, at 1280 × 300:** the viewport less the 46 px header and the chat's 1 px border; FR-01 bounds only the chat region. Part of F-01.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** report §7.0 lists the report's own commit as "head of the branch", not `6683eb6`. A commit cannot contain its own hash; every other hash is given.
- **O-02:** change-866fc4ca is v1.0, status `approved`, and issue-866fc4ca is `open`, although the change is implemented and merged. The operator's Safari check named in the change's deployment notes and the prompt's notes is not recorded. change-b93e1a9b and issue-b93e1a9b also await closure per audit-b93e1a9b §9.0.
- **O-03:** the session branch `claude/loving-ritchie-t66rgy` is still on `origin` at `6683eb6`, which is `origin/main` (fast-forward).
- **O-04:** report §3.2 gives a before overrun of 14.19 px for 1280 × 500 with a selection; this measurement gives 12.19 px, light and dark. Every other value agrees with the report to its rounding. The difference does not change the before or after result.
- **O-05:** at list share 0.15 with a selection the list shows no full row below its header, and at 1280 × 600 chat 0.45 list share 0.85 with a selection the details heading is not fully visible; identical before and after, outside FR-02's matrix, and in line with report-b93e1a9b §6.0.
- **O-06:** the tests were not run under Python 3.11 (Python 3.13.18 here), and no check was made in Safari or Firefox.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-866fc4ca"
  title: "Verification audit — change-866fc4ca context panel minimum height in Over/under (remediation of change-b93e1a9b)"
  date: "2026-12-09"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "ai/webui/static/app.css (:root --ctxmin, body.stack aside height), tests/webui/test_webui_screens.py T1 and T2 (b1e4426..6683eb6; change-866fc4ca)"
  criteria:
    - "prompt-866fc4ca FR-01, FR-02, test cases T1 and T2 and success criteria"
    - "FR-02 matrix: 3 windows x 2 screens x with and without a selection at chat share 0.85, light and dark"
    - "unchanged layouts: Over/under chat 0.15 and 0.45, Side by side 1280 x 600, before and after"
    - "mutation M1, and M2, M3 on the altered rule, against the full offline suite"
    - "regressions: full suite at b1e4426 and 6683eb6; linter.py dev and protocol_checker.py dev"
    - "commit scope against deliverable.files and the prompt move"
    - "defects introduced on lines changed by b1e4426..6683eb6"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "Operator check in Safari; here headless Chromium only"

findings:
  critical: []
  high: []
  medium: []
  low: []
  info:
    - location: "ai/webui/static/app.css line 44 (body.stack aside height, max(0px, ...) branch)"
      description: "F-01: below a 306 CSS px viewport the open chat region is 0 px high and its Hide/Chat control is out of view; specified by FR-01 ('never below 0'); the layout buttons stay in view"

observations:
  - "O-01: report §7.0 gives its own commit as 'head of the branch', not 6683eb6"
  - "O-02: change-866fc4ca v1.0 approved and issue open although merged; the Safari check is not recorded; change-b93e1a9b awaits closure"
  - "O-03: branch claude/loving-ritchie-t66rgy (6683eb6) is on origin; 6683eb6 is origin/main"
  - "O-04: before overrun at 1280 x 500 with a selection measured 12.19 px against 14.19 px in report §3.2"
  - "O-05: FR-02 flags fail at list share 0.15 with a selection and at 1280 x 600 chat 0.45 list 0.85 with a selection, identically before and after (outside FR-02)"
  - "O-06: tests not run under Python 3.11; no Safari or Firefox check"

metrics:
  items_audited: 8
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 0
    info: 1

recommendations:
  - "Close change-866fc4ca with issue-866fc4ca, prompt-866fc4ca (already closed), report-866fc4ca and this audit once the operator's Safari check is recorded: both acceptance criteria are met, all mutations are killed, no regression"
  - "Close change-b93e1a9b per audit-b93e1a9b §9.0; this was its one remediation round (P02.11)"
  - "F-01 (info): optionally bound the chat region from below by its collapsed bar height; no work required for closure"

traceability:
  design_refs:
    - "requirements-7d400678 FR-01-08"
  issue_refs:
    - "issue-866fc4ca"
    - "issue-b93e1a9b"
  related_audits:
    - { audit_ref: "audit-b93e1a9b", relationship: "related" }
    - { audit_ref: "audit-6e97d1c0", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, openai 3.66.0, mcp 1.30.0): b1e4426 1249 passed, 6683eb6 1251 passed, 4 skipped each. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings at both. M1 to M3 each killed by T1. Browser measurement (Chromium 158, Playwright 1.63.0, light and dark, servers at b1e4426 and 6683eb6): FR-02 24 of 24 cells after, 0 of 24 before; 96 further cells identical before and after; collapsed chat unchanged; below 306 px the chat region is 1 px and its control out of view."

version_history:
  - version: "1.0"
    date: "2026-12-09"
    changes: ["Initial verification audit of change-866fc4ca"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 for change-866fc4ca:**
  - Both acceptance criteria (FR-01, FR-02) are met.
  - Every success criterion is met:
    - FR-01 and FR-02 hold in every cell; T1 and T2 pass; M1 fails T1.
    - There is no failure beyond the baseline, and no existing assertion changed. Both checkers report 0 errors.
    - The diff touches only `deliverable.files` and the prompt move.
    - The session pushed its branch without merging (the operator merged fast-forward), and report §7.0 lists the branch, the starting commit and every hash but its own (O-01).
  - There is no regression.
  - The only finding is F-01, info. It does not hold the change open.
- **Remediation round:** change-866fc4ca is change-b93e1a9b's one remediation round (P02.11). Nothing found here requires another; F-01, if taken up, goes to the task register.
- **Planner actions:**
  - Record the operator's Safari check in change-866fc4ca and update its status and the issue's (O-02).
  - Then close change-866fc4ca with issue-866fc4ca, report-866fc4ca and this audit.
  - Close change-b93e1a9b with issue-b93e1a9b, report-b93e1a9b and audit-b93e1a9b, as audit-b93e1a9b §9.0 sets out, including its F-01 (low) in the task register.
  - Optionally record F-01 of this audit in the task register.
- **Operator check (Safari):** the points of report §6.0:
  - Over/under, chat divider at the top: the context panel stays about 260 px high;
  - in Work items and in Documents, select a row: the row can be clicked, and the details heading shows in full;
  - make the window taller and then shorter: the chat region regains its share, then yields again;
  - Hide: the collapsed chat bar shows as before; Side by side: unchanged;
  - optionally, F-01: at a high page zoom in Over/under, whether the chat's control leaves the view.
- **Observations:** the observations in §7.0 create no work. O-02 is a planner document matter.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-09 | Initial verification audit of change-866fc4ca |

---

Copyright (c) 2026 William Watson. MIT License.
