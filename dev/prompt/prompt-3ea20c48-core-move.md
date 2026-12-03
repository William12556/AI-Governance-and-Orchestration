Created: 2026 December 3

```yaml
prompt_info:
  id: "prompt-3ea20c48"
  task_type: "refactor"
  source_ref: "change-3ea20c48"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-03"
  iteration: 1
  coupled_docs:
    change_ref: "change-3ea20c48"
    change_iteration: 1

context:
  purpose: >
    Web GUI work item 1a: move six modules shared by the engine and the
    future web GUI from ai/engine/src/ to ai/core/src/, unchanged, and make
    every importer find them there. No behaviour change. Remediates
    issue-3ea20c48.
  integration: >
    Line numbers are at main d5fdc40; locate code by the quoted text if
    lines have moved.
    Modules to move: ai/engine/src/providers.py (imports parser),
    mcp_client.py (imports scope), manifest.py, stages.py (script entry at
    :522-525 inserts its own directory; imports manifest lazily at :490),
    parser.py, scope.py. None of the six imports orchestrator, approve,
    gates, linter or protocol_checker.
    Importers: ai/engine/src/orchestrator.py ('sys.path.insert(0,
    os.path.dirname(__file__))' at :61, then imports of mcp_client,
    providers, gates, scope, stages, manifest at :62-70);
    ai/engine/src/approve.py ('sys.path.insert(0,
    os.path.dirname(os.path.abspath(__file__)))' at :27, imports stages and
    manifest at :28-29). linter.py and protocol_checker.py import none of
    the six.
    ai/engine/mcp/server.py: _STAGES_REL = "ai/engine/src/stages.py" (:38),
    used by _task_document_error (:115-133) and work_status (:315-340),
    which run the project's stages.py as a script.
    Tests: tests/engine/conftest.py inserts ai/engine/src (:9-11);
    test_runtime_hygiene.py defines SRC as ai/engine/src (:20);
    test_stages.py runs ai/engine/src/stages.py as a script (:363);
    test_engine_mcp.py fixture proj symlinks ai/engine and ai/governance
    into a temporary project (:19-30).
    ai/core/ holds only README.md; its rules (§2.0): component layout
    (src/, requirements.txt, tests in tests/core/), and core imports no
    other framework component.
    Requirements: ai/engine/requirements.txt lists openai, anthropic, mcp,
    pyyaml, rich.
    bin/propagate.sh copies all of ai/ and relocates target files absent
    from the source, so downstream copies of the old paths are relocated
    on propagation; no script change is needed.
  knowledge_references:
    - "dev/change/change-3ea20c48-core-move.md (scope A to E)"
    - "dev/issue/issue-3ea20c48-core-move.md"
    - "dev/design/design-7d400678-web-gui.md §13.0 (v1.1 amendment)"
    - "ai/core/README.md §2.0"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Move the six modules with git mv; their content must not change (git diff -M must show 100% similarity renames), except the two lines of manifest.py allowed by FR-01 (amendment 1)."
    - "Source changes besides the moves are limited to ai/engine/src/orchestrator.py, ai/engine/src/approve.py, ai/engine/mcp/server.py, ai/engine/requirements.txt and the new ai/core/requirements.txt."
    - "Test changes are limited to path changes in tests/engine/conftest.py, test_runtime_hygiene.py, test_stages.py and test_engine_mcp.py, and the new tests under testing.unit_tests. Do not move test modules; tests/core/ is not created. If another test needs a path change, make it and record it in the report."
    - "Governance changes are limited to creating the report named in deliverable.files and moving this prompt to dev/prompt/closed/. Do not edit governance.md, manifest.yaml, ai/core/README.md, ai/profiles/, ai/engine/doc/, dev/design/, README files, dev/task.md or dev/smoke/; the planner updates path references after review."
    - "No new dependencies, no packaging (no __init__.py, setup files or pyproject changes), no change to any function body except _task_document_error and work_status in server.py."
    - "Do not fix anything outside FR-01 to FR-06, even if you notice it. Record such observations in report §6.0 in one line each (governance P02.10.1)."
    - "Git (CLAUDE.md §4.0): work on your session branch. Record the starting commit before any edit. Commit to the session branch and push it; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: if an FR conflicts with existing code or tests, or needs a file outside the scope, implement the unaffected FRs, record the conflict in report §5.0 and §6.0, and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."
    - "Stop condition: if either checker reports an error on dev/ after the change, do not edit dev/; record the findings in report §4.0 and §6.0 and stop."

specification:
  description: "Six changes, FR-01 to FR-06, with the tests listed under testing.unit_tests."
  requirements:
    functional:
      - "FR-01 (A) git mv ai/engine/src/{providers,mcp_client,manifest,stages,parser,scope}.py to ai/core/src/. No content change, with one exception (amendment 1, operator decision 2026-12-03): in manifest.py replace 'ENGINE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), \"..\"))' (:20) by 'AI_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), \"..\", \"..\"))' and 'ENGINE_DIR = os.path.join(AI_DIR, \"engine\")', with a comment change-3ea20c48 (amendment 1). ENGINE_DIR keeps its name and value; resolve_recipe and locate_manifest are unchanged."
      - "FR-02 (B) In orchestrator.py and approve.py, directly after the existing sys.path insertion, insert the absolute path of ai/core/src derived from the module's own location (os.path.join(<dir of this file>, '..', '..', 'core', 'src'), normalised), so that the six modules import unchanged. Comment: change-3ea20c48. stages.py needs no change: its script entry inserts its own directory, which now also holds manifest.py."
      - "FR-03 (C) In server.py replace _STAGES_REL by the new path 'ai/core/src/stages.py' and the old path 'ai/engine/src/stages.py' (for example _STAGES_RELS = (new, old)), and add one helper that returns the first of them that is a file under the project root, or None. _task_document_error and work_status use it; when neither exists, the error text is the existing 'stages.py not found: <path>' with the new path. Update the work_status docstring. Comment: change-3ea20c48 (fallback for projects not propagated since the move)."
      - "FR-04 (D) Create ai/core/requirements.txt with the openai, anthropic, mcp and pyyaml lines of ai/engine/requirements.txt, comments included. ai/engine/requirements.txt becomes '-r ../core/requirements.txt' followed by the rich line. Confirm that 'pip install -r ai/engine/requirements.txt' resolves the nested file (pip resolves it relative to the including file)."
      - "FR-05 (E) Tests: tests/engine/conftest.py also inserts ai/core/src; test_runtime_hygiene.py and test_stages.py use ai/core/src/stages.py where they reference the moved module's path; the proj fixture of test_engine_mcp.py also symlinks ai/core into the temporary project. Keep every assertion unchanged."
      - "FR-06 (tests) Add the cases under testing.unit_tests. Docstrings name change-3ea20c48."
    technical:
      language: "Python"
      version: "Python 3.11+"
      standards:
        - "PEP 8; docstrings in the existing module style"
        - "Comments referencing change-3ea20c48 at each change site"

design:
  architecture: "ai/core/src/ holds the six modules; ai/engine/src/ keeps orchestrator, approve, gates, linter, protocol_checker. Engine entry scripts extend sys.path; no packaging."
  components:
    - name: "server.py stages lookup"
      type: "function"
      purpose: "Run a project's stages.py from ai/core/src/, or from ai/engine/src/ in a project not propagated since the move"
      interface:
        inputs: [{ name: "root", type: "Path", description: "project root" }]
        outputs: { type: "Path | None", description: "the stages.py to run" }
        raises: []
      logic: ["new path if a file", "else old path if a file", "else None"]
  dependencies:
    internal: ["orchestrator", "approve", "engine-mcp server"]
    external: ["os", "sys"]

testing:
  unit_tests:
    - { scenario: "T1 (FR-01): import check — parse each file in ai/core/src/ with ast and collect imported module names", expected: "none names orchestrator, approve, gates, linter, protocol_checker, overwatch or server" }
    - { scenario: "T2 (FR-02): run 'python3 ai/engine/src/approve.py --help' (or its cheapest no-op invocation) and 'python3 ai/engine/src/orchestrator.py --help' from the repository root in a subprocess", expected: "exit 0; no ImportError or ModuleNotFoundError in stderr" }
    - { scenario: "T3 (FR-03): engine-mcp work_status and the task check on the proj fixture (which links ai/core)", expected: "results as the existing tests; the command line runs ai/core/src/stages.py" }
    - { scenario: "T4 (FR-03): a temporary project with ai/engine/src/stages.py and ai/engine/src/manifest.py (copied from ai/core/src/) and no ai/core/", expected: "work_status runs the old path and returns the same JSON shape as T3" }
    - { scenario: "T5 (FR-03): a project with neither path", expected: "error 'stages.py not found: <root>/ai/core/src/stages.py'" }
    - { scenario: "T6 (FR-01 amendment 1): import manifest from ai/core/src and compare manifest.ENGINE_DIR with <repository>/ai/engine; load_manifest(locate_manifest()).recipe_paths('loop')", expected: "ENGINE_DIR equals the absolute path of ai/engine; both loop recipes resolve to files in ai/engine/recipes/" }
  edge_cases:
    - "Use tmp_path; no network."
    - "Extend the existing fixtures of test_engine_mcp.py rather than adding new modules."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui -q; python3 ai/engine/src/linter.py dev; python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; the pass count equals the baseline plus the new tests; no new failures, skips or errors; both checkers unchanged on dev/."
    - "git diff -M --stat <starting commit>..HEAD -- ai/: the six modules appear as renames without content change."
    - "Mutation check (not committed), each on a temporary copy, full offline suite: (M1) the ai/core/src insertion removed from orchestrator.py: T2 fails; (M2) the same in approve.py: T2 fails; (M3) the fallback removed from server.py (new path only): T4 fails; (M4) the new path removed (old path only): T3 fails; (M5) 'import orchestrator' added to ai/core/src/stages.py: T1 fails; (M6) ENGINE_DIR back to os.path.join(os.path.dirname(__file__), '..') in ai/core/src/manifest.py: T6 fails. Record each result and the first failing test."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-3ea20c48-core-move.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: Conventional Commits; the moves and import changes as refactor(core), the server fallback as fix(engine) or refactor(engine), tests as test, report and prompt move as docs(dev)"
  files:
    - { path: "ai/core/src/providers.py, mcp_client.py, manifest.py, stages.py, parser.py, scope.py", content: "moved from ai/engine/src/ (FR-01)" }
    - { path: "ai/engine/src/orchestrator.py", content: "modified (FR-02)" }
    - { path: "ai/engine/src/approve.py", content: "modified (FR-02)" }
    - { path: "ai/engine/mcp/server.py", content: "modified (FR-03)" }
    - { path: "ai/core/requirements.txt", content: "new (FR-04)" }
    - { path: "ai/engine/requirements.txt", content: "modified (FR-04)" }
    - { path: "tests/engine/conftest.py, test_runtime_hygiene.py, test_stages.py, test_engine_mcp.py", content: "modified (FR-05, FR-06)" }
    - path: "dev/reports/report-3ea20c48-core-move.md"
      content: >
        New file in Obsidian-compatible GitHub Flavored Markdown, laid out as
        README.md: unnumbered H1 title followed by the line 'Created: <year>
        <month> <day>'; unnumbered '## Table of Contents' as a bulleted list
        of the H2 sections linked by GitHub heading slugs (for example
        [1.0 Summary](#10-summary)); numbered sections; '---' between
        sections; '[Return to Table of Contents](#table-of-contents)' at the
        end of each section except Version History; Version History table;
        final '---' and the line 'Copyright (c) 2026 William Watson. MIT
        License.'. Sections: 1.0 Summary; 2.0 Files changed (moves with
        similarity, edits with functions); 3.0 Test results (baseline and
        final counts, new test names, mutation results M1 to M5); 4.0
        Governance checks (both checkers on dev/ before and after); 5.0
        Deviations from this prompt (or 'None'); 6.0 Observations
        (pre-existing defects noticed in passing, one line each, not fixed),
        the list of documents that still name the old paths, and open points
        for the planner; 7.0 Session branch, starting commit and commit
        hashes.

success_criteria:
  - "FR-01 to FR-06 implemented as specified; all new tests present and passing"
  - "The six modules are renames without content change, except the two manifest.py lines of FR-01 amendment 1"
  - "Mutations M1 to M6 fail their named tests"
  - "Full suite: baseline pass count plus the new tests; no new failures"
  - "Both checkers on dev/ unchanged from the baseline"
  - "git diff <starting commit>..HEAD touches only the files in deliverable.files, recorded path-only test changes and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and commit hashes"

notes: "Amendment 1 (2026-12-03): the first session (branch claude/inspiring-bardeen-2vjc04, report-3ea20c48 v1.0) stopped on FR-01 because manifest.py resolved ai/engine/recipes/ relative to its own location; FR-01 now allows two lines in manifest.py, T6 and M6 are added. Resume on that branch: keep its commits, implement FR-01, FR-02, FR-05 and the missing tests (T1, T2, T3, T6), change T4 to copy stages.py and manifest.py from ai/core/src/, run M1 to M6, update the report (new version row, §5.0 deviations of both sessions) and then close this prompt. Abbreviated triple (operator decision 2026-11-30). The planner reviews the session branch before the operator merges it into main fast-forward only, then updates the path references in ai/core/README.md, ai/profiles/mistral_api.md, ai/profiles/mlx_devstral_magistral_heterogeneous.md and dev/design/design-ael-orchestrator.md, plus any further documents listed in report §6.0. A verification audit by an independent session follows (governance P02.10.1)."
```

Copyright (c) 2026 William Watson. MIT License.
