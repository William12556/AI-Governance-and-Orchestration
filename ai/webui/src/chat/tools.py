"""
Read-only tools of the planner chat (design-7d400678 §8.3; requirements
FR-03-10, CON-08, CON-09; change-e534ddb0).

Offered tools:

    MCP       MCPClient.get_openai_tools(readonly=True) of one MCPClient per GUI
              process, built from ai/config.yaml mcp_servers with
              '{PROJECT_ROOT}' substituted in command, args and env values as
              the engine does; connected on first use and closed with the
              application.
    GUI       work_status, read_template, read_guide, assess_approval,
              propose_document.

No write tool is ever offered, and dispatch() refuses at call time every name
that is not in the offered set (CON-09). change-22173e83: propose_document
validates a document proposal (chat/proposals.py) and records it in the
session through the ToolSet's record callable; it writes no project file.
The operator's accept writes the document (services/writer.py). No command is run on behalf of the
model. Results are truncated to MAX_RESULT_CHARS. change-6e97d1c0: assess_approval records the planner's
assessment of an open review of the calling session (chat/reviews.py)
through the ToolSet's assess callable; it never approves (CON-08) and
writes no project file. change-4ada53af (FR-05): propose_commit_message
validates a commit proposal {paths, message} (proposals.validate_commit)
and records it through the same record callable; it runs no git command
and writes nothing (CON-09). The operator's accept commits. change-af917615
(FR-04): propose_task_entry validates a task register row proposal
(proposals.validate_task) and records it through the record callable; the
operator's accept appends the row; propose_dispositions (FR-06) validates
the dispositions of an audit report's findings
(proposals.validate_dispositions); the operator's accept applies them
together; propose_audit_index (FR-07) validates an audit index
(proposals.validate_audit_index); the operator's accept writes it with the
audit task file and starts the audit run. A reply uses at most
MAX_ROUNDS tool rounds (runner.py). When mcp_servers is absent or fails to
connect, only the GUI tools are offered and the failure is reported once.
"""

from __future__ import annotations

import asyncio
import copy
import json
import os
from pathlib import Path
from typing import Any, Callable

from providers import ConfigError, validate_timeout
from services import items as items_service
from services import logs as logs_service

from chat import proposals, reviews

MAX_ROUNDS = 8
MAX_RESULT_CHARS = 20000
DEFAULT_MCP_TIMEOUT = 120.0
PLACEHOLDER = "{PROJECT_ROOT}"
# change-22173e83; change-6e97d1c0: assess_approval directly before propose_document, which stays last
# change-4ada53af (FR-05): propose_commit_message before assess_approval
# change-af917615 (FR-04, FR-06, FR-07): the register and audit proposal tools after propose_commit_message
GUI_TOOL_NAMES = ("work_status", "read_template", "read_guide", "propose_commit_message", "propose_task_entry",
                  "propose_dispositions", "propose_audit_index", "assess_approval", "propose_document")


def truncate(text: str, limit: int = MAX_RESULT_CHARS) -> str:
    if len(text) <= limit:
        return text
    return text[:limit] + f"\n[truncated: {len(text) - limit} of {len(text)} characters omitted]"


def substitute_project_root(servers: dict, project_root: str) -> dict:
    """A copy of mcp_servers with '{PROJECT_ROOT}' replaced in command, args and env values."""
    out = copy.deepcopy(servers)

    def sub(value: Any) -> Any:
        return value.replace(PLACEHOLDER, project_root) if isinstance(value, str) else value

    for definition in out.values():
        if not isinstance(definition, dict):
            continue
        if "command" in definition:
            definition["command"] = sub(definition["command"])
        if isinstance(definition.get("args"), list):
            definition["args"] = [sub(a) for a in definition["args"]]
        if isinstance(definition.get("env"), dict):
            definition["env"] = {k: sub(v) for k, v in definition["env"].items()}
    return out


def _default_mcp_factory(servers: dict, timeout_seconds: float) -> Any:
    from mcp_client import MCPClient  # imported on first use: the mcp package is heavy
    return MCPClient(servers, timeout_seconds=timeout_seconds)


class MCPTools:
    """
    The MCP client of one GUI process. connect() and close() of MCPClient must
    run in one task, so a dedicated owner task connects, waits for shutdown and
    closes; requests only call tools.
    """

    def __init__(self, project_root: str | Path,
                 factory: Callable[[dict, float], Any] = _default_mcp_factory) -> None:
        self.project_root = Path(project_root)
        self.factory = factory
        self.client: Any = None
        self.failure: str | None = None
        self._notice_pending = False
        self._started = False
        self._ready: asyncio.Event | None = None
        self._stop: asyncio.Event | None = None
        self._task: asyncio.Task | None = None

    async def ensure(self, config: dict) -> Any:
        """The connected client, or None (no mcp_servers, or no server connected)."""
        if not self._started:
            self._started = True
            self._ready, self._stop = asyncio.Event(), asyncio.Event()
            servers = config.get("mcp_servers")
            if not servers:
                self._ready.set()
            elif not isinstance(servers, dict):
                self._fail("mcp_servers: must be a mapping")
                self._ready.set()
            else:
                try:
                    timeout = (config.get("loop") or {}).get("mcp_timeout_seconds")
                    timeout = DEFAULT_MCP_TIMEOUT if timeout is None else validate_timeout(
                        timeout, "loop.mcp_timeout_seconds")
                except (ConfigError, AttributeError) as e:
                    self._fail(str(e))
                    self._ready.set()
                else:
                    servers = substitute_project_root(servers, str(self.project_root.absolute()))
                    self._task = asyncio.create_task(self._own(servers, timeout))
        await self._ready.wait()
        return self.client

    def _fail(self, text: str) -> None:
        self.failure = text
        self._notice_pending = True

    async def _own(self, servers: dict, timeout: float) -> None:
        client = None
        try:
            client = self.factory(servers, timeout)
            await client.connect()
            # MCPClient reports a server that failed only in its output; it has
            # no public list of connected servers, so its session table is read.
            connected = set(getattr(client, "_sessions", {}) or {})
            failed = [name for name in servers if name not in connected]
            if failed:
                self._fail("MCP servers not connected: " + ", ".join(failed)
                           + " (see the GUI's terminal output)")
            if connected:
                self.client = client
        except Exception as e:  # noqa: BLE001 - the chat continues with the GUI tools
            self._fail(f"MCP: {type(e).__name__}: {e}")
        finally:
            self._ready.set()
        try:
            await self._stop.wait()
        finally:
            if client is not None:
                await client.close()

    def take_notice(self) -> str | None:
        """The failure text the first time it is asked for after the failure, else None."""
        if self._notice_pending:
            self._notice_pending = False
            return f"Only the GUI tools are offered: {self.failure}"
        return None

    async def close(self) -> None:
        if self._stop is not None:
            self._stop.set()
        if self._task is not None:
            try:
                await asyncio.wait_for(self._task, 10)
            except (asyncio.TimeoutError, Exception):  # noqa: BLE001 - shutdown continues
                self._task.cancel()


def _schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required}


def _choice(values: list[str]) -> dict:
    """A string parameter, limited to values when there are any."""
    return {"type": "string", "enum": values} if values else {"type": "string"}


def _guides(project_root: str | Path, manifest: Any) -> dict[str, tuple[Path, Path]]:
    """name -> (guide folder as configured, resolved guide folder), by the rules of guide_files."""
    out: dict[str, tuple[Path, Path]] = {}
    root = Path(project_root) / "ai"
    for folder in (Path(manifest.model_dir) / "doc", root / "engine" / "doc", root / "webui" / "doc"):
        if not folder.is_dir():
            continue
        base = folder.resolve()
        for entry in sorted(folder.iterdir()):
            if entry.suffix != ".md" or entry.is_symlink() or not entry.is_file() or entry.name in out:
                continue
            if not entry.resolve().is_relative_to(base):  # change-250201d5 (FR-02)
                continue
            out[entry.name] = (folder, base)
    return out


def guide_files(project_root: str | Path, manifest: Any) -> dict[str, Path]:
    """
    name -> path of the .md guides in ai/governance/<model>/doc/, ai/engine/doc/
    and ai/webui/doc/, in that order; the first file of a name wins.
    change-9d647a8e (FR-03): ai/webui/doc/ added (the web GUI guide, DEP-08).
    change-250201d5 (FR-02; audit-9d647a8e F-02): an entry is listed only when
    it is not a symlink, is a regular file and its resolved path lies inside
    the resolved guide folder (the folder itself may be a link); other entries
    are neither listed nor served.
    """
    return {name: folder / name for name, (folder, _) in _guides(project_root, manifest).items()}


def guide_sources(project_root: str | Path, manifest: Any) -> dict[str, Path]:
    """
    change-9dac8a16 (FR-03; audit-a0ffeb1d O-04): the guides of guide_files,
    each below the resolved guide folder, for guide_text, which so finds a
    folder that is replaced by a link after the discovery.
    """
    return {name: base / name for name, (_, base) in _guides(project_root, manifest).items()}


def guide_text(path: Path) -> str | None:
    """
    The text of a guide of guide_sources, or None when it is no regular file any
    more, for example a link put in its place after the discovery
    (change-a0ffeb1d, FR-01; audit-250201d5 F-02). Used by read_guide here and
    by services/help.py. OSError when it cannot be read otherwise.
    change-9dac8a16 (FR-03; audit-a0ffeb1d O-04): None too when the real path
    differs from path after the open: a folder on the way is a link now.
    """
    try:
        fd = logs_service.open_plain(path)
    except logs_service.NotPlainError:
        return None
    with os.fdopen(fd, encoding="utf-8", errors="replace") as f:
        if os.path.realpath(path) != str(path):
            return None
        return f.read()


class ToolSet:
    """The tools offered for one reply and their dispatcher."""

    def __init__(self, project_root: str | Path, manifest: Any, mcp_client: Any = None,
                 hub: Any = None, record: Callable[[dict], str] | None = None,
                 assess: Callable[[dict], str] | None = None,
                 session_uuid: Callable[[], str | None] | None = None) -> None:
        self.project_root = Path(project_root)
        self.manifest = manifest
        self.mcp = mcp_client
        self.hub = hub
        self.record = record  # change-22173e83: stores a valid proposal in the session; returns its id
        self.assess = assess  # change-6e97d1c0: records an assessment in the session; returns the result text
        # change-78bead3c (FR-01): the work item of the session at the time of the call
        self.session_uuid = session_uuid
        self.guides = guide_sources(project_root, manifest)
        self.kinds = sorted(manifest.documents)
        self.offered: list[dict] = []
        if mcp_client is not None:
            self.offered += [t for t in mcp_client.get_openai_tools(readonly=True)
                             if t["function"]["name"] not in GUI_TOOL_NAMES]
        self.offered += self._gui_tools()
        self.names = frozenset(t["function"]["name"] for t in self.offered)

    def _gui_tools(self) -> list[dict]:
        def tool(name: str, description: str, parameters: dict) -> dict:
            return {"type": "function",
                    "function": {"name": name, "description": description, "parameters": parameters}}

        guides = ", ".join(self.guides) or "none"
        return [
            tool("work_status",  # change-81d5b289 (FR-05): approvals and engine in the description
                 "Stage report of one work item (uuid) or of all open work items: current stage, "
                 "next action, stages that need the operator's approval, the engine result of a run "
                 "that names the item, stage chips, documents. Computed from the project files.",
                 _schema({"uuid": {"type": "string", "description": "8-hex work item id; omit for all open items"}}, [])),
            tool("read_template",
                 f"The governance template of one document kind. Kinds: {', '.join(self.kinds) or 'none'}.",
                 _schema({"kind": _choice(self.kinds)}, ["kind"])),
            tool("read_guide",
                 # change-9d647a8e (FR-03, FR-17-05): help questions are answered from the guides
                 f"One guide by exact file name. Available: {guides}. Answer help questions, the operator's questions "
                 "about using the web GUI, the engine and the governance model from these guides "
                 "(guide-webui.md for the GUI's screens, controls and sessions); name the guide and "
                 "section you used.",
                 _schema({"name": _choice(list(self.guides))}, ["name"])),
            # change-4ada53af (FR-05)
            tool("propose_commit_message",
                 "Record a commit proposal for the operator, who accepts, edits or rejects it in the "
                 "chat. This tool runs no git command and writes nothing; an accepted proposal commits "
                 "exactly these paths with a Co-Authored-By line naming you. paths: changed files as "
                 "the Git screen lists them (repository-relative), all in the current git status; "
                 "message: a Conventional Commits message whose first line is at most "
                 f"{proposals.COMMIT_SUBJECT_MAX} characters, '<type>[(scope)]: <description>' with type "
                 "feat, fix, docs, test, refactor, chore, style, perf, build or ci, optionally followed "
                 "by a blank line and a body without trailer lines such as Signed-off-by. An invalid proposal "
                 "returns an error listing every problem.",
                 _schema({"paths": {"type": "array", "items": {"type": "string"},
                                    "description": "the changed files to commit"},
                          "message": {"type": "string", "description": "the commit message"}},
                         ["paths", "message"])),
            # change-af917615 (FR-04)
            tool("propose_task_entry",
                 "Record a task register entry (a row of ai/task.md) for the operator, who accepts or "
                 "rejects it in the chat. This tool writes nothing; an accepted proposal appends the row. "
                 "item: the row's text, one line without '|'; status: one of the governance model's "
                 f"statuses ({self._statuses()}), default the initial status; references: optional "
                 "references, one line; audit_ref: '<report path> <finding id>' when the entry disposes "
                 "of an audit finding, with the id exactly as listed, blanks included (the disposition is "
                 "recorded on accept). An invalid proposal "
                 "returns an error listing every problem.",
                 _schema({"item": {"type": "string", "description": "the row's text"},
                          "status": {"type": "string", "description": "a register status"},
                          "references": {"type": "string", "description": "optional references"},
                          "audit_ref": {"type": "string", "description": "'<report> <finding>' or omitted"},
                          "summary": {"type": "string", "description": "one line: why"}},
                         ["item"])),
            # change-af917615 (FR-06)
            tool("propose_dispositions",
                 "Record dispositions of audit findings for the operator, who accepts or rejects them in "
                 "the chat. This tool writes nothing; an accepted proposal applies every item in order. "
                 "report: the report path (ai/workspace/audit/...); items: one per finding, each "
                 "{finding: the finding id exactly as listed, such as F-1, blanks included, "
                 "action: issue | task | none, reason: required for none, item: the task register text, required for task}. issue opens a planner "
                 "session to raise the issue; task appends a task register row; none records the "
                 "reason. An invalid proposal returns an error listing every problem.",
                 _schema({"report": {"type": "string", "description": "the report path"},
                          "items": {"type": "array", "description": "one disposition per finding",
                                    "items": {"type": "object", "properties": {
                                        "finding": {"type": "string"},
                                        "action": _choice(["issue", "task", "none"]),
                                        "reason": {"type": "string"},
                                        "item": {"type": "string"}},
                                        "required": ["finding", "action"]}},
                          "summary": {"type": "string", "description": "one line: why"}},
                         ["report", "items"])),
            # change-af917615 (FR-07)
            tool("propose_audit_index",
                 "Record an audit index for an ad-hoc audit for the operator, who accepts or rejects it in "
                 "the chat. This tool writes nothing and starts nothing; an accepted proposal writes the "
                 "index and starts the audit run. target: 'project' or the work item UUID named in the "
                 "operator's request; items: in audit order, one per significant file, class or function, "
                 "each 'path' or 'path::name' with path project-relative, below the readable paths or "
                 "among the target's deliverables (1 to 200 items); model: the auditor model when the "
                 "request names one. An invalid proposal returns an error listing every problem.",
                 _schema({"target": {"type": "string", "description": "'project' or a work item UUID"},
                          "items": {"type": "array", "items": {"type": "string"},
                                    "description": "'path' or 'path::name', in audit order"},
                          "model": {"type": "string", "description": "the auditor model, optional"},
                          "summary": {"type": "string", "description": "one line: why"}},
                         ["target", "items"])),
            # change-6e97d1c0 (FR-03)
            tool("assess_approval",
                 "Record your assessment of an open review for the operator, who decides on the "
                 "approval. This tool records an assessment only; it never approves and writes no "
                 "project file. review: the review id (r-<8 hex>) named in the operator's request; "
                 "recommendation: approve or revise; assessment: your reasons (at most "
                 f"{reviews.MAX_ASSESSMENT_CHARS} characters). A later assessment of the same review "
                 "replaces the earlier one on the card.",
                 _schema({"review": {"type": "string", "description": "review id r-<8 hex>"},
                          "recommendation": _choice(list(reviews.RECOMMENDATIONS)),
                          "assessment": {"type": "string", "maxLength": reviews.MAX_ASSESSMENT_CHARS,
                                         "description": "the reasons for the recommendation"}},
                         ["review", "recommendation", "assessment"])),
            # change-22173e83 (FR-01)
            tool("propose_document",
                 "Record a governance document proposal for the operator, who accepts or rejects it in "
                 "the chat. This tool writes nothing; an accepted proposal is written from the template "
                 "and checked by the linter. op create: a new document of kind doc for work item uuid "
                 "(null for the first document of a new work item), with fields (the root fields) and "
                 "groups (top-level groups of the template). op group: the revision of one group of the "
                 "existing document of doc and uuid; groups holds exactly one group, the name 'fields' "
                 "standing for the root fields. Never supply generated keys (id, date, iteration, "
                 "coupled_docs, version_history, metadata). Use read_template for the keys and allowed "
                 "values. An invalid proposal returns an error listing every problem.",
                 _schema({"op": _choice(list(proposals.OPS)),
                          "doc": _choice(self.kinds),
                          "uuid": {"type": "string",
                                   "description": "8-hex work item id; null or omitted for a new work item "
                                                  "(op create only)"},
                          "fields": {"type": "object", "description": "op create: root fields to set"},
                          "groups": {"type": "object",
                                     "description": "op create: groups to set; op group: exactly one group"},
                          "summary": {"type": "string", "description": "one line: why"}},
                         ["op", "doc", "summary"])),
        ]

    async def dispatch(self, name: str, arguments: dict) -> str:
        """The result text of one call, truncated; a refused or failed call gives an error text."""
        # CON-09: checked at call time against the offered set, whatever the model asks for
        if name not in self.names:
            return f"Error: tool '{name}' is not offered to the planner; only the read-only tools listed are available."
        if not isinstance(arguments, dict):
            arguments = {}
        try:
            if name == "work_status":
                text = await asyncio.to_thread(self._work_status, arguments.get("uuid"))
            elif name == "read_template":
                text = await asyncio.to_thread(self._read_template, arguments.get("kind"))
            elif name == "read_guide":
                text = await asyncio.to_thread(self._read_guide, arguments.get("name"))
            elif name == "propose_document":  # change-22173e83
                text = await asyncio.to_thread(self._propose, arguments)
            elif name == "propose_commit_message":  # change-4ada53af (FR-05)
                text = await asyncio.to_thread(self._propose_commit, arguments)
            elif name == "assess_approval":  # change-6e97d1c0 (FR-03)
                text = await asyncio.to_thread(self._assess, arguments)
            elif name == "propose_task_entry":  # change-af917615 (FR-04)
                text = await asyncio.to_thread(lambda: self._propose_kind(name, proposals.validate_task(
                    self.project_root, self.manifest, arguments)))
            elif name == "propose_audit_index":  # change-af917615 (FR-07)
                text = await asyncio.to_thread(lambda: self._propose_kind(name, proposals.validate_audit_index(
                    self.project_root, self.manifest, arguments)))
            elif name == "propose_dispositions":  # change-af917615 (FR-06)
                text = await asyncio.to_thread(lambda: self._propose_kind(name, proposals.validate_dispositions(
                    self.project_root, arguments)))
            else:
                text = await self.mcp.call_tool(name, arguments)
        except Exception as e:  # noqa: BLE001 - a tool error goes back to the model
            text = f"Error: {name}: {type(e).__name__}: {e}"
        return truncate(str(text))

    def _work_status(self, uuid: Any) -> str:
        if self.hub is not None:
            result = items_service.cached_items(self.project_root, self.hub, lambda: self.manifest)
        else:
            result = items_service.items(self.project_root, self.manifest)
        if uuid:
            found = items_service.find(result, str(uuid))
            if found is None:
                return f"Error: work item {uuid}: not found"
            return json.dumps(found, indent=1)
        open_items = [i for i in result["items"] if not i["closed"]]
        return json.dumps({"items": open_items, "warnings": result["warnings"]}, indent=1)

    def _read_template(self, kind: Any) -> str:
        spec = self.manifest.documents.get(kind) if isinstance(kind, str) else None
        if spec is None:
            return f"Error: unknown document kind {kind!r}; kinds: {', '.join(self.kinds)}"
        return Path(spec.template).read_text(encoding="utf-8", errors="replace")

    def _read_guide(self, name: Any) -> str:
        # only an exact listed name; no path is ever built from the argument
        path = self.guides.get(name) if isinstance(name, str) else None
        text = guide_text(path) if path is not None else None  # change-a0ffeb1d (FR-01)
        if text is None:
            return f"Error: unknown guide {name!r}; available: {', '.join(self.guides)}"
        return text

    def _propose(self, arguments: dict) -> str:
        """
        Validate and record a document proposal (change-22173e83, FR-01):
        'Proposal p-<8 hex> recorded for the operator's decision.' or
        'Error: <problems>'. No project file is written.
        change-78bead3c (FR-01): without a uuid, the rule of
        proposals.for_session applies; a uuid it filled in is named in the result.
        """
        uuid = self.session_uuid() if self.session_uuid is not None else None
        checked, problem = proposals.for_session(self.project_root, self.manifest, arguments, uuid)
        if problem:
            return f"Error: {problem}"
        proposal, problems = proposals.validate(self.project_root, self.manifest, checked)
        if problems:
            return "Error: " + "; ".join(problems)
        if self.record is None:
            return "Error: propose_document: a proposal is recorded only in a chat reply"
        pid = self.record(proposal)
        if checked is not arguments:
            return f"Proposal {pid} for work item {uuid} recorded for the operator's decision."
        return f"Proposal {pid} recorded for the operator's decision."

    def _propose_commit(self, arguments: dict) -> str:
        """
        Validate and record a commit proposal (change-4ada53af, FR-05): the
        same result texts as _propose. No git command runs.
        """
        proposal, problems = proposals.validate_commit(self.project_root, arguments)
        if problems:
            return "Error: " + "; ".join(problems)
        if self.record is None:
            return "Error: propose_commit_message: a proposal is recorded only in a chat reply"
        pid = self.record(proposal)
        return f"Proposal {pid} recorded for the operator's decision."

    def _statuses(self) -> str:
        rules = getattr(self.manifest, "task_register", None)
        return ", ".join(rules.statuses) if rules is not None else "none: the register is read-only"

    def _propose_kind(self, name: str, validated: tuple[dict | None, list[str]]) -> str:
        """
        change-af917615 (FR-04, FR-06, FR-07): record a validated task,
        dispositions or audit-index proposal; the same result texts as
        _propose. No project file is written.
        """
        proposal, problems = validated
        if problems:
            return "Error: " + "; ".join(problems)
        if self.record is None:
            return f"Error: {name}: a proposal is recorded only in a chat reply"
        pid = self.record(proposal)
        return f"Proposal {pid} recorded for the operator's decision."

    def _assess(self, arguments: dict) -> str:
        """
        Record an assessment of an open review of the calling session
        (change-6e97d1c0, FR-03): 'Assessment recorded for review <r-id>; the
        operator decides.' or 'Error: <reason>'. Nothing is approved.
        """
        if self.assess is None:
            return "Error: assess_approval: an assessment is recorded only in a chat reply"
        return self.assess(arguments)
