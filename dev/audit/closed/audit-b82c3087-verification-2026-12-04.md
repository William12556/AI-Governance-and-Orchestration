# Verification Audit — Template Metadata, ai/chat/ Project-Owned, Documents Screen (change-b82c3087)

Created: 2026 December 4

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

- **Subject:** change-b82c3087 (issue-b82c3087; prompt-b82c3087 with amendments 1 and 2, closed; report-b82c3087 v1.2). Starting commit `453374c`. Implementation commits `3480e22`, `6b0edd3`, `d89705c`, `6219c3c`, `67f936c`, `473e980`, `fa63032`, `a9949c1`, `5ccfa17` and `40a9823`. The report and prompt commits are `55cabd6`, `c25e530` and `61d87d8`. The merges `c36781a`, `7cb73e6` and `5970349` bring in the planner's amendments. `61d87d8` is an ancestor of `main`. The planner commit `20a094d` that follows sets governance 12.16 and manifest `model.version` 12.16. Line references below are to `61d87d8`.
- **Protocol:** P02 Audit, strategic mode (P02.9.1), verification class (P02.10.1). `dev/README.md` puts `dev/` in place of `ai/workspace/`. This session did not implement the change. It treated the issue, change, prompt and report documents as claims, and it changed no source, test or governance file.
- **Verdict:**
  - FR-01 to FR-08 are implemented. T1 to T10 each have tests, and all of them pass.
  - The document view reads only listed paths. Twelve unlisted path forms, and a symbolic link in a workspace folder, give `None` from the service and 404 from the route (§3.1 FR-04, FR-05).
  - M1 to M9 were re-run against the full offline suite. Each is killed by its named test (§4.0).
  - Suite results: `453374c` gives 1035 passed, 4 skipped. `61d87d8` and `20a094d` each give 1080 passed, 4 skipped. There is no regression. Both checkers on `dev/` give identical output at all three commits, and `bash -n` passes on both scripts.
  - Implementation paths are limited to `deliverable.files` and the amendment edits (§5.2).
  - Governance 12.16 (P10.2, P10.6) and manifest `model.version` 12.16 match the change (§3.3).
  - **Findings:** one low finding, F-01. The Documents details panel can show a document other than the selected row when two view responses arrive out of order (§6.0).
- **Recommendation:** close change-b82c3087 with issue-b82c3087 and report-b82c3087. The P02.11 change stop condition is met. Record F-01 in the task register as deferred (§9.0).

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Method

- Read governance P02.10 and P02.11, and the claim documents:
  - issue-b82c3087 v1.1;
  - change-b82c3087 v1.4;
  - prompt-b82c3087, closed, with amendments 1 and 2;
  - report-b82c3087 v1.2;
  - `dev/task.md` row `7d400678`.
- Created detached worktrees in the session scratchpad at `453374c`, `61d87d8` and `20a094d`.
- Installed dependencies with `pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest` (Python 3.13.18, aiohttp 3.14.5, yarl 1.25.1, Linux, root). Installed rsync with apt, so T4 exercises the copy step.
- Ran the following at each worktree:
  - `python3 -m pytest tests/engine tests/webui tests/core -q`
  - `python3 ai/engine/src/linter.py dev`
  - `python3 ai/engine/src/protocol_checker.py dev`
  - `bash -n bin/propagate.sh bin/release.sh`
- Read `git diff 453374c..61d87d8` for `ai/`, `bin/` and `tests/` line by line against the prompt. Read `git diff 61d87d8..20a094d` for `ai/governance/`.
- Applied each mutation, M1 to M9, to its own copy of the `61d87d8` worktree. Each was an exact text substitution, asserted to match once. The full offline suite then ran on each copy.
- Ran probes of changed lines only:
  - `documents.view` and `GET /api/docs/view` on a fixture project built with `tests/webui/fixture_project.py`. The project had an added symbolic link `issues/issue-eeeeeeee-link.md` pointing to a file outside the project. Twelve unlisted path forms were sent, plus a request with no `path` parameter and a request with two.
  - A headless Chromium check (Playwright, viewport 1280 × 800, light and dark). The fixture had 35 extra issue documents (38 Work items rows, 43 Documents rows). Both tables were scrolled 200 px. Every pixel row above the header's lower edge was probed with `elementFromPoint`. The Work items details links for item `ddddddd4` were followed to Documents.
  - A Documents selection race. The first view request was delayed by 1.5 s, using Playwright request routing. A second row was selected 100 ms after the first (F-01).
  - The new and changed test modules and `tests/engine/test_engine_mcp.py` under Python 3.11.18, the stated minimum.
- Listed each commit's files with `git show --name-status` and checked the ancestry of `main`.
- No exploratory mutation and no probe of code the change did not alter was made (P02.10.1).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Acceptance Criteria

### 3.1 Functional Requirements

| FR | Requirement (abridged) | Evidence | Result |
|---|---|---|---|
| FR-01 | `manifest.yaml` `documents:` block for issue, change, prompt, test, result and audit, with template, root, folder, prefix, generated, fields, groups and approval_status per the rule of design v1.4 §14.0; a comment naming design §10.1 and change-b82c3087; no other key changed | `manifest.yaml:83-203` at `61d87d8`. `git diff 453374c..61d87d8` adds only this block. T1 applies the rule to each template with its own reader, independent of the loader, and compares order too. Prefixes equal the P00.10 classes, as report §6.0 states. `result` uses folder `test/result`. `audit` has `generated: [id, date]`, because `audit_info` has no `iteration` or `coupled_docs` | Met |
| FR-02 | `DocumentSpec`; `Manifest.documents`, empty when the key is absent; validation of each listed case with `ManifestError` naming the file and `documents.<kind>.<key>`; the template block is the first yaml block after `## Template`; no import of another core module (amendment 1) | `ai/core/src/manifest.py:41-57`, `:70-71` and `:142-255`. `_load_documents` is called at `:374`. Every case of the FR has a check: missing key `:199-200`, template `:203-211`, root `:213-215`, generated and fields `:216-221`, groups and sub-keys `:223-235`, folder `:237-239`, prefix `:240-242`, approval_status `:244-249`. The imports are `os`, `re`, `dataclasses`, `typing` and `yaml` only | Met |
| FR-03 | `propagate.sh`: `is_declared` covers `chat` and `chat/*`; `EXCLUDES` gains `--exclude='/chat'` with the stated comment. `release.sh`: the tarball excludes `ai/chat`. Comments are required | `bin/propagate.sh:187` and `:198`, `bin/release.sh:70` and `:77`. The `/chat` exclude is anchored at the transfer root, like the existing entries. Both use bash 3.2 syntax | Met |
| FR-04 | `list_documents`: every file in `<folder>/` and `<folder>/closed/` matching the prefix pattern, with kind, uuid, path, closed, status and title, sorted. `view`: a structured view for a listed path only, else None. Values JSON-serialisable; cached by hub generation | `ai/webui/src/services/documents.py:59-85` and `:107-133`. `view` resolves the path only through exact equality with a listed entry (`:116`) and reads `project_root / doc["path"]` of that entry (`:120`). Listing skips symbolic links (`:50-56`). Probe: the symlinked document is not listed; `view` returns `None` for `''`, `./…`, `…//…`, a trailing `/`, a trailing NUL, upper case, an absolute path, `%2F`, `test/result/../../issues/…` and the symlink. `cached_view` never caches an unlisted path (`:155-157`) | Met |
| FR-05 | Core plugin `docs` (amendment 2), label Documents, order 30. `GET /api/docs/` gives `{documents, kinds}`. `GET /api/docs/view?path=` gives the view, or 404 `{error}` for an unlisted path. Screen: search, kind filter, Show closed off by default, root fields with "generated", collapsible groups, "not in template", parse error as text, `api.params.path`, re-fetch on state events | `plugins/docs/plugin.yaml`; `routes.py:26-49`, with services under `asyncio.to_thread`; `screen.js:65-245`. Probe: every unlisted form above gives 404 over HTTP, as do a missing `path` and a repeated `path` (`request.query.get` takes the first). The listed path gives 200. Browser: 43 rows; a details link opened the closed change with Show closed switched on, 6 "generated" chips (4 fields, 2 groups), and no console message. F-01 concerns `select` and `loadView` | Met (F-01, low) |
| FR-06 | Each document path in the Work items details panel (stage evidence and documents list) calls `api.open('docs', {path})` | `plugins/items/screen.js:55-61` (`docLink`), used at `:194` and `:212`. Browser: 6 links for item `ddddddd4`, and the link opens Documents on that path | Met |
| FR-07 | The Work items table header stays at the top of its scroll area with an opaque background in both layouts and both appearances; the same applies to the Documents list | `app.css:78-80`: `.tscroll{padding-top:0}`; the sticky rule is unchanged. Browser, default layout, light and dark, both screens: header offset 1 px (border), 0 leaked pixel rows, background `rgb(255, 255, 255)` or `rgb(22, 22, 24)`. The side-by-side layout was not re-measured here; report §3.0 records it | Met |
| FR-08 | The tests T1 to T10; docstrings name change-b82c3087 | §3.2. Every new test docstring or module docstring names change-b82c3087 | Met |

### 3.2 Test Cases

| Test | Test functions | Result |
|---|---|---|
| T1 | `test_t1_kinds_in_order`, `test_t1_metadata_follows_the_rule` (6), `test_t1_folder_prefix_and_approval` (6) | Present, pass |
| T2 | `test_b82_t2_se_manifest_documents` | Present, pass |
| T3 | `test_b82_t3_invalid_documents` (11: every prompt case, plus `generated-nope`), `test_b82_t3_without_documents_loads`, `test_b82_t3_manifest_imports_no_core_module` | Present, pass |
| T4 | `test_b82_t4_propagate_never_touches_ai_chat` (rsync installed; the copy assertion ran) | Present, pass |
| T5 | `test_b82_t5_release_excludes_ai_chat_and_scripts_parse` | Present, pass |
| T6 | `test_b82_t6_list_documents` | Present, pass |
| T7 | `test_b82_t7_view_change`, `test_b82_t7_view_extra_key`, `test_b82_t7_view_unparsable`, `test_b82_t7_view_outside_the_list` (6), `test_b82_t7_cached_by_generation` | Present, pass |
| T8 | `test_b82_t8_routes` (listed 200; `../config.yaml`, absolute and unlisted 404; no cookie 401) | Present, pass |
| T9 | `test_b82_t9_table_header_rule`, `test_b82_t9_docs_screen`, `test_b82_t9_items_links_open_docs`, `test_t13_static_checks[docs/screen.js]` | Present, pass |
| T10 | `tests/engine/test_runtime_hygiene.py::test_core_imports_no_engine_or_webui_module` scans every `ai/core/src/*.py`, `manifest.py` included; it is unchanged | Pass |

The amendment edits are within bounds:

- Amendment 1: `test_manifest_gates._write_manifest` adds only the `templates/` link (`:36-40`), and no assertion changes.
- Amendment 2: `test_t10_routes` adds `('docs', 'Documents', 30)`, and `SCREENS` adds `docs/screen.js`. No other existing assertion changes.

### 3.3 Governance 12.16 and Manifest Version

| Item (change-b82c3087 `affected_components`, governance row) | Evidence at `20a094d` | Result |
|---|---|---|
| P10.2 `.gitignore`: `ai/chat/sessions/` | `governance.md:589` | Met |
| P10.6: `ai/chat/` declared project-owned and shown in the layout | `governance.md:614` (declared list) and `:636` (layout line: `profiles.yaml` git-tracked, `sessions/` excluded from git, never changed by propagation) | Met |
| Governance version 12.16 | Version history row 12.16 (`:1317`) names P10.2, P10.6, the layout comments for `ai/core/` and `ai/webui/`, and the manifest `documents:` block (change-b82c3087). Marked non-breaking | Met |
| Manifest `model.version` 12.16 | `manifest.yaml:7`; `"12.16"   # tracks governance.md` | Met |

- The P10.6 text agrees with the implementation: `propagate.sh` declares `chat` and `chat/*`, and `release.sh` excludes `ai/chat`.
- The suite and both checkers give the same results at `20a094d` as at `61d87d8` (§5.1).

### 3.4 Success Criteria

| Criterion | Evidence | Result |
|---|---|---|
| FR-01 to FR-08 implemented; all new tests present and passing | §3.1, §3.2 | Met |
| M1 to M9 fail their named tests | §4.0 | Met |
| Full suite: no failures beyond the baseline; existing manifest and bin script tests pass unchanged | §5.1. `test_manifest_gates.py` and `test_bin_scripts.py` gain only the amendment 1 helper line and new cases | Met |
| Both checkers on `dev/` unchanged from the baseline; `bash -n` passes | §5.1 | Met |
| Browser smoke recorded | report §3.0 records it. It was reproduced here for the default layout in light and dark (§3.1 FR-05 to FR-07) | Met |
| `git diff <start>..HEAD` touches only `deliverable.files` and the prompt move | §5.2 | Met |
| Commits pushed to the session branch, not merged; report §7.0 lists branch, start and hashes | report §7.0 lists the branch, the three starting commits and 16 commits, and the hashes match `git log`. `61d87d8` is on `main` by fast-forward. The session branch is no longer on `origin` (CLAUDE.md §4.0: deleted after merge) | Met |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Mutations

Each mutation was applied to its own copy of the `61d87d8` worktree. The full offline suite then ran with `python3 -m pytest tests/engine tests/webui tests/core -q`. Unmutated: 1080 passed, 4 skipped.

| ID | Mutation (as applied) | Named test | Failed | First failing named test |
|---|---|---|---|---|
| M1 | `documents.issue.groups.loop_context` line removed from `manifest.yaml` | T1 | 1 | `test_t1_metadata_follows_the_rule[issue]` |
| M2 | `_load_documents`: the unknown generated or field name check removed | T3 | 2 | `test_b82_t3_invalid_documents[field-nope]`, `[generated-nope]` |
| M3 | `_load_documents`: an absent `documents:` raises `required` | T3 | 1 | `test_b82_t3_without_documents_loads` |
| M4 | `is_declared`: the `chat\|chat/*` line removed | T4 | 1 | `test_b82_t4_propagate_never_touches_ai_chat` |
| M5 | `release.sh`: `--exclude='ai/chat'` removed | T5 | 1 | `test_b82_t5_release_excludes_ai_chat_and_scripts_parse` |
| M6 | `list_documents` scans `(False, spec.folder)` only | T6 | 4 | `test_b82_t6_list_documents`; also `test_b82_t7_view_change`, `test_b82_t7_cached_by_generation`, `test_b82_t8_routes` |
| M7 | field `generated` always `False` | T7 | 1 | `test_b82_t7_view_change` |
| M8 | `view`: an unlisted path that is a file under `ai/workspace/` is read and viewed as the first kind | T8 | 4 | `test_b82_t7_view_outside_the_list[ai/workspace/issues/notes.md]` first, then `[…issue-XYZ-bad.md]` and `[…/../issues/…]`; `test_b82_t8_routes` |
| M9 | items `docLink` calls `api.open('items', { path })` | T9 | 1 | `test_b82_t9_items_links_open_docs` |

- All nine mutations are killed by their named tests.
- The tests and first failures agree with report §3.0. Report §5.0 item 11 explains the M8 ordering: T7 fails before T8 in collection order.
- For M8 the report gives 5 failing tests and this audit gives 4. The report does not give its mutation text. The form applied here also requires the path to be an existing file under `ai/workspace/`, so the `../config.yaml` and absolute-path cases still return `None`. Either form is killed by T8.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Regressions and Commit Scope

### 5.1 Regressions

| Check | `453374c` | `61d87d8` | `20a094d` |
|---|---|---|---|
| Suite (`tests/engine tests/webui tests/core`) | 1035 passed, 4 skipped | 1080 passed, 4 skipped | 1080 passed, 4 skipped |
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | identical output | identical output |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | identical output | identical output |
| `bash -n bin/propagate.sh bin/release.sh` | pass | pass | pass |

- 1035 + 45 = 1080. No pre-existing test fails at any commit, and the same 4 skips occur at every commit.
- Under Python 3.11.18 (aiohttp 3.14.5), the new and changed test modules and `tests/engine/test_engine_mcp.py` give 140 passed. The engine-mcp test that copies `manifest.py` alone into an old layout passes, as amendment 1 requires.
- The suite counts agree with report §3.0. The 1051 and 1076 intermediate counts were not re-run.

### 5.2 Commit Scope

| Commit | Files |
|---|---|
| `3480e22` | `ai/governance/software-engineering/manifest.yaml` |
| `6b0edd3` | `bin/propagate.sh`, `bin/release.sh` |
| `d89705c` | `ai/webui/static/app.css` |
| `6219c3c` | added: `tests/core/test_template_metadata.py`; modified: `tests/engine/test_bin_scripts.py`, `tests/webui/test_webui_screens.py` (cases added only) |
| `55cabd6` | report-b82c3087 v1.0 added |
| `c36781a` | merge of `main` `4329a1f` (planner: amendment 1 to change, prompt and design-7d400678 v1.5) |
| `67f936c` | `ai/core/src/manifest.py`, `tests/engine/test_manifest_gates.py` (amendment 1 helper) |
| `473e980` | added: `ai/webui/src/services/documents.py` |
| `fa63032` | added: `tests/core/test_manifest_documents.py`, `tests/webui/test_webui_documents.py`; modified: `tests/webui/fixture_project.py` (additions only) |
| `c25e530` | report-b82c3087 v1.1 |
| `7cb73e6`, `5970349` | merges of `main` `d47db49` (planner: amendment 2) and of the branch's own `c25e530` |
| `a9949c1` | added: `plugins/docs/plugin.yaml`, `routes.py`, `screen.js`; modified: `plugins/README.md`, `static/app.css` |
| `5ccfa17` | `ai/webui/src/plugins/items/screen.js` |
| `40a9823` | `tests/webui/test_webui_documents.py`, `tests/webui/test_webui_screens.py` (amendment 2 edits and new cases) |
| `61d87d8` | report-b82c3087 v1.2; prompt-b82c3087 renamed to `dev/prompt/closed/` (R100) |

- Every non-`dev/` path in `453374c..61d87d8` is in `deliverable.files`.
- The `dev/design/` and `dev/change/` changes in that range come from the planner commits merged in, not from the implementing sessions.
- The FR-05 rules in `app.css` are report deviation 9. The file is in `deliverable.files`.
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

- **F-01: Documents details can show a document other than the selected row.**
  - **Location:** `ai/webui/src/plugins/docs/screen.js:205-221` (`loadView`, `select`); also reached from `refresh` (`:223-241`).
  - **Defect:** `select(path)` sets `view.selected` and awaits `loadView()`. `loadView` assigns `doc` from whichever response arrives last, without checking that the response is still for `view.selected`. If the operator selects document A and then B, and A's response arrives after B's, `doc` becomes A. The panel then shows A's heading, fields and groups while row B is highlighted. This lasts until the next selection or state event. A `refresh` from a state event that runs while a selection is pending has the same exposure. If an earlier request fails, `docError` is shown with the later path (`:165`).
  - **Reproduction:** the fixture project with headless Chromium. The first `/api/docs/view` request (`issue-aaaaaaa1-alpha.md`) was delayed by 1.5 s, and `change-aaaaaaa1-alpha.md` was selected 100 ms later. The selected row was `ai/workspace/change/change-aaaaaaa1-alpha.md`. The details heading was `issue: aaaaaaa1 · ai/workspace/issues/issue-aaaaaaa1-alpha.md`.
  - **Exposure:** without the delay, reordering needs the first view to be slower than the second, for example an uncached view followed by a cached one. On the local server the window is short. The screen is read-only, so nothing is written on the wrong document. The heading names the document actually shown.
  - **Criterion affected:** FR-05, "selecting a document shows its root fields". The defect is on lines this change added.
  - **Remedy (suggested):** in `loadView`, capture the requested path and assign `doc` and `docError` only if it still equals `view.selected` when the response arrives.
  - **Disposition (P02.11):** other low. Record in the task register as deferred. It fits work item 2c, which changes the Documents screen.

### 6.5 Info

None.

Considered and not a finding:

- **A document file replaced by a symbolic link after listing.** The cached list keeps the entry until the next state event. `view` would then read the link target, because `_parse` uses `read_text`, which follows links. `_scan_area` in `events.py` uses `os.stat`, which also follows links, so a replacement whose target has the same mtime and size would not raise an event. This needs write access to the project's own workspace, the same principal the GUI serves. FR-04 lists regular files at scan time, and this behaviour meets that.
- **A workspace folder (or `closed/`) that is itself a symbolic link.** It is scanned through the link. Its matching files are then listed and may be viewed. FR-04 defines the list as the files in that folder, so this meets the FR.
- **The issue's `extra_key`** shows as "not in template". `version_history` and `metadata` are `known` (report §2.0, FR-04 interpretation). This agrees with FR-05: only keys outside the template are marked.
- **Report deviations 1 to 11** were each checked against the prompt, the amendments and the code. None contradicts a requirement. Deviations 1 and 6 are resolved by amendments 1 and 2.
- **Already known and excluded by the audit request:**
  - the two points for work item 2c in `dev/task.md`: a document without a YAML block shown as a parse error, and the private `docs._first_yaml_text` used by the service;
  - the list and details layout (change-7517d2b2).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Observations

These are not findings and create no work (P02.10.1).

- **O-01:** issue-b82c3087 `affected_scope.components` still names `ai/webui/src/plugins/documents/`. Amendment 2 made the folder `ai/webui/src/plugins/docs/`, and change-b82c3087 names it correctly.
- **O-02:** the session branch `claude/happy-clarke-1zmjr3` is no longer on `origin`. The "pushed, not merged" criterion is therefore evidenced by report §7.0 and the fast-forward ancestry of `main`, not by the branch itself.

[Return to Table of Contents](#table-of-contents)

---

## 8.0 T08 Record

```yaml
audit_info:
  id: "audit-b82c3087"
  title: "Verification audit — change-b82c3087 template metadata, ai/chat/ project-owned, read-only Documents screen"
  date: "2026-12-04"
  mode: "strategic"
  class: "verification"
  status: "complete"
  auditor: "independent session (not an implementing session)"

scope:
  target: "ai/governance/software-engineering/manifest.yaml (documents:, model.version), ai/governance/software-engineering/governance.md (12.16: P10.2, P10.6), ai/core/src/manifest.py, bin/propagate.sh, bin/release.sh, ai/webui/src/services/documents.py, ai/webui/src/plugins/docs/ (plugin.yaml, routes.py, screen.js), ai/webui/src/plugins/items/screen.js, ai/webui/src/plugins/README.md, ai/webui/static/app.css; tests/core/ (test_template_metadata.py, test_manifest_documents.py), tests/engine/ (test_bin_scripts.py, test_manifest_gates.py), tests/webui/ (fixture_project.py, test_webui_documents.py, test_webui_screens.py)"
  criteria:
    - "prompt-b82c3087 (amendments 1 and 2) FR-01 to FR-08, test cases T1 to T10 and success criteria"
    - "document view reads only listed paths (FR-04, FR-05)"
    - "mutations M1 to M9 at 61d87d8 against the full offline suite"
    - "regressions: full suite at 453374c, 61d87d8 and 20a094d; linter.py dev and protocol_checker.py dev; bash -n on both scripts; new modules and engine-mcp tests under Python 3.11"
    - "governance 12.16 (P10.2, P10.6) and manifest model.version 12.16 against change-b82c3087"
    - "commit scope against deliverable.files, the amendments and the prompt move"
    - "defects introduced on lines changed by 453374c..61d87d8"
  exclusions:
    - "Exploratory mutations; probes of code the change did not alter (P02.10.1)"
    - "Pre-existing defects (recorded under observations only)"
    - "dev/task.md work item 2c points (document without a YAML block shown as a parse error; private docs._first_yaml_text) and the list/details layout (change-7517d2b2): already known"
    - "Planner document commits and merges (4329a1f, d47db49, 20a094d documents other than governance.md and manifest.yaml)"
    - "Operator browser check in GTach; here headless Chromium, default layout only"

findings:
  critical: []
  high: []
  medium: []
  low:
    - location: "ai/webui/src/plugins/docs/screen.js:205-221 (loadView, select)"
      description: "F-01: a view response that arrives after a later selection's response replaces doc, so the details panel shows a document other than the selected row (reproduced with a delayed first request); FR-05 'selecting a document shows its root fields'. Suggested: apply a response only if its path still equals view.selected"
  info: []

observations:
  - "O-01: issue-b82c3087 affected_scope still names ai/webui/src/plugins/documents/; the folder is plugins/docs/ since amendment 2"
  - "O-02: session branch claude/happy-clarke-1zmjr3 is no longer on origin; 'pushed, not merged' evidenced by report §7.0 and main's fast-forward ancestry"

metrics:
  items_audited: 35
  findings_total: 1
  findings_by_severity:
    critical: 0
    high: 0
    medium: 0
    low: 1
    info: 0

recommendations:
  - "Close change-b82c3087 with issue-b82c3087 and report-b82c3087 (P02.11 change stop condition met: no unmet criterion, no regression, no introduced defect of medium or higher)"
  - "Record F-01 in the task register as deferred (P02.11 other low); remediate with work item 2c, which changes the Documents screen"

traceability:
  design_refs:
    - "design-7d400678 v1.5 §5.2, §9.1, §10.1, §14.0"
  issue_refs:
    - "issue-b82c3087"
  related_audits:
    - { audit_ref: "audit-1577d969", relationship: "related" }

notes: "Suite offline (Python 3.13.18, aiohttp 3.14.5, yarl 1.25.1, rsync installed): 453374c 1035 passed, 4 skipped; 61d87d8 1080 passed, 4 skipped; 20a094d 1080 passed, 4 skipped. New and changed modules and engine-mcp tests 140/140 on Python 3.11.18. linter.py dev 0 errors, 4 warnings and protocol_checker.py dev 0 errors, 0 warnings, output identical at 453374c, 61d87d8 and 20a094d. M1 to M9 killed by their named tests."

version_history:
  - version: "1.0"
    date: "2026-12-04"
    changes: ["Initial verification audit of change-b82c3087"]

metadata:
  copyright: "Copyright (c) 2026 William Watson. MIT License."
  template_version: "1.0"
  schema_type: "audit"
```

[Return to Table of Contents](#table-of-contents)

---

## 9.0 Closure Recommendation

- **P02.11 change stop condition for change-b82c3087:**
  - No acceptance criterion is unmet (§3.1 to §3.4).
  - There is no regression (§5.1).
  - The only introduced defect, F-01, is low (§6.4).
  - **change-b82c3087 may close**, with issue-b82c3087 and report-b82c3087.
- **F-01:** record it in `dev/task.md` as deferred, under work item 2c, next to the two Documents points already there. No remediation round is required to close the change.
- **Governance 12.16 and manifest `model.version` 12.16:** both are consistent with the change and need no action.
- **Observations:** the observations in §7.0 create no work.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial verification audit of change-b82c3087 |

---

Copyright (c) 2026 William Watson. MIT License.
