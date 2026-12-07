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

OPS = ("create", "group")
GENERATED_GROUPS = documents.GENERATED_GROUPS        # version_history, metadata
ROOT_GROUP = "fields"                                # op group: the root fields
PROPOSAL_ID = re.compile(r"^p-[0-9a-f]{8}$")
UUID = re.compile(r"^[0-9a-f]{8}$")
STATES = ("pending", "accepted", "rejected", "superseded")
_SCHEMA_HEADING = re.compile(r"^## Schema[ \t]*$")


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


def validate(project_root: str | Path, manifest: Any, args: Any) -> tuple[dict | None, list[str]]:
    """
    (proposal, problems) of propose_document arguments (FR-01, FR-02). The
    proposal is {op, uuid, doc, fields, groups, summary}; it is None when any
    problem is found. Reads the workspace; writes nothing.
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
        problems.append("summary: required, one line saying why")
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
            merged = {**(current.get(spec.root) if isinstance(current.get(spec.root), dict) else {}), **value}
            problems += _root_enums(root_schema, merged, spec, f"groups.{ROOT_GROUP}")
        else:
            existing = current.get(name)
            merged = ({**existing, **value} if isinstance(existing, dict) and isinstance(value, dict)
                      else value)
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
           path: str | None = None, warnings: list[str] | None = None) -> dict:
    """Append a decision event (design §8.4); returns it."""
    return store.append(session_id, {
        "type": "decision", "id": _event_id(), "proposal": proposal_id, "state": state_,
        "reason": reason, "path": path, "warnings": list(warnings or [])})


def _event_id() -> str:
    return sessions.new_event_id()


def record(store: Any, session_id: str, proposal: dict) -> str:
    """
    Append a pending proposal event and supersede the earlier pending
    proposals with the same op, uuid, doc and group (FR-03). Returns the
    proposal id.
    """
    pid = new_proposal_id()
    with store._lock:
        events, _ = store.read_events(session_id)
        decided = decisions(events)
        earlier = [e["proposal"]["id"] for e in events
                   if e.get("type") == "proposal" and isinstance(e.get("proposal"), dict)
                   and _key(e["proposal"]) == _key(proposal) and e["proposal"].get("id") not in decided]
        store.append(session_id, {"type": "proposal", "id": _event_id(), "proposal": {
            "id": pid, "kind": "document", "op": proposal["op"], "uuid": proposal["uuid"],
            "doc": proposal["doc"], "fields": proposal["fields"], "groups": proposal["groups"],
            "summary": proposal["summary"], "state": "pending"}})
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
            e = {**e, "proposal": {**e["proposal"], "state": d["state"] if d else "pending"},
                 "decision": ({k: d.get(k) for k in ("state", "reason", "path", "warnings", "time")}
                              if d else None)}
        out.append(e)
    return out


def context_line(event: dict) -> str | None:
    """The one system line a decision sends to the model (FR-03); None for superseded."""
    if event.get("type") != "decision":
        return None
    pid, state_ = event.get("proposal"), event.get("state")
    if state_ == "accepted":
        return f"Proposal {pid} accepted: {event.get('path') or ''}".rstrip()
    if state_ == "rejected":
        return f"Proposal {pid} rejected: {event.get('reason') or ''}".rstrip()
    return None
