Created: 2026 December 17

```yaml
prompt_info:
  id: "prompt-dc05ba17"
  task_type: "code_generation"
  source_ref: "change-dc05ba17"
  target_profile: "claude_code"  # Claude Code cloud session
  date: "2026-12-17"
  iteration: 1
  coupled_docs:
    change_ref: "change-dc05ba17"
    change_iteration: 1

context:
  purpose: >
    Close audit-e7d4d183 O-01 (credentials in DEBUG lines for a base_url
    without '//'), audit-d94195f2 O-02 (id patterns accept a trailing
    newline) and O-03 (archived sessions accept writes), per operator
    decisions 2026-12-17.
  integration: >
    Base: origin/main at or after the commit that adds this prompt. Read
    first: ai/core/src/providers.py (_log_url and its two callers);
    ai/webui/src/chat/sessions.py (ID_PATTERN, UUID_PATTERN, valid_id);
    ai/webui/src/chat/runner.py (_check_idle, _begin, _act, settings,
    archive, remove, and every caller of _act); ai/webui/static/chat.js
    (syncSend, renderNotices, renderPickers, the drawing of message,
    proposal and review actions and its 'no action while a reply runs'
    condition, renderHeadActions); dev/design/design-7d400678-web-gui.md
    §8.0, §9.1; dev/audit/audit-e7d4d183-verification-2026-12-17.md,
    dev/audit/audit-d94195f2-verification-2026-12-17.md;
    tests/webui/test_webui_load_error_log.py and
    tests/webui/test_webui_session_archive.py (styles).
  knowledge_references:
    - "dev/change/change-dc05ba17-log-url-ids-archived-read-only.md (rational.requirements FR-01 to FR-05 are normative)"
    - "dev/issue/issue-dc05ba17-log-url-ids-archived-read-only.md"
    - "CLAUDE.md"
  constraints:
    - "Execution environment: Claude Code cloud (Linux container, repository clone). No network other than package installation."
    - "Files: only those in deliverable.files. No governance, template, checker or README change."
    - "Existing tests: no existing assertion changes. Any conflict: stop."
    - "Front end: no inline style, inline script, external library or innerHTML; text through textContent."
    - "Docstrings and comments of changed code name change-dc05ba17 and the FR id; each changed file's module docstring or header comment gains a change-dc05ba17 paragraph."
    - "Record observations in report §6.0, one line each."
    - "Git (CLAUDE.md §4.0): work on your session branch from origin/main; record the starting commit; commit and push the branch; do not merge into main, open a pull request, force-push or rewrite history."
    - "Stop condition: on a conflict with existing code or tests not covered above, or a needed file outside the scope, record it in report §5.0 and §6.0 and stop."
    - "Stop condition: if the baseline suite has failures, do not fix them; record them and judge the final run against the baseline."

specification:
  description: "FR-01 to FR-05 as written in change-dc05ba17, with the precisions below."
  requirements:
    functional:
      - "FR-01 _log_url: keep the netloc branch. When parts.netloc is empty: s = url.split('#', 1)[0].split('?', 1)[0]; head, sep, tail = s.partition('/'); return head.rsplit('@', 1)[-1] + sep + tail. Examples: 'user:s3cret@127.0.0.1/admin/api/models' -> '127.0.0.1/admin/api/models'; 'omlx.local/v1?token=s3cret' -> 'omlx.local/v1'. A URL with a scheme but no '//' (urlsplit scheme 'user', path 's3cret@…') takes the same branch on the whole string."
      - "FR-02 sessions.py: ID_PATTERN = re.compile(r\"^(project|item-[0-9a-f]{8}|new-[0-9a-f]{8})\\Z\"); UUID_PATTERN = re.compile(r\"^[0-9a-f]{8}\\Z\")."
      - "FR-03 runner.py: a helper _check_writable(entry) raising RequestError(409, 'The session is archived; restore it first') when entry.get('archived') is True. Called in _begin after _check_idle, in _act after _check_idle (the entry it reads), and in settings after _check_idle. Every request routed through _begin or _act is thereby covered; list in the report which public methods that is. archive() and remove() do not call it."
      - "FR-04 chat.js: archived = Boolean(state.view && state.view.session && state.view.session.archived). syncSend: Send, the text area, the model picker and the profile picker are disabled while archived (in addition to the existing conditions; the text area is not disabled otherwise). renderNotices: 'This session is archived. Restore it to continue.' first when archived. Message actions (Edit, Delete, Copy stays, Regenerate), proposal card actions and review card actions are not drawn while archived, by extending the existing 'no action while a reply runs' condition. The view's drawn-data comparison must include the archived flag so Restore redraws."
      - "FR-05 design-7d400678 v1.21: §8.0 append to the change-d94195f2 paragraph: ' An archived session is shown read-only: the composer, the pickers and the message and card actions are disabled until it is restored (change-dc05ba17).' §9.1 append to the bullet that starts 'A `delete` event hides events': ' Requests that write to an archived session are refused with 409 (change-dc05ba17).' Version History row '| 1.21 | 2026-12-17 | §8.0, §9.1 archived sessions read-only (change-dc05ba17; audit-d94195f2 O-03) |'; Status line '(v1.16 to v1.21)'. No other design text."
    technical:
      language: "Python; JavaScript (ES modules); Markdown"
      version: "Python 3.11+"
      standards: ["Existing style of ai/core/src, ai/webui/src/chat and ai/webui/static"]

design:
  architecture: "No new module; one helper function body, two patterns, one runner helper and its three call sites, composer state in chat.js."
  components:
    - name: "_log_url"
      type: "Python function (ai/core/src/providers.py)"
      purpose: "Credential-free URL for log lines, for every base_url form (FR-01)"
      interface:
        inputs: [{ name: "url", type: "str", description: "the query URL" }]
        outputs: { type: "str", description: "host[:port]/path without userinfo, query and fragment" }
      logic: ["netloc branch unchanged", "no netloc: strip query and fragment; keep text after the last '@' before the first '/'"]
    - name: "ChatService._check_writable"
      type: "Python method (ai/webui/src/chat/runner.py)"
      purpose: "409 for a write to an archived session (FR-03)"
      interface:
        inputs: [{ name: "entry", type: "dict", description: "the session's index entry" }]
        outputs: { type: "None", description: "raises RequestError 409 when archived" }
      logic: ["entry.get('archived') is True -> RequestError(409, 'The session is archived; restore it first')"]
  dependencies:
    internal: ["providers", "chat.sessions", "chat.runner", "chat.js"]
    external: []

testing:
  unit_tests:
    - { scenario: "Q1 (FR-01): _log_url for 'user:s3cret@127.0.0.1/v1/models/m1', 'omlx.local/v1?token=s3cret#f', 'user:s3cret@omlx.local/admin/api/models?model_id=m1', 'http://user:s3cret@127.0.0.1:9/v1?token=s3cret'", expected: "'127.0.0.1/v1/models/m1', 'omlx.local/v1', 'omlx.local/admin/api/models', 'http://127.0.0.1:9/v1'" }
    - { scenario: "Q2 (FR-01): both live queries with base_url 'user:s3cret@127.0.0.1/v1' and 'omlx.local/v1?token=s3cret', DEBUG capture", expected: "no record at any level holds 's3cret', 'token=' or 'user:'" }
    - { scenario: "Q3 (FR-02): valid_id and UUID_PATTERN with 'project\\n', 'new-0000abcd\\n', '0000abcd\\n'", expected: "all False; the same ids without the newline True" }
    - { scenario: "Q4 (FR-03): an archived session: POST message, regenerate, delete, edit, settings, proposal accept and reject through the routes", expected: "409 with the FR-03 message; nothing appended to the session file" }
    - { scenario: "Q5 (FR-03): after restore, POST message", expected: "accepted (reply starts with a stub provider)" }
    - { scenario: "Q6 (FR-04): static check of chat.js", expected: "the archived condition in syncSend for Send, the text area and both pickers; the notice text; the action condition includes archived; no innerHTML" }
  edge_cases:
    - "Restore from the header of an open archived session enables the composer without reopening the session."
  validation:
    - "Baseline before any edit: python3 -m pytest tests/engine tests/webui tests/core -q; python3 ai/engine/src/linter.py dev and python3 ai/engine/src/protocol_checker.py dev; record counts."
    - "After the change: the same commands; no new failures; Q1 to Q6 pass; both checkers 0 errors."
    - "Mutations (not committed), full offline suite, each in its own copy: (M1) the no-netloc branch of _log_url removed: Q1 or Q2 fails. (M2) the '@' cut removed: Q1 fails. (M3) ID_PATTERN back to '$': Q3 fails. (M4) UUID_PATTERN back to '$': Q3 fails. (M5) _check_writable not called in _begin: Q4 fails. (M6) not called in _act: Q4 fails. (M7) not called in settings: Q4 fails. (M8) the archived condition removed from syncSend: Q6 fails. Record results."
    - "Smoke (headless Chromium, as report-d94195f2 §3.4): (S1) archive a session, open it from the Archived list: composer, Send and pickers disabled, the notice shown, no message actions. (S2) Restore: all enabled; a message is sent and answered. Record results in report §3.0."

deliverable:
  format_requirements:
    - "Save generated code directly to specified paths"
    - "Execute the full pytest suite on completion; report pass/fail summary"
    - "Setup if needed: pip install -r ai/engine/requirements.txt -r ai/webui/requirements.txt pytest (pip may need --break-system-packages)"
    - "Close this prompt with git mv dev/prompt/prompt-dc05ba17-log-url-ids-archived-read-only.md dev/prompt/closed/; leave the issue and change documents active"
    - "Commits: fix(core) for FR-01, fix(webui) for FR-02 to FR-04, test(webui) for tests, docs(dev) for the design text, docs(dev) for the report and prompt move"
  files:
    - { path: "ai/core/src/providers.py", content: "modified (FR-01)" }
    - { path: "ai/webui/src/chat/sessions.py", content: "modified (FR-02)" }
    - { path: "ai/webui/src/chat/runner.py", content: "modified (FR-03)" }
    - { path: "ai/webui/static/chat.js", content: "modified (FR-04)" }
    - { path: "dev/design/design-7d400678-web-gui.md", content: "modified (FR-05 only)" }
    - { path: "tests/webui/test_webui_hardening_archived.py", content: "new (Q1 to Q6)" }
    - path: "dev/reports/report-dc05ba17-log-url-ids-archived-read-only.md"
      content: >
        New report in the README.md layout (title, Created line, Table of
        Contents, numbered sections, '---' separators, Return to Table of
        Contents links, Version History, copyright line). Sections: 1.0
        Summary; 2.0 Files changed; 3.0 Test results (baseline and final
        counts, Q1 to Q6, M1 to M8, smoke S1 and S2); 4.0 Governance checks;
        5.0 Deviations; 6.0 Observations; 7.0 Session branch, starting commit
        and all commit hashes. Version History row 1.0. Complete in one
        commit: no placeholders.

success_criteria:
  - "FR-01 to FR-05 met; Q1 to Q6 pass; M1 to M8 each fail their tests; smoke S1 and S2 pass"
  - "Full suite: no failures beyond the baseline; both checkers 0 errors on dev/"
  - "git diff against main touches only the files in deliverable.files and the prompt move"
  - "Commits pushed to the session branch, not merged; report §7.0 lists the branch, starting commit and all hashes"

notes: "The planner reviews the branch; the operator merges per CLAUDE.md §4.0; a verification audit follows; the change is included in the combined live check of change-fede76db, change-e7d4d183 and change-d94195f2."
```

Copyright (c) 2026 William Watson. MIT License.
