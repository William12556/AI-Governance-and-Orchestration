Created: 2026 December 4

# Report: Template Metadata, ai/chat/ Project-Owned, Documents Screen (prompt-b82c3087)

---

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations from This Prompt](#50-deviations-from-this-prompt)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

**v1.2 (resumed under amendment 2): complete.** FR-01 to FR-08 are implemented. FR-05 uses plugin id `docs` (label Documents, order 30), so its routes mount at `/api/docs/` and `/api/docs/view` as specified. All new tests pass, mutations M1 to M9 fail their named tests, both checkers on `dev/` are unchanged, and the prompt is moved to `dev/prompt/closed/`.

| FR | State |
|---|---|
| FR-01 manifest `documents:` | Implemented (v1.0); T1 passes |
| FR-02 loader | Implemented (v1.1) with the amendment 1 change to `_write_manifest`; T2 and T3 pass |
| FR-03 propagation and release | Implemented (v1.0); T4 and T5 pass |
| FR-04 documents service | Implemented (v1.1); T6 and T7 pass |
| FR-05 routes and screen | Implemented (v1.2), plugin id `docs` (amendment 2); T8 and the FR-05 part of T9 pass |
| FR-06 Work items links | Implemented (v1.2): `api.open('docs', {path})`; the FR-06 part of T9 passes |
| FR-07 header fix | Implemented (v1.0); verified in the browser for Work items and Documents (§3.0) |
| FR-08 tests | T1 to T10 present and passing |

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/governance/software-engineering/manifest.yaml` | `documents:` block only (FR-01): issue, change, prompt, test, result, audit, each with template, root, folder, prefix, generated, fields, groups, approval_status; comment names design-7d400678 §10.1, §14.0 and change-b82c3087. `model.version` unchanged |
| `bin/propagate.sh` | `EXCLUDES`: `--exclude='/chat'`; `is_declared`: `chat\|chat/*` (FR-03) |
| `bin/release.sh` | tar `--exclude='ai/chat'`, with a comment line above the `tar` command (FR-03) |
| `ai/webui/static/app.css` | `.tscroll{padding-top:0}` with a comment; the existing sticky header rule is unchanged (FR-07) |
| `tests/core/test_template_metadata.py` | New: `test_t1_kinds_in_order`, `test_t1_metadata_follows_the_rule[kind]`, `test_t1_folder_prefix_and_approval[kind]` (T1) |
| `tests/engine/test_bin_scripts.py` | Added: `test_b82_t4_propagate_never_touches_ai_chat` (T4), `test_b82_t5_release_excludes_ai_chat_and_scripts_parse` (T5) |
| `tests/webui/test_webui_screens.py` | Added: `test_b82_t9_table_header_rule` (FR-07 part of T9) |
| `ai/core/src/manifest.py` | v1.1. New: `DocumentSpec`, `Manifest.documents` (default `{}`), `DOCUMENT_KEYS`, `_template_block`, `_name_list`, `_load_documents`; `load_manifest` calls `_load_documents` after the stage and path checks (FR-02). No import of another `ai/core/src/` module |
| `ai/webui/src/services/documents.py` | v1.1. New: `list_documents`, `view`, `cached_documents`, `cached_view`, `kinds`; helpers `_pattern`, `_plain`, `_files`, `_parse`, `_entry` (FR-04) |
| `tests/engine/test_manifest_gates.py` | v1.1. `_write_manifest` links the model's `templates/` into the temporary model folder (amendment 1); no assertion changed |
| `tests/core/test_manifest_documents.py` | v1.1. New: `test_b82_t2_se_manifest_documents` (T2); `test_b82_t3_invalid_documents[11 cases]`, `test_b82_t3_without_documents_loads`, `test_b82_t3_manifest_imports_no_core_module` (T3) |
| `tests/webui/test_webui_documents.py` | v1.1. New: `test_b82_t6_list_documents` (T6); `test_b82_t7_view_change`, `test_b82_t7_view_extra_key`, `test_b82_t7_view_unparsable`, `test_b82_t7_view_outside_the_list[6 paths]`, `test_b82_t7_cached_by_generation` (T7) |
| `tests/webui/fixture_project.py` | v1.1. Added: `D`, `CHANGE_DOC`, `add_documents` (documents of every kind, a bad name and a non-document file) |
| `ai/webui/src/plugins/docs/plugin.yaml` | v1.2. New: id `docs`, label Documents, order 30, `screen.js`, `routes.py` (FR-05, amendment 2) |
| `ai/webui/src/plugins/docs/routes.py` | v1.2. New: `register` with `list_docs` (`GET /api/docs/` → `{documents, kinds}`) and `view_doc` (`GET /api/docs/view?path=` → view or 404 `{error}`); services run in a thread (FR-05) |
| `ai/webui/src/plugins/docs/screen.js` | v1.2. New: `render(api)`; helpers `el`, `cell`, `isScalar`, `scalar`, `lines`, `valueNode`; inner `visible`, `drawKinds`, `drawRows`, `drawDetails`, `loadView`, `select`, `refresh` (FR-05) |
| `ai/webui/src/plugins/items/screen.js` | v1.2. New `docLink(api, path)`; the stage evidence paths and the Documents card paths use it (FR-06) |
| `ai/webui/static/app.css` | v1.2. Added `.doctext`, `td .doctext`, `details>summary` for the Documents view (FR-05) |
| `ai/webui/src/plugins/README.md` | v1.2. §4.0 lists the core plugin `docs`; version 1.2 |
| `tests/webui/test_webui_documents.py` | v1.2. Added `test_b82_t8_routes` (T8) |
| `tests/webui/test_webui_screens.py` | v1.2. Amendment 2: `test_t10_routes` adds `('docs', 'Documents', 30)`; `SCREENS` adds `plugins/docs/screen.js` (so `test_t13_static_checks[docs/screen.js]` runs). Added `test_b82_t9_docs_screen`, `test_b82_t9_items_links_open_docs` (T9) |
| `dev/prompt/closed/prompt-b82c3087-webui-template-metadata-documents.md` | v1.2. Moved from `dev/prompt/` with `git mv`; content unchanged |
| `dev/reports/report-b82c3087-webui-template-metadata-documents.md` | This report |

The metadata was generated by applying the rule of design v1.4 §14.0 to each template, then written out. It therefore differs from the illustrative example in design §10.1: issue fields are `[title, reporter, status, severity, type]`, and change fields are `[title, author, status, priority]`. The audit kind has `generated: [id, date]`, because `audit_info` has no `iteration` or `coupled_docs`.

FR-02 validation: a missing key, a template not found or without a yaml block after `## Template`, a root that is not a top-level mapping key, a generated or field name not in the root, a group not a top-level key of the template (or equal to the root), a group sub-key not in the group, a folder not in `workspace_folders`, a prefix not matching `^[a-z]+$`, and `approval_status` not a mapping of `from` and `to` with string or null values. Errors name `documents`, `documents.<kind>.<key>`, or a deeper field (`documents.issue.groups.source`, `documents.issue.approval_status.from`).

FR-04 interpretations: `known` is true for a group listed in the kind's `groups` and for `version_history` and `metadata` (template keys that the rule leaves out of `groups` and marks generated); otherwise false, so only keys outside the template would show as "not in template". A document whose root is missing or not a mapping gives `error: "<root>: missing or not a mapping"`. Symbolic links in the workspace folders are not listed. Views are cached with the list per hub generation; an unlisted path is never cached.

FR-05 interpretations (v1.2): the list shows UUID, kind, title, status (with "closed") and path; the sticky header rule of `.tscroll` applies to it unchanged. Values that are mappings or lists are rendered as indented `key: value` and `- item` lines in a `<pre>` set by `textContent`; scalars as text, `null` as `null`. Each group is a `<details>` section, closed by default. When the screen is opened with `api.params.path` of a closed document, "Show closed" is switched on once, so the selected row is visible; later refreshes keep the operator's choice. The 404 message is `document not found` and does not echo the requested path.

FR-07 cause: a sticky element sticks at its scroll container's content edge, so the card's 12 px top padding left a band above the header. Rows scrolled through that band.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

**Command:** `python3 -m pytest tests/engine tests/webui tests/core -q`

| Run | Result |
|---|---|
| Baseline (453374c, before any edit) | 1035 passed, 4 skipped |
| Final, v1.0 | 1051 passed, 4 skipped (16 new tests) |
| Baseline, v1.1 (c36781a, before any edit of the resumed session) | 1051 passed, 4 skipped |
| Final, v1.1 | 1076 passed, 4 skipped (25 new tests) |
| Baseline, v1.2 (5970349, before any edit of the second resumed session; rsync installed) | 1076 passed, 4 skipped |
| Final, v1.2 | 1080 passed, 4 skipped (4 new tests: `test_b82_t8_routes`, `test_b82_t9_docs_screen`, `test_b82_t9_items_links_open_docs`, `test_t13_static_checks[docs/screen.js]`) |

The four skips are the same in both runs and depend on the environment (case-sensitive file system, running as root).

**Mutations** (each on a temporary copy, full offline suite):

| Mutation | Result | First failing test |
|---|---|---|
| M1 group `loop_context` removed from `documents.issue` | Fails | `tests/core/test_template_metadata.py::test_t1_metadata_follows_the_rule[issue]` |
| M1 (rerun, v1.1) | Fails | `tests/core/test_template_metadata.py::test_t1_metadata_follows_the_rule[issue]` |
| M2 loader accepts an unknown generated or field name | Fails | `tests/core/test_manifest_documents.py::test_b82_t3_invalid_documents[field-nope]` (and `[generated-nope]`) |
| M3 loader requires `documents:` | Fails | `tests/core/test_manifest_documents.py::test_b82_t3_without_documents_loads` |
| M4 `is_declared` without `chat` | Fails | `tests/engine/test_bin_scripts.py::test_b82_t4_propagate_never_touches_ai_chat` |
| M4b (extra) propagate `EXCLUDES` without `/chat` | Fails | `tests/engine/test_bin_scripts.py::test_b82_t4_propagate_never_touches_ai_chat` (rsync installed) |
| M5 release without the `ai/chat` exclude | Fails | `tests/engine/test_bin_scripts.py::test_b82_t5_release_excludes_ai_chat_and_scripts_parse` |
| M4, M5 (rerun, v1.1) | Fail | the same tests as above |
| M6 `list_documents` ignores `closed/` | Fails | `tests/webui/test_webui_documents.py::test_b82_t6_list_documents` |
| M7 generated marking off | Fails | `tests/webui/test_webui_documents.py::test_b82_t7_view_change` |
| M1 to M7 (rerun, v1.2) | Fail | the same first failing tests as above |
| M8 (v1.2) `view` reads any path under `ai/workspace/` | Fails (5 tests) | `tests/webui/test_webui_documents.py::test_b82_t7_view_outside_the_list[ai/workspace/issues/notes.md]`; `test_b82_t8_routes` also fails |
| M9 (v1.2) items links call `api.open('items', …)` | Fails | `tests/webui/test_webui_screens.py::test_b82_t9_items_links_open_docs` |
| M7h (extra) `.tscroll{padding-top:0}` removed | Fails | `tests/webui/test_webui_screens.py::test_b82_t9_table_header_rule` |

**Browser smoke** (headless Chromium, not committed): a fixture project from `tests/webui/fixture_project.py` plus 35 issue documents. The Work items table was scrolled 200 px. The check probed every pixel row between the scroll card's top edge and the header's top edge with `elementFromPoint`; a hit on a `tbody` element is a leaked row.

| Appearance and layout | Before: header top − card top | Before: leaked pixel rows | After: header top − card top | After: leaked pixel rows | Header background | Console |
|---|---|---|---|---|---|---|
| light, over/under | 13 px | 11 | 1 px (border) | 0 | rgb(255, 255, 255) | none |
| light, side by side | 13 px | 11 | 1 px | 0 | rgb(255, 255, 255) | none |
| dark, over/under | 13 px | 11 | 1 px | 0 | rgb(22, 22, 24) | none |
| dark, side by side | 13 px | 11 | 1 px | 0 | rgb(22, 22, 24) | none |

v1.2: the same fixture (35 extra issue documents; 38 Work items rows, 43 active Documents rows), Node Playwright with the pre-installed Chromium, viewport 1280×800, both tables scrolled 200 px:

| Appearance and layout | Work items: header top − card top | Work items: leaked pixel rows | Documents: header top − card top | Documents: leaked pixel rows | Header background | Console |
|---|---|---|---|---|---|---|
| light, over/under | 1 px | 0 | 1 px | 0 | rgb(255, 255, 255) | none |
| light, side by side | 1 px | 0 | 1 px | 0 | rgb(255, 255, 255) | none |
| dark, over/under | 1 px | 0 | 1 px | 0 | rgb(22, 22, 24) | none |
| dark, side by side | 1 px | 0 | 1 px | 0 | rgb(22, 22, 24) | none |

Documents screen (v1.2): 43 rows active, 45 with Show closed; search `ddddddd4` gives the five documents of D. The closed change shows 4 fields marked generated (id, date, iteration, coupled_docs) and 2 groups marked generated (version_history, metadata); the `source` group expands to `type: issue` / `reference: issue-ddddddd4`. The issue's `extra_key` group is marked "not in template". The unparsable prompt shows `Parse error: while parsing a flow sequence`. Work items, item D, details panel: 6 document links; selecting the change path in the Documents card opens Documents with that row selected, Show closed on, and the heading `change: ddddddd4 · ai/workspace/change/closed/change-ddddddd4-delta.md · closed`. No console message.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Before | After |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings (same findings, plus this report: none); v1.1 and v1.2 the same |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings; v1.1 and v1.2 the same |
| `bash -n bin/propagate.sh bin/release.sh` | pass | pass; v1.1 and v1.2 pass |

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations from This Prompt

1. **Stop condition applied (FR-02 conflicts with an existing test).** A draft loader was written to FR-02, then reverted before any commit. It had the `DocumentSpec` dataclass, `Manifest.documents`, and validation of every listed case. With it, the full suite gave 1 failure: `tests/engine/test_manifest_gates.py::test_valid_fixture_loads`, raising `documents.audit.template: 'templates/T08-audit.md' not found`. The test writes `_loop_only(_se_data())` to `tmp_path/governance/model/manifest.yaml`, with no templates beside it. The prompt forbids changing this test ("added cases only"; "existing manifest tests pass unchanged"). Resolution options for the planner:
   - (a) allow `_write_manifest` in `test_manifest_gates.py` to link or copy `templates/`, or to drop `documents` from the copied data in that one test;
   - (b) make the template checks conditional, for example skipping them when the model folder has no `templates/`. This weakens FR-02 and T3's "missing template file" case;
   - (c) resolve templates against a fallback folder, like recipes. There is no natural fallback for templates.

   Option (a) is the least invasive.
2. A first loader draft imported `docs._first_yaml_text` from `ai/core/src/docs.py`. That broke `tests/engine/test_engine_mcp.py::test_work_status_falls_back_to_old_stages_path`, which copies `manifest.py` on its own into an old layout. The draft was changed to a self-contained fence reader. This only concerns the uncommitted FR-02 draft; the next implementation should keep `manifest.py` free of imports from other core modules.
3. v1.0: FR-04 to FR-06 depend on FR-02 (`Manifest.documents`) and were not implemented. FR-08 was limited to the tests of the implemented FRs.
4. The prompt was not moved (v1.0 and v1.1) to `dev/prompt/closed/`, because the work is incomplete.
5. `tests/engine/test_bin_scripts.py` T4 adds one framework file to the source, so the copy step runs, and it uses rsync where installed. In this session rsync was installed with apt for the run. Without rsync, the harness's no-op stand-in skips the copy assertion; the relocation and preview assertions still hold. v1.1: rsync was installed with apt again.
6. **v1.1: stop condition applied again (FR-05 conflicts with the plugin mechanism and the design).** FR-05 specifies a core plugin `ai/webui/src/plugins/documents/` with id `documents`, and the routes `GET /api/docs/` and `GET /api/docs/view?path=`. The server mounts each plugin's routes at `/api/<id>/` (`ai/webui/src/server.py:224`, `app.add_subapp(f"/api/{plugin.id}/", sub)`), as design §11.0 states. With id `documents` the routes would be `/api/documents/` and `/api/documents/view`; T8 and design §5.2 require `/api/docs/`. A draft plugin folder was created and removed before any commit. Resolution options for the planner:
   - (a) plugin id `docs`, label Documents; FR-06 calls `api.open('docs', {path})`. No code outside scope changes; design §5.2 and §11.0 hold as written;
   - (b) keep id `documents` and serve `/api/documents/` and `/api/documents/view`; amend design §5.2, the change's `interface_changes` and T8;
   - (c) allow `plugin.yaml` to name its mount point; changes `plugins.py`, `server.py` and the plugin README rules.

   Option (a) is the least invasive. FR-06 depends on the chosen screen id, so it was not implemented either.
7. v1.1: the FR-07 rule, the FR-03 scripts and the FR-01 block were not changed; the v1.0 commits are kept.
8. v1.2: the session's local checkout of `claude/happy-clarke-1zmjr3` was 6 commits behind `origin/claude/happy-clarke-1zmjr3` (it lacked the v1.1 commits). After `git merge origin/main` (commit `7cb73e6`), `origin/claude/happy-clarke-1zmjr3` was also merged (commit `5970349`), so all earlier commits are kept. No rebase or force-push.
9. v1.2: `ai/webui/static/app.css` gained three rules for the Documents view (`.doctext`, `td .doctext`, `details>summary`). The file is in `deliverable.files` for FR-06 and FR-07; the rules serve FR-05.
10. v1.2: the browser smoke used Node Playwright with the pre-installed Chromium, because the Python package is not installed; the server ran in Python with `create_app` on the fixture project. Not committed.
11. v1.2: M8 fails `test_b82_t8_routes` as named, but the first failing test in collection order is `test_b82_t7_view_outside_the_list[…notes.md]`, which tests the same service function.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Conflict (see §5.0 item 1): FR-02's "template file not found" validation against `test_valid_fixture_loads`, which loads the shipped manifest without its templates. Resolved by amendment 1 (v1.1).
- Conflict (v1.1, see §5.0 item 6): FR-05's plugin id `documents` against the routes `/api/docs/`; the server mounts plugin routes at `/api/<id>/`.
- v1.1: `tests/webui/test_webui_screens.py::test_t10_routes` asserts that the screen registry is exactly Dashboard and Work items. Any FR-05 resolution adds a third screen, so the next session must extend that assertion; the planner may want to say so in the resumed prompt, since FR-08 reads "added cases only".
- v1.1: the documents service reads `docs._first_yaml_text`, a private helper of `ai/core/src/docs.py`, to report the parse error's first line (`docs.first_yaml_block` hides the error). A public helper in `docs.py` would be cleaner; `docs.py` is outside scope.
- Interface difference: the prompt specifies `GET /api/docs/view?path=…`. Design §5.2 and change-b82c3087 `interface_changes` list `GET /api/docs/{uuid}/{kind}`. Aligned by the planner in design v1.5 and change v1.2 (amendment 1).
- Design §10.1 example field lists (`issue: [title, status, severity, type]`, `change: [title, status, priority]`) differ from the v1.4 §14.0 rule's result. The rule was followed: `reporter` and `author` are included.
- Prefixes against P00.10: no difference. P00.10 names documents `<document class>-<uuid>-<name>.md`, and each prefix equals its class (issue, change, prompt, test, result, audit). P00.10 lists issue, change, prompt, test and result as iteration classes. `audit` is not in that list, which agrees with T08 having no `iteration` field.
- `bin/propagate.sh` `list0` and `snapshot` prune only `workspace`, `state` and `logs`, so the files under `ai/chat/` are still listed and checksummed (read, never written). FR-03 asked only for `is_declared` and `EXCLUDES`; not changed.
- v1.2: in the over/under layout at the default split (chat 60 %), the Documents table and the details panel share about 340 px, so the details panel scrolls. This is the FR-01-08 layout shared with Work items; not changed.
- v1.2: `/api/docs/` and `/api/docs/view` return 500 `{error}` when the manifest cannot be loaded, as the items and dashboard routes do.
- Operator browser check (v1.2): open Documents in GTach; check the list, search, kind filter and Show closed; select a change and confirm generated fields and the version_history and metadata groups are marked; open a document from a Work items details link. In GTach, scroll the Work items table with many rows in both layouts and in dark appearance, and confirm that no row text shows above the header.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

- Branch: `claude/happy-clarke-1zmjr3`
- Starting commit: `453374cb8c68428dd926ec31b6a577fddcbc07f4` (453374c, main after f51f443)
- Starting commit of the resumed session (v1.1): `c36781a` (merge of origin/main `4329a1f`, amendment 1, into the branch; before any edit)
- Starting commit of the second resumed session (v1.2): `5970349` (merges of origin/main `d47db49`, amendment 2, and of `origin/claude/happy-clarke-1zmjr3` `c25e530`; before any edit)

| Commit | Message |
|---|---|
| `3480e22` | feat(governance): template metadata documents: block in the manifest |
| `6b0edd3` | feat(bin): ai/chat/ is project-owned in propagation and release |
| `d89705c` | fix(webui): Work items table header hides scrolled rows |
| `6219c3c` | test: template metadata rule, ai/chat/ propagation and release, table header |
| `55cabd6` | docs(dev): report-b82c3087, stopped at the FR-02 conflict |
| `c36781a` | Merge remote-tracking branch 'origin/main' (amendment 1) |
| `67f936c` | feat(core): load and validate the manifest documents: block |
| `473e980` | feat(webui): documents service (list and structured view) |
| `fa63032` | test: manifest documents: loader and documents service |
| `c25e530` | docs(dev): report-b82c3087 v1.1, stopped at the FR-05 conflict |
| `7cb73e6` | Merge remote-tracking branch 'origin/main' (amendment 2) |
| `5970349` | Merge remote-tracking branch 'origin/claude/happy-clarke-1zmjr3' |
| `a9949c1` | feat(webui): Documents screen (core plugin docs) |
| `5ccfa17` | feat(webui): Work items document paths open the Documents screen |
| `40a9823` | test: Documents routes and screen, Work items links |
| the commit adding this version | docs(dev): report-b82c3087 v1.2; close prompt-b82c3087 |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-04 | Initial report (prompt-b82c3087, stopped under the first stop condition) |
| 1.1 | 2026-12-04 | Resumed under amendment 1: FR-02 and FR-04 implemented, T2, T3, T6, T7 added, M1 to M7 run; stopped at the FR-05 plugin id and route conflict |
| 1.2 | 2026-12-04 | Resumed under amendment 2: FR-05 (plugin id docs) and FR-06 implemented, T8 and T9 completed, M1 to M9 run, browser smoke of Documents and the Work items links; prompt closed |

---

Copyright (c) 2026 William Watson. MIT License.
