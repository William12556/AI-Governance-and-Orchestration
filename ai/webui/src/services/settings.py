"""
Settings service of the web GUI (design-7d400678 §7.11; requirements
FR-13-02 to FR-13-04, FR-13-08; change-3da86f31 FR-02).

view() gives what the Settings screen shows and edits: values, read from
one content of ai/config.yaml, with its revision; the defaults; the
providers without any key; the fields that are locked.

    values: {roles: {worker, reviewer: '<provider>/<model>' | None},
             planner: '<provider>/<model>' | None,
             gates: {<manifest gate>: command | ''},
             loop: {<LOOP_KEYS>: value | None}, readable_paths: [...],
             log_patterns: [...], test_targets: [{...}], port,
             framework_path}

A field is named by its path in values: roles.worker, gates.pytest,
loop.max_iterations, port; test targets as test_targets.<index>.<key>. A
value whose type does not fit its field is locked: shown as text, not
editable and never part of a write.

validate() checks a whole draft and returns every error as {field,
message}; the rules of readable paths, log patterns and test targets are
those of services/logs.py and services/tests.py. changes() gives the
changes of services/config_writer.py for the values that differ.
ChatService.save_settings (chat/runner.py) writes them (FR-03).
change-a4efecdd (FR-09): the roles, the planner and framework_path are
checked only when the draft changes them, except that a role must be set;
notes() names the problems of the unchanged ones, which do not stop a save.

No write, no model call, no network; framework_path is only looked at.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import math
import os
import shlex
import unicodedata
from pathlib import Path
from typing import Any

from providers import ROLES, ConfigError

from chat import binding
from services import config_writer, logs, tests

LOOP_KEYS = config_writer.LOOP_KEYS
PORT = 8731  # server.DEFAULT_PORT
PORT_MIN, PORT_MAX = 1024, 65535
TIMEOUT_MAX = 86400
# what the engine does without a loop: key (orchestrator.main_async), as text
LOOP_DEFAULTS = {
    "max_iterations": "required",
    "phase_max_iterations": "same as max_iterations",
    "mcp_error_threshold": "3",
    "mcp_timeout_seconds": "120",
    "max_tool_calls_per_iteration": "10",
    "phase_duration_minutes": "no limit",
}
BINDINGS = (*(f"roles.{role}" for role in ROLES), "planner")
EXTERNAL = (*BINDINGS, "framework_path")  # change-a4efecdd (FR-09)
NOT_SAVED = "Settings not saved"


class SettingsError(Exception):
    """A refused save (FR-03): the HTTP status, every error as {field, message}, whether the file changed."""

    def __init__(self, status: int, errors: list[dict[str, str]], changed: bool = False) -> None:
        super().__init__("; ".join(e["message"] for e in errors))
        self.status = status
        self.errors = errors
        self.changed = changed


def _error(field: str, message: str) -> dict[str, str]:
    return {"field": field, "message": message}


def _label(field: str) -> str:
    """A field of EXTERNAL as the messages name it: 'worker', 'framework path'."""
    return field.rpartition(".")[2].replace("_", " ")


def get(values: dict[str, Any], field: str) -> Any:
    """The value of a field in values."""
    group, _, name = field.partition(".")
    return values[group][name] if name else values[group]


def fields(values: dict[str, Any]) -> list[str]:
    """Every field name of values, in the order of the screen's tabs."""
    out = []
    for group, value in values.items():
        out += [f"{group}.{name}" for name in value] if isinstance(value, dict) else [group]
    return out


# --- view ---

def _is_whole(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_plain(value: Any) -> bool:
    """True for a value JSON can carry unchanged."""
    if isinstance(value, dict):
        return all(isinstance(k, str) and _is_plain(v) for k, v in value.items())
    if isinstance(value, list):
        return all(_is_plain(v) for v in value)
    return value is None or isinstance(value, (str, int)) or (isinstance(value, float) and math.isfinite(value))


def _read(project_root: str | Path) -> tuple[dict[str, Any], str | None, str | None]:
    """(configuration, revision, error text), all of one reading of ai/config.yaml."""
    path = Path(project_root) / config_writer.CONFIG_REL
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        return {}, None, config_writer.NOT_FOUND
    except OSError as e:
        return {}, None, f"ai/config.yaml: cannot be read: {e.strerror or type(e).__name__}"
    revision = config_writer.revision_of(raw)
    try:
        config = binding.parse_config(raw.decode("utf-8"))
        binding.providers_config(config)
    except UnicodeDecodeError:
        return {}, revision, "ai/config.yaml: not UTF-8 text"
    except (ConfigError, RecursionError, ValueError) as e:
        return {}, revision, (str(e).splitlines() or [type(e).__name__])[0]
    return config, revision, None


def _binding(entry: Any) -> str | None:
    """'<provider>/<model>' of a {provider, model} mapping, or None."""
    provider, model = entry.get("provider"), entry.get("model")
    return binding.model_key(str(provider), str(model)) if provider and model else None


def _values(manifest: Any, config: dict[str, Any]) -> tuple[dict[str, Any], dict[str, str]]:
    """(values, locked) of a configuration (module docstring)."""
    locked: dict[str, str] = {}

    def block(name: str) -> dict[str, Any]:
        """A top-level mapping; {} when absent, null or something else."""
        return config[name] if isinstance(config.get(name), dict) else {}

    def bad(name: str) -> str | None:
        """Why the fields below a top-level key cannot be edited."""
        if config.get(name) is None or isinstance(config[name], dict):
            return None
        return f"{name}: must be a mapping; edit ai/config.yaml by hand"

    def take(field: str, key: str, value: Any, fits: bool, empty: Any, kind: str, reason: str | None) -> Any:
        """value when it fits; empty for null; else the field is locked and the value shown as text."""
        if reason is None and value is not None and not (fits and _is_plain(value)):
            reason = f"{key}: must be {kind}; edit ai/config.yaml by hand"
        if reason is None:
            return empty if value is None else value
        locked[field] = reason
        return empty if value is None else str(value)

    roles: dict[str, str | None] = {}
    bound = binding.engine_roles(config)
    for role in ROLES:
        field = f"roles.{role}"
        entry = block("roles").get(role)
        if entry is not None and not isinstance(entry, dict) or bad("roles"):
            roles[role] = take(field, field, entry, False, None, "a mapping {provider, model}", bad("roles"))
        else:
            roles[role] = binding.model_key(*bound[role]) if role in bound else None

    webui, webui_bad = block("webui"), bad("webui")
    entry = webui.get("planner")
    if webui_bad or entry is not None and not isinstance(entry, dict):
        planner = take("planner", "webui.planner", entry, False, None, "a mapping {provider, model}", webui_bad)
    elif isinstance(entry, dict):
        planner = _binding(entry)
    else:  # the legacy omlx: block, or none
        found = binding.planner_binding({**config, "webui": None})
        planner = _binding(found) if found else None

    gates = {}
    for name in manifest.gates:
        gate, reason = block("gates").get(name), bad("gates")
        if reason is None and gate is not None and not isinstance(gate, dict):
            reason = f"gates.{name}: must be a mapping; edit ai/config.yaml by hand"
        command = gate.get("command") if isinstance(gate, dict) else gate
        gates[name] = take(f"gates.{name}", f"gates.{name}.command", command, isinstance(command, str), "",
                           "a text", reason)
    loop = {key: take(f"loop.{key}", f"loop.{key}", block("loop").get(key), _is_whole(block("loop").get(key)),
                      None, "a whole number", bad("loop"))
            for key in LOOP_KEYS}

    def of_webui(name: str, empty: Any, kind: str, fits: Any) -> Any:
        value = webui.get(name)
        return take(name, f"webui.{name}", value, fits(value), empty, kind, webui_bad)

    def list_of(kind: type) -> Any:
        return lambda value: isinstance(value, list) and all(isinstance(v, kind) for v in value)

    return {"roles": roles, "planner": planner, "gates": gates, "loop": loop,
            "readable_paths": of_webui("readable_paths", [], "a list of texts", list_of(str)),
            "log_patterns": of_webui("log_patterns", [], "a list of texts", list_of(str)),
            "test_targets": of_webui("test_targets", [], "a list of mappings", list_of(dict)),
            "port": of_webui("port", PORT, "a whole number", _is_whole),
            "framework_path": of_webui("framework_path", "", "a text", lambda v: isinstance(v, str))}, locked


def _endpoint(pcfg: dict[str, Any]) -> str | None:
    try:
        return binding.endpoint(pcfg.get("base_url"))
    except ValueError:  # a port that is no number
        return None


def view(project_root: str | Path, manifest: Any) -> dict[str, Any]:
    """
    {revision, values, defaults, locked, providers, builtin_gates, error}
    (module docstring). When ai/config.yaml cannot be read, error says why
    and values is empty. No key value (NFR-02). Blocking.
    """
    config, revision, error = _read(project_root)
    values, locked = ({}, {}) if error else _values(manifest, config)
    providers = [{"name": str(name), "kind": str(p["kind"]) if p.get("kind") else None, "endpoint": _endpoint(p),
                  "key_source": binding.key_source(config, name)}
                 for name, p in binding.providers_config(config).items() if isinstance(p, dict)]
    return {"revision": revision, "values": values, "locked": locked, "error": error,
            "defaults": {"gates": {name: g["command"] for name, g in manifest.gates.items()},
                         "loop": dict(LOOP_DEFAULTS), "port": PORT},
            "providers": providers,
            "builtin_gates": [g for g in manifest.loop_stage().gates if g not in manifest.gates]}


# --- validation ---

def shape_errors(values: dict[str, Any], draft: Any) -> list[dict[str, str]]:
    """Errors when draft has not exactly the fields of values (FR-03)."""
    def compare(have: Any, want: dict[str, Any], prefix: str) -> list[dict[str, str]]:
        name = prefix.rstrip(".") or "values"
        if not isinstance(have, dict):
            return [_error(name, f"{name}: must be an object")]
        out = [_error(prefix + k, f"{prefix}{k}: missing") for k in want if k not in have]
        out += [_error(prefix + k, f"{prefix}{k}: unknown field") for k in have if k not in want]
        for key, value in want.items():
            if isinstance(value, dict) and key in have:
                out += compare(have[key], value, f"{prefix}{key}.")
        return out
    return compare(draft, values, "")


def _text_problem(value: Any) -> str | None:
    """Why a text cannot be written on one line of the file, else None (FR-01); lists and mappings: any text in them."""
    if isinstance(value, dict):
        value = list(value.values())
    if isinstance(value, list):
        return next((p for p in map(_text_problem, value) if p), None)
    for c in value if isinstance(value, str) else "":
        if unicodedata.category(c) in ("Cc", "Zl", "Zp", "Cs") or c in "\ufeff\ufffe\uffff":
            return f"the character U+{ord(c):04X} cannot be written"
    return None


def _whole_problem(value: Any, low: int, high: int | None) -> str | None:
    if _is_whole(value) and value >= low and (high is None or value <= high):
        return None
    if high is None:
        return f"must be a whole number of at least {low}"
    return f"must be a whole number between {low} and {high}"


def _binding_problem(value: Any, listing: dict[str, Any]) -> str | None:
    """The rule of a role or the planner: a usable listed model (binding.find_model)."""
    if value is None:
        return "no model is selected"
    parts = binding.split_model_key(value)
    if parts is None:
        return "must be '<provider>/<model>'"
    entry = next((p for p in listing.get("providers", []) if p["name"] == parts[0]), None)
    if entry is None:
        return f"provider {parts[0]} is not configured"
    if not entry["usable"]:
        return f"provider {parts[0]}: {entry['reason']}"
    if entry["error"]:
        return f"provider {parts[0]} did not answer: {entry['error']}"
    if binding.find_model(listing, value) is None:
        return f"model {parts[1]} is not offered by {parts[0]}"
    return None


def _gate_problem(value: Any) -> str | None:
    if not isinstance(value, str):
        return "must be a text"
    if not value.strip():
        return None  # the manifest's command
    if "{targets}" not in value:
        return "the command must contain {targets}"
    try:
        shlex.split(value)
    except ValueError as e:
        return f"cannot be split: {e}"
    return None


def framework_problem(value: Any, model: str) -> str | None:
    """Why value is not the folder of a framework clone with the governance model, else None."""
    if not isinstance(value, str):
        return "must be a text"
    if not value:
        return None
    if not value.startswith(("/", "~/")):
        return "must be absolute or start with ~/"
    folder = Path(os.path.expanduser(value))
    for rel in ("bin/propagate.sh", f"ai/governance/{model}/manifest.yaml"):
        try:
            found = (folder / rel).is_file()
        except (OSError, ValueError):
            found = False
        if not found:
            return f"no framework clone: {rel} not found in {value}"
    return None


def _path_errors(draft: dict[str, Any], skip: set[str]) -> list[dict[str, str]]:
    """The errors of the readable paths and, with the draft's paths, of the log patterns."""
    out: list[dict[str, str]] = []
    roots: list[str] = []
    paths = draft["readable_paths"]
    if "readable_paths" in skip:
        paths = []
    elif not isinstance(paths, list):
        out.append(_error("readable_paths", "readable paths: must be a list"))
        paths = []
    for value in paths:
        problem = logs.readable_problem(value)
        if problem is None and logs.readable_root(value) in roots:
            problem = "listed twice"
        if problem is None:
            roots.append(logs.readable_root(value))
        else:
            out.append(_error("readable_paths", f"readable path {value}: {problem}"))
    if "log_patterns" in skip:
        return out
    if not isinstance(draft["log_patterns"], list):
        return out + [_error("log_patterns", "log patterns: must be a list")]
    for value in draft["log_patterns"]:
        problem = logs.admitting_root(value, roots)[1]
        if problem is not None:
            out.append(_error("log_patterns", f"log pattern {value}: {problem}"))
    return out


def _target_errors(targets: Any) -> list[dict[str, str]]:
    """The errors of the test targets: tests.check_target, unique names, known keys."""
    if not isinstance(targets, list):
        return [_error("test_targets", "test targets: must be a list")]
    out = []
    seen: set[str] = set()
    for index, entry in enumerate(targets):
        found, problems = tests.check_target(entry)
        name = entry.get("name") if isinstance(entry, dict) else None
        name = name.strip() if isinstance(name, str) else ""
        if name and name in seen:
            problems.append(("name", "used by an earlier target"))
        seen.add(name)
        if isinstance(entry, dict):
            problems += [(str(k), "unknown key") for k in entry if k not in config_writer.TARGET_KEYS]
        label = f"test target {name or index + 1}"
        out += [_error(f"test_targets.{index}.{key}", f"{label}: {key}: {reason}") for key, reason in problems]
    return out


def _external_problem(manifest: Any, field: str, value: Any, listing: dict[str, Any]) -> str | None:
    """The problem of a field of EXTERNAL, whose value names something outside the file (change-a4efecdd FR-09)."""
    if field in BINDINGS:
        return _binding_problem(value, listing)
    return framework_problem(value, manifest.name)


def notes(manifest: Any, values: dict[str, Any], locked: dict[str, str], draft: dict[str, Any],
          listing: dict[str, Any]) -> list[dict[str, str]]:
    """
    change-a4efecdd (FR-09): the problems, as {field, message}, of the roles,
    the planner and framework_path that the draft leaves as they are. They do
    not stop the save. An unset planner gives no note.
    """
    out = []
    for field in EXTERNAL:
        value = get(draft, field)
        if field in locked or value is None or value != get(values, field):  # an unset role: validate()
            continue
        problem = _external_problem(manifest, field, value, listing)
        if problem is not None:
            out.append(_error(field, f"{_label(field)}: {problem}"))
    return out


def validate(manifest: Any, values: dict[str, Any], locked: dict[str, str], draft: dict[str, Any],
             listing: dict[str, Any]) -> list[dict[str, str]]:
    """
    Every error of a draft with the shape of values, as {field, message}
    (FR-02); [] when it can be saved. listing is Providers.models(). A
    locked field must keep its value and is not checked further. The rule
    for characters concerns the changed texts only, and so do those of the
    fields of EXTERNAL (change-a4efecdd FR-09; see notes()).
    """
    out: list[dict[str, str]] = []

    def check(field: str, label: str, problem: str | None) -> None:
        if field not in locked and problem is not None:
            out.append(_error(field, f"{label}: {problem}"))

    def external(field: str) -> None:
        value = get(draft, field)
        # an unset role stays an error, changed or not: the engine cannot start without it
        if value != get(values, field) or (value is None and field != "planner"):
            check(field, _label(field), _external_problem(manifest, field, value, listing))

    for field in BINDINGS:
        external(field)
    for name, value in draft["gates"].items():
        check(f"gates.{name}", f"gates.{name}", _gate_problem(value))
    for name, value in draft["loop"].items():
        problem = _whole_problem(value, 1, TIMEOUT_MAX if name == "mcp_timeout_seconds" else None)
        if value is None and values["loop"][name] is None:
            problem = None
        check(f"loop.{name}", f"loop.{name}", problem)
    out += _path_errors(draft, set(locked))
    if "test_targets" not in locked:
        out += _target_errors(draft["test_targets"])
    check("port", "port", _whole_problem(draft["port"], PORT_MIN, PORT_MAX))
    external("framework_path")
    for field in fields(values):
        if get(draft, field) == get(values, field):
            continue
        if field in locked:
            out.append(_error(field, locked[field]))
        else:
            check(field, field.replace("_", " "), _text_problem(get(draft, field)))
    return out


def changes(values: dict[str, Any], draft: dict[str, Any], defaults: dict[str, Any],
            locked: dict[str, str]) -> list[dict[str, Any]]:
    """
    The changes of config_writer.apply_many that make draft out of values
    (FR-02): only differing values, never a locked one. An empty gate
    command, or the manifest's, removes the override. Removals come last,
    so a parent is not left empty while something is still added to it.
    """
    sets: list[dict[str, Any]] = []
    removals: list[dict[str, Any]] = []
    for field in fields(values):
        old, new = get(values, field), get(draft, field)
        if new == old or field in locked:
            continue
        group, _, name = field.partition(".")
        if field in BINDINGS:
            provider, model = binding.split_model_key(new)  # type: ignore[misc]
            kind = {"kind": "planner"} if field == "planner" else {"kind": "role", "role": name}
            sets.append({**kind, "provider": provider, "model": model})
            continue
        path = {"gates": ["gates", name, "command"], "loop": ["loop", name]}.get(group, ["webui", group])
        if group == "gates" and new.strip() in ("", defaults["gates"][name]):
            new = None if old else old
            if new == old:
                continue
        elif field == "framework_path":
            new = new or None
        change = {"kind": "list" if isinstance(new, list) else "value", "path": path, "value": new}
        (removals if new is None else sets).append(change)
    return sets + removals


def field_of(key: str) -> str:
    """The field of a key of ai/config.yaml named by a ConfigWriteError."""
    if key.startswith("gates."):
        return key.removesuffix(".command")
    return key.removeprefix("webui.")
