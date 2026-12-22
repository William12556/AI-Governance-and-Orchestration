Created: 2026 December 3

# Web GUI Plugins

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 plugin.yaml](#20-pluginyaml)
- [3.0 Rules](#30-rules)
- [4.0 Core Plugins](#40-core-plugins)
- [Version History](#version-history)

---

## 1.0 Purpose

A plugin is one screen of the web GUI (`design-7d400678` §11.0). Each plugin is a folder in this folder holding a `plugin.yaml`. The server (`ai/webui/src/plugins.py`) reads every such folder at start, lists the plugin in the screen registry of `GET /api/shell` and registers its routes. The shell loads the screen module when the operator selects the screen in the sidebar.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 plugin.yaml

```yaml
id: tests            # equals the folder name; matches ^[a-z][a-z0-9-]*$
label: Tests         # sidebar label; non-empty string
order: 60            # integer; sidebar position, then id
screen: screen.js    # ES module in the folder exporting render(api)
routes: routes.py    # optional; Python file in the folder defining register(app, ctx)
help: {}             # optional; not used yet
```

`render(api)` receives `api.element` (the context panel), `api.get(path)` and `api.post(path, body)` (JSON; `post` sends the request token), `api.on(eventType, callback)` (live events, such as `state`), `api.open(screenId, params)` (selects another screen and passes `params` to it) and `api.params` (the `params` of `api.open`; undefined when the screen was selected in the sidebar).

`register(app, ctx)` adds routes to `app`, an aiohttp sub-application mounted at `/api/<id>/`. `ctx` provides `project_root`, `ai_dir`, `state_dir()`, `manifest()`, `write_lock` (one `asyncio.Lock` per process), `publish(event_type, data)` and `hub` (the event hub; the services in `ai/webui/src/services/` compare its `generation` to reuse cached results).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Rules

1. `id` equals the folder name and matches `^[a-z][a-z0-9-]*$`; two plugins cannot share an id. The ids `shell` and `events` are reserved for the server's `/api/shell` and `/api/events`.
2. `label` is a non-empty string; `order` is an integer.
3. `screen` names a `.js` file directly in the folder; `routes`, if set, names a `.py` file directly in the folder that defines `register(app, ctx)`.
4. An invalid plugin stops the server start with one line naming the folder and the field.
5. A plugin's routes exist only under `/api/<id>/`; the server's security rules (`design-7d400678` §6.0) apply to them.
6. `GET /plugins/<id>/<file>` serves only `.js` and `.css` files directly in the plugin folder.
7. Front-end code uses no inline script, no inline style attribute and no external URL (Content-Security-Policy).
8. A screen module may export `badge(api)` besides `render(api)`. It returns `null` or `{text, alert, label}` (or a promise of it): the mark shown in the screen's navigation button; `alert` colours it, and `label` becomes part of the button's accessible name. `api` has `get(path)` only. The shell asks all modules at the start, and 500 ms after a `state` or `activity` event or the end of a test run. One round runs at a time, and answers are shared within a round. A module that fails has no badge (change-3a3db5d6 FR-04).

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Core Plugins

| Plugin | Label | Order | Routes | Purpose |
|---|---|---|---|---|
| `dashboard` | Dashboard | 10 | `GET /api/dashboard/`, `GET /api/dashboard/activity`, `GET /api/dashboard/compliance` | Engine, context budget and git cards; Waiting for you; pipeline counts; notices; the recent actions made in the GUI (read-only; change-3a3db5d6 FR-02); the governance linter's findings on open documents (read-only; change-3a3db5d6 FR-09) |
| `items` | Work items | 20 | `GET /api/items/`, `GET /api/items/activity?uuid=`, `GET /api/items/related?uuid=`, `GET /api/items/stages`, `GET /api/items/{uuid}` | Work items table with search, stage filter and Show closed; details panel with stages, documents, anomalies, engine runs, audit reports and test runs; New work item, Planner session and Review and approve open planner sessions (its own routes only read) |
| `docs` | Documents | 30 | `GET /api/docs/`, `GET /api/docs/view?path=`, `GET /api/docs/related?path=` | Governance documents of the manifest's `documents:` kinds with search, kind filter and Show closed; structured view of one document; proposals with Accept, Edit and Reject, Ask planner to revise and Edit directly through the server's `/api/proposals/` and `POST /api/docs/{uuid}/{kind}` (change-b82c3087, change-b93e1a9b) |
| `tasks` | Task register | 40 | `GET /api/tasks/`, `POST /api/tasks/action`, `/add`, `/start`, `/ask` | Rows of `ai/task.md` with the governance model's `task_register` rules: status chips, actions allowed for the status (reason for defer, park and drop), facts set automatically for linked rows; Add row, Ask planner to word it, Start work item (new planner session linked to the row by its first accepted document) (change-af917615 FR-05) |
| `engine` | Engine | 50 | `GET /api/engine/`, `GET /api/engine/runs`, `GET /api/engine/runs/{id}`, `POST /api/engine/start`, `/stop`, `/reset`; SSE `engine.log` | Engine status, start of a loop run for a ready work item with worker and reviewer overrides, Stop (STOP marker, forced after 60 s) and Reset; outcome with Review and accept, Return to stage or the stop record; gate table, live log with filters and run history (change-4ada53af FR-03) |
| `tests` | Tests | 60 | `GET /api/tests/?uuid=`, `GET /api/tests/runs/{id}`, `POST /api/tests/run`, `POST /api/tests/cancel` | Test targets of `webui.test_targets` (built-in `local` target when none); the five testing steps of a work item; runs of a target's prepare, run and collect commands without a shell, streamed as `tests.output`; run records in `<state_dir>/tests/`; planner actions for T04, T05 and failures (change-c33c9452) |
| `audits` | Audits | 70 | `GET /api/audits/`, `GET /api/audits/report?path=`, `POST /api/audits/dispose`, `/issue`, `/task`, `/ask`, `/close`, `/start` | Reports of `ai/workspace/audit/` and `closed/` with findings and dispositions (issue, task, none with a reason) kept in the report; Ask planner, Close audit when every finding has a disposition; ad-hoc audit start through a planner-proposed audit index and `engine_control.start(audit=True)`; autonomy recommendation read-only (change-af917615 FR-08) |
| `logs` | Logs | 80 | `GET /api/logs/`, `GET /api/logs/read?path=&offset=`, `POST /api/logs/collect` | Engine logs and the files of `webui.log_patterns` below `ai/` or the readable paths; filter, Follow, Collect from a test target, Ask planner about the filtered lines (change-c33c9452) |
| `git` | Git | 90 | `GET /api/git/`, `GET /api/git/diff?path=`, `GET /api/git/diff-stat?path=`, `GET /api/git/log`, `GET /api/git/show?hash=`, `POST /api/git/commit`, `/fetch`, `/push`, `/pull-rebase`, `/rebase-continue`, `/rebase-abort` | Changes grouped by work item, diff, commit of selected paths, Draft message with planner, remote ahead and behind, Fetch, Push, a rejected push with Pull (rebase), then push, a stopped rebase with Continue and Abort, history with chips and the diff of a selected commit (change-4ada53af FR-04, change-a0ffeb1d FR-04) |
| `settings` | Settings | 100 | `GET /api/settings/`, `POST /api/settings/`, `GET /api/settings/data`, `POST /api/settings/trace`, `GET /api/settings/release` | One draft of the settings in `ai/config.yaml` over the tabs Roles, Gates, Loop, Access, Testing and Web GUI, validated together and written once with comments kept; provider status; stored chat files with rendering of completed sessions to `ai/workspace/trace/`; release check against a local framework clone; installed screens (change-3da86f31) |
| `help` | Help | 110 | `GET /api/help/`, `GET /api/help/guide?name=` | Guides of `ai/governance/<model>/doc/`, `ai/engine/doc/` and `ai/webui/doc/` rendered as text, search across guides, the Show tips switch, Ask the planner; help texts of the manifest and `help-catalogue.yaml` for the tips and the shell's help button (change-9d647a8e FR-01 to FR-03) |

All use the services in `ai/webui/src/services/` (change-1577d969, change-b82c3087).

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-03 | Initial document (change-12dc7ae4) |
| 1.1 | 2026-12-03 | §2.0 api.open, api.params, ctx.hub; §3.0 reserved ids; §4.0 core plugins (change-1577d969) |
| 1.2 | 2026-12-04 | §4.0 core plugin docs (change-b82c3087) |
| 1.3 | 2026-12-19 | §4.0 core plugins tests and logs (change-c33c9452) |
| 1.4 | 2026-12-19 | §4.0 core plugins engine and git (change-4ada53af FR-09) |
| 1.5 | 2026-12-22 | §4.0 core plugins settings (change-3da86f31 FR-07), tasks and audits (change-af917615) and help (change-9d647a8e) |
| 1.6 | 2026-12-22 | §4.0: rows and routes of all plugins checked against the code; items, docs and git corrected (change-a4efecdd FR-07) |
| 1.7 | 2026-12-22 | badge(api); §4.0: routes for activity, compliance and related documents (change-3a3db5d6 FR-02, FR-04, FR-06, FR-09, after change-a4efecdd) |

---

Copyright (c) 2026 William Watson. MIT License.
