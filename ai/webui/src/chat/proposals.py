"""
Document proposals of the planner chat (design-7d400678 §8.3, §8.4, §9.1,
§10.1; requirements FR-04, FR-05-01, CON-08, CON-09; change-22173e83).

The planner's propose_document tool (tools.py) records a proposal; it never
writes a project file (CON-09). This module:

    validate()   checks a proposal against the manifest's documents: block,
                 the template's YAML block (defaults, group keys) and the
                 template's Schema section (required and enum rules, read
                 directly without a JSON Schema library). Every problem is
                 listed. The linter stays the authoritative check at accept
                 time (services/writer.py).
    record()     appends {type: proposal, id, proposal: {id: p-<8 hex>,
                 kind: document, op, uuid, doc, fields, groups, summary,
                 state: pending}, time} to the session and supersedes the
                 earlier pending proposals of the same op, uuid, doc and
                 (for op group) group with decision events.
    decide()     appends {type: decision, id, proposal: <p-id>, state:
                 accepted | rejected | superseded, reason, path, warnings,
                 time}.
    annotate()   gives each proposal event of a view its current state and
                 its latest decision.

change-22173e83 amendment 1: a key counts as present only when its merged
value is not empty (null, '', an empty list or mapping, or a list or mapping
whose values are all empty: template placeholders). Enum rules are checked
on the merged values, so an enum field left at the template's empty default
is an error unless the enum allows ''. They apply to the root fields and to
the groups that are required by the Schema or supplied by the proposal; a
group neither required nor supplied keeps the template's placeholders
(report-22173e83 §5.0).

change-b93e1a9b (work item 2c2):

    pending_all()        FR-02: the pending proposals of every session,
                         newest first, with session, group, target path and
                         origin; filters uuid and path.
    record(origin, supersedes)
                         FR-03: an operator's edit is recorded as a new
                         proposal with origin operator that supersedes the
                         edited one. A proposal without origin is the
                         planner's.
    supersede_removed()  FR-06: removing a reply group supersedes the
                         pending proposals recorded in it (REMOVED_REASON).
    context_line()       FR-05: the decision line now goes into the next
                         operator message (context.py), not a system message.

change-4ada53af (FR-05): commit proposals.

    validate_commit()    {kind: commit, paths, message}: paths a non-empty
                         list, all in the current git status (services/git.py
                         check_paths); message non-empty, first line at most
                         COMMIT_SUBJECT_MAX characters and matching
                         COMMIT_SUBJECT (Conventional Commits); no body line
                         that starts with a word ending in '-by:', a trailer
                         (change-a0ffeb1d, FR-03). Every problem is listed,
                         as validate() does.
    record()             a commit proposal is stored as {id, kind: commit,
                         paths, message, summary, state, review?} (review:
                         the r-id of the commit-first request it answers,
                         FR-06) and supersedes the earlier pending commit
                         proposals of the same paths.
    pending_all()        leaves commit proposals out: the list serves the
                         document proposals of the Documents screen and the
                         Dashboard; a commit proposal is decided on its card.
    decide(hash=)        the accepted decision of a commit proposal records
                         the commit's hash; annotate() passes it on and
                         context_line() names it.

change-af917615 (FR-04, FR-06, FR-07): three more kinds, added beside the
document and commit kinds (which are unchanged):

    task          validate_task(): {item, status?, references?, audit_ref?}
                  (FR-04): item a non-empty single line without '|';
                  status, if given, a manifest task_register status
                  (default the initial status); audit_ref '<report>
                  <finding>' of an existing finding (services/audits.py).
    dispositions  validate_dispositions(): {report, items: [{finding,
                  action, reason?, item?}]} (FR-06), checked by
                  services/audits.py.
    audit-index   validate_audit_index(): {target, items: [str]} (FR-07),
                  checked by services/audits.py.

record() stores each with op 'create', doc '<kind>', uuid (the audit
target's work item, else null) and fields/groups holding the proposed
values, so the chat's generic proposal card (chat.js, not changed by this
batch) shows them; the kind's own keys hold the values the accept uses. A
later pending proposal of the same kind and key (task: item; dispositions:
report; audit-index: target) supersedes the earlier one. pending_all()
leaves these kinds out, as it does commit proposals.

change-78bead3c (FR-01): for_session() applies the rule for a create
proposal without a uuid in a session that is linked to a work item: it
belongs to that work item, starts a new one, or is refused. Used when a
proposal is recorded (tools.py), edited and accepted (runner.py).
"""

from __future__ import annotations

import copy
import re
import secrets
from pathlib import Path
from typing import Any

import yaml

from chat import sessions
from manifest import _template_block
from services import documents
from services import git as git_service

OPS = ("create", "group")
GENERATED_GROUPS = documents.GENERATED_GROUPS        # version_history, metadata
ROOT_GROUP = "fields"                                # op group: the root fields
PROPOSAL_ID = re.compile(r"^p-[0-9a-f]{8}$")
UUID = re.compile(r"^[0-9a-f]{8}$")
STATES = ("pending", "accepted", "rejected", "superseded")
_SCHEMA_HEADING = re.compile(r"^## Schema[ \t]*$")
ORIGINS = ("planner", "operator")                    # change-b93e1a9b (FR-02, FR-03)
EDITED_PREFIX = "Edited by the operator: "           # change-b93e1a9b (FR-03)
REMOVED_REASON = "Its reply was removed."            # change-b93e1a9b (FR-06)
COMMIT_KIND = "commit"                               # change-4ada53af (FR-05)
COMMIT_SUBJECT = re.compile(r"^(feat|fix|docs|test|refactor|chore|style|perf|build|ci)(\([^)]+\))?!?: .+$")
COMMIT_SUBJECT_MAX = 72
# change-a0ffeb1d (FR-03); change-9dac8a16 (FR-09): blanks and tabs before the colon too, as git accepts them
COMMIT_TRAILER = re.compile(r"^\s*\S*-by[ \t]*:", re.IGNORECASE)
TASK_KIND = "task"                                   # change-af917615 (FR-04)
DISPOSITIONS_KIND = "dispositions"                   # change-af917615 (FR-06)
AUDIT_INDEX_KIND = "audit-index"                     # change-af917615 (FR-07)
NEW_KINDS = (TASK_KIND, DISPOSITIONS_KIND, AUDIT_INDEX_KIND)


# --- template ---

def template_schema(path: str | Path) -> dict | None:
    """The first fenced yaml block after the '## Schema' heading (the template's second), parsed; None if absent."""
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return None
    start = next((i for i, line in enumerate(lines) if _SCHEMA_HEADING.match(line)), None)
    if start is None:
        return None
    i = start + 1
    while i < len(lines):
        if lines[i].strip() == "```yaml":
            body: list[str] = []
            i += 1
            while i < len(lines) and lines[i].strip() != "```":
                body.append(lines[i])
                i += 1
            try:
                data = yaml.safe_load("\n".join(body) + "\n")
            except Exception:  # noqa: BLE001 - any parse failure
                return None
            return data if isinstance(data, dict) else None
        i += 1
    return None


def template(spec: Any) -> tuple[dict, dict]:
    """(template YAML block, Schema) of a DocumentSpec; the block was validated by the manifest loader."""
    return _template_block(spec.template) or {}, template_schema(spec.template) or {}


# --- values ---

def is_empty(value: Any) -> bool:
    """None, '', an empty list or mapping, or a list or mapping whose values are all empty (amendment 1)."""
    if value is None:
        return True
    if isinstance(value, str):
        return value == ""
    if isinstance(value, dict):
        return all(is_empty(v) for v in value.values())
    if isinstance(value, list):
        return all(is_empty(v) for v in value)
    return False


def merge(default: Any, value: Any) -> Any:
    """value merged into a copy of default: mappings key by key (default order first); anything else replaced."""
    if isinstance(default, dict) and isinstance(value, dict):
        out = copy.deepcopy(default)
        for key, item in value.items():
            out[key] = merge(default.get(key), item)
        return out
    return copy.deepcopy(value)


def _props(schema: dict, key: str) -> dict:
    node = (schema.get("properties") or {}).get(key) if isinstance(schema, dict) else None
    return node if isinstance(node, dict) else {}


def _enum_problems(node: dict, value: Any, where: str) -> list[str]:
    """Enum rules of a Schema node applied to a merged value and the values below it."""
    out: list[str] = []
    if not isinstance(node, dict):
        return out
    if "enum" in node and isinstance(node["enum"], list):
        allowed = node["enum"]
        if value not in allowed or isinstance(value, bool):
            shown = "empty" if is_empty(value) else repr(value)
            out.append(f"{where}: {shown} is not one of {', '.join(map(str, allowed))}")
    if isinstance(value, dict):
        for key, sub in (node.get("properties") or {}).items():
            if key in value:
                out += _enum_problems(sub, value[key], f"{where}.{key}")
    elif isinstance(value, list) and isinstance(node.get("items"), dict):
        for n, item in enumerate(value):
            out += _enum_problems(node["items"], item, f"{where}[{n}]")
    return out


# --- validation (FR-02) ---

def _documents_of(project_root: str | Path, manifest: Any, kind: str, uuid: str) -> list[dict]:
    return [d for d in documents.list_documents(project_root, manifest)
            if d["kind"] == kind and d["uuid"] == uuid]


def is_closed(path: str) -> bool:
    """A path with a closed/ folder (P00.14)."""
    return "closed" in path.replace("\\", "/").split("/")[:-1]


def active_document(project_root: str | Path, manifest: Any, kind: str, uuid: str) -> dict | None:
    """The first listed document of kind and uuid that is not under a closed/ folder."""
    return next((d for d in _documents_of(project_root, manifest, kind, uuid)
                 if not d["closed"] and not is_closed(d["path"])), None)


def for_session(project_root: str | Path, manifest: Any, args: Any, uuid: str | None) -> tuple[Any, str | None]:
    """
    change-78bead3c (FR-01): (the arguments of propose_document to validate,
    None) or (args, the problem) in a session of the work item uuid (None: a
    session without one). Only a create without a uuid, of a kind with
    generated coupled_docs, in a session with a work item is concerned:

    (a) the work item has no document of the kind, active or closed: a copy
        of args with the work item's uuid;
    (b) the kind started the work item (it is the evidence of a stage, and
        there is no document of an earlier stage): args, a new work item;
    (c) otherwise the problem, naming the uuid and op group.

    args is not changed. Reads the workspace; writes nothing.
    """
    if not uuid or not isinstance(args, dict) or args.get("op") != "create" or args.get("uuid") not in (None, ""):
        return args, None
    kind = args.get("doc")
    spec = manifest.documents.get(kind) if isinstance(kind, str) else None
    if spec is None or "coupled_docs" not in spec.generated:
        return args, None
    own = active_or_any(project_root, manifest, kind, uuid)
    if own is None:
        return {**args, "uuid": uuid}, None
    from services.approvals import stage_kind  # local: services/approvals.py is not needed otherwise
    order = [stage_kind(manifest, s.id) for s in manifest.stages]
    if kind in order and not any(active_or_any(project_root, manifest, earlier, uuid)
                                 for earlier in order[:order.index(kind)] if earlier):
        return args, None
    return args, (f"uuid: this session belongs to work item {uuid}, which has a {kind} document "
                  f"({own['path']}); propose op group with uuid {uuid} to revise it")


def _group_value_problems(name: str, value: Any, default: Any, keys: list[str]) -> list[str]:
    """A group's proposed value: a mapping of the template's keys, or a value of the template's type."""
    where = f"groups.{name}"
    if isinstance(default, dict):
        if not isinstance(value, dict):
            return [f"{where}: must be a mapping of {', '.join(default) or 'no keys'}"]
        unknown = [k for k in value if k not in default]
        return [f"{where}.{k}: unknown key; keys: {', '.join(default)}" for k in unknown]
    if isinstance(default, list) and not isinstance(value, list):
        return [f"{where}: must be a list"]
    if isinstance(default, str) and not isinstance(value, str):
        return [f"{where}: must be a string"]
    return []


def validate(project_root: str | Path, manifest: Any, args: Any, *,
             replace: bool = False) -> tuple[dict | None, list[str]]:
    """
    (proposal, problems) of propose_document arguments (FR-01, FR-02). The
    proposal is {op, uuid, doc, fields, groups, summary}; it is None when any
    problem is found. Reads the workspace; writes nothing. replace
    (change-b93e1a9b, FR-09 amendment 1, direct edits): the enum rules of op
    group see the group as replaced by the value, not merged.
    """
    if not isinstance(args, dict):
        return None, ["arguments: must be an object"]
    problems: list[str] = []
    op, kind, uuid = args.get("op"), args.get("doc"), args.get("uuid")
    fields = args.get("fields") if args.get("fields") is not None else {}
    groups = args.get("groups") if args.get("groups") is not None else {}
    summary = args.get("summary")

    if op not in OPS:
        problems.append(f"op: must be one of {', '.join(OPS)}")
    kinds = list(manifest.documents)
    spec = manifest.documents.get(kind) if isinstance(kind, str) else None
    if spec is None:
        problems.append(f"doc: unknown kind {kind!r}; kinds: {', '.join(kinds)}")
    if uuid == "":
        uuid = None
    if uuid is not None and (not isinstance(uuid, str) or not UUID.match(uuid)):
        problems.append("uuid: must be 8 lowercase hex characters, or null for a new work item")
        uuid = False  # invalid: no workspace check
    if op == "group" and uuid is None:
        problems.append("uuid: required for op group")
    if not isinstance(fields, dict):
        problems.append("fields: must be an object")
        fields = {}
    if not isinstance(groups, dict):
        problems.append("groups: must be an object")
        groups = {}
    if not isinstance(summary, str) or not summary.strip():
        # change-78bead3c (FR-06): a planner looked for it among the document's keys
        problems.append("summary: required, one line saying why; an argument of propose_document beside "
                        "op, doc, uuid, fields and groups")
        summary = ""
    summary = " ".join(summary.split())
    if spec is None or op not in OPS:
        return None, problems

    block, schema = template(spec)
    generated = list(spec.generated) + list(GENERATED_GROUPS)

    def field_problems(values: dict, where: str) -> list[str]:
        out = []
        for key in values:
            if key in generated:
                out.append(f"{where}.{key}: generated by the writer; do not supply it")
            elif key not in spec.fields:
                out.append(f"{where}.{key}: unknown field of {spec.root}; fields: {', '.join(spec.fields)}")
        return out

    def group_problems(name: str, value: Any) -> list[str]:
        if name in GENERATED_GROUPS:
            return [f"groups.{name}: generated by the writer; do not supply it"]
        if name not in spec.groups:
            return [f"groups.{name}: unknown group of {kind}; groups: {', '.join(spec.groups)}"]
        return _group_value_problems(name, value, block.get(name), spec.groups[name])

    # usable parts: the merged checks below see only the parts without a problem, so
    # every problem is listed in one answer (FR-01)
    usable_fields = {k: v for k, v in fields.items() if not field_problems({k: v}, "fields")}
    usable_groups: dict[str, Any] = {}
    if op == "create":
        problems += field_problems(fields, "fields")
        for name, value in groups.items():
            found = group_problems(str(name), value)
            problems += found
            if not found:
                usable_groups[name] = value
    else:
        if fields:
            problems.append(f"fields: not used with op group; give groups {{{ROOT_GROUP}: {{...}}}}")
        if len(groups) != 1:
            problems.append(f"groups: op group revises exactly one group (or '{ROOT_GROUP}' for the root fields)")
        for name, value in groups.items():
            if name == ROOT_GROUP:
                found = (field_problems(value, f"groups.{ROOT_GROUP}") if isinstance(value, dict)
                         else [f"groups.{ROOT_GROUP}: must be a mapping of root fields"])
            else:
                found = group_problems(str(name), value)
            problems += found
            if not found and len(groups) == 1:
                usable_groups[name] = value

    # workspace state
    target = None
    if isinstance(uuid, str):
        if op == "create":
            existing = _documents_of(project_root, manifest, kind, uuid)
            if existing:
                problems.append(f"uuid: a {kind} document exists for {uuid} ({existing[0]['path']}); "
                                f"propose op group to revise it")
        else:
            found = _documents_of(project_root, manifest, kind, uuid)
            target = active_document(project_root, manifest, kind, uuid)
            if target is None and found:
                problems.append(f"uuid: the {kind} document of {uuid} is closed ({found[0]['path']}); "
                                f"a closed document is never revised (P00.14)")
            elif target is None:
                problems.append(f"uuid: no {kind} document exists for {uuid}; propose op create")

    # merged values: required (create) and enum rules (amendment 1)
    root_default = block.get(spec.root) if isinstance(block.get(spec.root), dict) else {}
    root_schema = _props(schema, spec.root)
    if op == "create":
        root_value = merge(root_default, usable_fields)
        for key in root_schema.get("required") or []:
            if key not in spec.generated and is_empty(root_value.get(key)):
                problems.append(f"fields.{key}: required")
        problems += _root_enums(root_schema, root_value, spec, "fields")
        checked = [g for g in block if g in spec.groups
                   and (g in (schema.get("required") or []) or g in usable_groups)]
        for name in checked:
            value = (merge(block.get(name), usable_groups[name]) if name in usable_groups
                     else copy.deepcopy(block.get(name)))
            node = _props(schema, name)
            if name in (schema.get("required") or []):
                if isinstance(value, dict):
                    for key in node.get("required") or []:
                        if is_empty(value.get(key)):
                            problems.append(f"groups.{name}.{key}: required")
                elif is_empty(value):
                    problems.append(f"groups.{name}: required")
            problems += _enum_problems(node, value, f"groups.{name}")
        source = root_value.get("source_ref")
        if kind == "prompt" and isinstance(source, str) and source.startswith("change-"):
            # T03 Schema allOf/if-then: a change source needs coupled_docs from the change document
            if not isinstance(uuid, str) or active_or_any(project_root, manifest, "change", uuid) is None:
                problems.append("fields.source_ref: a prompt with a change source needs the work item's "
                                "change document; give the uuid of a work item that has one")
    elif target is not None and usable_groups:
        name, value = next(iter(usable_groups.items()))
        current = _current(project_root, target["path"])
        if name == ROOT_GROUP:
            merged = {} if replace else dict(current.get(spec.root) if isinstance(current.get(spec.root), dict)
                                             else {})
            merged.update(value)
            problems += _root_enums(root_schema, merged, spec, f"groups.{ROOT_GROUP}")
        else:
            existing = current.get(name)
            merged = ({**existing, **value}
                      if not replace and isinstance(existing, dict) and isinstance(value, dict) else value)
            problems += _enum_problems(_props(schema, name), merged, f"groups.{name}")

    if problems:
        return None, problems
    return {"op": op, "uuid": uuid, "doc": kind, "fields": copy.deepcopy(fields),
            "groups": copy.deepcopy(groups), "summary": summary}, []


def _root_enums(root_schema: dict, value: dict, spec: Any, where: str) -> list[str]:
    """Enum rules of the root's non-generated fields present in the merged value."""
    out: list[str] = []
    for key, node in (root_schema.get("properties") or {}).items():
        if key in spec.generated or key not in value:
            continue
        out += _enum_problems(node, value[key], f"{where}.{key}")
    return out


def _current(project_root: str | Path, rel: str) -> dict:
    data, _ = documents._parse(Path(project_root) / rel)
    return data or {}


def active_or_any(project_root: str | Path, manifest: Any, kind: str, uuid: str) -> dict | None:
    """The active document of kind and uuid, else a closed one, else None."""
    found = _documents_of(project_root, manifest, kind, uuid)
    return next((d for d in found if not d["closed"]), found[0] if found else None)


# --- events (FR-03) ---

def new_proposal_id() -> str:
    return f"p-{secrets.token_hex(4)}"


def _key(proposal: dict) -> tuple:
    if proposal.get("kind") == COMMIT_KIND:  # change-4ada53af (FR-05): one pending proposal per path set
        return (COMMIT_KIND, tuple(sorted(proposal.get("paths") or [])))
    if proposal.get("kind") == TASK_KIND:  # change-af917615 (FR-04): one pending proposal per item text
        return (TASK_KIND, proposal.get("item"))
    if proposal.get("kind") == DISPOSITIONS_KIND:  # change-af917615 (FR-06): one per report
        return (DISPOSITIONS_KIND, proposal.get("report"))
    if proposal.get("kind") == AUDIT_INDEX_KIND:  # change-af917615 (FR-07): one per target
        return (AUDIT_INDEX_KIND, proposal.get("target"))
    group = next(iter(proposal.get("groups") or {}), None) if proposal.get("op") == "group" else None
    return (proposal.get("op"), proposal.get("uuid"), proposal.get("doc"), group)


def decisions(events: list[dict]) -> dict[str, dict]:
    """p-id -> the latest decision event of that proposal."""
    out: dict[str, dict] = {}
    for e in events:
        if e.get("type") == "decision" and isinstance(e.get("proposal"), str):
            out[e["proposal"]] = e
    return out


def find(events: list[dict], proposal_id: str) -> dict | None:
    """The proposal event whose proposal id is proposal_id, or None."""
    return next((e for e in events if e.get("type") == "proposal"
                 and isinstance(e.get("proposal"), dict) and e["proposal"].get("id") == proposal_id), None)


def state(events: list[dict], proposal_id: str) -> str:
    decided = decisions(events).get(proposal_id)
    return decided["state"] if decided else "pending"


def decide(store: Any, session_id: str, proposal_id: str, state_: str, *, reason: str | None = None,
           path: str | None = None, warnings: list[str] | None = None, hash: str | None = None) -> dict:
    """
    Append a decision event (design §8.4); returns it. change-4ada53af
    (FR-05): hash, the commit of an accepted commit proposal, only when given.
    """
    event = {"type": "decision", "id": _event_id(), "proposal": proposal_id, "state": state_,
             "reason": reason, "path": path, "warnings": list(warnings or [])}
    if hash:
        event["hash"] = hash
    return store.append(session_id, event)


def record_opened(store: Any, session_id: str, proposal_id: str, finding: str, opened: str) -> None:
    """
    change-a0ffeb1d (FR-06): record with a dispositions proposal the session
    opened for one of its findings, so that a second Accept reuses it.
    """
    store.append(session_id, {"type": "opened", "id": _event_id(), "proposal": proposal_id,
                              "finding": finding, "session": opened})


def opened(events: list[dict], proposal_id: str) -> dict[str, str]:
    """{finding: session id} of the opened events of a proposal, the latest of a finding (change-a0ffeb1d, FR-06)."""
    return {e["finding"]: e["session"] for e in events if e.get("type") == "opened"
            and e.get("proposal") == proposal_id and isinstance(e.get("finding"), str)
            and isinstance(e.get("session"), str)}


def _event_id() -> str:
    return sessions.new_event_id()


def record(store: Any, session_id: str, proposal: dict, *, origin: str | None = None,
           supersedes: list[str] | None = None) -> str:
    """
    Append a pending proposal event and supersede the earlier pending
    proposals with the same op, uuid, doc and group (FR-03), and those named
    in supersedes (change-b93e1a9b, FR-03: the proposal an operator edited).
    origin 'operator' is stored in the proposal; none means the planner's.
    Returns the proposal id.
    """
    pid = new_proposal_id()
    with store._lock:
        events, _ = store.read_events(session_id)
        decided = decisions(events)
        earlier = [e["proposal"]["id"] for e in events
                   if e.get("type") == "proposal" and isinstance(e.get("proposal"), dict)
                   and (_key(e["proposal"]) == _key(proposal) or e["proposal"].get("id") in (supersedes or []))
                   and e["proposal"].get("id") not in decided]
        if proposal.get("kind") == COMMIT_KIND:  # change-4ada53af (FR-05)
            stored = {"id": pid, "kind": COMMIT_KIND, "paths": list(proposal["paths"]),
                      "message": proposal["message"], "summary": proposal.get("summary") or "",
                      "state": "pending"}
            if proposal.get("review"):
                stored["review"] = proposal["review"]  # change-4ada53af (FR-06): commit-first
        elif proposal.get("kind") in NEW_KINDS:  # change-af917615 (FR-04, FR-06, FR-07)
            stored = {**copy.deepcopy(proposal), "id": pid, "state": "pending"}
        else:
            stored = {"id": pid, "kind": "document", "op": proposal["op"], "uuid": proposal["uuid"],
                      "doc": proposal["doc"], "fields": proposal["fields"], "groups": proposal["groups"],
                      "summary": proposal["summary"], "state": "pending"}
        if origin is not None:
            stored["origin"] = origin  # change-b93e1a9b (FR-03)
        store.append(session_id, {"type": "proposal", "id": _event_id(), "proposal": stored})
        for old in earlier:
            decide(store, session_id, old, "superseded", reason=f"superseded by {pid}")
    return pid


def annotate(events: list[dict]) -> list[dict]:
    """
    events with each proposal event's proposal.state set to its current state
    and decision set to its latest decision event (or None); other events unchanged.
    """
    decided = decisions(events)
    out = []
    for e in events:
        if e.get("type") == "proposal" and isinstance(e.get("proposal"), dict):
            d = decided.get(e["proposal"].get("id"))
            decision = ({k: d.get(k) for k in ("state", "reason", "path", "warnings", "time")}
                        if d else None)
            if d and d.get("hash"):
                decision["hash"] = d["hash"]  # change-4ada53af (FR-05)
            e = {**e, "proposal": {**e["proposal"], "state": d["state"] if d else "pending"},
                 "decision": decision}
        out.append(e)
    return out


def context_line(event: dict) -> str | None:
    """
    The one line a decision sends to the model (FR-03); None for superseded.
    change-b93e1a9b (FR-05): put at the start of the next operator message.
    """
    if event.get("type") != "decision":
        return None
    pid, state_ = event.get("proposal"), event.get("state")
    if state_ == "accepted" and event.get("hash"):  # change-4ada53af (FR-05)
        return f"Proposal {pid} accepted: commit {event['hash'][:12]}"
    if state_ == "accepted":
        return f"Proposal {pid} accepted: {event.get('path') or ''}".rstrip()
    if state_ == "rejected":
        return f"Proposal {pid} rejected: {event.get('reason') or ''}".rstrip()
    return None


# --- listing, operator edits, removed replies (change-b93e1a9b) ---

def origin_of(proposal: dict) -> str:
    """'operator' for an operator-edited proposal, else 'planner' (FR-02)."""
    return "operator" if proposal.get("origin") == "operator" else "planner"


def edited_summary(summary: str) -> str:
    """'Edited by the operator: <original summary>'; an edit of an edit keeps one prefix (FR-03)."""
    original = summary[len(EDITED_PREFIX):] if summary.startswith(EDITED_PREFIX) else summary
    return EDITED_PREFIX + original


def group_of(proposal: dict) -> str | None:
    """The group an op group proposal revises (ROOT_GROUP for the root fields); None for op create."""
    if proposal.get("op") != "group":
        return None
    return next(iter(proposal.get("groups") or {}), None)


def pending_all(store: Any, project_root: str | Path, manifest: Any, *, uuid: str | None = None,
                path: str | None = None) -> list[dict]:
    """
    GET /api/proposals?state=pending (FR-02): the pending proposals of every
    session's visible events (superseded and decided left out), newest
    first: {id, session, doc, op, uuid, group, path, summary, fields,
    groups, origin, time}. group and path (the target document) are set for
    op group. uuid and path filter. Reads only; blocking: run in a thread.
    """
    listed = None
    out: list[dict] = []
    for entry in store.entries():
        events, _ = store.visible(entry["id"])
        decided = decisions(events)
        for n, e in enumerate(events):
            p = e.get("proposal") if e.get("type") == "proposal" else None
            if not isinstance(p, dict) or p.get("id") in decided:
                continue
            if p.get("kind") == COMMIT_KIND:  # change-4ada53af (FR-05): decided on its chat card only
                continue
            if p.get("kind") in NEW_KINDS:  # change-af917615: decided on their chat cards only
                continue
            if uuid is not None and p.get("uuid") != uuid:
                continue
            target = None
            if p.get("op") == "group" and p.get("doc") in manifest.documents and isinstance(p.get("uuid"), str):
                if listed is None:
                    listed = documents.list_documents(project_root, manifest)
                target = next((d["path"] for d in listed if d["kind"] == p["doc"] and d["uuid"] == p["uuid"]
                               and not d["closed"] and not is_closed(d["path"])), None)
            if path is not None and target != path:
                continue
            out.append({"id": p.get("id"), "session": entry["id"], "doc": p.get("doc"), "op": p.get("op"),
                        "uuid": p.get("uuid"), "group": group_of(p), "path": target,
                        "summary": p.get("summary"), "fields": p.get("fields") or {},
                        "groups": p.get("groups") or {}, "origin": origin_of(p), "time": e.get("time"),
                        "_n": n})
    # stored times have whole seconds: within one session, a later event of the same second is newer
    out.sort(key=lambda x: (str(x.get("time") or ""), x["_n"]), reverse=True)
    for x in out:
        del x["_n"]
    return out


def pending_cards(store: Any) -> list[dict]:
    """
    The pending proposals that are decided on their chat card only, kinds
    commit, task, dispositions and audit-index, of every session's visible
    events, newest first: {session, proposal: the stored proposal}
    (change-3a3db5d6, FR-04; they are not in pending_all, which feeds the
    Documents screen). Reads only; blocking: run in a thread.
    """
    out: list[tuple[str, int, dict]] = []
    for entry in store.entries():
        events, _ = store.visible(entry["id"])
        decided = decisions(events)
        for n, e in enumerate(events):
            p = e.get("proposal") if e.get("type") == "proposal" else None
            if isinstance(p, dict) and p.get("kind") in (COMMIT_KIND, *NEW_KINDS) and p.get("id") not in decided:
                out.append((str(e.get("time") or ""), n, {"session": entry["id"], "proposal": p}))
    # stored times have whole seconds: within one session, a later event of the same second is newer
    return [x[2] for x in sorted(out, key=lambda x: x[:2], reverse=True)]


# --- commit proposals (change-4ada53af, FR-05) ---

def validate_commit(project_root: str | Path, args: Any) -> tuple[dict | None, list[str]]:
    """
    (proposal, problems) of a propose_commit_message call: proposal is
    {kind: commit, paths, message, summary} when problems is empty.
    """
    if not isinstance(args, dict):
        return None, ["the arguments must be an object"]
    problems: list[str] = []
    paths_, message = args.get("paths"), args.get("message")
    if not isinstance(paths_, list) or not paths_ or not all(isinstance(p, str) for p in paths_):
        problems.append("paths: a non-empty list of changed file paths is required")
    else:
        try:
            git_service.check_paths(project_root, paths_)
        except git_service.GitError as e:
            problems.append(f"paths: {e}")
    if not isinstance(message, str) or not message.strip():
        problems.append("message: a non-empty commit message is required")
    else:
        subject = message.strip().splitlines()[0]
        if len(subject) > COMMIT_SUBJECT_MAX:
            problems.append(f"message: the first line has {len(subject)} characters; at most {COMMIT_SUBJECT_MAX}")
        if not COMMIT_SUBJECT.match(subject):
            problems.append("message: the first line must be '<type>[(scope)][!]: <description>' with type one "
                            "of feat, fix, docs, test, refactor, chore, style, perf, build, ci")
        for line in message.strip().splitlines()[1:]:  # change-a0ffeb1d (FR-03): a commit typed in Git may have them
            if COMMIT_TRAILER.match(line):
                problems.append(f"message: the line '{line.strip()[:80]}' is a trailer; leave it out, "
                                "the GUI adds the Co-Authored-By trailer")
    if problems:
        return None, problems
    return {"kind": COMMIT_KIND, "paths": list(dict.fromkeys(paths_)), "message": message.strip(),
            "summary": message.strip().splitlines()[0]}, []


def _is_user(event: dict) -> bool:
    return event.get("type") == "message" and event.get("role") == "user"


def supersede_removed(store: Any, session_id: str, ids: list[str]) -> list[str]:
    """
    FR-06: after a delete event hid ids (a reply group, or everything from an
    edited message on), supersede with REMOVED_REASON every pending proposal
    recorded from the first hidden event up to the next visible operator
    message (or the end of the session): those recorded in the group or by
    a tool call of a hidden message. Decided proposals are left as they are.
    Returns the superseded proposal ids.
    """
    wanted = set(ids)
    with store._lock:
        events, _ = store.read_events(session_id)
        positions = [i for i, e in enumerate(events) if e.get("id") in wanted]
        if not positions:
            return []
        visible = {e.get("id") for e in sessions.visible_events(events)}
        start, last = min(positions), max(positions)
        end = next((i for i in range(last + 1, len(events))
                    if _is_user(events[i]) and events[i].get("id") in visible), len(events))
        decided = decisions(events)
        out = []
        for e in events[start:end]:
            p = e.get("proposal") if e.get("type") == "proposal" else None
            if isinstance(p, dict) and isinstance(p.get("id"), str) and p["id"] not in decided:
                decide(store, session_id, p["id"], "superseded", reason=REMOVED_REASON)
                out.append(p["id"])
        return out


# --- task, dispositions and audit-index proposals (change-af917615) ---

def _summary(args: dict, default: str) -> str:
    value = args.get("summary")
    text = " ".join(value.split()) if isinstance(value, str) and value.strip() else default
    return text[:300]


def validate_task(project_root: str | Path, manifest: Any, args: Any) -> tuple[dict | None, list[str]]:
    """
    (proposal, problems) of propose_task_entry {item, status?, references?,
    audit_ref?, summary?} (FR-04). The proposal is {kind: task, op: create,
    doc: task, uuid: None, item, status, references, audit_ref, fields,
    groups, summary}.
    """
    from services import tasks  # local: services/tasks.py imports services/writer.py lazily
    if not isinstance(args, dict):
        return None, ["arguments: must be an object"]
    rules = getattr(manifest, "task_register", None)
    if rules is None:
        return None, ["the governance model has no task_register rules; no row can be proposed"]
    problems: list[str] = []
    item = status = references = None
    try:
        item = tasks.check_item(args.get("item"))
    except tasks.TaskError as e:
        problems.append(e.message)
    status = args.get("status")
    if status in (None, ""):
        status = rules.initial
    elif not isinstance(status, str) or status not in rules.statuses:
        problems.append(f"status: must be one of {', '.join(rules.statuses)}")
    try:
        references = tasks._check_text(args.get("references"), "references", tasks.MAX_ITEM_CHARS,
                                       required=False)
    except tasks.TaskError as e:
        problems.append(e.message)
    audit_ref = args.get("audit_ref")
    if audit_ref in (None, ""):
        audit_ref = None
    else:
        from services import audits  # local: change-af917615 (FR-06)
        try:
            audits.check_ref(project_root, audit_ref)
        except audits.AuditError as e:
            problems.append(f"audit_ref: {e.message}")
    if problems:
        return None, problems
    fields = {"item": item, "status": status}
    if references:
        fields["references"] = references
    if audit_ref:
        fields["audit_ref"] = audit_ref
    return {"kind": TASK_KIND, "op": "create", "doc": TASK_KIND, "uuid": None, "item": item,
            "status": status, "references": references or "", "audit_ref": audit_ref,
            "fields": fields, "groups": {},
            "summary": _summary(args, f"Task register entry: {item}")}, []


def validate_dispositions(project_root: str | Path, args: Any) -> tuple[dict | None, list[str]]:
    """(proposal, problems) of propose_dispositions {report, items} (FR-06); see services/audits.py."""
    from services import audits  # local: change-af917615 (FR-06)
    if not isinstance(args, dict):
        return None, ["arguments: must be an object"]
    report, items, problems = audits.check_dispositions(project_root, args.get("report"), args.get("items"))
    if problems:
        return None, problems
    return {"kind": DISPOSITIONS_KIND, "op": "create", "doc": DISPOSITIONS_KIND, "uuid": None,
            "report": report, "items": items, "fields": {"report": report}, "groups": {"items": items},
            "summary": _summary(args, f"Dispositions for {report}")}, []


def validate_audit_index(project_root: str | Path, manifest: Any, args: Any) -> tuple[dict | None, list[str]]:
    """(proposal, problems) of propose_audit_index {target, items, model?} (FR-07); see services/audits.py."""
    from services import audits  # local: change-af917615 (FR-07)
    if not isinstance(args, dict):
        return None, ["arguments: must be an object"]
    target, items, model, problems = audits.check_index(project_root, manifest, args.get("target"),
                                                        args.get("items"), args.get("model"))
    if problems:
        return None, problems
    fields = {"target": target}
    if model:
        fields["model"] = model
    return {"kind": AUDIT_INDEX_KIND, "op": "create", "doc": AUDIT_INDEX_KIND,
            "uuid": target if target != "project" else None, "target": target, "items": items,
            "model": model, "fields": fields, "groups": {"items": items},
            "summary": _summary(args, f"Audit index for {target}: {len(items)} item(s)")}, []
