Created: 2026 October 01

# Engine Generalisation Design (Phase 2)

**UUID:** `14e05e35`
**Status:** Approved 2026-10-01. Implemented (steps 1–7, design §13.0); Phase 2 closed 2026-10-01. DI-04 and DI-05 remain open; DI-03 and DI-06 accepted.
**Requirements:** `dev/requirements/requirements-14e05e35-engine-generalisation.md` v1.0
**Baseline:** `dev/design/design-ael-orchestrator.md` v0.6. This document describes changes only; everything not mentioned here is unchanged.

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Architecture](#20-architecture)
- [3.0 Configuration](#30-configuration)
- [4.0 Providers](#40-providers)
- [5.0 Manifest](#50-manifest)
- [6.0 Gates and Stage Flow](#60-gates-and-stage-flow)
- [7.0 Write Scope](#70-write-scope)
- [8.0 Stage Tracking and Approvals](#80-stage-tracking-and-approvals)
- [9.0 engine-mcp](#90-engine-mcp)
- [10.0 Terminology Migration](#100-terminology-migration)
- [11.0 Error Handling](#110-error-handling)
- [12.0 Testing](#120-testing)
- [13.0 Implementation Plan](#130-implementation-plan)
- [14.0 Open Issues](#140-open-issues)
- [15.0 Requirements Traceability](#150-requirements-traceability)
- [References](#references)
- [Version History](#version-history)

---

## 1.0 Purpose

This document designs the Phase 2 requirements (14e05e35): a manifest-driven engine with a provider interface, declared gates, a write scope, stage tracking with operator approvals, a refactored engine-mcp and the agent-role terminology.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Architecture

### 2.1 Module Structure

New modules sit beside `orchestrator.py`. `orchestrator.py` keeps loop control and is changed only to call them.

```
ai/engine/
├── src/
│   ├── orchestrator.py   loop control, entry point (changed: wiring only)
│   ├── providers.py      NEW  Provider interface; OpenAICompatProvider, AnthropicProvider
│   ├── manifest.py       NEW  load and validate manifest.yaml
│   ├── gates.py          NEW  syntax, command and reviewer gates (moved from orchestrator.py)
│   ├── scope.py          NEW  write-tool classification and write scope (moved from orchestrator.py)
│   ├── stages.py         NEW  work-item stage derivation, approvals, pre-run check
│   ├── approve.py        NEW  operator command: record and commit an approval
│   ├── mcp_client.py     unchanged
│   └── parser.py         unchanged; called only by OpenAICompatProvider
├── mcp/server.py         engine-mcp (refactored in place, §9.0)
└── requirements.txt      adds anthropic
ai/governance/software-engineering/
├── manifest.yaml         NEW
└── recipes/              audit-work.yaml, audit-review.yaml (moved from ai/engine/recipes/)
bin/migrate-terms.py      NEW  framework repository only (§10.0)
```

### 2.2 Run Sequence

1. Load `ai/config.yaml` and the installed model's `manifest.yaml`; validate both (§11.0).
2. Resolve the role bindings and build one provider per role (§4.0).
3. If the task is a T03 prompt file, derive its work item's stage and run the pre-run check (§8.0).
4. Run the loop as today. Model calls go through `Provider.complete()`; write tools go through `scope.check()`; gates run from the manifest.
5. On SHIP, record that operator approval is awaited. On BLOCKED, add the return stage to `BLOCKED.md`.

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Configuration

New blocks in `ai/config.yaml`:

```yaml
providers:
  omlx:
    kind: omlx                       # OpenAI-compatible plus live context query and readiness polling
    base_url: "http://127.0.0.1:8000/v1"
    api_key: "local"
  mistral:
    kind: openai_compatible
    base_url: "https://api.mistral.ai/v1"
    api_key_env: MISTRAL_API_KEY
  anthropic:
    kind: anthropic
    api_key_env: ANTHROPIC_API_KEY
    max_tokens: 8192                 # the Anthropic API requires max_tokens
    strict_tools: true

roles:
  worker:   { provider: omlx, model: "mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit" }
  reviewer: { provider: omlx, model: "Magistral-Small-2509-MLX-8bit" }

gates:
  python: null                       # interpreter for {python}; null = the engine's own interpreter
  pytest:
    command: "{python} -m pytest -q {targets}"
    timeout_seconds: 300
```

| Rule | Behaviour |
|---|---|
| Keys | `api_key_env` names an environment variable. `api_key_keychain` names a Keychain service in the user's Keychain search list (normally the login Keychain), read with `/usr/bin/security find-generic-password -s <service> -w` (macOS only, 10 s timeout). Order: `api_key_env` when configured and set, then `api_key_keychain` when configured; each source is read only when configured. The source label (`env:<VAR>` or `keychain:<service>`) is logged at INFO, never the key (change-7d953510). Bindings are resolved before the run log exists; records emitted on the `engine` logger during resolution are held in memory and written to the run log once it is created, and a run that stops before then writes no log (change-7d953510 iteration 4). A literal `api_key` is accepted only for `kind: omlx` or a provider whose `base_url` is on this machine (no secret; change-43091424). |
| Legacy | Without `roles:`, both roles use a provider built from the `omlx:` block; worker model = `omlx.worker_model` or `omlx.default_model`; reviewer model = `omlx.reviewer_model` or `omlx.default_model` (FR-04-08). |
| CLI | `--worker-model`, `--reviewer-model` and `--model` override the model within the role's provider. |
| Model IDs | Roles use pinned model IDs, not `-latest` aliases, so runs are reproducible. Devstral is not available on the Mistral API (deprecated); a tested Mistral API model is `mistral-medium-2604` (`dev/reports/report-14e05e35-mistral-api-hypothesis.md`). Model choice per role is an operator decision. |
| Gates | `gates.<name>` overrides the command gate of that name declared in the manifest (FR-03-03). |
| Timeouts | `request_timeout_seconds` per provider (default 300 s, also accepted in the legacy `omlx:` block) bounds each model request. The SDK's own retries are off, so the engine's bounded retry (3 attempts) is the only retry. `loop.mcp_timeout_seconds` (default 120 s) bounds each MCP request (initialize, list_tools, call_tool). Both must be positive numbers of at most 86400 s (one day); an invalid value, including NaN, infinity, a larger value or one that cannot be converted to a float, stops the run before any state is written (change-711a57d5; change-5e8aea4f; change-b8c75bac). |

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Providers

### 4.1 Interface

```python
@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict

@dataclass
class Completion:
    text: str
    tool_calls: list[ToolCall]
    finish_reason: str            # "stop", "tool_calls", "length"
    usage: dict | None            # input/output tokens where reported
    reasoning_content: str | None # reasoning text where the provider returns it
    native: list[dict] | None     # original content of a reply that came as a list of chunks

class Provider(Protocol):
    async def complete(self, model: str, messages: list[dict],
                       tools: list[dict] | None,
                       max_tokens: int | None = None) -> Completion: ...
    async def await_ready(self, model: str, timeout: float = 60.0,
                          interval: float = 2.0,
                          echo: Callable[[str], None] = ...) -> None: ...
    def live_context_window(self, model: str) -> int | None: ...
    def redact(self, text: str) -> str: ...
```

The interface is stated as built in `providers.py` (change-541f5c58; audit-caab2052 L-19). `await_ready` polls every `interval` seconds, reports progress through `echo`, returns when the provider is ready, raises `TimeoutError` when the endpoint is not reachable within `timeout`, and raises `ProviderError` when the endpoint answers but the model is not available (for `omlx` an unlisted model is accepted). `live_context_window` is the provider's live query for tier 1 of the context-window chain (§4.2; change-0ba10345); it returns `None` where the provider has none. `redact` replaces the provider's key in error text (change-5e8aea4f). `Completion` also carries `reasoning_content: str | None`.

`Completion.text` is always a string. `native` holds the original content as a list of JSON-serialisable chunks when the reply's content was a list, else `None` (change-c174aa0a). It is `None` as well when nothing remains of the list (`[]`, or empty text chunks without other keys) or when the content cannot be written as JSON; the next request then carries the text. `run_phase` puts it into the assistant message of the phase's history, so the next call returns the content to the model that produced it; the terminal output, the log, `work-summary.txt` and the marker checks use the text. The token estimate counts the text and the thinking of such a list. `AnthropicProvider` leaves `native` at `None`.

The engine's message history stays in the current OpenAI chat format. Each provider converts at its boundary, so the loop does not branch on provider (NFR-03).

### 4.2 OpenAICompatProvider (kinds `omlx`, `openai_compatible`)

- Wraps the existing `AsyncOpenAI` call and retry logic.
- Moves the plain-text tool-call fallback (`parser.parse_tool_calls`) out of `run_phase` into the provider.
- Converts message content with one function, `content_parts()` (change-c174aa0a): a string is text; in a list a chunk of type `text` is text and one of type `thinking` is reasoning (`reasoning_content`). A chunk of another type is left out of both and logged by its type only. Plain-text tool calls are parsed from the text only. For `native`, adjacent text chunks and adjacent thinking chunks are joined, and other chunks are kept unchanged at their place.
- Generates missing tool call IDs with one helper: 9 characters from `[A-Za-z0-9]` (FR-04-09).
- A response without `choices` raises `ProviderError` inside the existing bounded retry, so it is retried and ends BLOCKED instead of crashing (closes backlog §3.0-5; amended in change-53c6f252).
- `kind: omlx` keeps the live context-window query and readiness polling (FR-AEL-008, FR-AEL-009). For `openai_compatible`, readiness is a successful `models.list()` containing the model; its live context window is the `max_context_length` of `GET <base_url>/models/<model>` (change-0ba10345).
- Context-window chain for every role (change-0ba10345; operator decision 2026-12-16: the provider is authoritative): tier 1 the provider's live value (`omlx`: `settings.max_context_window` of the oMLX admin API, set by the operator in oMLX; oMLX's `model_context_length` is not used; `openai_compatible`: `max_context_length` of the Models API); tier 2 the per-model entry `context.model_context_windows`; tier 3 the global `context.context_window`; tier 4 the conservative default of 32,768 tokens (operator decision 2026-12-16), so budget tracking is always on.

### 4.3 AnthropicProvider (kind `anthropic`)

| Aspect | Conversion |
|---|---|
| System prompt | `system` messages become the `system` parameter (text blocks). |
| Tools | `{name, description, input_schema}`; `strict: true` when `strict_tools` is true [1]. |
| Assistant tool calls | `tool_calls` become `tool_use` content blocks. |
| Tool results | Consecutive `tool` messages merge into one `user` message of `tool_result` blocks. |
| Caching | `cache_control: {type: "ephemeral"}` on the last system block and the last tool definition, so the static prefix is cached (FR-04-04). |
| Readiness | `models.retrieve(model)` succeeds. With an optional `base_url` (an Anthropic-compatible local endpoint such as oMLX), the model list must answer and an unlisted model is accepted (change-43091424). |
| Context window | No live value; configuration tiers 2 and 3 (§4.2). |

Worker and reviewer phases keep separate message histories, so tool call IDs never cross providers.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Manifest

### 5.1 Schema

| Key | Content |
|---|---|
| `model` | `name`, `version` |
| `workspace_folders` | Folders under `ai/workspace/`, each with an optional `closed/` subfolder |
| `writable_paths` | Paths the worker may always write (prefixes), e.g. `tests/` (FR-01-07) |
| `run_types` | Name → `{worker: <recipe>, reviewer: <recipe>}`; recipe paths relative to the model folder or `ai/engine/recipes/` |
| `gates` | Command gate definitions: name → `{command, timeout_seconds}` (§6.0) |
| `stages` | Ordered list; each: `id`, `owner` (`planner`, `loop`, `human`), `evidence`, `approval` (bool), `gates` (list), `on_blocked` (stage id) |
| `paths` | Name → ordered list of stage ids; `detect` names the evidence that selects the path |

`evidence` is `{folder, prefix, status_field, complete_statuses}`; a document matches when it is named `<prefix>-<uuid>-*.md` in `<folder>/` or `<folder>/closed/`.

### 5.2 SE Manifest (outline)

```yaml
model: { name: software-engineering, version: "<governance.md version>" }
writable_paths: ["tests/"]
run_types:
  loop:  { worker: loop-work.yaml,  reviewer: loop-review.yaml }
  audit: { worker: recipes/audit-work.yaml, reviewer: recipes/audit-review.yaml }
gates:
  pytest: { command: "{python} -m pytest -q {targets}", timeout_seconds: 300 }
stages:
  - { id: issue,  owner: planner, evidence: { folder: issues, prefix: issue,  status_field: issue_info.status,  complete_statuses: [open, investigating, resolved, verified, closed] } }
  - { id: change, owner: planner, approval: true, evidence: { folder: change, prefix: change, status_field: change_info.status, complete_statuses: [approved, implemented, verified] } }
  - { id: prompt, owner: planner, approval: true, evidence: { folder: prompt, prefix: prompt } }
  - { id: implement, owner: loop, gates: [syntax, pytest, reviewer], on_blocked: prompt }
  - { id: accept, owner: human, approval: true }
paths:
  full:            { detect: issue,  stages: [issue, change, prompt, implement, accept] }
  change_sourced:  { detect: change, stages: [change, prompt, implement, accept] }
  design_sourced:  { detect: prompt, stages: [prompt, implement, accept] }
```

The trivial exemption (P04.12) creates no documents and is not tracked; the git commit remains its record. Status values and folder names are taken from the templates at implementation time.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Gates and Stage Flow

| Gate | Type | Behaviour |
|---|---|---|
| `syntax` | Built-in | `py_compile` of the `.py` files named in `work-summary.txt` that lie inside the project; a path outside it is skipped with a warning. Bytecode goes to a temporary directory removed after each compile, never beside the file. A FAIL overrides SHIP (FR-03-04 v1.8; change-a5bd4fe1). The edit-failure and post-write checks in `run_phase` and the preflight criterion check compile the same way; the preflight check marks a path outside the project `UNCHECKED (outside the project)`. |
| `pytest` (any declared command gate) | Command exit code | Command from the manifest, overridden by `gates.<name>` in config. Placeholders: `{python}`, `{targets}` (current deliverable-to-test mapping), `{project_root}`. Exit 0 = PASS, non-zero = FAIL, not runnable = UNCHECKED. FAIL overrides SHIP, as today (FR-03-04). UNCHECKED ends the run BLOCKED, naming the gate, before the review phase. A gate with nothing to check (no targets, no command) is SKIPPED: not applicable, listed in `awaiting-approval.md` (FR-03-02 v1.3; change-82dbf16a). Provider key variables (`api_key_env`) are removed from the gate environment. A key in the Keychain (`api_key_keychain`) has no such protection: gate code can read it through `/usr/bin/security` with the operator's permissions, an instance of DI-06 (audit-7d953510 M-01, accepted). When it has a target and `tests/` exists, the pytest gate also runs a collection-only pass, `pytest --collect-only -q tests`, with the gate's interpreter, timeout and environment (a custom command does not apply, so that interpreter, `gates.python` or the engine's, must provide pytest and the project's dependencies); exit 0 or 5 (no tests) passes. The gate status is the worse of the two steps, and the block shows both (change-a5bd4fe1). |
| `reviewer` | Reviewer verdict | SHIP or REVISE from the reviewer's final response only. `review-result.txt` is not read (change-82dbf16a iteration 2, follow-up F-01). After the gates and before the review phase the engine clears `review-result.txt`, `review-feedback.txt`, `.complete` and `awaiting-approval.md`, so files written by gate processes do not survive into the verdict or the status (iteration 3, F2-03, F2-04). The clear runs before the UNCHECKED check, so this also holds when a gate cannot run (iteration 4, F3-01). Symlinks and directories are removed as well; an entry that cannot be removed ends the run BLOCKED naming it; `engine_status` reports `shipped` only for a regular `.complete` (iteration 5, F4-01). |
| Human approval | Approval | Never passed by the engine (FR-03-05). Checked before a run (§8.0); after SHIP the engine writes `awaiting-approval.md` to the state directory naming the work item and stage. |

Each gate result is logged as `gate=<name> type=<type> result=<PASS|FAIL|UNCHECKED|SKIPPED>` per iteration (FR-03-06).

On BLOCKED the engine appends `Return to stage: <on_blocked>` to `BLOCKED.md` when the task belongs to a tracked work item, in loop and worker mode (FR-02-03; change-82dbf16a).

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Write Scope

`scope.py` owns `WRITE_TOOLS`, the path-key tables and path extraction, moved from `orchestrator.py`. The loop and the scope check import them from there (FR-05-02). Classification is fail-closed: a tool is read-only only when its name starts with a read-only prefix (`read`, `list`, `grep`, `search`, `stat`, `get_file_info`, `find`, `head`, `tail`, `cat`, `diff`, `count`) and contains no write verb; every other tool, including an unrecognised one, is a write tool. Write verbs are matched in any letter case: `replace`, `write`, `edit`, `create`, `delete`, `remove`, `move`, `rename`, `patch`, `mkdir`, `append`, `copy`, `truncate`, `save`, `update`, `upload`, `set`, `put`, `insert` (change-b8c75bac). Verbs match anywhere in the name, not as whole words, so a read tool such as `list_datasets` or `read_output` is classified as a write tool; this fail-closed effect is accepted (audit-b8c75bac F-01). The class decides the scope check, deliverable tracking and the tools offered to the reviewer (change-a5bd4fe1).

| Task | Allowed write targets |
|---|---|
| T03 prompt file | `deliverable.files[].path`, the manifest's `writable_paths` and the state directory (FR-05-01) |
| Free-text task (CLI only) | The project root, as today (NFR-02) |

A rejected call returns a tool error to the worker: `write outside the declared scope: <path>; allowed: <list>`. It is logged with tool, path and reason (FR-05-04). Paths are resolved (symlinks included) before matching; `writable_paths` match as prefixes, deliverables match exactly. A write call with no recognised path argument is rejected (change-82dbf16a), and so is a write path that cannot be resolved (change-a5bd4fe1).

The worker never writes the engine signal files in the state directory (`review-result.txt`, `review-feedback.txt`, `.complete`, `.timeout`, `awaiting-approval.md`, `mcp-run.json`, `iteration.txt`, `task.md`, `context-budget.md`, `run.json`), whatever the task, nor a directory that holds one (tools such as `replace_text` rewrite under a directory); names are compared case-insensitively. `work-summary.txt`, `work-complete.txt` and `BLOCKED.md` stay writable. Only tools offered to a phase are dispatched, and a review phase dispatches no write tool (change-82dbf16a).

Before the review phase the engine injects a `[DELIVERABLES]` block listing each deliverable as an absolute path, so the reviewer does not resolve relative paths against the state directory (FR-05-03). The block merges the worker's reported deliverables with the prompt's declared `deliverable.files` that exist (change-82dbf16a).

[Return to Table of Contents](#table-of-contents)

---

## 8.0 Stage Tracking and Approvals

### 8.1 Derivation

`stages.scan(project_root, manifest)` reads `ai/workspace/` and returns one record per UUID:

| Field | Content |
|---|---|
| `uuid` | Work-item UUID |
| `path` | Path selected by the earliest stage with evidence (`detect`) |
| `documents` | Stage → file, status, active or closed |
| `approvals` | Stages approved in the committed approvals file |
| `current_stage` | First stage on the path whose evidence or approval is incomplete |
| `missing` | Evidence and approvals still required before `current_stage` completes |
| `anomalies` | Status that contradicts location: an active status in `closed/`, or documents of one stage in both the active and the closed folder (FR-08-07). A completed status in an active folder is not detected (backlog, audit-14e05e35 L-11). |

The scan only reads files.

### 8.2 Approvals File

```yaml
# ai/approvals.yaml — written only by ai/engine/src/approve.py
approvals:
  - { uuid: "14e05e35", stage: "prompt", date: "2026-10-01T09:30:00Z",
      blobs: { "prompt/prompt-14e05e35-x.md": "<git blob hash>" } }
```

`python ai/engine/src/approve.py <uuid> <stage>` checks that the stage exists and requires approval, appends the entry, and commits `ai/approvals.yaml` with the message `approve: <uuid> <stage>`. The UUID is a quoted string; an unquoted UUID is skipped. `blobs` records the git blob hash of each evidence document of the stage, keyed by its path relative to `ai/workspace/` (an active and a `closed/` copy are distinct); the last entry for a UUID and stage wins, so running the command again after an edit re-approves (change-82dbf16a).

### 8.3 Protection (requirements OQ-04)

The engine reads approvals with `git show HEAD:./ai/approvals.yaml`, so uncommitted edits do not count; `./` resolves the path from the project directory, so a project in a subdirectory of a repository reads its own file (change-4b0a5592). If `approve.py` cannot add or commit the file, it restores the file and resets its index entry to HEAD. A planner with filesystem access only cannot create a valid approval. A planner with git or shell access could; that limit is recorded, not solved. A project that is not a git repository has no approvals, and tracked loop runs are refused with that reason.

### 8.4 Pre-run Check

For a T03 prompt task, the engine derives the work item and refuses to start when any stage before `implement` lacks evidence or a required approval, or when an approval no longer matches its stage's documents: a document changed, added or removed since approval, or an entry without `blobs`. The message lists what is missing (FR-08-05). Git runs with `--no-optional-locks`, so the check and `work_status` do not write the index (FR-08-06). A task is tracked when it exists and lies at `ai/workspace/` or inside it, as given or as resolved, whatever its name or file type; one that is not the approved prompt is refused by the rules below (change-4b0a5592). Containment is decided by file identity (`os.path.samestat` against `ai/workspace/` for the path and each of its ancestors), so a symlink in `ai/workspace/` that resolves outside it and, on a case-insensitive file system, a path that spells `ai/workspace` in another case are tracked; a task whose resolved path lies outside `ai/workspace/` is refused (change-d4f527e7; audit-4b0a5592 F-01, F-02). The letter-case behaviour is not yet confirmed on macOS; there a differently cased path to the approved prompt is expected to be tracked and then refused, because the document comparison below uses resolved path strings. An evidence document match that is not a regular file (a directory, a FIFO, a dangling symlink) is not listed by the scan and is reported as the warning `<path>: not a regular file; ignored` (change-d4f527e7; audit-4b0a5592 F-04). The CLI and engine-mcp take the work-item UUID only from names starting `prompt-`, so a governance model with another task-stage prefix cannot run tracked tasks (audit-4b0a5592 F-03; design-63c98596 §10.2). A tracked task must itself be one of its work item's active evidence documents of the last stage with evidence before the loop stage, as the scan lists them (SE: `ai/workspace/prompt/prompt-<uuid>-<name>.md`, not `closed/`). The UUID comes from the task name as given; the resolved task path must equal the resolved path of one of that work item's documents. Names are matched in full (iteration 3, F2-01, F2-02). The engine reads the task file once, before the check; the blob hash of those bytes must equal the approved hash of the matched document, and the run uses only those bytes for the task text and the write scope (iteration 4, F3-02). A tracked task whose content was not read is refused (iteration 5, F4-02); otherwise the run is refused with exit 3 (change-82dbf16a iteration 2, follow-up F-02). Free-text CLI tasks are not tracked.

[Return to Table of Contents](#table-of-contents)

---

## 9.0 engine-mcp

Refactored in place in `ai/engine/mcp/server.py`.

| Change | Design |
|---|---|
| Tools | `start_engine`, `engine_status`, `reset_engine` keep their arguments (FR-06-01). New `work_status(project_dir)` returns the §8.1 records as JSON; read-only (FR-08-06). |
| Tracked runs only | `start_engine` in `loop` and `worker` mode accepts only a T03 prompt path under `ai/workspace/`, so a planner cannot bypass the pre-run check with a free-text task (worker mode added in change-793992ae; the pre-run check covers both modes). The task must also pass the §8.4 task file rule, checked by running the project's `stages.py --task-check` before the engine starts (follow-up F-02). |
| State directory | Read from `loop.state_dir` in `ai/config.yaml`, default `ai/state` (FR-06-02). `bin/migrate-layout.sh` warns on any other value. |
| Reaping | The server keeps the `Popen` handle per project and calls `poll()` before the liveness probe; without a handle (server restarted) it calls `os.waitpid(pid, WNOHANG)` and treats `ChildProcessError` as not a child (FR-06-03). |

[Return to Table of Contents](#table-of-contents)

---

## 10.0 Terminology Migration

`bin/migrate-terms.py` runs in the framework repository. It plans by default and applies with `--apply` (FR-07-04).

| Rule | Behaviour |
|---|---|
| Line-prefix forms | `Strategic Domain:` → `Planner:`; `- Tactical Domain:` → `- Worker:`. |
| Table cells and headings | `Strategic Domain` → `Planner`; `Tactical Domain` → `Worker and Reviewer`, or `Worker/Reviewer` before a noun. |
| Other prose | Rewritten by the same rules: `planner`; `worker and reviewer`, or `worker/reviewer` before a noun such as profile or context. Capitalised at a sentence, cell or list start. Anchors follow their headings. |
| Bare forms | `Strategic`/`Tactical` without `Domain` are edited by hand; a test scans for them, allowing the audit mode names and `tactical_brief` (change-82dbf16a). |
| Excluded | `closed/` folders, Version History tables, `dev/` records, template field names such as `tactical_brief` (FR-07-02, FR-07-03). |

Downstream projects receive the changed framework files through `bin/propagate.sh --allow-major` (FR-07-05). Occurrences in project-owned files are reported by the script's `--scan <project>` option, not rewritten.

[Return to Table of Contents](#table-of-contents)

---

## 11.0 Error Handling

| Condition | Behaviour |
|---|---|
| Missing or invalid manifest or configuration | Stop before any model call; message names file and field (NFR-04). For `ai/config.yaml`: a file that cannot be read, invalid YAML, a top level that is not a mapping, a missing `loop` or `loop.state_dir`, a `loop.max_iterations` that is not a positive integer without `--max-iterations`, an invalid timeout, a `max_tokens` that is not a positive integer, or a gate `timeout_seconds` override that is not a positive number gives `configuration error (<file>): <field>: <reason>` and exit 1 before any state is written, in reset mode too for the file and `loop` checks (change-b8c75bac). The same holds for YAML nested too deeply to load (`invalid YAML: nesting too deep`), for a `context.model_context_windows` that is neither null nor a mapping, and for an entry of it that is not a positive integer; a null `model_context_windows` is treated as empty (change-bae631c7). A null `context:` or `execution:` block is read as empty; any other value that is not a mapping is refused (`<key>: must be a mapping`); an unquoted value that YAML cannot convert, such as the date `2026-11-31`, is invalid YAML (change-f68d51c2). |
| Missing API key environment variable | Stop at startup naming the variable; the value is never logged (NFR-05). |
| Keychain lookup fails (not macOS, `security` missing, non-zero exit, timeout, output not valid text, empty item) | Stop at startup naming the provider and service; the message holds the exit code at most, never the command output (NFR-05; change-7d953510). |
| Provider not ready within the readiness timeout | `BLOCKED.md`, as today. |
| Anthropic rejects a tool schema under strict mode | Stop at the first call with the API message; the operator sets `strict_tools: false`. |
| Pre-run check fails | No run; exit code 3; message lists missing evidence and approvals. |
| Rejected write | Tool error to the worker; run continues. |
| Call to a tool not recognised as read-only | Checked as a write: outside the scope, or without a recognised path argument, it is a tool error; not offered to the reviewer (change-a5bd4fe1). |
| Write path that cannot be resolved (for example one containing NUL) | Tool error `write refused: path '<path>' cannot be resolved`; run continues (change-a5bd4fe1). |
| Syntax gate FAIL with a reviewer SHIP | SHIP overridden; feedback `Syntax gate failed.` followed by the gate block (change-a5bd4fe1). |
| Collection-only pass cannot run | pytest gate UNCHECKED; the run ends BLOCKED naming the gate (change-a5bd4fe1). |
| Tool call whose arguments are not a JSON object | Tool error to the worker; run continues. Such calls count as MCP errors, so with the default `loop.mcp_error_threshold` of 3 the run ends BLOCKED at the third consecutive one, before the repeated-identical-call limit of 4 (change-711a57d5). |
| Model request times out or fails with a retryable error | Up to 3 attempts with backoff, then `BLOCKED.md` (change-711a57d5). |
| Model request fails with HTTP 400, 401, 403 or 404 | Not retried; `BLOCKED.md` names the status (change-711a57d5; audit-14e05e35 L-09; 404 added by change-86c958dd). |
| MCP request exceeds `loop.mcp_timeout_seconds` | Tool error to the worker, or the server is skipped at connection; run continues (change-711a57d5). |
| Read call whose `path` is not a string or whose `paths` is not a list | Dispatched as usual; read tracking ignores the value; run continues (change-5e8aea4f). |
| Write call in an audit run whose path or content is not a string | The `audit-report.md` check ignores non-string paths and treats non-string content as empty; it never raises (change-b8c75bac). |
| Compile at the edit-failure or post-write check raises (other than a timeout) | Warning logged; the file is not checked; run continues. The edit-failure check runs only for a dispatched call (change-b8c75bac). |
| Closing the MCP client raises (for example a late answer after a timeout) | Warning printed; the run's exit status is unchanged (change-5e8aea4f). |
| A state file or `ai/approvals.yaml` is read while it is rewritten | The reader sees the previous or the new content: state files and `ai/approvals.yaml` are written to a temporary file and moved into place (change-d4f527e7; audit-caab2052 L-10). The temporary file is created exclusively with a random name (`tempfile.mkstemp`) in the target's directory, so an entry planted at a temporary name is never followed; an existing regular file keeps its permission bits, a new file gets 0666 masked by the umask (change-f68d51c2; audit-d4f527e7 F-01). |
| An audit archive for the work item exists | The new archive is written as `audit-<uuid>-index-<n>.md` and `audit-<uuid>-report-<n>.md` with the smallest free `n` from 2; a warning is logged; nothing is overwritten (change-d4f527e7; audit-caab2052 L-14). |
| An MCP server fails to connect, or two servers offer a tool of the same name | Warning on the console and in the engine log; the run continues without that server, or with the tool of the server connected last (change-bae631c7; audit-caab2052 L-13). |
| Run record (`run.json`) cannot be built or written at start or end | Warning `run record not written` logged; the run continues and its exit code is unchanged (change-b8a6c445; change-86c958dd). |
| Run ends with an exception after the run record was started | The end record has `rc` null and `error` naming the exception type; the exception propagates (change-86c958dd). |
| Provider error text on the completion or readiness path | A key from `api_key_env` or `api_key_keychain` is replaced by `API-KEY-REDACTED` before the text is logged, printed, written to `BLOCKED.md` or raised. Literal keys (kind `omlx` or a local `base_url`) are not secrets and are not replaced (NFR-05; change-5e8aea4f). |

[Return to Table of Contents](#table-of-contents)

---

## 12.0 Testing

| Area | Tests | Verification |
|---|---|---|
| Manifest | Valid and invalid fixtures; named-field errors | V-01 |
| Providers | Message conversion both ways; ID format; stub HTTP servers for both kinds | V-03 |
| Gates | Command gate placeholders and outcomes; syntax gate results as before Phase 2 (V-02). Since change-a5bd4fe1: a syntax FAIL overrides SHIP and paths outside the project are skipped (`tests/engine/test_scope_gate_hardening.py`) | V-02 (live) |
| Scope | Deliverable, prefix and state-dir writes allowed; others rejected and logged | V-05 |
| Reviewer paths | `[DELIVERABLES]` block holds absolute paths | V-06 |
| Stages | Fixture workspaces for each SE path, closed documents and anomalies | V-10 |
| Pre-run check | Missing approval, uncommitted approval, missing evidence | V-11 |
| engine-mcp | `state_dir` from config; `pid_alive` false after exit; `work_status` writes nothing | V-07, V-12 |
| Terminology | Plan output against a fixture corpus; exclusions honoured | V-08 |

All tests run without network access or a loaded model (NFR-06). Live runs: V-02 and V-04.

[Return to Table of Contents](#table-of-contents)

---

## 13.0 Implementation Plan

Each step has one change record and one prompt (abbreviated records, as for Phase 1, D-14), and ends with the full test suite passing.

| Step | Content | Requirements |
|---|---|---|
| 1 | Providers and role configuration | FR-04 |
| 2 | Manifest, gates and stage flow; SE manifest; audit recipes moved | FR-01, FR-02, FR-03 |
| 3 | Write scope and reviewer deliverables block | FR-05 |
| 4 | Stage tracking, approvals file and `approve.py` | FR-08 |
| 5 | engine-mcp | FR-06 |
| 6 | Terminology migration | FR-07 |
| 7 | Live verification (V-02, V-04) and independent audit (V-14) | All |

[Return to Table of Contents](#table-of-contents)

---

## 14.0 Open Issues

| ID | Issue |
|---|---|
| DI-01 | **Closed 2026-10-01:** tool results sent to the Mistral API need no `name` field; the provider adds none (`dev/reports/report-14e05e35-mistral-api-hypothesis.md` §4.0). |
| DI-02 | **Closed 2026-10-01:** proposal §4.2 and governance P10.6 list `ai/approvals.yaml`; propagate.sh treats it as a project file (change-ee5357ec). |
| DI-03 | A planner with git or shell access can commit an approval (§8.3). Accepted for Phase 2. |
| DI-06 | Command gates run code the worker can write (`tests/` is writable). That code runs with the operator's permissions and can change any file the operator can, including state files, `ai/approvals.yaml` and the engine. The engine removes its own verdict channel (follow-up F-01) but cannot contain gate code. Accepted for Phase 2; operator guidance: treat a SHIP as unreviewed when the cycle changed test infrastructure such as `conftest.py`. This includes reading a provider key from the Keychain through `/usr/bin/security`; scrubbing `api_key_env` from the gate environment does not prevent that when the key is also stored in the Keychain (audit-7d953510 M-01, accepted 2026-10-14). |
| DI-04 | Mistral Pro subscription for the `mistral` provider. **Partially confirmed 2026-10-01** (`dev/reports/report-14e05e35-mistral-api-hypothesis.md` §5.0): a standard Studio key in the subscription's workspace works with pay-as-you-go disabled and no payment method; the account shows a $30 monthly included API allowance (the public pricing page states $15). Drawdown from the allowance is still to be observed after V-04. Guidance: (1) use a Studio key, not the Vibe-scoped key [5]; (2) keep the key in the macOS Keychain and let the engine read it through `api_key_keychain` (change-7d953510); a per-process `MISTRAL_API_KEY` remains an override, never exported globally [6]; (3) free-mode rate limits apply while pay-as-you-go is off and are sufficient for `mistral-medium` (1,000,000 tokens/min); some models allow 0.5 requests/s; (4) a subscription billed through Apple needs a separate payment method in the Mistral Admin Panel for pay-as-you-go. |
| DI-05 | The error returned when the included allowance is exhausted with pay-as-you-go off is not yet known (report O-02). Once recorded, the provider treats it as non-retryable and the run ends BLOCKED naming the provider. |

[Return to Table of Contents](#table-of-contents)

---

## 15.0 Requirements Traceability

| Requirement | Design |
|---|---|
| FR-01 | §5.0 |
| FR-02 | §2.2, §6.0 |
| FR-03 | §3.0, §6.0 |
| FR-04 | §3.0, §4.0 |
| FR-05 | §7.0 |
| FR-06 | §9.0 |
| FR-07 | §10.0 |
| FR-08 | §8.0, §9.0 |
| NFR-01 to NFR-06 | §4.1, §11.0, §12.0 |
| OQ-04 | §8.3 |

[Return to Table of Contents](#table-of-contents)

---

## References

[1] ANTHROPIC, 2026. *OpenAI SDK compatibility* [online]. Available from: https://platform.claude.com/docs/en/cli-sdks-libraries/libraries/openai-sdk [Accessed 30 September 2026].

[2] MISTRAL AI, 2026. *Pricing* [online]. Available from: https://mistral.ai/pricing [Accessed 1 October 2026].

[3] MISTRAL AI, 2026. *Subscriptions* [online]. Available from: https://docs.mistral.ai/admin/billing-usage/subscriptions [Accessed 1 October 2026].

[4] MISTRAL AI, 2026. *Activate Studio and generate an API key* [online]. Available from: https://docs.mistral.ai/getting-started/quickstarts/studio/activate-and-generate-api-key [Accessed 1 October 2026].

[5] MISTRAL AI, 2026. *mistral-vibe issue 515: Cannot use Pro subscription with leanstral* [online]. Available from: https://github.com/mistralai/mistral-vibe/issues/515 [Accessed 1 October 2026].

[6] MISTRAL AI, 2026. *mistral-vibe issue 1055: MISTRAL_API_KEY silently overrides subscription-linked Vibe key* [online]. Available from: https://github.com/mistralai/mistral-vibe/issues/1055 [Accessed 1 October 2026].

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.37 | 2027-01-02 | §4.1 `native` is `None` when nothing remains of the list or it cannot be written as JSON (change-c174aa0a; report-c174aa0a Q-01, Q-05) |
| 1.36 | 2026-12-30 | §4.1 field `native` of `Completion`, its use in `run_phase` and the token estimate; §4.2 conversion of message content (change-c174aa0a) |
| 1.35 | 2026-12-16 | §4.1 to §4.3: provider value first in the context-window chain; live window for `openai_compatible` (change-0ba10345; operator decision 2026-12-16) |
| 1.34 | 2026-11-18 | §11.0: null `context:` and `execution:` blocks, other non-mappings refused, unconvertible YAML scalars; exclusive temporary files for atomic writes (change-f68d51c2) |
| 1.33 | 2026-11-14 | Layout conformance with README.md v4.5: Table of Contents formatted as a bulleted list (dev/task.md work item 7a) |
| 1.32 | 2026-11-14 | §4.1: provider interface as built: `live_context_window`, `await_ready(..., interval, echo) -> None` raising `TimeoutError` or `ProviderError`, `redact`, `Completion.reasoning_content` (change-541f5c58; audit-caab2052 L-19) |
| 1.31 | 2026-11-14 | §8.4: tracking by file identity, a task resolving outside `ai/workspace/` refused, non-regular evidence documents skipped; §11.0: atomic writes, audit archive names (change-d4f527e7) |
| 1.30 | 2026-11-14 | §11.0: deeply nested configuration YAML and `context.model_context_windows` checks; MCP connection failures and duplicate tool names reported in the engine log (change-bae631c7) |
| 1.29 | 2026-11-14 | §12.0 Gates row: "syntax gate unchanged" limited to V-02; tests of change-a5bd4fe1 named (report-0fce4169 F3) |
| 1.28 | 2026-11-07 | §8.4: known limits of tracking and the `prompt-` prefix (audit-4b0a5592 F-01 to F-03). |
| 1.27 | 2026-11-07 | §8.3: approvals read with `HEAD:./ai/approvals.yaml`; `approve.py` restores the file after a failed commit. §8.4: tracking by location whatever the name or file type (change-4b0a5592). |
| 1.26 | 2026-11-06 | §4.2: context-window tiers (per-model entry before the live query); §11.0: HTTP 404 not retried, run record build failure and exception record (change-86c958dd). |
| 1.25 | 2026-11-06 | §7.0: write verbs match as substrings; effect on read tool names accepted (audit-b8c75bac F-01). |
| 1.24 | 2026-11-06 | §7.0: write verbs case-insensitive, list extended; §11.0: configuration errors in `ai/config.yaml`, audit-report check arguments, compile exceptions (change-b8c75bac). |
| 1.23 | 2026-11-06 | §3.0 Timeouts: maximum of 86400 s for `request_timeout_seconds` and `loop.mcp_timeout_seconds` (audit-5e8aea4f F-02; change-b8c75bac). |
| 1.22 | 2026-11-05 | §6.0: compile behaviour of the edit-failure, post-write and preflight checks; collection-pass interpreter requirement (audit-a5bd4fe1 F-03, F-05). |
| 1.21 | 2026-11-05 | §6.0: syntax gate project paths, temporary bytecode cache, FAIL overrides SHIP; pytest collection-only pass. §7.0: fail-closed tool classification, unresolvable paths rejected. §11.0: four rows (change-a5bd4fe1). |
| 1.20 | 2026-11-05 | §7.0: `run.json` added to the engine signal files; §11.0: run-record write failure (change-b8a6c445). |
| 1.19 | 2026-11-05 | §7.0: "the run type's own paths" removed; no requirement or implementation exists (audit-caab2052 OQ-04, operator decision). |
| 1.18 | 2026-11-04 | §3.0 Timeouts: finite values; §11.0 non-string read paths, MCP close errors, API key redaction in error text (change-5e8aea4f). |
| 1.17 | 2026-10-29 | §3.0 Timeouts row; §11.0 malformed tool arguments, model request timeouts, non-retryable client errors, MCP request timeouts (change-711a57d5). |
| 1.16 | 2026-10-15 | §3.0 Keys: binding-time log records reach the run log (change-7d953510 iteration 4). |
| 1.15 | 2026-10-14 | §6.0 gate row and §14.0 DI-06: a Keychain key is readable by gate code (audit-7d953510 M-01, accepted by the operator). |
| 1.14 | 2026-10-14 | §3.0 Keys: Keychain search list wording (audit-7d953510 L-02); §14.0 DI-04 guidance (2) points to `api_key_keychain` (L-06). |
| 1.13 | 2026-10-14 | §11.0: Keychain output that is not valid text is a lookup failure (change-7d953510 iteration 2). |
| 1.12 | 2026-10-14 | §3.0 Keys, §11.0: `api_key_keychain` key source (change-7d953510; FR-04-07 v1.5). |
| 1.11 | 2026-10-01 | Phase 2 closure: status. |
| 1.10 | 2026-10-01 | Fourth follow-up audit (change-82dbf16a iteration 5): §6.0 non-regular state entries removed or BLOCKED, regular `.complete` only for `shipped`; §8.4 tracked task without bytes refused. |
| 1.9 | 2026-10-01 | Third follow-up audit (change-82dbf16a iteration 4): §6.0 clear before the UNCHECKED check; §8.4 task read once and its bytes bound to the approved hash. |
| 1.8 | 2026-10-01 | Second follow-up audit (change-82dbf16a iteration 3): §6.0 signal files cleared after the gates; §8.4 task file must be a scanned document of its work item, full-name matching. |
| 1.7 | 2026-10-01 | Follow-up audit of change-82dbf16a (iteration 2): §6.0 verdict from the final response only; §7.0 directory targets and case-insensitive signal files; §8.2 blob keys relative to ai/workspace/; §8.4 and §9.0 task file rule; §14.0 DI-06 gate code runs with operator permissions. |
| 1.6 | 2026-10-01 | Audit-14e05e35 remediation (change-82dbf16a): §6.0 UNCHECKED blocks, SKIPPED listed, gate environment, verdict source, return stage in worker mode; §7.0 signal files, dispatch allowlist, no-path writes, symlinks, declared deliverables; §8.1 anomaly scope narrowed (L-11); §8.2 quoted UUID and blob hashes; §8.4 content-bound approvals, no optional locks, resolved task path; §10.0 implemented rules (L-04). |
| 1.5 | 2026-10-01 | §3.0, §4.3: optional base_url for the Anthropic provider; literal key for local endpoints (change-43091424). |
| 1.4 | 2026-10-01 | §9.0: worker mode also limited to tracked prompts (change-793992ae). |
| 1.3 | 2026-10-01 | DI-02 closed (change-ee5357ec). |
| 1.2 | 2026-10-01 | §3.0, §5.2: pytest gate timeout 300 s, the historical value (FR-03-04; change-e58fd295). |
| 1.1 | 2026-10-01 | §4.2: a response without choices is retried, not returned as finish_reason error (change-53c6f252). |
| 1.0 | 2026-10-01 | Approved by the operator. DI-04 and DI-05 remain open and do not block implementation. |
| 0.3 | 2026-10-01 | From report-14e05e35 (Mistral API test): DI-01 closed; DI-04 updated (partially confirmed, guidance); DI-05 added (allowance exhaustion error); §3.0 pinned model IDs, Devstral unavailable on the Mistral API. |
| 0.2 | 2026-10-01 | DI-04 added: Mistral Pro subscription for the `mistral` provider; References [2]–[6] added. |
| 0.1 | 2026-10-01 | Initial draft from requirements 14e05e35 v1.0 |

---

Copyright (c) 2026 William Watson. MIT License.
