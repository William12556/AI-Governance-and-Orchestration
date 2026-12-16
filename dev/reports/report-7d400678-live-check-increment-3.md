# Live Check Report: Web GUI Increment 3 (Changes A, B and C)

Created: 2026 December 16

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Scope and Setup](#20-scope-and-setup)
- [3.0 Results by Step](#30-results-by-step)
- [4.0 Engine Runs](#40-engine-runs)
- [5.0 Findings](#50-findings)
- [6.0 Operator Requests and Decisions](#60-operator-requests-and-decisions)
- [7.0 State After the Check](#70-state-after-the-check)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Summary

The operator live check of web GUI increment 3 ran from 2026-12-15 to 2026-12-16 in Safari on the Mac Mini, in solax-modbus. The planner gave each step and checked results from screenshots, the session files and, on 2026-12-16, read-only computer use.

- **Changes under test:**
  - change A: change-81d5b289 (approval workflow gaps);
  - change B: change-94f50b11 with remediation change-347c1afe (interaction reliability);
  - change C: change-9796bd57 with remediation change-c797fb0f (layout and display).
- **Work item used:** 7eb23f26 "Add a quiet command-line flag that suppresses informational output". It went through issue, change (two revisions), prompt, engine run and acceptance, all from the GUI.
- **Result:** every step passed or is covered as stated in Section 3.0. No failure was caused by increment 3.
  - A3 was skipped, because no review from the old GUI was still open.
  - B5, B9 and C12 could not be set up live; the verification audits cover them in the browser.
- **Findings:** 6 for the task register, none from increment 3 (Section 5.0). Provider problems (Mistral API timeouts and 503) and model behaviour (Devstral, Magistral) are recorded as observations.
- **Operator decisions:**
  - audit-c797fb0f F-01 is accepted without change (C14);
  - solax-modbus keeps the worker and reviewer on oMLX Devstral-Small-2 8-bit;
  - a review of how the GUI manages model connections is added to `dev/task.md`.
- **Closure:** the five changes and their issues are closed with this report (Section 7.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Scope and Setup

### 2.1 Checklist

The checklist was the Claude Doc "AI-G&O web GUI live check (increment 3)", steps S1 to S4, A1 to A8, B1 to B12, C1 to C14 and Z1 to Z2. Each change added its steps as it was implemented.

### 2.2 Environment

| Item | solax-modbus |
|---|---|
| Framework | Propagated from AI-G&O `main` (governance software-engineering 12.17, unchanged) |
| Planner | `mistral/mistral-medium-3.5`; oMLX Devstral-Small-2 8-bit from 2026-12-15 afternoon (Mistral 503) |
| Worker and reviewer | `mistral/mistral-medium-3.5` for run 1; oMLX `mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit` from run 2 (operator decision 2026-12-15) |
| Browser | Safari, window 1708x781 CSS px with Web Inspector open |

### 2.3 Setup Steps

- **S1:** solax-modbus and AI-G&O working trees clean.
- **S2:** propagation without labelled relocations of project content.
- **S3:** all six reviews in solax-modbus were approved; none was open, so A3 was skipped.
- **S4:** GUI started.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Results by Step

### 3.1 Change A (change-81d5b289)

| Step | Result |
|---|---|
| A1 | Pass. The revision of the approved change reset its status to `proposed`, with the notice. Review and approve was offered again, and the re-approval committed (`0d515dc`, `8a09b32`) |
| A2 | Pass. A revision accepted during an open review superseded it ("Superseded: changed: …", no Approve). A new review gave a new assessment |
| A3 | Skipped (S3) |
| A4 | Pass. After SHIP, Work items showed implement current and accept with Review and approve, next "You: approve accept" (as designed). The planner assessed (approve), citing the SHIP with exit code 0. The first attempt on Magistral returned an empty reply (Section 4.0) |
| A5 | Pass. The review request is labelled "Review request" with Copy only. Asked how to approve, the planner pointed to Review and approve, not to `approve.py` |
| A6 | Pass. "You: approve change" in Work items; the entry in Waiting for you |
| A7 | Pass. A failed prompt approval (blocking pre-commit hook) showed "The approval failed." only |
| A8 | Pass. A failed change approval showed "The approval failed; the status change was undone."; the status stayed `proposed`. No false supersede (audit-81d5b289 F-01 did not occur) |

### 3.2 Change B (change-94f50b11, change-347c1afe)

| Step | Result |
|---|---|
| B1 | Pass. "Accept…" and "Approve…" at once; a double click on Approve made one approve commit |
| B2 | Pass. A rejection made in Documents showed on the chat card without a reload |
| B3 | Pass. A commit made in Terminal raised "commits not pushed" 11 → 12 without a reload; the reset returned it to 11. A first attempt with an untracked file did not update the card (finding LC3-03) |
| B4 | Pass. The approved card stayed in view |
| B5 | Not observed (replies too fast); covered by audit-94f50b11 |
| B6 | Pass. Provider unusable: the model stayed selected as "(unavailable: …)", with the notice, and Send was disabled |
| B7 | Pass. Refresh models restored the provider without a browser restart |
| B8 | Pass (covered by C2 and the editor checks) |
| B9 | Not observed (replies too fast); covered by audit-347c1afe |
| B10 | Pass. Documents stayed after a screen switch during Refresh models |
| B11 | Pass. After a right-click the reply was drawn and Send enabled without a click |
| B12 | Superseded by C9: focus stays on the picker |

### 3.3 Change C (change-9796bd57, change-c797fb0f)

| Step | Result |
|---|---|
| C1 | Pass. Accept filled; Accept, Edit and Reject in the sticky heading |
| C2 | Pass. Save and Cancel stay at the bottom while the editor is in view; the edit was saved ("edited by the operator") |
| C3 | Pass. The Path cell of the proposed row reads — |
| C4 | Pass. `issue-7eb23f26-add-a-quiet-command-line-flag-that.md` ends in a whole word |
| C5 | Pass. List and details scroll to their end with the chat at its maximum; L-13 not seen |
| C6 | Pass. The chat bar stays in view in a very short window |
| C7 | Pass. Git card with counts |
| C8 | Pass. Send, Regenerate and the chat's Send rejection disabled with the reason as tooltip |
| C9 | Pass. The "Model: … a reply is running" error disappears when the reply ends; keyboard change keeps focus on the picker |
| C10 | Pass. In a very low details area the heading scrolls away and the content is readable |
| C11 | Pass. "Give a reason." shown in the heading |
| C12 | Not done (no refusable model available without a running reply); covered by audit-c797fb0f B14 |
| C13 | Pass. A rejection in Documents with the session model unavailable was refused beside the revision's actions; the proposal stayed pending |
| C14 | Pass. At the default layout the heading stays at the top; audit-c797fb0f F-01 accepted |

### 3.4 Method Note

B6, C8 and C13 made the provider unusable by locking the login Keychain. This also disturbed iMessage and FaceTime, which needed a new sign-in. Future checks change `api_key_keychain` in the project's `ai/config.yaml` to a name that does not exist and restart the GUI instead.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Engine Runs

| Run | Worker and reviewer | Result |
|---|---|---|
| 1 (2026-12-15) | `mistral/mistral-medium-3.5` | Stopped in the reviewer phase after Mistral API request timeouts (300 s per attempt, 3 attempts) |
| 2 (2026-12-15) | oMLX Devstral-Small-2 8-bit | BLOCKED in the worker phase. Devstral called the tool `run`, which the worker phase does not offer, three times; the refusals count towards the MCP error threshold (3) |
| 3 (2026-12-16) | oMLX Devstral-Small-2 8-bit | SHIP after 1 loop iteration. The reviewer listed reasons before SHIP (relevant to O-03 in `dev/task.md`) |

Planner observations:
- The Mistral API answered 503 "Service temporarily unavailable due to high load" on 2026-12-15 afternoon.
- The first acceptance assessment ran on oMLX Magistral-Small-2509 8-bit and returned an empty reply after 244 s.
- Devstral 8-bit as planner assessed correctly, but slowly (`work_status` took 221 s).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Findings

None of these was introduced by increment 3. All go to `dev/task.md`.

| ID | Finding |
|---|---|
| LC3-01 | A session whose history holds two operator messages in a row is refused by oMLX with 400 "Chat template error: … roles must alternate user and assistant". This happens after failed replies, because their error events are not messages. The Mistral API accepts it. The chat request builder should merge consecutive messages of one role. |
| LC3-02 | For an oMLX model without a `model_context_windows` entry (Devstral 6-bit), the context counter showed the GUI default 32,768. The live oMLX query did not answer, although oMLX lists 393,216 for that model. |
| LC3-03 | A new untracked file outside the watched areas does not refresh the Dashboard Git card; the card follows HEAD, index and refs only. |
| LC3-04 | A failed approval card shows the error twice: "The approval failed; …" with git's message, and again as "Approve: git failed …". |
| LC3-05 | The chat renderer shows Markdown headings (`### Summary`) as plain text. |
| LC3-06 | Model connections need a review. Observed during the check: provider failures (timeouts, 503) only show after long waits; the session model, the planner binding and the engine roles are set in different places; the model picker cuts long names; models differ in tool-call and chat-template behaviour. Operator request 2026-12-16. |

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Operator Requests and Decisions

- **R-04:** proposal and review cards in their own collapsible panel beside the chat.
- **R-05:** focus-driven Over/under sizing (chat about two thirds when used, one third otherwise).
- **R-06:** a wider model picker.
- **Decision C14:** audit-c797fb0f F-01 accepted without change.
- **Decision on the engine roles:** solax-modbus keeps the worker and reviewer on oMLX Devstral-Small-2 8-bit.
- **Decision on model connections:** review how the GUI manages model connections (LC3-06; `dev/task.md`).
- **Test automation:** a committed Playwright WebKit smoke suite on the Mac against the stub-planner fixture was discussed. It is not recorded as a task.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 State After the Check

- **Closed in AI-G&O** (issue status `closed`, change status `verified`, documents moved to `closed/`):
  - change-81d5b289;
  - change-94f50b11 and change-347c1afe;
  - change-9796bd57 and change-c797fb0f.

  Their reports and audits are moved to `closed/` as well.
- **Deferred items:** remain in `dev/task.md`. These are the approval flow items from change-81d5b289, and audit-c797fb0f F-02 and F-03.
- **solax-modbus:** work item 7eb23f26 is complete. To be committed by the operator (step Z2):
  - the `--quiet` implementation and tests written by the engine;
  - the 7eb23f26 documents;
  - the role change in `ai/config.yaml`.

[Return to Table of Contents](#table-of-contents)

---

## References

No external sources were used.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-16 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
