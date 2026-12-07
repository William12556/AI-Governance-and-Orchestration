"""
Document writer of accepted proposals (design-7d400678 §7.2, §7.3, §10.1;
requirements FR-04, FR-05-01, CON-08, NFR-05; change-22173e83).

apply() writes one accepted proposal (chat/proposals.py) into ai/workspace/:

    create   ai/workspace/<folder>/<prefix>-<uuid>-<slug>.md (P00.10): the
             line 'Created: <YYYY Month D>', a blank line, one fenced yaml
             block, a blank line and the template's footer (its last line
             starting with 'Copyright'). The block is the template's YAML
             (root and groups in template order) with its defaults, the
             proposal's fields and groups merged in and the generated
             fields filled (FR-04); version_history and metadata only when
             the template has them. A uuid of null chooses an unused 8-hex
             uuid (FR-08).
    group    replaces one group (or the root fields) inside the first yaml
             block of the existing document; every byte outside the block
             is kept; a version_history entry is appended when the document
             has version_history. A revision of a document whose status is
             the manifest's approval_status.to sets it back to .from (FR-07).
    reciprocal  the references the templates declare in the other document
             of the work item, unless it is closed (FR-05).

Every write goes through write_atomic (NFR-05). After the writes the linter
runs as a subprocess ('<python> ai/engine/src/linter.py ai/workspace' from
the project root, timeout LINTER_TIMEOUT s); an ERROR on a written file, a
linter that cannot run or any failure undoes every write of the accept
(previous bytes restored through write_atomic, created files removed) and
raises WriteError. Findings on other files are ignored. Nothing here
approves; approvals.yaml is never written (CON-08). The GUI imports no
engine code: the linter is run, never imported.
"""

from __future__ import annotations

import copy
import datetime
import os
import re
import secrets
import subprocess
import sys
from pathlib import Path
from typing import Any

import yaml

from atomic import write_atomic
from chat import proposals
from services import documents

WORKSPACE_REL = documents.WORKSPACE_REL
LINTER_REL = "ai/engine/src/linter.py"
LINTER_TIMEOUT = 120.0
SLUG_CHARS = 40
_FINDING = re.compile(r"^(ERROR|WARN)\s+\[[^\]]*\] (.*)$")
_SUMMARY = re.compile(r"^\s*\d+ error\(s\)\s+\d+ warning\(s\)")
# FR-05 (amendment 1): kind created -> (other kind, keys set in its root's coupled_docs)
RECIPROCAL = {"change": ("issue", ("change_ref", "change_iteration")),
              "result": ("test", ("result_ref",))}


class WriteError(Exception):
    """A refused or undone accept: HTTP status, message and the linter findings on the written files."""

    def __init__(self, status: int, message: str, findings: list[str] | None = None) -> None:
        super().__init__(message)
        self.status = status
        self.message = message
        self.findings = list(findings or [])


# --- helpers ---

def created_line(day: datetime.date) -> str:
    """'Created: <YYYY Month D>' as the dev/ documents."""
    return f"Created: {day.year} {day.strftime('%B')} {day.day}"


def slug(title: Any, kind: str) -> str:
    """lowercase a-z0-9 and hyphens, at most SLUG_CHARS characters; the kind when nothing is left."""
    text = re.sub(r"[^a-z0-9]+", "-", str(title or "").lower()).strip("-")
    text = text[:SLUG_CHARS].strip("-")
    return text or kind


def footer(template_path: str) -> str:
    """The last line of the template file that starts with 'Copyright' (amendment 1)."""
    lines = Path(template_path).read_text(encoding="utf-8").splitlines()
    found = [ln for ln in lines if ln.startswith("Copyright")]
    if not found:
        raise WriteError(500, f"{template_path}: no line starting with 'Copyright'")
    return found[-1]


def dump(data: dict) -> str:
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=1000)


def _random_uuid() -> str:
    return secrets.token_hex(4)


def choose_uuid(project_root: str | Path, attempts: int = 1000) -> str:
    """An 8-hex uuid that no file name in ai/workspace/ (closed/ folders included) contains (FR-08)."""
    names: list[str] = []
    for _dirpath, _dirs, files in os.walk(Path(project_root) / WORKSPACE_REL):
        names += files
    for _ in range(attempts):
        candidate = _random_uuid()
        if not any(candidate in name for name in names):
            return candidate
    raise WriteError(500, "no unused work item uuid found")


def _yaml_span(lines: list[str]) -> tuple[int, int] | None:
    """(index of the opening fence line, index of the closing fence line) of the first yaml block."""
    i = 0
    while i < len(lines):
        stripped = lines[i].strip()
        if stripped.startswith("```"):
            info = stripped[3:].strip()
            j = i + 1
            while j < len(lines) and lines[j].strip() != "```":
                j += 1
            if info == "yaml":
                return (i, j) if j < len(lines) else None
            i = j
        i += 1
    return None


def _status_path(manifest: Any, spec: Any) -> str:
    """The stage's evidence status_field for the kind's prefix, else '<root>.status' (FR-07)."""
    for st in manifest.stages:
        ev = st.evidence or {}
        if ev.get("prefix") == spec.prefix and ev.get("status_field"):
            return str(ev["status_field"])
    return f"{spec.root}.status"


def _get(data: Any, dotted: str) -> Any:
    for key in dotted.split("."):
        if not isinstance(data, dict):
            return None
        data = data.get(key)
    return data


def _set(data: dict, dotted: str, value: Any) -> None:
    keys = dotted.split(".")
    for key in keys[:-1]:
        if not isinstance(data.get(key), dict):
            data[key] = {}
        data = data[key]
    data[keys[-1]] = value


def _next_version(history: list) -> str:
    """Minor version + 1 of the last entry ('1.0' -> '1.1'); '1.1' when it cannot be read."""
    last = history[-1].get("version") if history and isinstance(history[-1], dict) else None
    m = re.match(r"^\s*(\d+)(?:\.(\d+))?", str(last or ""))
    if not m:
        return "1.1"
    return f"{m.group(1)}.{int(m.group(2) or 0) + 1}"


def _iteration(project_root: str | Path, manifest: Any, doc: dict) -> int:
    data = proposals._current(project_root, doc["path"])
    value = _get(data, f"{manifest.documents[doc['kind']].root}.iteration")
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 1 else 1


def _revise_text(text: str, change) -> str:
    """text with its first yaml block replaced by change(data) dumped; every other byte kept."""
    lines = text.splitlines(keepends=True)
    span = _yaml_span(lines)
    if span is None:
        raise WriteError(409, "the document has no yaml block to revise")
    start, end = span
    try:
        data = yaml.safe_load("".join(lines[start + 1:end]))
    except Exception as e:  # noqa: BLE001 - any parse failure
        raise WriteError(409, f"the document's yaml block does not parse: "
                              f"{(str(e).splitlines() or [type(e).__name__])[0]}") from None
    if not isinstance(data, dict):
        raise WriteError(409, "the document's yaml block is not a mapping")
    change(data)
    return "".join(lines[:start + 1]) + dump(data) + "".join(lines[end:])


def _insert(data: dict, key: str, value: Any, before: tuple[str, ...]) -> dict:
    """A new mapping: data with key set; a new key goes before the first of `before` present, else at the end."""
    if key in data or not any(b in data for b in before):
        return {**data, key: value}
    out: dict = {}
    for k, v in data.items():
        if k in before and key not in out:
            out[key] = value
        out[k] = v
    return out


# --- plan ---

def _create(project_root: Path, manifest: Any, proposal: dict, pid: str, uuid: str,
            today: datetime.date) -> tuple[str, str, int]:
    """(project-relative path, content, iteration) of a new document."""
    kind = proposal["doc"]
    spec = manifest.documents[kind]
    block, _ = proposals.template(spec)
    day = today.isoformat()
    root = proposals.merge(block.get(spec.root) or {}, proposal["fields"])
    if "id" in spec.generated:
        root["id"] = f"{spec.prefix}-{uuid}"
    if "date" in spec.generated:
        root["date"] = day
    if "iteration" in spec.generated:
        root["iteration"] = 1
    if "coupled_docs" in spec.generated and "coupled_docs" in root:
        source = root.get("source_ref")
        if kind == "prompt" and isinstance(source, str) and source.startswith("design-"):
            del root["coupled_docs"]  # T03 Schema allOf/if-then: omitted for a design source
        elif isinstance(root["coupled_docs"], dict):
            coupled = root["coupled_docs"]
            for key in list(coupled):
                other = key[:-len("_ref")] if key.endswith("_ref") else None
                if other not in manifest.documents:
                    continue
                found = proposals.active_or_any(project_root, manifest, other, uuid)
                coupled[key] = f"{manifest.documents[other].prefix}-{uuid}" if found else ""
                if f"{other}_iteration" in coupled:
                    coupled[f"{other}_iteration"] = (_iteration(project_root, manifest, found)
                                                     if found else None)
    data: dict = {}
    for key, default in block.items():
        if key == spec.root:
            data[key] = root
        elif key == "version_history":
            data[key] = [{"version": "1.0", "date": day, "changes": [f"Initial {kind} (proposal {pid})"]}]
        elif key == "metadata":
            meta = copy.deepcopy(default) if isinstance(default, dict) else {}
            meta["schema_type"] = kind
            data[key] = meta
        elif key in proposal["groups"]:
            data[key] = proposals.merge(default, proposal["groups"][key])
        else:
            data[key] = copy.deepcopy(default)
    name = f"{spec.prefix}-{uuid}-{slug(root.get('title'), kind)}.md"
    rel = f"{WORKSPACE_REL}/{spec.folder}/{name}"
    content = f"{created_line(today)}\n\n```yaml\n{dump(data)}```\n\n{footer(spec.template)}\n"
    return rel, content, int(root.get("iteration") or 1)


def _revise(project_root: Path, manifest: Any, proposal: dict, pid: str,
            today: datetime.date) -> tuple[str, str, dict | None]:
    """(path, new content, status reset or None) of a group revision."""
    kind = proposal["doc"]
    spec = manifest.documents[kind]
    target = proposals.active_document(project_root, manifest, kind, proposal["uuid"])
    if target is None:
        raise WriteError(409, f"no active {kind} document for {proposal['uuid']}")
    name, value = next(iter(proposal["groups"].items()))
    status_path = _status_path(manifest, spec)
    reset: dict | None = None

    def change(data: dict) -> None:
        nonlocal reset
        if name == proposals.ROOT_GROUP:
            root = data.get(spec.root) if isinstance(data.get(spec.root), dict) else {}
            root.update(copy.deepcopy(value))
            data[spec.root] = root
        else:
            existing = data.get(name)
            new = ({**existing, **copy.deepcopy(value)} if isinstance(existing, dict) and isinstance(value, dict)
                   else copy.deepcopy(value))
            ordered = _insert(data, name, new, documents.GENERATED_GROUPS)
            data.clear()
            data.update(ordered)
        if spec.approval_to is not None and _get(data, status_path) == spec.approval_to:
            _set(data, status_path, spec.approval_from)  # FR-07: approvals.yaml is not touched
            reset = {"field": status_path, "from": spec.approval_to, "to": spec.approval_from}
        history = data.get("version_history")
        if isinstance(history, list):
            history.append({"version": _next_version(history), "date": today.isoformat(),
                            "changes": [f"Revised {name} (proposal {pid})"]})

    path = Path(project_root) / target["path"]
    text = _revise_text(path.read_text(encoding="utf-8"), change)
    return target["path"], text, reset


def _reciprocal(project_root: Path, manifest: Any, kind: str, uuid: str,
                iteration: int) -> tuple[str, str] | None:
    """(path, content) of the other document's reciprocal reference (FR-05), or None."""
    if kind not in RECIPROCAL:
        return None
    other, keys = RECIPROCAL[kind]
    if other not in manifest.documents:
        return None
    doc = proposals.active_document(project_root, manifest, other, uuid)
    if doc is None:
        return None  # none, or closed: a closed document is never changed (P00.14)
    spec = manifest.documents[other]
    ref = f"{manifest.documents[kind].prefix}-{uuid}"

    def change(data: dict) -> None:
        root = data.get(spec.root)
        if not isinstance(root, dict):
            raise WriteError(409, f"{doc['path']}: {spec.root} is not a mapping")
        coupled = root.get("coupled_docs") if isinstance(root.get("coupled_docs"), dict) else {}
        coupled[keys[0]] = ref
        if len(keys) > 1:
            coupled[keys[1]] = iteration
        root["coupled_docs"] = coupled

    path = Path(project_root) / doc["path"]
    return doc["path"], _revise_text(path.read_text(encoding="utf-8"), change)


# --- linter ---

def run_linter(project_root: str | Path, python: str | None = None,
               timeout: float = LINTER_TIMEOUT) -> list[str]:
    """The finding lines of '<python> ai/engine/src/linter.py ai/workspace'; WriteError 500 if it cannot run."""
    try:
        proc = subprocess.run([python or sys.executable, LINTER_REL, WORKSPACE_REL], cwd=str(project_root),
                              capture_output=True, text=True, errors="replace", timeout=timeout)
    except subprocess.TimeoutExpired:
        raise WriteError(500, f"Linter: did not finish within {timeout:g} s") from None
    except OSError as e:
        raise WriteError(500, f"Linter: cannot run: {e.strerror or e}") from None
    lines = proc.stdout.splitlines()
    if proc.returncode not in (0, 1) or not any(_SUMMARY.match(ln) for ln in lines):
        detail = (proc.stderr.strip().splitlines() or [f"exit status {proc.returncode}"])[-1]
        raise WriteError(500, f"Linter: cannot run: {detail}")
    return [ln for ln in lines if _FINDING.match(ln)]


def findings_on(lines: list[str], paths: list[str]) -> list[str]:
    """The finding lines whose path is one of paths (project-relative, as the linter prints them)."""
    out = []
    for line in lines:
        rest = _FINDING.match(line).group(2)
        if any(rest.startswith(f"{p}: ") for p in paths):
            out.append(line)
    return out


# --- apply ---

def _undo(project_root: Path, previous: list[tuple[str, bytes | None]]) -> None:
    for rel, before in reversed(previous):
        path = project_root / rel
        try:
            if before is None:
                path.unlink(missing_ok=True)
            else:
                write_atomic(path, before)
        except OSError:
            pass  # best effort: the remaining writes are still undone


def apply(project_root: str | Path, manifest: Any, proposal: dict, pid: str, *,
          today: datetime.date | None = None, python: str | None = None,
          timeout: float = LINTER_TIMEOUT) -> dict[str, Any]:
    """
    Write an accepted, validated proposal; returns {path, uuid, written,
    warnings, status_reset}. Raises WriteError (nothing left written).
    """
    root = Path(project_root)
    today = today or datetime.date.today()
    reset = None
    planned: list[tuple[str, str]] = []
    if proposal["op"] == "create":
        uuid = proposal["uuid"] or choose_uuid(root)
        rel, content, iteration = _create(root, manifest, proposal, pid, uuid, today)
        if (root / rel).exists():
            raise WriteError(409, f"{rel} exists")
        planned.append((rel, content))
        other = _reciprocal(root, manifest, proposal["doc"], uuid, iteration)
        if other is not None:
            planned.append(other)
    else:
        uuid = proposal["uuid"]
        rel, content, reset = _revise(root, manifest, proposal, pid, today)
        planned.append((rel, content))

    previous: list[tuple[str, bytes | None]] = []
    try:
        for path_rel, text in planned:
            path = root / path_rel
            before = path.read_bytes() if path.exists() else None
            path.parent.mkdir(parents=True, exist_ok=True)
            previous.append((path_rel, before))
            write_atomic(path, text)
        written = [p for p, _ in planned]
        mine = findings_on(run_linter(root, python, timeout), written)
        errors = [ln for ln in mine if ln.startswith("ERROR")]
        if errors:
            raise WriteError(422, f"Linter: {errors[0]}", mine)
    except BaseException:
        _undo(root, previous)
        raise
    return {"path": rel, "uuid": uuid, "written": written,
            "warnings": [ln for ln in mine if ln.startswith("WARN")], "status_reset": reset}
