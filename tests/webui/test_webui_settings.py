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
from pathlib import Path

import pytest
import yaml

from chat_support import StubProvider, factory_for
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, load_server, with_client

import fixture_project as fx
from chat import runner
from manifest import load_manifest, locate_manifest
from services import config_writer as cw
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
