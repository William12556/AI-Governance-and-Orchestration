# Verification Audit — Remediation of RC1 Batch C2: Review Card Test Line, Symlinked Guides, openSession by Id (change-250201d5)

Created: 2026 December 21

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Method](#20-method)
- [3.0 Acceptance Criteria](#30-acceptance-criteria)
- [4.0 audit-9d647a8e F-01: Review Card Test Line](#40-audit-9d647a8e-f-01-review-card-test-line)
- [5.0 audit-9d647a8e F-02: Symlinked Guides](#50-audit-9d647a8e-f-02-symlinked-guides)
- [6.0 audit-9d647a8e O-01: openSession by Id](#60-audit-9d647a8e-o-01-opensession-by-id)
- [7.0 Report Deviations](#70-report-deviations)
- [8.0 Mutations, Suite and Checkers](#80-mutations-suite-and-checkers)
- [9.0 Findings](#90-findings)
- [10.0 Observations](#100-observations)
- [11.0 T08 Record](#110-t08-record)
- [12.0 Stop Condition and Recommendation](#120-stop-condition-and-recommendation)
- [Version History](#version-history)

---

## 1.0 Summary

- **Subject:** change-250201d5, the remediation round of change-9d647a8e for audit-9d647a8e F-01, F-02 and O-01: the test line on the chat's acceptance review card, symlink-safe guide discovery, `api.openSession` with session ids.
  - Claims audited: change-250201d5 v1.1, prompt-250201d5 (closed), report-250201d5 v1.0. The code was read and run.
- **State audited:** `origin/main` at `b194950`. The session branch `claude/funny-fermat-dmwvm6` (`0f5fac3`, `12d5ac0`, `9fe319a`, `e74ec8c`, base `ea4b4f3`) was merged fast-forward and is deleted on `origin`; `b194950` is the planner's `dev/task.md` commit on top.
- **Protocol:** P02 Audit, strategic mode, verification class (P02.10.1). This session did not implement the change and changed no file other than this audit.
- **Verdict:**
  - FR-01, FR-02 and FR-03 met (§3.0). audit-9d647a8e F-01, F-02 and O-01 are closed (§4.0 to §6.0).
  - Report deviations D-01 to D-05 accepted (§7.0).
  - N1, N3 and N4 killed; N2 survives, as the prompt and the report anticipate; control C0 passes (§8.0).
  - Suite at `b194950`: 1623 passed, 2 skipped, 0 failed. `linter.py dev` 0 errors, 4 warnings (pre-existing); `protocol_checker.py dev` 0 errors, 0 warnings.
- **Findings:** 3 low (1 security-relevant), 3 info (1 security-relevant), §9.0. None is medium or higher.
- **Stop condition (P02.11): met for change-250201d5 and for change-9d647a8e** (§12.0). change-9d647a8e closes after the combined RC1 live check (dev/README.md §7.1 rule 5).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- **Sources read:** CLAUDE.md; dev/README.md §7.1; governance.md P02.10, P02.11; change-250201d5 v1.1; prompt-250201d5 (closed); report-250201d5 v1.0; audit-9d647a8e v1.0.
- **Code read:** `chat/tools.py` (`guide_files`, `ToolSet`, `_read_guide`), `services/help.py` (`guides`, `read_guide`), `plugins/items/routes.py` (`/activity`), `services/status.py` (`test_line`, `acceptance_stages`), `chat/reviews.py` (where `engine` is set), `chat/sessions.py` (`ID_PATTERN`), `static/chat.js` (`reviewCard`, `drawKey`, `loadSession`, `loadTestLines`, `openSession`, `openItem`, `openExisting`, `openNew`, `sendText`, the `state` handler), `static/app.js` (`api.openSession`), the callers of `api.openSession` and `api.openPlannerSession` in the plugins, and `tests/webui/test_webui_c2_remediation.py`.
- **Environment:** Linux, Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, Node 22.23.5; offline.
- **Runs:**
  - Full suite `python3 -m pytest tests/engine tests/webui tests/core -q` at `b194950`.
  - Both checkers on `dev/` at `b194950`.
  - Mutations N1 to N4 and a control C0, each in its own copy of the tracked files of `b194950` (`git archive`), full offline suite per copy.
- **Probes (scratch, not committed):**
  - **Q-1 (F-02):** `guide_files`, `GET /api/help/`, `GET /api/help/guide`, `services.help.read_guide` and the `read_guide` tool on a fixture project with 12 entries (§5.0), and a guide replaced by a link after discovery.
  - **Q-2 (F-01):** `chat.js` in Node with the stub DOM of the change's tests and a stub server with per-request delays: review states, request count over state events, late lines, session switch, out-of-order responses, failed fetch.
  - **Q-3 (O-01):** `api.openSession` of `app.js` bound to the Node chat with 20 ids and focus values; the server's answer for an unknown session id through `server.create_app`.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

| Id | Evidence | Result |
|---|---|---|
| FR-01 | `/api/items/activity` adds `test_line` from `status.test_line` (R2); `status.py` unchanged. `chat.js` fetches it once per load per distinct valid uuid of a review with `engine` set (R4, Q-2); the line is drawn below the engine line in every review state (R3, Q-2: open, approved, failed, superseded, an unknown state); a failed fetch shows `Tests: not available (<message>)`; cards with evidence and an invalid uuid get no line and no request. The Dashboard line is unchanged | Met (F-01, O-01) |
| FR-02 | `guide_files` skips symlinks, non-regular files and entries resolving outside the resolved folder; a linked guide folder is still searched (R1, Q-1). Route 404, service 404, tool "unknown guide" for every link (Q-1) | Met (F-02, F-03) |
| FR-03 | `openItem` opens an existing session for ids matching `SESSION_RE` (equal to `sessions.ID_PATTERN`, R6) and sends `focus.send` there; `'new'`, an 8-hex uuid and `null` keep their paths (R5, Q-3). `api.openSession` passes session ids on unchanged (D-01) | Met (F-04) |
| Success criteria | R1 to R7 pass; N1, N3, N4 killed; suite and checkers clean at `b194950`; `git diff --stat ea4b4f3 e74ec8c` lists only `deliverable.files`, the report and the prompt move | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 audit-9d647a8e F-01: Review Card Test Line

- **Every state:** the line is appended inside `if (r.engine)`, after the engine line, and independent of `r.state`. Q-2 drew six cards from one session: open, approved, failed and superseded reviews of `bbbbbbb2` and an unknown state for `aaaaaaa1` each carry the engine line followed by their test line; a review with documents carries neither.
- **Which cards:** `engine` is set by `reviews.open_review` for a stage without evidence. In the software-engineering manifest only `accept` has `approval` and no evidence, so the card condition and the Dashboard's `acceptance_stages` select the same stage (O-01).
- **Drawn data (report D-04):**
  - `drawKey` includes `[...state.testLines]`, so a line that arrives after the first draw is drawn: Q-2 shows the card without the line at 30 ms and with it once a 200 ms response arrives; a changed line on the next load replaces it.
  - `openSession` replaces the map; a response whose session is no longer current is dropped (`id !== state.current`). Q-2: a 300 ms response of the Project session's item arrived while `item-ccccccc3` was open and did not reach its cards; returning to the Project session fetched again.
  - Within one session, responses are not ordered: when an earlier load's response arrives after a later one, the older line stays drawn until the next load (Q-2, F-01).
- **Request count:** one request per distinct valid uuid per `loadSession`, as the prompt specifies. Q-2: two acceptance items, the initial load and two debounced `chat` state events gave 2, 4 and 6 requests; an `engine` state event and a `workspace` event without status gave none. Loads also follow card actions and sends; during a streaming reply `loadSession` is not called by the `chat` handler. Report O-02 is accepted (O-02).
- **Result: closed.** The operator sees the latest test result on the card on which acceptance is approved, whichever screen opened the session.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 audit-9d647a8e F-02: Symlinked Guides

### 5.1 Q-1 Probe Repeated

Fixture: `ai/webui/doc/` with one regular guide and the entries below; `ai/engine/doc/` a link to a folder outside the project.

| Entry | Listed | Route | Service | `read_guide` |
|---|---|---|---|---|
| `guide-real.md` (regular) | yes | 200 | 200 | text |
| link to a file outside the project | no | 404 | 404 | unknown |
| link to a project file (`ai/config-secret.md`) | no | 404 | 404 | unknown |
| link to a guide of the same folder, absolute | no | 404 | 404 | unknown |
| link to a guide of the same folder, relative | no | 404 | 404 | unknown |
| link to a folder named `*.md` | no | 404 | 404 | unknown |
| dangling link | no | 404 | 404 | unknown |
| link loop (two links) | no | 404 | 404 | unknown |
| guide in the linked folder `ai/engine/doc/` | yes | 200 | 200 | text |
| link inside the linked folder to a file outside | no | 404 | 404 | unknown |
| hard link to a file outside the project | yes | 200 | 200 | outside content (F-03) |
| hard link to a project file | yes | 200 | 200 | project content (F-03) |

- No link is listed or served; loops and dangling links raise nothing. The linked guide folder is searched, as FR-02 states.
- **Hard links** are regular files of the folder and cannot be told apart from a guide by type; FR-02 does not cover them (F-03, info).
- **Replaced after discovery:** `ToolSet` discovers the guides once when it is built, which is once per reply (`runner.py:840`, `:1644`), and `_read_guide` reads the stored path, which follows a link. A guide replaced by a link to an outside file after the `ToolSet` was built is read through the link for the rest of that reply (Q-1: `read_guide` returned the outside content; a fresh `guide_files` does not list it). The help routes discover and read within one request. The read path predates change-250201d5 (F-02, low, security-relevant, residual).
- **Result: closed** for the case audit-9d647a8e F-02 names (a link present in a guide folder). The residual is F-02 below.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 audit-9d647a8e O-01: openSession by Id

### 6.1 Q-3 Probe

| `api.openSession(id, focus)` | Requests | Result |
|---|---|---|
| `'project'` | none | Project session opened; `{id: 'project'}` (path `openItem(null)`, unchanged) |
| `'item-1a2b3c4d'`, listed; also with `{review: 'r-9'}` | none | that session opened; its list entry `{id, title}` |
| `'new-5e6f7a8b'`, `{send: 'hello'}` | POST `/api/chat/sessions/new-5e6f7a8b/messages` | opened, text sent; list entry |
| `'new'`; `'new'`, `{send}` | POST `{kind: new}` (+ message) | new session; create response (unchanged) |
| `'1a2b3c4d'`; with `{send}` | POST `{kind: item, uuid}` (+ message) | `item-1a2b3c4d`; create response (unchanged) |
| `'item-deadbeef'`, no such session | none | resolves `{id}`; the chat shows "could not be loaded" (F-04) |
| `'item-deadbeef'`, `{send}` | POST message, 404 | rejects with the server's error |
| `'item-XYZ'`, `'new-'`, `'../x'`, `'ITEM-1A2B3C4D'`, `'item-1a2b3c4d\n'`, `'project '`, `'new-1a2b3c4d/x'`, `'item-1a2b3c4d9'` | POST `{kind: item, uuid: <id>}` | rejected 400 (existing behaviour, report O-03) |
| `''`, `null` | none | Project session (existing behaviour of `openItem(null)`) |

- Server side: `GET /api/chat/sessions/item-deadbeef` and `new-5e6f7a8b` on a fresh fixture are 404 "not found"; an unknown session is not created by a GET.
- **Existing callers:** no plugin file changed. Tests (`uuid` or `'new'`), Logs (`'project'` or a uuid from the item list), Help (`'project'`), Work items (`'new'`) and every `api.openPlannerSession(uuid)` caller (Engine, Git, Work items, Dashboard, Documents) pass values that do not match `SESSION_RE`; their paths and results are those of Q-3's unchanged rows.
- **Result: closed.** B1's `api.openSession(<session id>)` opens the server-created session.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Report Deviations

| Id | Subject | Assessment |
|---|---|---|
| D-01 | `app.js` code unchanged; the session-id branch is in `openItem` | **Accept.** `test_webui_parity.py:35` asserts the exact line; session ids other than `'project'` already reach `openItem` unchanged, and the prompt's FR-03 text for `chat.js` puts the branch there |
| D-02 | Session-id path resolves to the list entry, or `{id}` | **Accept.** No existing caller passes a session id; the entry carries `id` and `title`, which callers read. The unlisted case hides a missing session (F-04) |
| D-03 | S1's second card is a copied, superseded event | **Accept.** The line is required in every state; Q-2 confirms the superseded state independently |
| D-04 | Map reset on session switch; late responses of another session dropped | **Accept.** Confirmed by Q-2; ordering within one session is F-01 |
| D-05 | `Tests: not available (no test line)` for a body without `test_line` | **Accept.** Unreachable with this server; harmless |

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Mutations, Suite and Checkers

### 8.1 Mutations

Each mutation was applied to its own copy of the tracked files of `b194950`; the full offline suite was run in each copy.

| Id | Mutation | Result | Killed by |
|---|---|---|---|
| C0 | none (control) | 1623 passed, 2 skipped | — |
| N1 | `entry.is_symlink()` removed from `guide_files` | 2 failed | `test_r1_guide_files_skip_links`, `test_r1_guide_route_and_read_guide_refuse_links` |
| N2 | containment check removed, `is_symlink` kept | 1623 passed: **survives** | — (F-05) |
| N3 | test line not appended in `reviewCard` | 1 failed | `test_r3_r4_review_card_test_line` |
| N4 | session-id branch removed from `openItem` | 1 failed | `test_r5_open_session_by_id` |

The results equal report §3.3.

### 8.2 Suite and Checkers

| Run | Result |
|---|---|
| Suite at `b194950` | 1623 passed, 2 skipped, 0 failed |
| Report §3.1 baseline at `ea4b4f3` | 1613 passed, 2 skipped |
| `linter.py dev` at `b194950` | 0 errors, 4 warnings (pre-existing: three `metadata.schema_type` in design documents, one anchor in design-eb782f83) |
| `protocol_checker.py dev` at `b194950` | 0 errors, 0 warnings |

- The ten new tests account for the difference; no existing test changed (`git diff --stat ea4b4f3 b194950 -- tests/` lists only the new file).
- Commit scope: `ai/webui/src/chat/tools.py`, `ai/webui/src/plugins/items/routes.py`, `ai/webui/static/app.js`, `ai/webui/static/chat.js`, the new test file, the report and the prompt move; `dev/task.md` is the planner's `b194950`.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Findings

"SR" marks security-relevant findings. "Introduced" means on lines change-250201d5 altered.

| Id | Severity | SR | Location | Finding |
|---|---|---|---|---|
| F-01 | Low | — | `ai/webui/static/chat.js:1226` (`loadTestLines`) | **Out-of-order activity responses within one session draw an older line** (introduced). Each load fetches again without a sequence number; when an earlier load's response arrives after a later one, the earlier line replaces the newer one until the next load (Q-2: `Tests: OLD` drawn after `Tests: NEW`). The window is small (loads are debounced by 300 ms). **Remediation:** a per-uuid sequence, as `state.listSeq` does for the session list |
| F-02 | Low | SR | `ai/webui/src/chat/tools.py:219`, `:345` (`ToolSet.guides`, `_read_guide`); `services/help.py:102` | **A guide replaced by a link after discovery is read through the link** (residual of audit-9d647a8e F-02; read path pre-existing). `ToolSet` discovers once per reply and reads the stored path; the routes discover and read within one request. Needs write access to a framework-owned guide folder during a reply; the content then goes to the planner's provider. **Remediation:** re-check at read time (refuse when `path.is_symlink()` or open with `O_NOFOLLOW`) |
| F-03 | Info | SR | `ai/webui/src/chat/tools.py:199` | **Hard links in a guide folder are served** (Q-1), including a hard link to a file outside the project. A hard link is a regular file; FR-02 does not cover it, and a link count check would also reject legitimate files. Creating one needs write access to the folder and the same file system. No action recommended beyond noting it in the hardening review |
| F-04 | Low | — | `ai/webui/static/chat.js:1278` (`openExisting`) | **An unknown session id without `send` resolves as success** (introduced, D-02). `api.openSession('item-deadbeef')` resolves `{id}` while the chat region shows "could not be loaded"; the caller cannot tell. With `send`, the message POST rejects with the server's 404. **Remediation:** reject when the id is neither listed nor loadable |
| F-05 | Info | — | `ai/webui/src/chat/tools.py:201` | **Surviving mutation N2** (test gap, P02.11): once links are skipped, every remaining entry is a direct child and resolves inside the resolved folder, so the containment check is unreachable and untestable without a link. Kept as defence in depth, as FR-02 requires (report O-01) |
| F-06 | Info | — | commit `e74ec8c` | **Code change under a `docs(dev)` commit**: the report commit also changes `chat.js` (D-02) and the test file, against the Conventional Commits type rule of CLAUDE.md §4.0. Published history; no action other than noting it |

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Observations

- **O-01:** the card shows the line for any review with `engine` set (an approval stage without evidence); the Dashboard uses `acceptance_stages` (approval, no evidence, no gates). Equal for the software-engineering manifest; a model with a gated approval stage without evidence would show the line on its card but not on the Dashboard.
- **O-02:** one activity request per acceptance item per load (report O-02). Acceptable at one or two acceptance reviews per session; a cache invalidated by the `tests` state area would remove the repeat requests.
- **O-03:** smoke S1 to S3 were not re-run; Q-2 and Q-3 cover the same behaviour in Node, and the combined RC1 live check covers the browser.
- **O-04:** audit-9d647a8e F-03 to F-08 and O-02 to O-07 remain assigned to the hardening batch; this round did not touch them.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 T08 Record

```yaml
audit_info:
  id: "audit-250201d5"
  title: "Verification audit — change-250201d5 remediation of RC1 batch C2: review card test line, symlinked guides, openSession by id"
  date: "2026-12-21"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not the implementing session)"

scope:
  target: "origin/main b194950 after the fast-forward merge of claude/funny-fermat-dmwvm6 (0f5fac3..e74ec8c, base ea4b4f3)"
  criteria:
    - "change-250201d5 rational.requirements FR-01 to FR-03"
    - "prompt-250201d5 R1 to R7, N1 to N4 and success criteria"
    - "report-250201d5 §5.0 D-01 to D-05"
    - "audit-9d647a8e F-01, F-02 and O-01 closed"
    - "security: guide discovery with symlinks, hard links and replacement after discovery"
    - "mutations N1 to N4 re-run, each in its own copy with the full suite, with a control copy; full suite and both checkers on dev/"
  exclusions:
    - "Smoke S1 to S3 (not re-run; report §3.4)"
    - "Visual parity with the prototype (combined RC1 live check, V-10)"
    - "audit-9d647a8e F-03 to F-08 (hardening batch)"

findings:
  critical: []
  high: []
  medium: []
  low:
    - "F-01: out-of-order activity responses within one session draw an older test line until the next load (chat.js loadTestLines; introduced)"
    - "F-02 (security-relevant): a guide replaced by a link after discovery is read through the link for the rest of a reply (ToolSet._read_guide; residual of audit-9d647a8e F-02, read path pre-existing)"
    - "F-04: api.openSession with an unknown session id and no send resolves {id}; the caller cannot see the failure (chat.js openExisting; introduced)"
  info:
    - "F-03 (security-relevant): hard links in a guide folder are served, including one to a file outside the project"
    - "F-05: mutation N2 survives; the containment check is unreachable once links are skipped (test gap)"
    - "F-06: commit e74ec8c typed docs(dev) changes chat.js and the test file"

observations:
  - "O-01: card condition review.engine and Dashboard acceptance_stages coincide for the software-engineering manifest only"
  - "O-02: one activity request per acceptance item per load (accepted)"
  - "O-03: smoke S1 to S3 not re-run; covered by node probes and the combined live check"
  - "O-04: audit-9d647a8e F-03 to F-08 and O-02 to O-07 remain with the hardening batch"

metrics:
  items_audited: 3
  findings_total: 6
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 3
    info: 3

recommendations:
  - "Close the remediation round of change-9d647a8e; F-01, F-02 and O-01 of audit-9d647a8e are closed"
  - "Hardening batch: F-01, F-02 (security-relevant low, treated as medium: before the RC1 release), F-04; note F-03"
  - "change-af917615 (B1) may rely on api.openSession(<session id>)"

traceability:
  design_refs:
    - "design-7d400678"
  issue_refs:
    - "issue-250201d5"
    - "issue-9d647a8e"
  related_audits:
    - "audit-9d647a8e"

notes: "Offline on Linux (Python 3.13.18, aiohttp 3.14.5, pytest 9.1.1, git 2.43.0, Node 22.23.5). b194950: 1623 passed, 2 skipped; linter.py dev 0 errors, 4 warnings; protocol_checker.py dev 0 errors. N1, N3, N4 killed; N2 survives; control C0 passes. Probes Q-1 to Q-3 not committed."

version_history:
  - version: "1.0"
    date: "2026-12-21"
    changes: ["Initial verification audit of change-250201d5"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Stop Condition and Recommendation

- **change-250201d5: stop condition (P02.11) met.**
  - No unmet acceptance criterion: FR-01 to FR-03 met.
  - No regression: the suite and both checkers are clean at `b194950`; N1, N3 and N4 are killed.
  - No introduced defect of medium or higher severity: the introduced defects F-01 and F-04 are low.
- **change-9d647a8e: stop condition (P02.11) met.**
  - audit-9d647a8e F-01 (medium, FR-15-08) and F-02 (security-relevant low) are closed; O-01 is closed.
  - Its one remediation round is complete; remaining findings (audit-9d647a8e F-03 to F-08, and F-01, F-02, F-04 of this audit) are recorded in the task register and do not hold the change open (P02.11, dev/README.md §7.1 rule 3).
  - Closure follows the combined RC1 live check (dev/README.md §7.1 rule 5), as audit-9d647a8e §13.0 states.
- **Hardening batch** (§7.1 rule 4): F-01, F-02 and F-04. F-02 is security-relevant low, treated as medium (P02.11): remediate before the RC1 release.
- **Planner actions:** record this audit and the hardening items in `dev/task.md`; mark change-250201d5 verified.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial verification audit of change-250201d5 |

---

Copyright (c) 2026 William Watson. MIT License.
