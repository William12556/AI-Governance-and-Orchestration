"""
Governance model manifest loader (design-14e05e35 §5.0; change-e58fd295).

Each governance model ships ai/governance/<name>/manifest.yaml (D-04). One
model is installed per project (D-05). The engine locates the manifest next
to its own ai/engine/ folder, validates it, and reads run types, gates,
stages and paths from it. Every validation error names the file and field
and stops the engine before any model call (FR-01-05, NFR-04).

change-af917615 (FR-01): the optional task_register: block (design-7d400678
§10.2, DEP-04) holds the web GUI's task register rules: statuses (a
non-empty list of strings), initial and linked (among the statuses), paused
(a subset of them), reason_required (among the actions) and actions (keys
among the statuses, values among TASK_ACTIONS). A manifest without the
block stays valid; Manifest.task_register is then None.
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from typing import Any

import yaml

OWNERS = ("planner", "loop", "human")
BUILT_IN_GATES = ("syntax", "reviewer")
# change-3ea20c48 (amendment 1): ai/ derived from ai/core/src/; ENGINE_DIR unchanged
AI_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ENGINE_DIR = os.path.join(AI_DIR, "engine")


# change-af917615 (FR-01): the actions a task_register: rule may name
TASK_ACTIONS = ("plan", "defer", "park", "drop", "start", "resume")


class ManifestError(Exception):
    """Missing or invalid manifest. The message names the file and field."""


@dataclass
class Stage:
    id: str
    owner: str
    gates: list[str] = field(default_factory=list)
    on_blocked: str | None = None
    approval: bool = False
    evidence: dict | None = None


@dataclass
class DocumentSpec:
    """
    Template metadata of one document kind (manifest documents:;
    design-7d400678 §10.1, §14.0; change-b82c3087).
    """
    kind: str
    template: str            # absolute path of the template file
    root: str                # root key of the template's YAML block
    folder: str              # workspace folder
    prefix: str              # file-name prefix (governance P00.10)
    generated: list[str]
    fields: list[str]
    groups: dict[str, list[str]]
    approval_from: str | None
    approval_to: str | None


@dataclass
class TaskRegister:
    """
    The task register rules (manifest task_register:; design-7d400678 §10.2;
    change-af917615 FR-01).
    """
    statuses: list[str]
    initial: str
    linked: str
    paused: list[str]
    reason_required: list[str]
    actions: dict[str, list[str]]


@dataclass
class Manifest:
    path: str
    name: str
    version: str
    workspace_folders: list[str]
    writable_paths: list[str]
    run_types: dict[str, dict[str, str]]
    gates: dict[str, dict[str, Any]]
    stages: list[Stage]
    paths: dict[str, dict[str, Any]]
    # change-b82c3087: template metadata; empty when the manifest has no documents:
    documents: dict[str, DocumentSpec] = field(default_factory=dict)
    # change-9d647a8e (FR-01): help texts {stages, statuses, documents}; empty mappings without help:
    help: dict[str, dict[str, str]] = field(
        default_factory=lambda: {section: {} for section in HELP_SECTIONS})
    # change-af917615 (FR-01): task register rules; None when the manifest has no task_register:
    task_register: TaskRegister | None = None

    @property
    def model_dir(self) -> str:
        return os.path.dirname(self.path)

    def stage(self, stage_id: str) -> Stage:
        return next(s for s in self.stages if s.id == stage_id)

    def loop_stage(self) -> Stage:
        """The first stage owned by the loop (FR-02-02)."""
        return next(s for s in self.stages if s.owner == "loop")

    def next_approval_stage(self, after: str) -> Stage | None:
        """The first stage after `after` that requires operator approval."""
        ids = [s.id for s in self.stages]
        for s in self.stages[ids.index(after) + 1:]:
            if s.approval:
                return s
        return None

    def recipe_paths(self, run_type: str) -> tuple[str, str]:
        """Resolve (worker, reviewer) recipe files for a run type."""
        if run_type not in self.run_types:
            raise ManifestError(f"{self.path}: run_types.{run_type}: not declared")
        rt = self.run_types[run_type]
        return (resolve_recipe(self.model_dir, rt["worker"]),
                resolve_recipe(self.model_dir, rt["reviewer"]))


def resolve_recipe(model_dir: str, rel: str) -> str:
    """A recipe path resolves against the model folder first, then ai/engine/recipes/."""
    for base in (model_dir, os.path.join(ENGINE_DIR, "recipes")):
        candidate = os.path.normpath(os.path.join(base, rel))
        if os.path.isfile(candidate):
            return candidate
    return ""


def locate_manifest(governance_dir: str | None = None) -> str:
    """Return the single ai/governance/<name>/manifest.yaml beside the engine."""
    root = governance_dir or os.path.normpath(os.path.join(ENGINE_DIR, "..", "governance"))
    found = []
    if os.path.isdir(root):
        for name in sorted(os.listdir(root)):
            candidate = os.path.join(root, name, "manifest.yaml")
            if os.path.isfile(candidate):
                found.append(candidate)
    if not found:
        raise ManifestError(f"{root}: no governance model with a manifest.yaml")
    if len(found) > 1:
        raise ManifestError(f"{root}: more than one governance model installed "
                            f"({', '.join(os.path.basename(os.path.dirname(f)) for f in found)}); one is allowed")
    return found[0]


def _err(path: str, field_name: str, msg: str) -> ManifestError:
    return ManifestError(f"{path}: {field_name}: {msg}")


def _str_list(path: str, data: dict, key: str, required: bool) -> list[str]:
    value = data.get(key)
    if value is None:
        if required:
            raise _err(path, key, "required")
        return []
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise _err(path, key, "must be a list of non-empty strings")
    return list(value)


# --- documents: (change-b82c3087) ------------------------------------------
# manifest.py imports no other module of ai/core/src/ (test_engine_mcp copies it
# alone into an old layout), so the template's YAML block is read here.

DOCUMENT_KEYS = ("template", "root", "folder", "prefix", "generated", "fields", "groups",
                 "approval_status")
_PREFIX = re.compile(r"^[a-z]+$")
_TEMPLATE_HEADING = re.compile(r"^## Template[ \t]*$")


def _template_block(path: str) -> dict | None:
    """The first fenced yaml block after the '## Template' heading, parsed; None if absent or invalid."""
    try:
        with open(path, encoding="utf-8") as fh:
            lines = fh.read().splitlines()
    except (OSError, ValueError):
        return None
    start = next((i for i, line in enumerate(lines) if _TEMPLATE_HEADING.match(line)), None)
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
            except Exception:  # noqa: BLE001 - any parse failure, RecursionError included
                return None
            return data if isinstance(data, dict) else None
        i += 1
    return None


def _name_list(path: str, where: str, value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and v for v in value):
        raise _err(path, where, "must be a list of non-empty strings")
    return list(value)


def _load_documents(path: str, data: dict, folders: list[str]) -> dict[str, DocumentSpec]:
    """Validate the documents: block against workspace_folders and each template (change-b82c3087)."""
    if "documents" not in data:
        return {}
    raw = data["documents"]
    if not isinstance(raw, dict):
        raise _err(path, "documents", "must be a mapping of document kinds")
    model_dir = os.path.dirname(path)
    specs: dict[str, DocumentSpec] = {}
    for kind, spec in raw.items():
        base = f"documents.{kind}"
        if not isinstance(spec, dict):
            raise _err(path, base, "must be a mapping")
        for key in DOCUMENT_KEYS:
            if key not in spec:
                raise _err(path, f"{base}.{key}", "required")

        rel = spec["template"]
        if not isinstance(rel, str) or not rel:
            raise _err(path, f"{base}.template", "must be a non-empty string")
        template = os.path.normpath(os.path.join(model_dir, rel))
        if not os.path.isfile(template):
            raise _err(path, f"{base}.template", f"'{rel}' not found")
        block = _template_block(template)
        if block is None:
            raise _err(path, f"{base}.template",
                       f"'{rel}' has no valid yaml block after the '## Template' heading")

        root = spec["root"]
        if not isinstance(root, str) or not isinstance(block.get(root), dict):
            raise _err(path, f"{base}.root", f"'{root}' is not a top-level mapping key of '{rel}'")
        root_keys = block[root]
        for key in ("generated", "fields"):
            names = _name_list(path, f"{base}.{key}", spec[key])
            unknown = [n for n in names if n not in root_keys]
            if unknown:
                raise _err(path, f"{base}.{key}", f"not a key of {root}: {', '.join(unknown)}")

        groups = spec["groups"]
        if not isinstance(groups, dict):
            raise _err(path, f"{base}.groups", "must be a mapping of group to list of keys")
        for group, subkeys in groups.items():
            if group not in block or group == root:
                raise _err(path, f"{base}.groups", f"'{group}' is not a top-level key of '{rel}'")
            names = _name_list(path, f"{base}.groups.{group}", subkeys)
            value = block[group]
            unknown = [n for n in names if not isinstance(value, dict) or n not in value]
            if unknown:
                raise _err(path, f"{base}.groups.{group}",
                           f"not a key of {group}: {', '.join(unknown)}")

        folder = spec["folder"]
        if folder not in folders:
            raise _err(path, f"{base}.folder", f"'{folder}' is not in workspace_folders")
        prefix = spec["prefix"]
        if not isinstance(prefix, str) or not _PREFIX.match(prefix):
            raise _err(path, f"{base}.prefix", "must match ^[a-z]+$")

        approval = spec["approval_status"]
        if not isinstance(approval, dict) or set(approval) != {"from", "to"}:
            raise _err(path, f"{base}.approval_status", "must be a mapping with from and to")
        for end in ("from", "to"):
            if approval[end] is not None and not isinstance(approval[end], str):
                raise _err(path, f"{base}.approval_status.{end}", "must be a string or null")

        specs[str(kind)] = DocumentSpec(
            kind=str(kind), template=template, root=root, folder=folder, prefix=prefix,
            generated=list(spec["generated"]), fields=list(spec["fields"]),
            groups={str(g): list(v) for g, v in groups.items()},
            approval_from=approval["from"], approval_to=approval["to"])
    return specs


# --- help: (change-9d647a8e, FR-01; design-7d400678 §10.3) -----------------

HELP_SECTIONS = ("stages", "statuses", "documents")


def known_statuses(data: dict) -> list[str]:
    """
    The status names the manifest itself declares (change-9d647a8e, FR-01):
    the stages' evidence complete_statuses, the documents' approval_status
    values and, when present, task_register.statuses (design §10.2).
    """
    names: list[str] = []

    def add(value: Any) -> None:
        if isinstance(value, str) and value and value not in names:
            names.append(value)

    for st in data.get("stages") or []:
        evidence = st.get("evidence") if isinstance(st, dict) else None
        if isinstance(evidence, dict) and isinstance(evidence.get("complete_statuses"), list):
            for s in evidence["complete_statuses"]:
                add(s)
    documents = data.get("documents")
    if isinstance(documents, dict):
        for spec in documents.values():
            approval = spec.get("approval_status") if isinstance(spec, dict) else None
            if isinstance(approval, dict):
                add(approval.get("from"))
                add(approval.get("to"))
    register = data.get("task_register")
    if isinstance(register, dict) and isinstance(register.get("statuses"), list):
        for s in register["statuses"]:
            add(s)
    return names


def _load_help(path: str, data: dict, stage_ids: list[str],
               documents: dict[str, DocumentSpec]) -> dict[str, dict[str, str]]:
    """
    Validate help: (change-9d647a8e, FR-01). Optional; each section is a
    mapping of a known key (a stage id, a declared status, a document kind)
    to a non-empty string. An unknown section or key is an error naming it.
    A manifest without a documents: block declares no document kinds and no
    approval statuses: then unknown documents and statuses keys are dropped
    instead (the texts apply to a model that declares them), so removing
    documents: keeps the manifest loadable (change-b82c3087 FR-02).
    change-ee853b77 (FR-06): so are unknown statuses keys of a manifest
    without a task_register: block, which declares no Status keywords.
    """
    out: dict[str, dict[str, str]] = {section: {} for section in HELP_SECTIONS}
    if "help" not in data or data["help"] is None:
        return out
    raw = data["help"]
    if not isinstance(raw, dict):
        raise _err(path, "help", "must be a mapping of stages, statuses and documents")
    known = {"stages": stage_ids, "statuses": known_statuses(data), "documents": list(documents)}
    for section, texts in raw.items():
        if section not in HELP_SECTIONS:
            raise _err(path, f"help.{section}", f"unknown section; allowed: {', '.join(HELP_SECTIONS)}")
        if texts is None:
            continue
        if not isinstance(texts, dict):
            raise _err(path, f"help.{section}", "must be a mapping of names to texts")
        for key, text in texts.items():
            if str(key) not in known[section]:
                if "documents" not in data and section in ("documents", "statuses"):
                    continue
                if section == "statuses" and "task_register" not in data:  # change-ee853b77 (FR-06)
                    continue
                raise _err(path, f"help.{section}.{key}", f"unknown key '{key}'")
            if not isinstance(text, str) or not text.strip():
                raise _err(path, f"help.{section}.{key}", "must be a non-empty string")
            out[section][str(key)] = text.strip()
    return out


def _load_task_register(path: str, data: dict) -> TaskRegister | None:
    """Validate the task_register: block (change-af917615, FR-01); None when absent."""
    if "task_register" not in data:
        return None
    raw = data["task_register"]
    base = "task_register"
    if not isinstance(raw, dict):
        raise _err(path, base, "must be a mapping")
    statuses = raw.get("statuses")
    if not isinstance(statuses, list) or not statuses or not all(isinstance(v, str) and v for v in statuses):
        raise _err(path, f"{base}.statuses", "must be a non-empty list of non-empty strings")
    if len(set(statuses)) != len(statuses):
        raise _err(path, f"{base}.statuses", "must not repeat a status")
    for key in ("initial", "linked"):
        value = raw.get(key)
        if not isinstance(value, str) or value not in statuses:
            raise _err(path, f"{base}.{key}", f"must be one of the statuses: {', '.join(statuses)}")
    paused = raw.get("paused", [])
    if not isinstance(paused, list) or not all(isinstance(v, str) for v in paused):
        raise _err(path, f"{base}.paused", "must be a list of statuses")
    unknown = [v for v in paused if v not in statuses]
    if unknown:
        raise _err(path, f"{base}.paused", f"not a status: {', '.join(unknown)}")
    reasons = raw.get("reason_required", [])
    if not isinstance(reasons, list) or not all(isinstance(v, str) for v in reasons):
        raise _err(path, f"{base}.reason_required", "must be a list of actions")
    unknown = [v for v in reasons if v not in TASK_ACTIONS]
    if unknown:
        raise _err(path, f"{base}.reason_required",
                   f"not an action: {', '.join(unknown)}; actions: {', '.join(TASK_ACTIONS)}")
    actions = raw.get("actions")
    if not isinstance(actions, dict):
        raise _err(path, f"{base}.actions", "must be a mapping of status to a list of actions")
    out: dict[str, list[str]] = {}
    for status, allowed in actions.items():
        if status not in statuses:
            raise _err(path, f"{base}.actions", f"'{status}' is not a status")
        where = f"{base}.actions.{status}"
        if not isinstance(allowed, list) or not all(isinstance(v, str) for v in allowed):
            raise _err(path, where, "must be a list of actions")
        unknown = [v for v in allowed if v not in TASK_ACTIONS]
        if unknown:
            raise _err(path, where, f"not an action: {', '.join(unknown)}; actions: {', '.join(TASK_ACTIONS)}")
        out[str(status)] = list(allowed)
    return TaskRegister(statuses=list(statuses), initial=raw["initial"], linked=raw["linked"],
                        paused=list(paused), reason_required=list(reasons), actions=out)


def load_manifest(path: str) -> Manifest:
    """Load and validate a manifest file."""
    try:
        with open(path) as fh:
            data = yaml.safe_load(fh)
    except OSError as e:
        raise ManifestError(f"{path}: cannot be read: {e}") from e
    except yaml.YAMLError as e:
        raise ManifestError(f"{path}: invalid YAML: {e}") from e
    except RecursionError as e:  # change-9377f9b9 (audit-e4428fd5 F-01)
        raise ManifestError(f"{path}: invalid YAML: nesting too deep") from e
    except (ValueError, TypeError, OverflowError) as e:
        # change-f68d51c2 (audit-9377f9b9-followup F-01): a scalar the
        # constructor cannot convert (an invalid date, for one)
        first = (str(e).splitlines() or [type(e).__name__])[0]
        raise ManifestError(f"{path}: invalid YAML: {first}") from e
    if not isinstance(data, dict):
        raise ManifestError(f"{path}: must be a mapping")

    model = data.get("model")
    if not isinstance(model, dict) or not model.get("name") or model.get("version") in (None, ""):
        raise _err(path, "model", "name and version are required")

    folders = _str_list(path, data, "workspace_folders", required=True)
    for f in folders:
        if f.startswith("/") or ".." in f.split("/"):
            raise _err(path, "workspace_folders", f"'{f}' must be a relative path inside ai/workspace/")
    writable = _str_list(path, data, "writable_paths", required=False)
    for w in writable:  # change-82dbf16a (L-03)
        parts = [x for x in w.split("/") if x]
        if w.startswith("/") or ".." in parts or not parts or parts == ["."]:
            raise _err(path, "writable_paths", f"'{w}' must be a relative path below the project root")

    model_dir = os.path.dirname(path)
    run_types = data.get("run_types")
    if not isinstance(run_types, dict) or not run_types:
        raise _err(path, "run_types", "at least one run type is required")
    for rt_name, rt in run_types.items():
        if not isinstance(rt, dict):
            raise _err(path, f"run_types.{rt_name}", "must be a mapping with worker and reviewer")
        for role in ("worker", "reviewer"):
            rel = rt.get(role)
            if not isinstance(rel, str) or not rel:
                raise _err(path, f"run_types.{rt_name}.{role}", "required")
            if not resolve_recipe(model_dir, rel):
                raise _err(path, f"run_types.{rt_name}.{role}", f"recipe '{rel}' not found")

    gates = data.get("gates") or {}
    if not isinstance(gates, dict):
        raise _err(path, "gates", "must be a mapping")
    for g_name, g in gates.items():
        if g_name in BUILT_IN_GATES:
            raise _err(path, f"gates.{g_name}", "name is reserved for a built-in gate")
        if not isinstance(g, dict) or not isinstance(g.get("command"), str) or not g["command"].strip():
            raise _err(path, f"gates.{g_name}.command", "required")
        timeout = g.get("timeout_seconds", 300)
        if not isinstance(timeout, (int, float)) or timeout <= 0:
            raise _err(path, f"gates.{g_name}.timeout_seconds", "must be a positive number")

    raw_stages = data.get("stages")
    if not isinstance(raw_stages, list) or not raw_stages:
        raise _err(path, "stages", "at least one stage is required")
    stages: list[Stage] = []
    ids: list[str] = []
    for i, st in enumerate(raw_stages):
        where = f"stages[{i}]"
        if not isinstance(st, dict) or not isinstance(st.get("id"), str) or not st["id"]:
            raise _err(path, f"{where}.id", "required")
        if st["id"] in ids:
            raise _err(path, f"{where}.id", f"duplicate stage id '{st['id']}'")
        if st.get("owner") not in OWNERS:
            raise _err(path, f"{where}.owner", f"must be one of {', '.join(OWNERS)}")
        st_gates = st.get("gates") or []
        if not isinstance(st_gates, list):
            raise _err(path, f"{where}.gates", "must be a list")
        for g in st_gates:
            # change-e4428fd5 (audit-caab2052 L-11): type check before the membership test
            if not isinstance(g, str):
                raise _err(path, f"{where}.gates", "entries must be strings")
            if g not in BUILT_IN_GATES and g not in gates:
                raise _err(path, f"{where}.gates", f"gate '{g}' is neither built in nor declared under gates")
        if st["owner"] == "loop" and "reviewer" not in st_gates:
            raise _err(path, f"{where}.gates", "a loop stage requires the reviewer gate")
        evidence = st.get("evidence")
        if evidence is not None:
            if not isinstance(evidence, dict) or not evidence.get("folder") or not evidence.get("prefix"):
                raise _err(path, f"{where}.evidence", "folder and prefix are required")
            if evidence["folder"] not in folders:
                raise _err(path, f"{where}.evidence.folder", f"'{evidence['folder']}' is not in workspace_folders")
            if "status_field" in evidence and not isinstance(evidence.get("complete_statuses"), list):
                raise _err(path, f"{where}.evidence.complete_statuses", "required with status_field")
        stages.append(Stage(id=st["id"], owner=st["owner"], gates=list(st_gates),
                            on_blocked=st.get("on_blocked"), approval=bool(st.get("approval", False)),
                            evidence=evidence))
        ids.append(st["id"])
    for i, st in enumerate(stages):
        if st.on_blocked is not None and st.on_blocked not in ids[:i]:
            raise _err(path, f"stages[{i}].on_blocked", f"'{st.on_blocked}' is not an earlier stage")
    if not any(s.owner == "loop" for s in stages):
        raise _err(path, "stages", "at least one stage owned by the loop is required")

    paths = data.get("paths") or {}
    if not isinstance(paths, dict):
        raise _err(path, "paths", "must be a mapping")
    for p_name, p in paths.items():
        where = f"paths.{p_name}"
        if not isinstance(p, dict) or not isinstance(p.get("stages"), list) or not p["stages"]:
            raise _err(path, f"{where}.stages", "required")
        unknown = [s for s in p["stages"] if s not in ids]
        if unknown:
            raise _err(path, f"{where}.stages", f"unknown stage(s): {', '.join(map(str, unknown))}")
        if [s for s in ids if s in p["stages"]] != p["stages"]:
            raise _err(path, f"{where}.stages", "must follow the stage order")
        if p.get("detect") not in p["stages"]:
            raise _err(path, f"{where}.detect", "must name a stage on the path")

    documents = _load_documents(path, data, folders)  # change-b82c3087
    task_register = _load_task_register(path, data)  # change-af917615 (FR-01)
    # change-ee853b77 (FR-06): after task_register, so that an error of that block is named first
    help_texts = _load_help(path, data, ids, documents)  # change-9d647a8e (FR-01)

    return Manifest(path=path, name=str(model["name"]), version=str(model["version"]),
                    workspace_folders=folders, writable_paths=writable, run_types=run_types,
                    gates=gates, stages=stages, paths=paths, documents=documents,
                    help=help_texts, task_register=task_register)
