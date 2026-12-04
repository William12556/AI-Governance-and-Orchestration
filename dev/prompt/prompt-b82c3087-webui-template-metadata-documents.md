Created: 2026 December 4

```yaml
prompt_info:
  id: "prompt-b82c3087"
  task_type: "code_generation"
  source_ref: "change-b82c3087"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-04"
  iteration: 1
  coupled_docs:
    change_ref: "change-b82c3087"
    change_iteration: 1

context:
  purpose: >
    Web GUI work item 2a: template metadata in the governance model
    manifest and its validation (DEP-02), ai/chat/ declared project-owned
    for propagation and release (DEP-03), a read-only Documents screen
    (FR-05-02), links from Work items to it, and the Work items table
    header fix. Remediates issue-b82c3087.
  integration: >
    Read first: dev/design/design-7d400678-web-gui.md v1.4 §5.2, §7.2,
    §9.1, §10.1, §14.0 (amendment v1.4: template metadata rule);
    dev/requirements/requirements-7d400678-web-gui.md FR-05-02, DEP-02,
    DEP-03, NFR-09; the Documents screen of dev/mockups/webui-prototype.html
    for appearance only.
    Existing code at main f51f443. ai/governance/software-engineering/
    manifest.yaml (model, workspace_folders, writable_paths, run_types,
    gates, stages, paths); templates T03-prompt.md (root prompt_info),
    T04-test.md (test_info), T05-result.md (result_info), T06-issue.md
    (issue_info), T07-change.md (change_info), T08-audit.md (audit_info),
    each with a '## Template' section holding one YAML block and a
    '## Schema' section. ai/core/src/manifest.py: Manifest dataclass,
    load_manifest(path) with _err(path, field, msg) giving ManifestError
    messages that name the file and field. ai/core/src/docs.py:
    first_yaml_block, title. bin/propagate.sh: EXCLUDES (:178-190) and
    is_declared (:193-199) list project-owned paths below ai/; plan()
    (:297-) skips declared paths for relocation and copying.
    bin/release.sh: tar excludes (:70-80). tests/engine/test_bin_scripts.py
    holds the propagate and bootstrap harness. ai/webui/src/: services/
    (items.py, status.py, __init__.py caching by hub generation),
    plugins/items/ (screen.js details panel, routes.py), plugins/dashboard/,
    static/app.js (api.open(id, params), api.params), static/app.css.
    tests/webui/fixture_project.py builds fixture projects.
  knowledge_references:
    - "dev/change/change-b82c3087-webui-template-metadata-documents.md (scope A to D)"
    - "dev/issue/issue-b82c3087-webui-template-metadata-documents.md"
    - "dev/design/design-7d400678-web-gui.md v1.4"
    - "dev/requirements/requirements-7d400678-web-gui.md v1.0"
    - "ai/governance/software-engineering/governance.md P00.10 (document naming), P10.2 (read only)"
    - "ai/core/README.md; ai/webui/src/plugins/README.md; CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: create and change only those in deliverable.files. In manifest.yaml add only the documents: block; do not change model.version or any other key. Do not change governance.md, the templates, the orchestrator, approve.py, the checkers, stages.py, Overwatch or bin/bootstrap.sh."
    - "Read-only GUI: no endpoint or screen writes a file. No new dependency; front end in plain JavaScript and CSS with text set by textContent or element creation, no inline script or style attribute."
    - "ai/core/ imports no other component; ai/webui/ may import ai/core/src/ and must not import ai/engine/."
    - "Scripts stay compatible with bash 3.2 and macOS BSD tools."
    - "Amendment 1 (operator approval 2026-12-04): in tests/engine/test_manifest_gates.py, _write_manifest may link (os.symlink) the real model folder's templates/ into the temporary model folder, so a copied manifest with documents: finds its templates; no assertion of any existing test changes. manifest.py must not import any other module of ai/core/src/ (test_engine_mcp copies manifest.py on its own into an old layout); read the template's YAML block with a self-contained reader."
    - "Amendment 2 (operator approval 2026-12-04): the core plugin of FR-05 has id docs (folder ai/webui/src/plugins/docs/, label Documents, order 30), so its routes mount at /api/docs/ and /api/docs/view as specified; FR-06 calls api.open('docs', {path}). In tests/webui/test_webui_screens.py, test_t10_routes may add ('docs', 'Documents', 30) to the screen registry assertion and SCREENS may add the new screen.js; no other existing assertion changes."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit dev/design/, dev/requirements/, ai/core/README.md or dev/task.md; ai/webui/src/plugins/README.md may list the new core plugin."
    - "Do not fix anything outside FR-01 to FR-08, even if you notice it. Record such observations in report §6.0, one line each (governance P02.10.1)."
    - "Git (CLAUDE.md §4.0): work on your session branch. Record the starting commit before any edit. Commit to the session branch and push it; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if an FR conflicts with existing code, tests or the design, or needs a file outside the scope, implement the unaffected FRs, record the conflict in report §5.0 and §6.0, and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Stop condition: if either checker reports an error on dev/ after the change, do not edit dev/; record the findings in report §4.0 and §6.0 and stop."

specification:
  description: "Eight requirements, FR-01 to FR-08, with the tests listed under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (A, metadata) Add to manifest.yaml a 'documents:' block, with a comment naming design-7d400678 §10.1 and change-b82c3087, holding one entry per kind issue, change, prompt, test, result, audit with keys: template (path relative to the model folder, e.g. templates/T06-issue.md); root (the template's root key); folder (workspace folder: issues, change, prompt, test, test/result, audit); prefix (file-name prefix per governance P00.10: issue, change, prompt, test, result, audit; confirm each against P00.10 and record any difference in the report); generated (those of id, date, iteration, coupled_docs that are keys of the root); fields (the root's other keys, in template order); groups (each top-level key of the template's YAML block other than the root, version_history and metadata, in template order, mapped to the list of its sub-keys in order, or to [] when its value is not a mapping); approval_status ({from: proposed, to: approved} for change; {from: null, to: null} for the others). The rule is design v1.4 §14.0."
      - "FR-02 (A, loader) manifest.py: a DocumentSpec dataclass (kind, template (absolute path), root, folder, prefix, generated, fields, groups (dict[str, list[str]]), approval_from, approval_to) and Manifest.documents: dict[str, DocumentSpec], empty when the key is absent. load_manifest validates a present block and raises ManifestError naming the file and 'documents.<kind>.<key>' for: not a mapping; a missing key; template file not found; root not a top-level mapping key of the template's YAML block; a generated or field name that is not a key of the root; a group that is not a top-level key of the template, or a group sub-key that is not one of its keys; folder not listed in workspace_folders; prefix not matching ^[a-z]+$; approval_status values other than a string or null. The template's YAML block is the first fenced yaml block after the '## Template' heading. Manifests without documents: load as today. Comment: change-b82c3087."
      - "FR-03 (B, propagation and release) bin/propagate.sh: is_declared also returns true for 'chat' and 'chat/*', and EXCLUDES gains --exclude='/chat' with the comment '# GUI profiles and sessions (design-7d400678 §9.1)', so propagation never copies into, relocates or backs up anything under ai/chat/. bin/release.sh: the tarball excludes ai/chat. Comment: change-b82c3087."
      - "FR-04 (C, documents service) ai/webui/src/services/documents.py: list_documents(project_root, manifest) -> list of {kind, uuid, path (project-relative), closed, status (value of the root's status field if the kind has one, else null), title (docs.title)} for every file in <ai/workspace>/<folder>/ and <folder>/closed/ whose name matches ^<prefix>-([0-9a-f]{8})-.+\\.md$, sorted by uuid, then by the order of kinds in documents:, then path; view(project_root, manifest, path) -> structured view for a path that is in that list, else None: {kind, uuid, path, closed, root, fields: [{name, value, generated}] for the root's keys in document order, groups: [{name, value, known (true when the group is in the kind's metadata), generated (true for version_history and metadata)}] for the other top-level keys in document order, error (first line of the parse problem, or null)}. Values are returned as parsed (JSON-serialisable; dates as ISO strings). Cached by hub generation as the other services."
      - "FR-05 (C, routes and screen) Core plugin ai/webui/src/plugins/docs/ (id docs per amendment 2, label Documents, order 30, routes routes.py, screen screen.js): GET /api/docs/ returns {documents, kinds}; GET /api/docs/view?path=<project-relative path> returns view() or 404 {error} for a path not in the list (no other path is ever read). Screen: list with search by UUID, title or path, a kind filter and 'Show closed' (off by default); selecting a document shows its root fields in a table with generated fields marked 'generated', then each group as a collapsible section rendering mappings and lists as indented key/value text; unknown groups marked 'not in template'; a parse error shown as text. When opened with api.params {path}, the screen selects that document. Re-fetches on state events."
      - "FR-06 (D, Work items links) In the Work items details panel, each document path (stage evidence and the documents list) is a link that calls api.open('docs', {path})."
      - "FR-07 (D, header fix) The Work items table header stays at the top of the table's own scroll area with an opaque background, so no scrolled row is visible above or behind it, in both layouts and in light and dark appearance. Apply the same rule to the Documents list if it uses a sticky header."
      - "FR-08 (tests) Add the cases under testing.unit_tests. Docstrings name change-b82c3087."
    technical:
      language: "Python; JavaScript (ES modules); CSS; bash"
      version: "Python 3.11+; bash 3.2+; current Safari, Chrome and Firefox"
      standards:
        - "PEP 8; type hints on public functions; docstrings in the style of ai/core/src/"
        - "Comments referencing change-b82c3087 at each change site"

design:
  architecture: "Metadata in the manifest, validated by the core loader; a documents service and core plugin on the existing plugin and caching mechanism."
  components:
    - name: "DocumentSpec and validation"
      type: "class"
      purpose: "Template metadata of one document kind"
      interface:
        inputs: [{ name: "documents block", type: "dict", description: "manifest.yaml documents:" }]
        outputs: { type: "dict[str, DocumentSpec]", description: "Manifest.documents" }
        raises: ["ManifestError naming file and documents.<kind>.<key>"]
      logic: ["read the template's YAML block", "check root, generated, fields, groups, folder, prefix, approval_status"]
    - name: "documents service"
      type: "module"
      purpose: "List and structured view of governance documents"
      interface:
        inputs: [{ name: "project_root, manifest, path", type: "Path, Manifest, str", description: "project and document" }]
        outputs: { type: "list[dict] | dict | None", description: "list and view" }
        raises: []
      logic: ["scan folder and folder/closed by prefix pattern", "parse first YAML block", "mark generated fields and groups"]
  dependencies:
    internal: ["manifest", "docs", "services caching"]
    external: ["yaml"]

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): apply the rule of design v1.4 to each of the six templates (parse the YAML block of '## Template') and compare with manifest.yaml documents:", expected: "root, generated, fields and groups equal the rule's result for every kind; change has approval_status proposed -> approved, the others null" }
    - { scenario: "T2 (FR-02): load the software-engineering manifest", expected: "Manifest.documents has the six kinds with absolute template paths; existing manifest tests pass unchanged" }
    - { scenario: "T3 (FR-02): copies of the manifest with: documents not a mapping; a kind missing template; a missing template file; root 'nope'; a field 'nope'; a group 'nope'; a group sub-key 'nope'; folder 'nowhere'; prefix 'Bad1'; approval_status from [1]; and a manifest without documents:", expected: "ManifestError naming the file and documents.<kind>.<key> for each invalid case; the last loads with documents == {}" }
    - { scenario: "T4 (FR-03): propagate.sh into a project that has ai/chat/profiles.yaml and ai/chat/sessions/a.jsonl, from a source that also contains ai/chat/x (harness of test_bin_scripts.py)", expected: "both project files unchanged and not relocated or backed up; ai/chat/x not copied; preview lists nothing under chat/" }
    - { scenario: "T5 (FR-03): bin/release.sh text", expected: "the tar command excludes ai/chat; bash -n passes for both scripts" }
    - { scenario: "T6 (FR-04): fixture project with an active issue, a closed change, a prompt, a test and a test/result document of one uuid, a file 'issue-XYZ-bad.md' and a non-document file", expected: "list_documents returns the five documents in kind order with closed, status and title; the bad names are absent; result files are not listed as test documents" }
    - { scenario: "T7 (FR-04): view() of the change document; of a document with an extra top-level key; of an unparsable document; of a path outside the list", expected: "generated fields marked (id, date, iteration, coupled_docs); version_history and metadata groups generated; the extra key known false; error with the first line; None" }
    - { scenario: "T8 (FR-05): GET /api/docs/ and /api/docs/view with a listed path, with '../config.yaml', with an absolute path, with a path to an unlisted file in ai/workspace/ (TestServer, cookie, Host)", expected: "200 with the list and kinds; 200 view; 404 for the other three" }
    - { scenario: "T9 (FR-05, FR-06, FR-07): static checks of plugins/docs/screen.js, plugins/items/screen.js, app.css: no http(s) URL, no innerHTML of service data, render exported, items details links call api.open('docs'; the table header rule has top 0 and a background", expected: "all hold" }
    - { scenario: "T10 (ai/core rule): the existing core import check covers manifest.py", expected: "passes unchanged" }
  edge_cases:
    - "Use tmp_path; no network."
    - "Use the existing harness and fixtures (test_bin_scripts.py, fixture_project.py); extend rather than duplicate."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; bash -n bin/propagate.sh bin/release.sh; record counts."
    - "After the change: the same commands; no new failures; all new tests pass; both checkers unchanged on dev/."
    - "Browser smoke (headless Chromium, not committed): Documents lists the fixture documents and opens one with generated fields marked; a Work items details link opens it; scrolling the Work items table with 30 or more rows shows no row above the header (screenshot measurement of the header's top edge and the first visible row), in both layouts and in dark appearance; no console message. Record in the report."
    - "Mutation check (not committed), each on a temporary copy, full offline suite: (M1) a group omitted from manifest.yaml documents:: T1 fails; (M2) loader accepts an unknown field: T3 fails; (M3) loader requires documents: (manifest without it fails): T3 fails; (M4) is_declared without chat: T4 fails; (M5) release without the chat exclude: T5 fails; (M6) list_documents ignores closed/: T6 fails; (M7) generated marking off: T7 fails; (M8) view reads any path under ai/workspace/: T8 fails; (M9) items links not calling api.open('docs': T9 fails. Record each result and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-b82c3087-webui-template-metadata-documents.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: Conventional Commits; feat(governance) for the manifest block, feat(core) for the loader, fix(bin) or feat(bin) for the scripts, feat(webui) and fix(webui) for the GUI, test for tests, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/governance/software-engineering/manifest.yaml", content: "documents: block only (FR-01)" }
    - { path: "ai/core/src/manifest.py", content: "modified (FR-02)" }
    - { path: "bin/propagate.sh, bin/release.sh", content: "modified (FR-03)" }
    - { path: "ai/webui/src/services/documents.py", content: "new (FR-04)" }
    - { path: "ai/webui/src/plugins/docs/plugin.yaml, routes.py, screen.js; ai/webui/src/plugins/README.md", content: "new and modified (FR-05)" }
    - { path: "ai/webui/src/plugins/items/screen.js, ai/webui/static/app.css", content: "modified (FR-06, FR-07)" }
    - { path: "tests/core/, tests/webui/, tests/engine/test_bin_scripts.py and tests/engine/test_manifest_gates.py (added cases only)", content: "new and modified (FR-08)" }
    - path: "dev/reports/report-b82c3087-webui-template-metadata-documents.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md: unnumbered H1 title followed by the line 'Created: <year>
        <month> <day>'; unnumbered Table of Contents as a bulleted list of
        the H2 sections linked by GitHub heading slugs; numbered sections;
        '---' between sections; a Return to Table of Contents link at the
        end of each section except Version History; Version History table;
        final '---' and the line 'Copyright (c) 2026 William Watson. MIT
        License.'. Sections: 1.0 Summary; 2.0 Files changed (with
        functions); 3.0 Test results (baseline and final counts, new test
        names, mutation results M1 to M9, browser smoke); 4.0 Governance
        checks (both checkers on dev/ before and after; bash -n); 5.0
        Deviations from this prompt (or 'None'); 6.0 Observations
        (pre-existing defects noticed in passing, one line each, not fixed),
        prefix differences from P00.10 if any, and open points for the
        planner, including what the operator should check in the browser;
        7.0 Session branch, starting commit and commit hashes.

success_criteria:
  - "FR-01 to FR-08 implemented as specified; all new tests present and passing"
  - "Mutations M1 to M9 fail their named tests"
  - "Full suite: no failures beyond the recorded baseline; existing manifest and bin script tests pass unchanged"
  - "Both checkers on dev/ unchanged from the baseline; bash -n passes"
  - "Browser smoke recorded"
  - "git diff <starting commit>..HEAD touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and commit hashes"

notes: "Amendment 2 (operator approval 2026-12-04): the resumed session (report v1.1) implemented FR-02 and FR-04 and stopped because plugin id documents cannot serve /api/docs/; resume again on claude/happy-clarke-1zmjr3: keep all commits; implement FR-05 with plugin id docs and FR-06; add T8 and the rest of T9 with the amendment 2 change to test_t10_routes; run M1 to M9 (M9: items links not calling api.open('docs')); add a version row to the report; then close this prompt. Amendment 1 (operator approval 2026-12-04): the first session (branch claude/happy-clarke-1zmjr3, report v1.0) implemented FR-01, FR-03 and FR-07 and stopped because FR-02 conflicts with test_valid_fixture_loads (manifest copied without templates). Resume on that branch: keep its commits; apply the amendment 1 change to _write_manifest; implement FR-02, FR-04, FR-05 (endpoint GET /api/docs/view?path= as specified; the design is aligned by the planner) and FR-06; add the remaining tests (T2, T3, T6 to T9) and run M1 to M9; add a version row to the report and update its sections; then close this prompt. The planner reviews the session branch and, after review, amends governance P10.2 (.gitignore: ai/chat/sessions/) and P10.6 (layout: ai/chat/), and sets governance and manifest model.version to 12.16. The operator checks the Documents screen in GTach before merging fast-forward only. A verification audit by an independent session follows (governance P02.10.1). Work item 2b (planner chat and planner profile) follows."
```

Copyright (c) 2026 William Watson. MIT License.
