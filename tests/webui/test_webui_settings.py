"""Settings screen: service, routes, release check and screen (change-3da86f31 FR-02 to FR-04,
FR-06, FR-07; prompt-3da86f31 T7 to T11, T15, T16).

No network: providers are stub listings or chat_support stubs; every
ai/config.yaml is a fixture in a temporary folder.
"""

from __future__ import annotations

import copy
import re
from pathlib import Path

import pytest
import yaml

from webui_support import REPO, load_server

from manifest import load_manifest, locate_manifest
from services import config_writer as cw
from services import settings

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
TEMPLATE = (REPO / "ai" / "engine" / "config.template.yaml").read_text(encoding="utf-8")
CONFIG = """\
# project settings
providers:
  local:
    kind: openai_compatible
    base_url: "http://user:SECRET-URL@127.0.0.1:9/v1?key=SECRET-QUERY"
    api_key: "SECRET-KEY"
  far:
    kind: anthropic
    api_key_env: SETTINGS_TEST_UNUSED
roles:
  worker:   { provider: local, model: "m-1" }   # the worker
  reviewer: { provider: local, model: "m-2" }
gates:
  pytest:
    command: "venv/bin/python -m pytest {targets}"   # ours
    timeout_seconds: 60
loop:
  max_iterations: 5   # cycles
  phase_max_iterations: null
  state_dir: "ai/state"
webui:
  planner: { provider: local, model: "org/m-3" }
  readable_paths: [src/, logs/]   # no docs
  log_patterns: ["logs/*.log"]
"""


def project_at(root: Path, text: str | None = CONFIG) -> Path:
    (root / "ai").mkdir(parents=True, exist_ok=True)
    if text is not None:
        (root / "ai" / "config.yaml").write_text(text, encoding="utf-8")
    return root


def entry(name: str, models: list[str], *, usable: bool = True, reason=None, error=None) -> dict:
    return {"name": name, "kind": "openai_compatible", "usable": usable, "reason": reason, "error": error,
            "models": models}


LISTING = {"providers": [entry("local", ["m-1", "m-2", "org/m-3", "m-4"]),
                         entry("far", [], usable=False, reason="not usable: streaming")]}


def framework(folder: Path, version: str = "99.1", model: str = MANIFEST.name) -> Path:
    """A folder with the two files that make it a framework clone."""
    (folder / "bin").mkdir(parents=True)
    (folder / "bin" / "propagate.sh").write_text("#!/bin/sh\n")
    path = folder / "ai" / "governance" / model / "manifest.yaml"
    path.parent.mkdir(parents=True)
    path.write_text(f'model:\n  name: {model}\n  version: "{version}"\n')
    return folder


def draft_of(root: Path, **new) -> tuple[dict, dict]:
    """(view, draft with the given fields changed; '__' stands for the dot of a field name)."""
    view = settings.view(root, MANIFEST)
    draft = copy.deepcopy(view["values"])
    for field, value in new.items():
        group, _, name = field.partition("__")
        if name:
            draft[group][name] = value
        else:
            draft[group] = value
    return view, draft


def errors_of(root: Path, listing: dict = LISTING, **new) -> list[tuple[str, str]]:
    view, draft = draft_of(root, **new)
    return [(e["field"], e["message"])
            for e in settings.validate(MANIFEST, view["values"], view["locked"], draft, listing)]


def changes_of(root: Path, **new) -> list[dict]:
    view, draft = draft_of(root, **new)
    return settings.changes(view["values"], draft, view["defaults"], view["locked"])


# --- FR-02: the view ---

def test_view_values_and_defaults(tmp_path):
    root = project_at(tmp_path)
    view = settings.view(root, MANIFEST)
    assert view["values"] == {
        "roles": {"worker": "local/m-1", "reviewer": "local/m-2"}, "planner": "local/org/m-3",
        "gates": {"pytest": "venv/bin/python -m pytest {targets}"},
        "loop": {**{k: None for k in cw.LOOP_KEYS}, "max_iterations": 5},
        "readable_paths": ["src/", "logs/"], "log_patterns": ["logs/*.log"], "test_targets": [], "port": 8731,
        "framework_path": ""}
    assert (view["locked"], view["error"]) == ({}, None)
    assert view["revision"] == cw.revision_of((root / "ai" / "config.yaml").read_bytes())
    assert view["defaults"]["gates"] == {"pytest": "{python} -m pytest -q {targets}"}
    assert view["defaults"]["port"] == load_server().DEFAULT_PORT
    assert view["builtin_gates"] == ["syntax", "reviewer"]
    assert view["providers"] == [
        {"name": "local", "kind": "openai_compatible", "endpoint": "http://127.0.0.1:9/v1",
         "key_source": "literal value in ai/config.yaml"},
        {"name": "far", "kind": "anthropic", "endpoint": None,
         "key_source": "environment variable SETTINGS_TEST_UNUSED"}]
    assert "SECRET" not in repr(view)


def test_view_of_the_legacy_block_and_of_no_file(tmp_path):
    root = project_at(tmp_path / "a", TEMPLATE)
    omlx = yaml.safe_load(TEMPLATE)["omlx"]
    view = settings.view(root, MANIFEST)
    assert view["values"]["roles"] == {"worker": f"omlx/{omlx['default_model']}",
                                       "reviewer": f"omlx/{omlx['reviewer_model']}"}
    assert view["values"]["planner"] == f"omlx/{omlx['default_model']}"
    missing = settings.view(project_at(tmp_path / "b", None), MANIFEST)
    assert (missing["error"], missing["values"], missing["revision"]) == (cw.NOT_FOUND, {}, None)
    broken = settings.view(project_at(tmp_path / "c", "a: [\n"), MANIFEST)
    assert broken["error"].startswith("ai/config.yaml: cannot be read") and broken["values"] == {}


def test_loop_defaults_are_those_of_the_engine():
    """The texts of LOOP_DEFAULTS against orchestrator.main_async, so that they cannot drift."""
    text = (REPO / "ai" / "engine" / "src" / "orchestrator.py").read_text(encoding="utf-8")
    found = {
        "max_iterations": "required" if '"loop.max_iterations: required as a positive integer "' in text else "",
        "phase_max_iterations": "same as max_iterations"
        if 'phase_max_iter    = config["loop"].get("phase_max_iterations", max_iter)' in text else "",
        "phase_duration_minutes": "no limit"
        if 'config["loop"].get("phase_duration_minutes")\n' in text and
        "phase_duration_seconds = _phase_duration_min * 60 if _phase_duration_min else None" in text else "",
        "mcp_timeout_seconds": f'{float(re.search(r"if mcp_timeout is None:\n +mcp_timeout = ([0-9.]+)", text)[1]):g}',
        **{key: re.search(rf'config\["loop"\]\.get\("{key}", (\d+)\)', text)[1]
           for key in ("mcp_error_threshold", "max_tool_calls_per_iteration")}}
    assert found == settings.LOOP_DEFAULTS and set(found) == set(cw.LOOP_KEYS)


# --- T7: every error of a draft ---

BAD = {"roles__worker": "local/none", "roles__reviewer": "gone/m-1", "planner": "far/x", "gates__pytest": "make test",
       **{f"loop__{k}": 0 for k in cw.LOOP_KEYS}, "readable_paths": ["/x", "src"], "log_patterns": ["docs/*.log"],
       "test_targets": [{"name": "", "run": "", "levels": [], "shell": "x"}], "port": 80,
       "framework_path": "clone"}


def test_t7_every_error_is_listed(tmp_path):
    found = errors_of(project_at(tmp_path), **BAD)
    assert [f for f, _ in found] == [
        "roles.worker", "roles.reviewer", "planner", "gates.pytest", *(f"loop.{k}" for k in cw.LOOP_KEYS),
        "readable_paths", "log_patterns", "test_targets.0.name", "test_targets.0.run", "test_targets.0.levels",
        "test_targets.0.shell", "port", "framework_path"]
    assert dict(found)["roles.worker"] == "worker: model none is not offered by local"
    assert dict(found)["roles.reviewer"] == "reviewer: provider gone is not configured"
    assert dict(found)["loop.max_iterations"] == "loop.max_iterations: must be a whole number of at least 1"


def test_an_unchanged_valid_draft_has_no_error(tmp_path):
    assert errors_of(project_at(tmp_path)) == []


# --- T8: each rule at its limits ---

LIMITS = [
    *(("port", v, ok) for v, ok in ((1023, False), (1024, True), (65535, True), (65536, False), ("8731", False),
                                    (True, False), (None, False))),
    *(("loop__max_iterations", v, ok) for v, ok in ((0, False), (1, True), (1.5, False), (True, False), ("3", False),
                                                    (None, False), (10**6, True))),
    ("loop__phase_max_iterations", None, True), ("loop__mcp_error_threshold", None, True),
    ("loop__mcp_timeout_seconds", 86400, True), ("loop__mcp_timeout_seconds", 86401, False),
    ("gates__pytest", "pytest", False), ("gates__pytest", "pytest {targets}", True), ("gates__pytest", "", True),
    ("gates__pytest", "pytest '{targets}", False), ("gates__pytest", None, False),
    ("gates__pytest", "a\n{targets}", False),
    *(("readable_paths", ["logs", v], ok) for v, ok in (
        ("docs/", True), ("/x", False), ("../x", False), ("ai/x", False), ("a\\b", False), ("logs/", False),
        ("", False), (".", False), ("~x", False), (1, False), ("a\u2028b", False), ("a\ufeff", False),
        ("a\ud800", False), ("ü 🛠", True))),
    ("readable_paths", "logs", False),
    *(("log_patterns", [v], ok) for v, ok in (("logs/**/*.txt", True), ("ai/logs/*", True), ("docs/*.log", False),
                                              ("*.log", False), ("/logs/*", False), ("logs\\*", False))),
    ("log_patterns", None, False),
    *(("test_targets", v, ok) for v, ok in (
        ([{"name": "a", "run": "r", "levels": ["l"]}], True),
        ([{"name": "a", "run": "r", "levels": ["l"]}, {"name": " a ", "run": "r", "levels": ["l"]}], False),
        ([{"name": "a", "run": "r", "levels": ["l"], "env": "x"}], False),
        ([{"name": "a", "run": "r '", "levels": ["l"]}], False),
        ([{"name": "a", "run": "r", "levels": ["l"], "timeout_seconds": 0}], False),
        ([{"name": "a", "run": "r\tb", "levels": ["l"]}], False), (["a"], False), ({}, False))),
]


@pytest.mark.parametrize("field, value, ok", LIMITS)
def test_t8_limits(tmp_path, field, value, ok):
    found = errors_of(project_at(tmp_path), **{field: value})
    assert (found == []) is ok, found
    assert ok or found[0][0].partition(".")[0] == field.partition("__")[0]


def test_t8_log_patterns_follow_the_drafts_paths(tmp_path):
    root = project_at(tmp_path)
    assert errors_of(root, readable_paths=["docs/"], log_patterns=["docs/*.log"]) == []
    assert [f for f, _ in errors_of(root, readable_paths=["docs/"])] == ["log_patterns"]


def test_t8_framework_path(tmp_path, monkeypatch):
    root = project_at(tmp_path / "p")
    clone = framework(tmp_path / "home" / "fw")
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    for value in (str(clone), "~/fw", ""):
        assert errors_of(root, framework_path=value) == []
    for value in ("fw", "~other/fw", "../fw", str(tmp_path / "none"), str(tmp_path / "home"), None, "/a\0"):
        assert {f for f, _ in errors_of(root, framework_path=value)} == {"framework_path"}
    (clone / "bin" / "propagate.sh").unlink()
    assert "bin/propagate.sh not found" in errors_of(root, framework_path=str(clone))[0][1]


# --- T9: roles ---

def test_t9_roles(tmp_path):
    root = project_at(tmp_path)
    without = {"providers": [entry("local", ["m-2", "org/m-3"])]}
    assert errors_of(root, without) == [("roles.worker", "worker: model m-1 is not offered by local")]
    silent = {"providers": [entry("local", ["org/m-3"], error="ConnectError: refused")]}
    assert errors_of(root, silent) == []
    assert errors_of(root, silent, roles__worker="local/m-4") == [
        ("roles.worker", "worker: provider local did not answer: ConnectError: refused")]
    assert errors_of(root, silent, roles__worker="local/org/m-3")  # listed only as the planner's model
    assert errors_of(root, roles__reviewer="far/claude") == [
        ("roles.reviewer", "reviewer: provider far: not usable: streaming")]
    assert errors_of(root, roles__reviewer=None) == [("roles.reviewer", "reviewer: no model is selected")]
    assert errors_of(root, planner="local") == [("planner", "planner: must be '<provider>/<model>'")]


# --- T10: what becomes a change ---

def test_t10_gate_command_equal_to_the_default(tmp_path):
    root = project_at(tmp_path / "a")
    default = "{python} -m pytest -q {targets}"
    removal = [{"kind": "value", "path": ["gates", "pytest", "command"], "value": None}]
    assert changes_of(root, gates__pytest=default) == changes_of(root, gates__pytest="") == removal
    bare = project_at(tmp_path / "b", "loop: {}\n")
    assert changes_of(bare, gates__pytest=default) == []
    same = project_at(tmp_path / "c", f'gates:\n  pytest:\n    command: "{default}"\n')
    assert changes_of(same) == []


def test_t10_port_absent_and_equal_values(tmp_path):
    root = project_at(tmp_path)
    assert changes_of(root) == changes_of(root, port=8731) == []


def test_t10_changes(tmp_path):
    root = project_at(tmp_path, CONFIG + "  framework_path: /old\n")
    target = {"name": "a", "run": "r", "levels": ["l"]}
    found = changes_of(root, framework_path="", roles__worker="local/m-4", planner="local/org/x",
                       loop__max_iterations=6, readable_paths=[], test_targets=[target], port=9000)
    assert found == [
        {"kind": "role", "role": "worker", "provider": "local", "model": "m-4"},
        {"kind": "planner", "provider": "local", "model": "org/x"},
        {"kind": "value", "path": ["loop", "max_iterations"], "value": 6},
        {"kind": "list", "path": ["webui", "readable_paths"], "value": []},
        {"kind": "list", "path": ["webui", "test_targets"], "value": [target]},
        {"kind": "value", "path": ["webui", "port"], "value": 9000},
        {"kind": "value", "path": ["webui", "framework_path"], "value": None}]
    cw.apply_many(root, found)
    values = settings.view(root, MANIFEST)["values"]
    assert (values["roles"]["worker"], values["planner"], values["port"]) == ("local/m-4", "local/org/x", 9000)
    assert (values["test_targets"], values["framework_path"]) == ([target], "")


WRONG = """\
roles: { worker: local/m-1 }
gates:
  pytest: "x {targets}"
loop:
  max_iterations: "5"
  mcp_error_threshold: 1.5
webui:
  planner: local/m-1
  port: "8731"
  readable_paths: src/
  log_patterns: [1]
  test_targets: [ { name: 2026-12-22, run: r, levels: [l] } ]
  framework_path: [x]
"""


def test_t10_values_of_a_wrong_type_are_locked(tmp_path):
    root = project_at(tmp_path / "a", WRONG)
    view, draft = draft_of(root)
    locked = view["locked"]
    assert set(locked) == {"roles.worker", "gates.pytest", "loop.max_iterations", "loop.mcp_error_threshold",
                           "planner", "port", "readable_paths", "log_patterns", "test_targets", "framework_path"}
    assert all(reason.endswith("edit ai/config.yaml by hand") for reason in locked.values())
    assert (view["values"]["port"], view["values"]["gates"]["pytest"]) == ("8731", "x {targets}")
    # an unchanged locked field is no error; a changed one is, and it is never written
    assert errors_of(root) == [("roles.reviewer", "reviewer: no model is selected")]
    assert ("port", locked["port"]) in errors_of(root, port=9000)
    assert changes_of(root, port=9000, loop__max_iterations=6, planner="local/m-2") == []
    outer = settings.view(project_at(tmp_path / "b", "loop: 5\nwebui: x\ngates: []\nroles: y\n"), MANIFEST)
    assert set(outer["locked"]) == set(settings.fields(outer["values"]))


def test_shape(tmp_path):
    values = settings.view(project_at(tmp_path), MANIFEST)["values"]
    assert settings.shape_errors(values, copy.deepcopy(values)) == []
    draft = copy.deepcopy(values)
    del draft["port"], draft["loop"]["max_iterations"]
    draft["gates"]["other"] = "x"
    draft["roles"] = None
    assert {e["field"] for e in settings.shape_errors(values, draft)} == {
        "port", "loop.max_iterations", "gates.other", "roles"}
    assert settings.shape_errors(values, None)[0]["field"] == "values"
