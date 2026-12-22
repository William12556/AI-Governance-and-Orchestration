"""Settings screen: service, routes, release check and screen (change-3da86f31 FR-02 to FR-04,
FR-06, FR-07; prompt-3da86f31 T7 to T11, T15, T16).

No network: providers are stub listings or chat_support stubs; every
ai/config.yaml is a fixture in a temporary folder.
"""

from __future__ import annotations

import copy
import json
import re
import shlex
import subprocess
from pathlib import Path

import pytest
import yaml

from chat_support import StubProvider, factory_for
from test_webui_c2_remediation import BUSY_JS, DOM_JS, NODE
from test_webui_help import _code
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, load_server, with_client

import fixture_project as fx
from chat import runner
from manifest import load_manifest, locate_manifest
from services import config_writer as cw
from services import help as help_service
from services import release, settings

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
        "mcp_timeout_seconds": format(float(re.search(r"if mcp_timeout is None:\n +mcp_timeout = ([0-9.]+)", text)[1]), "g"),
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
    assert errors_of(root, without) == []  # unchanged: a note (change-a4efecdd FR-09)
    assert errors_of(root, without, roles__reviewer="local/m-1") == [
        ("roles.reviewer", "reviewer: model m-1 is not offered by local")]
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


# --- T11: the routes ---

POST_HEADERS = headers(**{"X-AIGO-Token": TOKEN, "Origin": f"http://{HOST_HEADER}"})


@pytest.fixture
def served(server, tmp_path, monkeypatch):
    """(application, chat service, project root, engine states); the last state is the current one."""
    root = project_at(fx.build(tmp_path / "proj", MANIFEST))
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(StubProvider(models=["m-1", "m-2", "org/m-3", "m-4"]))
    states = ["idle"]
    monkeypatch.setattr(runner.engine_control, "engine_state", lambda *a, **k: {"status": states[-1]})
    return app, svc, root, states


def calls(app, *steps) -> list:
    """The (status, body) of each step: a path for GET, (path, body) for POST, or a function run in between."""
    async def go(client):
        out = []
        for step in steps:
            if callable(step):
                out.append(step())
                continue
            if isinstance(step, str):
                r = await client.get(step, headers=headers())
            else:
                body = step[1](out) if callable(step[1]) else step[1]
                r = await client.post(step[0], headers=POST_HEADERS, json=body)
            out.append((r.status, await r.json()))
        return out
    return with_client(app, go)


def save(**new):
    """A POST body from the view of the latest GET or POST answer, with fields changed."""
    def body(out):
        view = next(o[1] for o in reversed(out) if isinstance(o, tuple) and "values" in o[1])
        values = copy.deepcopy(view["values"])
        for field, value in new.items():
            group, _, name = field.partition("__")
            if name:
                values[group][name] = value
            else:
                values[group] = value
        return {"revision": view["revision"], "values": values}
    return ("/api/settings/", body)


def test_t11_get_save_and_unchanged(served):
    app, svc, root, _ = served
    svc._windows[("m-1", "local")] = (0.0, 1)
    got, saved, same = calls(app, "/api/settings/", save(loop__max_iterations=7, port=9000, planner="local/m-4"), save())
    assert got == (200, json.loads(json.dumps(settings.view(project_at(root), MANIFEST))))
    assert (saved[0], saved[1]["saved"]) == (200, True)
    assert saved[1]["values"]["loop"]["max_iterations"] == 7 and saved[1]["revision"] != got[1]["revision"]
    assert (same[0], same[1]["saved"], same[1]["revision"]) == (200, False, saved[1]["revision"])
    assert svc._windows == {} and svc.providers._models is not None  # listed again for the third request
    assert "SECRET" not in repr((got, saved, same))


def test_t11_the_file_after_a_save(served):
    app, _, root, _ = served
    calls(app, "/api/settings/", save(loop__max_iterations=7, port=9000, planner="local/m-4"))
    text = (root / "ai" / "config.yaml").read_text(encoding="utf-8")
    assert text == (CONFIG.replace("max_iterations: 5 ", "max_iterations: 7 ")
                    .replace('planner: { provider: local, model: "org/m-3" }',
                             'port: 9000\n  planner: { provider: "local", model: "m-4" }'))


def test_t11_invalid(served):
    app, _, root, _ = served
    got, bad, missing, extra, other = calls(
        app, "/api/settings/", save(**BAD), ("/api/settings/", lambda out: {"revision": out[0][1]["revision"]}),
        ("/api/settings/", lambda out: {"revision": out[0][1]["revision"], "values": out[0][1]["values"], "x": 1}),
        save(other=1))
    assert (bad[0], bad[1]["error"]) == (400, "Settings not saved")
    assert len(bad[1]["errors"]) == 18 and "changed" not in bad[1]
    for answer in (missing, extra, other):
        assert answer[0] == 400 and answer[1]["error"] == "Settings not saved" and answer[1]["errors"]
    assert other[1]["errors"] == [{"field": "other", "message": "other: unknown field"}]
    assert (root / "ai" / "config.yaml").read_text(encoding="utf-8") == CONFIG


def test_t11_values_field_missing_and_no_json(served):
    app, _, _, _ = served

    def without_port(out):
        body = copy.deepcopy(out[0][1])
        del body["values"]["port"]
        return {"revision": body["revision"], "values": body["values"]}
    got = calls(app, "/api/settings/", ("/api/settings/", without_port), ("/api/settings/", [1]),
                ("/api/settings/", {"revision": 1, "values": {}}))
    assert [a[0] for a in got] == [200, 400, 400, 400]
    assert got[1][1]["errors"] == [{"field": "port", "message": "port: missing"}]


def test_t11_stale_revision(served):
    app, _, root, _ = served
    path = root / "ai" / "config.yaml"
    got = calls(app, "/api/settings/", lambda: path.write_text(CONFIG + "# hand edit\n", encoding="utf-8"),
                save(port=9000))
    assert got[2] == (409, {"error": "Settings not saved", "changed": True, "errors": [
        {"field": "revision", "message": cw.REVISED}]})
    assert path.read_text(encoding="utf-8") == CONFIG + "# hand edit\n"


def test_t11_refused_layout_names_the_fields(served):
    app, _, root, _ = served
    (root / "ai" / "config.yaml").write_text(CONFIG.replace("max_iterations: 5 ", "max_iterations: &m 5 ")
                                             .replace("[src/, logs/]", "\n  - src/ # x\n  - logs/"), encoding="utf-8")
    got = calls(app, "/api/settings/", save(loop__max_iterations=6, readable_paths=["logs/"], port=9000,
                                            gates__pytest="x {targets}"))
    assert got[1][0] == 409 and "changed" not in got[1][1]
    assert [e["field"] for e in got[1][1]["errors"]] == ["loop.max_iterations", "readable_paths"]


def test_t11_during_an_engine_run(served, monkeypatch):
    app, _, root, states = served
    states.append("running")
    got = calls(app, "/api/settings/", save(roles__worker="local/m-4", port=9000), save(port=9001),
                save(planner="local/m-4"))
    assert got[1] == (409, {"error": "Settings not saved", "errors": [
        {"field": "roles", "message": "Role change refused: an engine run is in progress"}]})
    assert [a[0] for a in got[2:]] == [200, 200]
    text = (root / "ai" / "config.yaml").read_text(encoding="utf-8")
    assert 'model: "m-1"' in text and "port: 9001" in text


def test_t11_run_that_starts_while_saving(served, monkeypatch):
    """The check runs again under the writer lock, directly before the write."""
    app, _, root, states = served
    original = cw.apply_many

    def late(*args, **kwargs):
        states.append("running")
        return original(*args, **kwargs)
    monkeypatch.setattr(cw, "apply_many", late)
    got = calls(app, "/api/settings/", save(roles__worker="local/m-4"))
    assert got[1][0] == 409 and got[1][1]["errors"][0]["field"] == "roles"
    assert (root / "ai" / "config.yaml").read_text(encoding="utf-8") == CONFIG


ROUTES = [("get", "/api/settings/"), ("post", "/api/settings/"), ("get", "/api/settings/release")]


@pytest.mark.parametrize("method, path", ROUTES)
def test_t11_every_route_is_protected(served, method, path):
    async def go(client):
        out = [(await getattr(client, method)(path, headers=headers(cookie=None))).status]
        if method == "post":
            for left_out in ("X-AIGO-Token", "Origin"):
                sent = {k: v for k, v in POST_HEADERS.items() if k != left_out}
                out.append((await client.post(path, headers=sent, json={})).status)
        return out
    assert set(with_client(served[0], go)) <= {401, 403}


# --- T15 (FR-06): the release check ---

def with_path(root: Path, value) -> Path:
    return project_at(root, CONFIG + f"  framework_path: {json.dumps(value)}\n")


INSTALLED = MANIFEST.version
MAJOR_NOW, MINOR_NOW = INSTALLED.split(".")[:2]


@pytest.mark.parametrize("version, state, major", [
    (f"{MAJOR_NOW}.{int(MINOR_NOW) + 1}", "newer", False), (f"{INSTALLED}.1", "newer", False),
    (INSTALLED, "current", False), (f"{INSTALLED}.0", "current", False), (f"v{INSTALLED}", "current", False),
    (f"{MAJOR_NOW}.2", "older", False), (f"{int(MAJOR_NOW) + 1}.0", "newer", True),
    (f"{int(MAJOR_NOW) - 1}.99", "older", True)])
def test_t15_states(tmp_path, version, state, major):
    clone = framework(tmp_path / "clone", version)
    root = with_path(tmp_path / "proj", str(clone))
    assert release.check(root, MANIFEST) == {
        "installed": INSTALLED, "framework_path": str(clone), "latest": version, "state": state,
        "command": f"{clone}/bin/propagate.sh {root}", "note": release.MAJOR if major else ""}
    assert "--allow-major" in release.MAJOR


def test_t15_without_a_path(tmp_path):
    root = project_at(tmp_path / "my project")
    for text in (CONFIG, CONFIG + '  framework_path: ""\n', CONFIG + "  framework_path:\n", "webui: 3\n", None):
        project_at(root, text)
        assert release.check(root, MANIFEST) == {
            "installed": INSTALLED, "framework_path": "", "latest": None, "state": "unknown",
            "command": f"<framework>/bin/propagate.sh '{root}'",
            "note": "No framework path is set (Web GUI tab)."}
        (root / "ai" / "config.yaml").unlink(missing_ok=True)


def test_t15_spaces_and_shell_characters_are_quoted(tmp_path):
    clone = framework(tmp_path / "a clone; rm -rf $HOME", "99.1")
    root = with_path(tmp_path / "it's a project", str(clone))
    command = release.check(root, MANIFEST)["command"]
    assert shlex.split(command) == [f"{clone}/bin/propagate.sh", str(root)]
    assert command.startswith(f"'{clone}/bin/propagate.sh' ")


def test_t15_home_folder_is_expanded_before_quoting(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path / "home dir"))
    framework(tmp_path / "home dir" / "clone", INSTALLED)
    got = release.check(with_path(tmp_path / "proj", "~/clone"), MANIFEST)
    assert got["framework_path"] == "~/clone" and got["state"] == "current"
    assert shlex.split(got["command"])[0] == f"{tmp_path}/home dir/clone/bin/propagate.sh"


@pytest.mark.parametrize("content, note", [
    ("model: [\n", "invalid YAML"), ("model: x\n", "model.version is missing"), ("model: {}\n", "model.version is missing"),
    ("- 1\n", "model.version is missing"), ("", "model.version is missing"), ("model: {version: [1]}\n", "model.version is missing"),
    ("a: 2026-99-99\n", "cannot be read"), (b"\xff\xfe", "cannot be read"), ("model: {version: next}\n", "cannot be compared")])
def test_t15_broken_manifest(tmp_path, content, note):
    clone = framework(tmp_path / "clone")
    path = clone / "ai" / "governance" / MANIFEST.name / "manifest.yaml"
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    got = release.check(with_path(tmp_path / "proj", str(clone)), MANIFEST)
    assert got["state"] == "unknown" and note in got["note"]


def test_t15_path_that_is_no_clone_and_broken_configuration(tmp_path):
    got = release.check(with_path(tmp_path / "proj", str(tmp_path / "nowhere")), MANIFEST)
    assert got["state"] == "unknown" and got["note"].startswith("framework path: no framework clone")
    assert got["command"].startswith("<framework>/")
    got = release.check(with_path(tmp_path / "proj", 3), MANIFEST)
    assert got["note"] == "framework path: must be a text"
    got = release.check(project_at(tmp_path / "proj", "webui: [\n"), MANIFEST)
    assert got["state"] == "unknown" and "ai/config.yaml" in got["note"]


def test_t15_release_route(served):
    app, _, root, _ = served
    got, = calls(app, "/api/settings/release")
    assert got == (200, release.check(root, MANIFEST))


def test_t15_no_subprocess_and_no_network():
    text = Path(release.__file__).read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from) (subprocess|socket|urllib|http|aiohttp|httpx|requests)", text, re.M)


# --- T16 (FR-04, FR-07): the screen under node, with a stubbed api and the stub DOM of the C2 tests ---

SCREEN = REPO / "ai" / "webui" / "src" / "plugins" / "settings" / "screen.js"
needs_node = pytest.mark.skipif(NODE is None, reason="node is not installed")

SCREEN_JS = r"""
import { walk } from './dom.mjs';
import { render, rebase, same, numberOf, listOf } from './screen.mjs';
const CFG = JSON.parse(process.argv[2]);
const clone = x => JSON.parse(JSON.stringify(x));
const posts = [], confirms = [], opened = [];
let tips = true, answer = null, release = CFG.release, confirmed = true, tracing = { rendered: [], refused: [] };
let served = clone(CFG.view);
document.querySelector = () => ({ content: 'the-token' });
El.prototype.contains = function (n) { return walk(this).includes(n); };
window.confirm = text => { confirms.push(text); return confirmed; };
Object.defineProperty(globalThis, 'navigator', { value: { clipboard: { writeText: async t => { opened.push(t); } } }, configurable: true });
globalThis.fetch = async (path, options) => {
  posts.push({ path, headers: options.headers, method: options.method, body: JSON.parse(options.body) });
  const out = typeof answer === 'function' ? answer(posts[posts.length - 1].body) : answer;
  return { ok: out.status === 200, status: out.status, json: async () => clone(out.body) };
};
let handlers = {};
function makeApi() {
  handlers = {};
  return {
    element: new El('main'), active: () => true, on(t, f) { (handlers[t] ||= []).push(f); },
    tips: () => tips, setTips(on) { tips = on; },
    async get(path) {
      if (path === '/api/settings/') return clone(served);
      if (path === '/api/chat/models') return clone(CFG.models);
      if (path === '/api/shell') return clone(CFG.shell);
      if (path === '/api/settings/data') return { files: clone(CFG.files || []) };
      if (path === '/api/settings/release') return clone(release);
      throw new Error(`unexpected GET ${path}`);
    },
    async post(path, body) { posts.push({ path, body }); return clone(tracing); },
  };
}
let api = makeApi();
const tick = (ms = 5) => new Promise(r => setTimeout(r, ms));
const all = () => walk(api.element).filter(n => n instanceof El);
const byTip = (tip, n = 0) => all().filter(x => x.dataset.tip === `settings.${tip}`)[n];
const click = async (tip, n = 0) => { const b = byTip(tip, n); if (b.disabled) throw new Error(`${tip} is disabled`); b.listeners.click[0](); await tick(); };
const type = (tip, text, n = 0) => { const i = byTip(tip, n); i.value = text; i.listeners.input[0](); return i; };
const state = async areas => { for (const f of handlers.state) f({ areas }); await tick(); };
const text = () => api.element.textContent;
const alerts = () => all().filter(n => n.className.startsWith('alert')).map(n => n.textContent);
const head = () => ({ state: all().find(n => n.id === 'cfgState').textContent, save: !byTip('save').disabled, discard: !byTip('discard').disabled });
const save = async () => { await click('save'); await tick(); };
const TABS = ['providers', 'roles', 'gates', 'loop', 'access', 'tests', 'webui', 'data', 'release', 'screens'];
const out = {};
await render(api);
await tick();
"""

MODELS = {"providers": [
    {"name": "local", "kind": "openai_compatible", "usable": True, "reason": None, "error": None, "models": ["m-1", "m-4", "org/m-3"]},
    {"name": "far", "kind": "anthropic", "usable": False, "reason": "streaming is not supported", "error": None, "models": []},
    {"name": "down", "kind": "openai_compatible", "usable": True, "reason": None, "error": "ConnectError: refused", "models": []}],
    "planner": "local/org/m-3", "notice": None}
SHELL = {"project": "p", "model": {"name": "software-engineering", "version": "12.19"}, "address": "http://127.0.0.1:8732/",
         "screens": [{"id": "dashboard", "label": "Dashboard", "order": 10, "screen": "x"},
                     {"id": "settings", "label": "Settings", "order": 100, "screen": "y"}]}
TARGETS = """\
  test_targets:
    - name: rig
      location: "ssh: rig"
      run: "bin/run.sh"
      levels: [system, acceptance]
      timeout_seconds: 900
"""


def screen(tmp_path: Path, script: str, config: str = CONFIG, **cfg) -> dict:
    """The value of `out` after script ran against the screen, which was rendered once."""
    view = settings.view(project_at(tmp_path / "proj", config), MANIFEST)
    folder = tmp_path / "node"
    folder.mkdir()
    for name, content in {"screen.mjs": SCREEN.read_text(encoding="utf-8").replace("'/static/busy.js'", "'./busy.mjs'"),
                          "dom.mjs": DOM_JS, "busy.mjs": BUSY_JS,
                          "run.mjs": SCREEN_JS + script + "\nconsole.log(JSON.stringify(out));\nprocess.exit(0);\n"}.items():
        (folder / name).write_text(content, encoding="utf-8")
    done = subprocess.run([NODE, str(folder / "run.mjs"), json.dumps({"view": view, "models": MODELS, "shell": SHELL, **cfg})],
                          capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return json.loads(done.stdout.strip().splitlines()[-1])


@needs_node
def test_t16_tabs(tmp_path):
    got = screen(tmp_path, r"""
out.head = head();
out.tabs = all().filter(n => (n.dataset.tip || '').startsWith('settings.tab-')).map(n => n.textContent);
out.text = {};
for (const t of TABS) { await click(`tab-${t}`); out.text[t] = all().find(n => n.className === 'card').textContent; }
await click('tab-loop');
out.placeholders = all().filter(n => (n.dataset.tip || '').startsWith('settings.loop-')).map(n => [n.dataset.tip, n.value, n.placeholder]);
await click('tab-gates');
out.gate = byTip('gate').placeholder;
""", CONFIG + TARGETS)
    assert got["head"] == {"state": "Saved", "save": False, "discard": False}
    assert got["tabs"] == ["Providers", "Roles", "Gates", "Loop", "Access", "Testing", "Web GUI", "Stored data", "Release", "Screens"]
    text = got["text"]
    assert "SECRET" not in json.dumps(got)
    for part in ("ready", "streaming is not supported", "literal value in ai/config.yaml", "environment variable SETTINGS_TEST_UNUSED",
                 "http://127.0.0.1:9/v1"):
        assert part in text["providers"], part
    assert "m-2 (not listed)" in text["roles"] and "far (not usable)" in text["roles"] and "down (no models)" in text["roles"]
    assert "built-in (py_compile)" in text["gates"] and "bound to the reviewer role" in text["gates"]
    assert got["gate"] == next(iter(MANIFEST.gates.values()))["command"]
    assert got["placeholders"] == [[f"settings.loop-{k.replace('_', '-')}", "5" if k == "max_iterations" else "", settings.LOOP_DEFAULTS[k]]
                                   for k in settings.LOOP_KEYS]
    assert "next run" in text["loop"] and "src/" in text["access"] and "Remove target" in text["tests"]
    assert "http://127.0.0.1:8732/" in text["webui"] and "Framework path" in text["webui"]
    assert "ai/chat/" in text["data"] and "Render all completed sessions to trace" in text["data"]
    assert "12.19" in text["release"] and "not checked" in text["release"]
    assert "ai/webui/src/plugins/dashboard/" in text["screens"]


@needs_node
def test_t16_draft_survives_tabs_and_screens_and_is_saved_once(tmp_path):
    got = screen(tmp_path, r"""
await click('tab-loop'); type('loop-max-iterations', ' 7 ');
out.typed = head();
await click('tab-access'); type('log-patterns', 'logs/*.log, src/*.txt ,'); type('new-path', ' docs/ '); await click('add-path');
await click('remove-path', 0);
await click('tab-gates'); type('gate', 'x {targets}');
api = makeApi(); await render(api); await tick();   // another screen, then back
out.again = head(); out.tab = byTip('gate').value;
await click('tab-loop'); out.loop = byTip('loop-max-iterations').value;
answer = body => ({ status: 200, body: { ...clone(served), revision: 'r2', values: body.values, saved: true } });
await save();
out.posts = posts; out.after = head(); out.loopAfter = byTip('loop-max-iterations').value;
await click('tab-access'); type('new-path', 'x/'); await click('add-path'); await click('discard'); out.discarded = head();
out.paths = text().includes('x/');
""")
    assert got["typed"] == got["again"] == {"state": "Unsaved changes", "save": True, "discard": True}
    assert got["tab"] == "x {targets}" and got["loop"] == "7"
    assert len(got["posts"]) == 1
    post = got["posts"][0]
    assert post["path"] == "/api/settings/" and post["headers"]["X-AIGO-Token"] == "the-token"
    view = settings.view(tmp_path / "proj", MANIFEST)
    want = copy.deepcopy(view["values"])
    want["loop"]["max_iterations"] = 7
    want["readable_paths"], want["log_patterns"] = ["logs/", "docs/"], ["logs/*.log", "src/*.txt"]
    want["gates"]["pytest"] = "x {targets}"
    assert post["body"] == {"revision": view["revision"], "values": want}
    assert got["after"] == got["discarded"] == {"state": "Saved", "save": False, "discard": False}
    assert got["loopAfter"] == "7" and got["paths"] is False


@needs_node
def test_t16_errors_name_field_and_tab_until_the_next_edit(tmp_path):
    got = screen(tmp_path, r"""
await click('tab-loop'); type('loop-max-iterations', 'many');
await click('tab-webui'); type('port', '80');
answer = { status: 400, body: { error: 'Settings not saved', errors: [
  { field: 'loop.max_iterations', message: 'loop.max_iterations: must be a whole number' }, { field: 'port', message: 'port: too low' },
  { field: 'test_targets.0.run', message: 'test target 1: run' }, { field: 'values', message: 'a layout' }] } };
await save();
out.errors = all().find(n => n.tagName === 'UL').children.map(n => n.textContent); out.alerts = alerts(); out.state = head();
out.sent = posts[0].body.values.loop.max_iterations;
await click('tab-roles'); out.kept = alerts().length;
await click('tab-webui'); type('port', '8080'); out.gone = alerts().length;
answer = { status: 500, body: { error: 'x failed' } }; await save(); out.other = alerts();
globalThis.fetch = async () => { throw new Error('no connection'); }; await save(); out.down = alerts();
""")
    assert got["errors"] == ["Loop: loop.max_iterations: must be a whole number", "Web GUI: port: too low",
                             "Testing: test target 1: run", "a layout"]
    assert got["alerts"][0].startswith("Not saved:") and got["state"] == {"state": "Unsaved changes", "save": True, "discard": True}
    assert got["sent"] == "many" and got["kept"] == 1 and got["gone"] == 0
    assert got["other"] == ["Not saved:x failed"] and got["down"] == ["Not saved:no connection"]


@needs_node
def test_t16_rebase(tmp_path):
    got = screen(tmp_path, r"""
await click('tab-loop'); type('loop-max-iterations', '7');
served.revision = 'r2'; served.values.loop.max_iterations = 9; served.values.loop.mcp_error_threshold = 4; served.values.port = 9100;
const input = byTip('loop-mcp-error-threshold');
document.activeElement = input;                 // a value is being typed: nothing is redrawn
await state(['config']);
out.while = [byTip('loop-mcp-error-threshold') === input, input.value, alerts().length];
document.activeElement = null;
walk(api.element).find(n => n.className === 'settings-screen').listeners.focusout[0](); await tick(20);
out.loop = [byTip('loop-max-iterations').value, byTip('loop-mcp-error-threshold').value]; out.alerts = alerts(); out.head = head();
await click('tab-webui'); out.port = byTip('port').value;
out.posts = posts.length;
// a 409 with changed: loaded again and kept
answer = body => { served.revision = 'r3'; served.values.port = 9200; return { status: 409, body: { error: 'Settings not saved', changed: true,
  errors: [{ field: 'revision', message: 'it changed' }] } }; };
await save(); await tick(20);
out.sent = posts[0].body.revision; out.port3 = byTip('port').value; out.alerts3 = alerts(); out.count = posts.length;
answer = body => ({ status: 200, body: { ...clone(served), revision: 'r4', values: body.values, saved: true } });
await save(); out.sent3 = posts[1].body; out.end = [head(), alerts()];
// nothing changed here: the values follow without a notice
served.revision = 'r5'; served.values = clone(posts[1].body.values); served.values.port = 9300;
await state(['config']); out.quiet = [byTip('port').value, alerts(), head()];
// the file cannot be read: the draft stays, Save is off; then it can be read again
type('port', '9400'); const good = clone(served);
served = { ...clone(served), revision: 'r6', values: {}, error: 'ai/config.yaml: broken' };
await state(['config']); out.broken = [alerts(), head(), byTip('port').value];
served = { ...good, revision: 'r7' }; await state(['config']); out.mended = [alerts(), head(), byTip('port').value];
""")
    kept = "ai/config.yaml changed outside this screen; your changes are kept."
    assert got["while"] == [True, "", 0]
    assert got["loop"] == ["7", "4"] and got["alerts"] == [kept] and got["port"] == "9100"
    assert got["head"]["state"] == "Unsaved changes" and got["posts"] == 0
    assert got["sent"] == "r2" and got["port3"] == "9200" and got["count"] == 1
    assert got["alerts3"] == [kept, "Not saved:it changed"]
    assert got["sent3"]["revision"] == "r3" and got["sent3"]["values"]["loop"]["max_iterations"] == 7
    assert got["end"] == [{"state": "Saved", "save": False, "discard": False}, []]
    assert got["quiet"] == ["9300", [], {"state": "Saved", "save": False, "discard": False}]
    assert got["broken"] == [["ai/config.yaml: broken"], {"state": "Unsaved changes", "save": False, "discard": True}, "9400"]
    assert got["mended"] == [[kept], {"state": "Unsaved changes", "save": True, "discard": True}, "9400"]


@needs_node
def test_t16_an_edit_during_a_save_is_kept_and_normalised_values_follow(tmp_path):
    got = screen(tmp_path, r"""
await click('tab-gates'); type('gate', CFG.view.defaults.gates.pytest);
answer = body => { type('gate', 'later {targets}'); return reply(body); };
const reply = body => { const v = clone(body.values); v.gates.pytest = ''; return { status: 200, body: { ...clone(served), revision: 'r2', values: v, saved: true } }; };
await save(); out.during = [byTip('gate').value, head().state];
await click('discard'); type('gate', CFG.view.defaults.gates.pytest);
answer = reply; await save(); out.normal = [byTip('gate').value, head().state];
""")
    assert got["during"] == ["later {targets}", "Unsaved changes"]
    assert got["normal"] == ["", "Saved"]


@needs_node
def test_t16_roles(tmp_path):
    got = screen(tmp_path, r"""
await click('tab-roles');
const options = tip => byTip(tip).children.map(o => [o.value, o.textContent, o.selected, o.disabled]);
out.provider = options('reviewer-provider'); out.model = options('reviewer-model');
const pick = (tip, value) => { const s = byTip(tip); s.value = value; s.listeners.change[0](); };
pick('reviewer-model', 'org/m-3'); out.state = head().state;
answer = body => ({ status: 200, body: { ...clone(served), revision: 'r2', values: body.values, saved: true } });
await save(); out.sent = posts[0].body.values.roles;
""")
    assert got["provider"] == [["local", "local", True, False], ["far", "far (not usable)", False, True],
                               ["down", "down (no models)", False, True]]
    assert got["model"] == [["m-2", "m-2 (not listed)", True, False], ["m-1", "m-1", False, False], ["m-4", "m-4", False, False],
                            ["org/m-3", "org/m-3", False, False]]
    assert got["state"] == "Unsaved changes" and got["sent"] == {"worker": "local/m-1", "reviewer": "local/org/m-3"}


@needs_node
def test_t16_test_targets(tmp_path):
    got = screen(tmp_path, r"""
await click('tab-tests');
type('target-prepare', 'bin/x "a, b"'); type('target-levels', 'system,  unit');
await click('add-target'); type('target-name', 'bench', 1); type('target-run', 'make', 1); type('target-location', '', 1);
answer = body => ({ status: 200, body: { ...clone(served), revision: 'r2', values: body.values, saved: true } });
await save(); out.sent = posts[0].body.values.test_targets;
type('target-prepare', ''); out.text = byTip('target-name', 1).value;
await click('remove-target', 0); await save(); out.left = posts[1].body.values.test_targets;
""", CONFIG + TARGETS)
    assert got["sent"] == [
        {"name": "rig", "location": "ssh: rig", "run": "bin/run.sh", "levels": ["system", "unit"], "timeout_seconds": 900,
         "prepare": 'bin/x "a, b"'}, {"name": "bench", "run": "make", "levels": ["system"]}]
    assert got["text"] == "bench" and got["left"] == [{"name": "bench", "run": "make", "levels": ["system"]}]


@needs_node
def test_t16_locked_fields_and_entries_with_a_comma(tmp_path):
    config = CONFIG.replace("max_iterations: 5 ", "max_iterations: many ").replace('["logs/*.log"]', '["logs/a,b.log"]')
    got = screen(tmp_path, r"""
await click('tab-loop'); out.loop = [byTip('locked').value, byTip('locked').disabled, text().includes('edit ai/config.yaml by hand')];
await click('tab-access'); out.patterns = [byTip('log-patterns').value, byTip('log-patterns').disabled];
await click('tab-loop'); type('loop-mcp-error-threshold', '4');
served.revision = 'r2'; served.values.loop.max_iterations = 'more'; await state(['config']);
out.follows = byTip('locked').value;
""", config)
    assert got == {"loop": ["many", True, True], "patterns": ["logs/a,b.log", True], "follows": "more"}


@needs_node
def test_t16_stored_data(tmp_path):
    row = {"size": 2048, "last_use": "2026-12-22T10:00:00+00:00", "archived": False, "can_render": False, "reason": None}
    files = [{**row, "path": "ai/chat/profiles.yaml", "session": None, "title": None, "item": None},
             {**row, "path": "ai/chat/sessions/project.jsonl", "session": "project", "title": "Project", "item": None, "reason": "no"},
             {**row, "path": "ai/chat/sessions/item-ccccccc3.jsonl", "session": "item-ccccccc3", "title": "Gamma", "archived": True,
              "item": {"uuid": "ccccccc3", "state": "closed"}, "can_render": True},
             {**row, "path": "ai/chat/sessions/new-00000001.jsonl", "session": "new-00000001", "title": "N",
              "item": {"uuid": "ccccccc3", "state": "closed"}, "reason": "Decide first"}]
    got = screen(tmp_path, r"""
await click('tab-data'); await tick();
out.text = text();
confirmed = false; await click('render'); out.refused = posts.length;
confirmed = true; tracing = { rendered: [{ session: 'item-ccccccc3', path: 'ai/workspace/trace/session-ccccccc3.md' }], refused: [] };
await click('render'); await tick(); out.done = alerts();
tracing = { rendered: [], refused: [{ session: 'new-00000001', reason: 'Decide first' }] };
await click('render-all'); await tick(); out.not = alerts();
out.posts = posts; out.confirms = confirms;
CFG.files = CFG.files.slice(0, 2); await state(['chat', 'workspace']); out.all = byTip('render-all').disabled; out.left = !!byTip('render');
""", files=files)
    for part in ("2.0 KB", "Gamma (archived)", "ccccccc3 complete", "Decide first", "ai/chat/profiles.yaml"):
        assert part in got["text"], part
    assert got["refused"] == 0
    assert got["posts"] == [{"path": "/api/settings/trace", "body": {"session": "item-ccccccc3"}},
                            {"path": "/api/settings/trace", "body": {"all": True}}]
    one, _, every = got["confirms"]
    assert '"Gamma" (item-ccccccc3)' in one and "item-ccccccc3  Gamma" in every and "new-00000001" not in every
    for question in (one, every):
        assert "the original is removed" in question and "reasoning and the results of tool calls are not kept" in question
    assert got["done"] == ["Rendered: ai/workspace/trace/session-ccccccc3.md"]
    assert got["not"] == ["Not rendered:new-00000001: Decide first"]
    assert got["all"] is True and got["left"] is False


@needs_node
def test_t16_release_tips_and_no_request_before_the_check(tmp_path):
    answer = {"installed": "12.19", "framework_path": "/f", "latest": "12.20", "state": "newer", "note": "a note",
              "command": "/f/bin/propagate.sh /p"}
    got = screen(tmp_path, r"""
await click('tab-release'); await tick(); out.before = [!!byTip('copy'), text().includes('not checked')];
await click('check-release'); await tick(); out.after = text(); byTip('copy').listeners.click[0](); await tick(); out.copied = [opened, byTip('copy').textContent];
await click('tab-webui'); const box = byTip('tips'); out.box = box.checked; box.checked = false; box.listeners.change[0]();
out.tips = tips; out.state = head().state; await click('tab-loop'); await click('tab-webui'); out.again = byTip('tips').checked;
""", release=answer)
    assert got["before"] == [False, True]
    for part in ("12.20", "an update is available", "a note", "/f/bin/propagate.sh /p"):
        assert part in got["after"], part
    assert got["copied"] == [["/f/bin/propagate.sh /p"], "Copied"]
    assert got["box"] is True and got["tips"] is False and got["again"] is False and got["state"] == "Saved"


@needs_node
def test_t16_values_of_texts(tmp_path):
    got = screen(tmp_path, r"""
out.numbers = ['', '7', '007', '1.5', '-1', 'x', '1e3', '99999999999999999999'].map(numberOf);
out.lists = ['', ' a , ,b,', 'x'].map(listOf);
out.same = [same({ a: [1, { b: null }] }, { a: [1, { b: null }] }), same([], {}), same({ a: 1 }, { b: 1 }), same(1, '1'), same(null, {})];
out.rebase = rebase({ g: { x: 1, y: 1 }, l: [1] }, { g: { x: 2, y: 1 }, l: [1, 2] }, { g: { x: 5, y: 6, z: 7 }, l: [9] }, {});
""")
    assert got["numbers"] == [None, 7, 7, 1.5, "-1", "x", "1e3", "99999999999999999999"]
    assert got["lists"] == [[], ["a", "b"], ["x"]] and got["same"] == [True, False, False, False, False]
    assert got["rebase"] == {"g": {"x": 2, "y": 6, "z": 7}, "l": [1, 2]}


@needs_node
def test_t16_no_configuration_file(tmp_path):
    (tmp_path / "proj" / "ai").mkdir(parents=True)
    got = screen(tmp_path, r"""
out.alerts = alerts(); out.head = head(); out.text = {};
for (const t of TABS) { await click(`tab-${t}`); out.text[t] = text(); }
""", None)
    view = settings.view(tmp_path / "proj", MANIFEST)
    assert view["error"] and got["alerts"] == [view["error"]]
    assert got["head"] == {"state": "Saved", "save": False, "discard": False} and "No values to edit." in got["text"]["loop"]


def test_t16_static_checks():
    text = _code(SCREEN)
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function", ".style",
                   "'style'", "<script", "import('http", "from 'http"):
        assert banned not in text, banned
    assert re.findall(r"^import .* from '([^']+)'", text, re.M) == ["/static/busy.js"]
    assert text.count("window.confirm(") == 1


@needs_node
def test_t16_every_control_has_a_text_in_the_catalogue(tmp_path):
    """The ids that the screen gives its controls in every tab, a locked field and stored sessions included."""
    row = {"path": "ai/chat/sessions/item-ccccccc3.jsonl", "size": 1, "last_use": "2026-12-22T10:00:00+00:00", "archived": False,
           "session": "item-ccccccc3", "title": "T", "item": {"uuid": "ccccccc3", "state": "closed"}, "can_render": True, "reason": None}
    got = screen(tmp_path, r"""
out.ids = []; out.bare = [];
for (const t of TABS) {
  await click(`tab-${t}`); await tick();
  if (t === 'release') { await click('check-release'); await tick(); }
  for (const n of all().filter(x => ['BUTTON', 'INPUT', 'SELECT', 'TEXTAREA'].includes(x.tagName))) {
    if (n.dataset.tip) out.ids.push(n.dataset.tip); else out.bare.push(n.textContent);
  }
}
""", CONFIG.replace("max_iterations: 5 ", "max_iterations: many ") + TARGETS, files=[row], release={
        "installed": "1", "framework_path": "", "latest": None, "state": "unknown", "note": "n", "command": "c"})
    controls = help_service.load_catalogue()["controls"]
    texts = {k for k in controls if k.startswith("settings.")}
    assert got["bare"] == []
    # max_iterations is the locked field of this run
    assert set(got["ids"]) | {"settings.loop-max-iterations"} == texts


def test_t16_catalogue_and_guide():
    catalogue = help_service.load_catalogue()
    assert catalogue["screens"]["settings"]["title"] == "Settings"
    assert catalogue["screens"]["settings"]["anchor"] == "130-settings"
    source = (REPO / "ai/webui/src/help-catalogue.yaml").read_text(encoding="utf-8")
    assert "still has to add" not in source
    guide = (REPO / "ai/webui/doc/guide-webui.md").read_text(encoding="utf-8")
    part = guide[guide.index("## 13.0 Settings"):guide.index("## 14.0 Help")]
    for name in ("Providers", "Roles", "Gates", "Loop", "Access", "Testing", "Web GUI", "Stored data", "Release", "Screens"):
        assert f"| {name} |" in part, name


def test_t16_template_names_the_new_keys_and_reads_as_configuration(tmp_path):
    """The commented webui: block of config.template.yaml, uncommented, is accepted by the view."""
    lines = TEMPLATE[TEMPLATE.index("# webui:"):].splitlines()
    data = yaml.safe_load("\n".join(line[2:] for line in lines))
    assert set(data["webui"]) == {"planner", "port", "python", "readable_paths", "log_patterns", "framework_path", "test_targets"}
    root = project_at(tmp_path / "proj", yaml.safe_dump(data))
    view = settings.view(root, MANIFEST)
    assert view["locked"] == {} and view["values"]["test_targets"] == data["webui"]["test_targets"]
    assert settings._target_errors(view["values"]["test_targets"]) == []
