"""Model tab roles and configuration writer (change-b5ecda1f; prompt-b5ecda1f G1 to G11).

No network and no model: providers are chat_support stubs, the engine state
is stubbed, and every ai/config.yaml is a fixture text in a temporary folder.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

import pytest
import yaml

from chat_support import StubProvider, factory_for
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from chat import binding, runner
from manifest import load_manifest, locate_manifest
from services import config_writer as cw

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
ORIGIN = f"http://{HOST_HEADER}"
STATIC = REPO / "ai" / "webui" / "static"
M6 = "mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-6Bit"
M8 = "mistralai_Devstral-Small-2-24B-Instruct-2512-MLX-8Bit"

COMMENTS = "".join(f"# comment line {i}: a note about the project configuration\n" for i in range(36))

SOLAX = (COMMENTS + f"""\
providers:
  omlx:
    kind: omlx
    base_url: "http://127.0.0.1:9/v1"   # local oMLX
  mistral:
    kind: mistral
    base_url: "http://127.0.0.1:9/v1"
    api_key_env: B5E_UNUSED_KEY

# engine roles
roles:
  worker:   {{ provider: omlx, model: "{M8}" }}   # the worker
  reviewer: {{ provider: omlx, model: "{M8}" }}   # the reviewer

webui:
  port: 8731   # GUI port
  planner: {{ provider: omlx, model: "{M8}" }}

# context
context:
  context_window: null
  model_context_windows:
    "{M6}": 393216   # oMLX value
    plain-model: 8192
# end
""")


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


def cfg_root(tmp_path: Path, text: str | bytes) -> Path:
    root = tmp_path / "cfg"
    (root / "ai").mkdir(parents=True)
    path = root / "ai" / "config.yaml"
    path.write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
    return root


def read(root: Path) -> str:
    return (root / "ai" / "config.yaml").read_bytes().decode("utf-8")


def differing(old: str, new: str) -> list[int]:
    """Indexes of the lines that differ; both texts must have the same number of lines."""
    a, b = old.splitlines(keepends=True), new.splitlines(keepends=True)
    assert len(a) == len(b), (len(a), len(b))
    return [i for i, (x, y) in enumerate(zip(a, b)) if x != y]


def refused(root: Path, change: dict, *needles: str) -> cw.ConfigWriteError:
    path = root / "ai" / "config.yaml"
    before, mtime = path.read_bytes(), path.stat().st_mtime_ns
    with pytest.raises(cw.ConfigWriteError) as info:
        cw.apply(root, change)
    assert path.read_bytes() == before and path.stat().st_mtime_ns == mtime
    for needle in needles:
        assert needle in info.value.message, info.value.message
    return info.value


def role(r: str, model: str, provider: str = "omlx") -> dict:
    return {"kind": "role", "role": r, "provider": provider, "model": model}


# --- G1 (FR-01): flow-form roles, aligned spacing, trailing comments, many comments ---

def test_g1_flow_role_changes_one_line(tmp_path):
    root = cfg_root(tmp_path, SOLAX)
    new = cw.apply(root, role("worker", M6))
    text = read(root)
    changed = differing(SOLAX, text)
    assert len(changed) == 1
    line = text.splitlines()[changed[0]]
    assert line == f'  worker:   {{ provider: "omlx", model: "{M6}" }}   # the worker'
    assert new["roles"]["worker"] == {"provider": "omlx", "model": M6}
    assert new["roles"]["reviewer"]["model"] == M8


# --- G2 (FR-01): block-form roles with a comment between provider and model ---

BLOCK = """\
providers:
  omlx: {kind: omlx, base_url: "http://127.0.0.1:9/v1"}
roles:
  worker:
    provider: omlx   # p
    # the model of the worker
    model: old-worker   # m
  reviewer:
    model: old-reviewer
    provider: omlx
"""


def test_g2_block_role_changes_two_values(tmp_path):
    root = cfg_root(tmp_path, BLOCK)
    cw.apply(root, role("reviewer", "new/rev"))
    text = read(root)
    changed = differing(BLOCK, text)
    assert [text.splitlines()[i] for i in changed] == ['    model: "new/rev"', '    provider: "omlx"']
    cw.apply(root, role("worker", "w2"))
    lines = read(root).splitlines()
    assert '    provider: "omlx"   # p' in lines and '    model: "w2"   # m' in lines
    assert "    # the model of the worker" in lines


# --- G3 (FR-01, FR-02): a legacy file without roles: ---

LEGACY = """\
# legacy project
omlx:
  base_url: "http://127.0.0.1:9/v1"   # local
  default_model: legacy-default
  worker_model: legacy-worker
"""


def test_g3_legacy_gets_a_roles_block(tmp_path):
    root = cfg_root(tmp_path, LEGACY)
    new = cw.apply(root, role("reviewer", "picked"))
    text = read(root)
    assert text.startswith(LEGACY)
    assert text[len(LEGACY):] == ('\nroles:\n'
                                  '  worker:   { provider: "omlx", model: "legacy-worker" }\n'
                                  '  reviewer: { provider: "omlx", model: "picked" }\n')
    assert new["roles"] == {"worker": {"provider": "omlx", "model": "legacy-worker"},
                            "reviewer": {"provider": "omlx", "model": "picked"}}
    assert new["omlx"] == yaml.safe_load(LEGACY)["omlx"]


def test_g3_legacy_unresolved_refused(tmp_path):
    root = cfg_root(tmp_path, 'omlx:\n  base_url: "http://127.0.0.1:9/v1"\n')
    refused(root, role("worker", "w"), "roles cannot be resolved from the legacy omlx: block")


# --- G4 (FR-01): webui.planner ---

PROVIDERS = 'providers:\n  omlx: {kind: omlx, base_url: "http://127.0.0.1:9/v1"}\n'


def test_g4_planner_forms(tmp_path):
    planner = {"kind": "planner", "provider": "omlx", "model": "p1"}
    root = cfg_root(tmp_path, PROVIDERS)  # webui absent
    cw.apply(root, planner)
    assert read(root) == PROVIDERS + '\nwebui:\n  planner: { provider: "omlx", model: "p1" }\n'

    text = PROVIDERS + "webui:\n    port: 8731  # p\n"  # webui without planner
    root = cfg_root(tmp_path / "b", text)
    cw.apply(root, planner)
    assert read(root) == PROVIDERS + 'webui:\n    planner: { provider: "omlx", model: "p1" }\n    port: 8731  # p\n'

    text = PROVIDERS + "webui:\n  planner: {provider: omlx, model: old}  # c\n  port: 1\n"  # flow
    root = cfg_root(tmp_path / "c", text)
    cw.apply(root, planner)
    assert differing(text, read(root)) == [3]
    assert read(root).splitlines()[3] == '  planner: {provider: "omlx", model: "p1"}  # c'

    text = PROVIDERS + "webui:\n  planner:\n    provider: omlx\n    model: old\n  port: 1\n"  # block
    root = cfg_root(tmp_path / "d", text)
    new = cw.apply(root, planner)
    assert differing(text, read(root)) == [4, 5]
    assert new["webui"] == {"planner": {"provider": "omlx", "model": "p1"}, "port": 1}


# --- G5 (FR-01): context.model_context_windows ---

def window(model: str, value: int | None) -> dict:
    return {"kind": "window", "model": model, "window": value}


def test_g5_windows(tmp_path):
    root = cfg_root(tmp_path, SOLAX)
    cw.apply(root, window(M6, 262144))  # quoted key, set existing
    lines = read(root).splitlines()
    assert differing(SOLAX, read(root)) == [SOLAX.splitlines().index(f'    "{M6}": 393216   # oMLX value')]
    assert f'    "{M6}": 262144   # oMLX value' in lines
    before = read(root)
    cw.apply(root, window("plain-model", 4096))  # unquoted key
    assert len(differing(before, read(root))) == 1 and "    plain-model: 4096" in read(root).splitlines()
    before = read(root)
    new = cw.apply(root, window("new/model", 1000))  # add new after the last entry
    after = read(root).splitlines()
    assert after[after.index("    plain-model: 4096") + 1] == '    "new/model": 1000'
    assert len(after) == len(before.splitlines()) + 1
    assert new["context"]["model_context_windows"]["new/model"] == 1000
    new = cw.apply(root, window("new/model", None))  # remove
    assert read(root) == before and "new/model" not in new["context"]["model_context_windows"]


def test_g5_parents_absent(tmp_path):
    root = cfg_root(tmp_path, PROVIDERS)  # context absent
    cw.apply(root, window("m", 10))
    assert read(root) == PROVIDERS + '\ncontext:\n  model_context_windows:\n    "m": 10\n'
    text = PROVIDERS + "context:\n  context_window: 5\n"  # model_context_windows absent
    root = cfg_root(tmp_path / "b", text)
    new = cw.apply(root, window("m", 10))
    assert read(root) == PROVIDERS + 'context:\n  model_context_windows:\n    "m": 10\n  context_window: 5\n'
    assert new["context"] == {"context_window": 5, "model_context_windows": {"m": 10}}
    text = PROVIDERS + "context:\n  model_context_windows:\n  context_window: 5\n"  # no entries
    root = cfg_root(tmp_path / "c", text)
    cw.apply(root, window("m", 10))
    assert read(root) == PROVIDERS + 'context:\n  model_context_windows:\n    "m": 10\n  context_window: 5\n'
    new = cw.apply(root, window("m", None))  # the last entry removed: the block reads as null
    assert read(root) == text and new["context"]["model_context_windows"] is None


@pytest.mark.parametrize("value", ["null", "{}"])
def test_g5_null_or_empty_refused(tmp_path, value):
    root = cfg_root(tmp_path, PROVIDERS + f"context:\n  model_context_windows: {value}\n")
    refused(root, window("m", 10), "context.model_context_windows")


# --- G6 (FR-01): refused layouts, file unchanged ---

@pytest.mark.parametrize("text,key", [
    (PROVIDERS + 'roles:\n  worker: { provider: omlx,\n    model: "x" }\n  reviewer: { provider: omlx, model: y }\n',
     "roles.worker"),
    (PROVIDERS + 'roles:\n  worker: &w { provider: omlx, model: "x" }\n  reviewer: *w\n', "roles"),
    (PROVIDERS + 'roles:\n\tworker: { provider: omlx, model: "x" }\n', "roles"),
    (PROVIDERS + 'roles:\n  worker: { provider: omlx, model: "x" }\n  worker: { provider: omlx, model: y }\n'
                 '  reviewer: { provider: omlx, model: y }\n', "roles.worker"),
    (PROVIDERS + 'roles:\n  worker: { provider: omlx, model: "x" }\n  reviewer: { provider: omlx, model: y }\n'
                 'roles:\n  worker: { provider: omlx, model: "x" }\n', "roles"),
    (PROVIDERS + "roles: null\n", "roles"),
    (PROVIDERS + "roles: {}\n", "roles"),
], ids=["multiline-flow", "anchor", "tab", "duplicate-child", "duplicate-top", "null", "empty"])
def test_g6_refused_layouts(tmp_path, text, key):
    root = cfg_root(tmp_path, text)
    error = refused(root, role("worker", "new"))
    assert error.message.startswith(key), error.message


# --- G7 (FR-02): a line edit that would change another value ---

def test_g7_semantic_check(tmp_path, monkeypatch):
    root = cfg_root(tmp_path, SOLAX)
    real = cw.edit_text
    monkeypatch.setattr(cw, "edit_text", lambda text, change: real(text, change).replace("8731", "8732"))
    refused(root, role("worker", M6), "the edit would change other values; not written")


# --- G8 (FR-01): CRLF, no final newline, unusual ids ---

def test_g8_line_endings_and_ids(tmp_path):
    crlf = SOLAX.replace("\n", "\r\n")
    root = cfg_root(tmp_path, crlf)
    cw.apply(root, role("reviewer", M6))
    cw.apply(root, window("added", 7))
    text = read(root)
    assert "\n" not in text.replace("\r\n", "") and text.endswith("\r\n")

    bare = PROVIDERS.rstrip("\n")
    root = cfg_root(tmp_path / "b", bare)
    cw.apply(root, window("m", 10))
    assert read(root) == PROVIDERS + '\ncontext:\n  model_context_windows:\n    "m": 10'
    cw.apply(root, window("m", None))
    assert not read(root).endswith("\n")
    text = PROVIDERS + "webui:\n  planner: {provider: omlx, model: a}"
    root = cfg_root(tmp_path / "c", text)
    cw.apply(root, {"kind": "planner", "provider": "omlx", "model": "b"})
    assert read(root) == PROVIDERS + 'webui:\n  planner: {provider: "omlx", model: "b"}'

    root = cfg_root(tmp_path / "d", SOLAX)
    for model in ['org/name/with/slashes', 'say "hi" it\'s', 'mödel-ünïcode-模型', 'hash # inside: colon']:
        new = cw.apply(root, role("worker", model))
        assert new["roles"]["worker"]["model"] == model
        assert binding.read_config(root)["roles"]["worker"]["model"] == model
        cw.apply(root, window(model, 123))
        assert binding.read_config(root)["context"]["model_context_windows"][model] == 123
        cw.apply(root, window(model, 456))
        assert binding.read_config(root)["context"]["model_context_windows"][model] == 456


# --- G9 to G10 (FR-03 to FR-05): routes ---

@pytest.fixture
def proj(tmp_path):
    root = fx.build(tmp_path / "proj", MANIFEST)
    (root / "ai" / "config.yaml").write_text(SOLAX)
    return root


def make_app(server, root):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(StubProvider(models=[M6, M8]))
    svc.window_query = lambda m, u: None
    return app, svc


def running(monkeypatch, status: str = "running") -> None:
    monkeypatch.setattr(runner.engine_control, "engine_state", lambda *a, **k: {"status": status})


def test_g9_get_roles(server, proj, monkeypatch):
    running(monkeypatch, "idle")
    app, _ = make_app(server, proj)

    async def go(client):
        out = []
        for text in (SOLAX, LEGACY, PROVIDERS):
            (proj / "ai" / "config.yaml").write_text(text)
            r = await client.get("/api/chat/roles", headers=headers())
            out.append((r.status, await r.json()))
        return out

    (s1, roles), (s2, legacy), (s3, none) = with_client(app, go)
    assert s1 == s2 == s3 == 200
    assert roles == {"roles": {"worker": {"provider": "omlx", "model": M8},
                               "reviewer": {"provider": "omlx", "model": M8}},
                     "source": "roles", "planner_default": f"omlx/{M8}", "engine_running": False}
    assert legacy["source"] == "legacy" and legacy["roles"]["worker"]["model"] == "legacy-worker"
    assert legacy["roles"]["reviewer"]["model"] == "legacy-default"
    assert legacy["planner_default"] == "omlx/legacy-default"
    assert none == {"roles": {"worker": None, "reviewer": None}, "source": "none",
                    "planner_default": None, "engine_running": False}


def test_g9_post_roles(server, proj, monkeypatch):
    running(monkeypatch, "idle")
    app, svc = make_app(server, proj)
    path = proj / "ai" / "config.yaml"

    async def go(client):
        out = {}
        r = await client.post("/api/chat/roles", headers=post_headers(), json={"role": "reviewer", "model": f"omlx/{M6}"})
        out["ok"] = (r.status, await r.json(), path.read_text())
        r = await client.post("/api/chat/roles", headers=post_headers(), json={"role": "worker", "model": "omlx/unlisted"})
        out["unlisted"] = (r.status, await r.json())
        r = await client.post("/api/chat/roles", headers=post_headers(), json={"role": "planner", "model": f"omlx/{M6}"})
        out["role"] = (r.status, await r.json())
        r = await client.post("/api/chat/roles", headers=headers(), json={"role": "worker", "model": f"omlx/{M6}"})
        out["token"] = r.status
        running(monkeypatch)
        before = path.read_bytes()
        r = await client.post("/api/chat/roles", headers=post_headers(), json={"role": "worker", "model": f"omlx/{M6}"})
        out["running"] = (r.status, await r.json(), path.read_bytes() == before)
        r = await client.get("/api/chat/roles", headers=headers())
        out["get"] = (await r.json())["engine_running"]
        return out

    out = with_client(app, go)
    status, body, text = out["ok"]
    assert status == 200 and body["roles"]["reviewer"] == {"provider": "omlx", "model": M6}
    assert differing(SOLAX, text) == [SOLAX.splitlines().index(f'  reviewer: {{ provider: omlx, model: "{M8}" }}   # the reviewer')]
    assert out["unlisted"][0] == 400 and out["unlisted"][1]["field"] == "model"
    assert out["role"][0] == 400 and out["role"][1]["field"] == "role"
    assert out["token"] == 403
    assert out["running"] == (409, {"error": "Role change refused: an engine run is in progress", "field": "role"}, True)
    assert out["get"] is True
    assert "omlx-" not in str(out)  # no key value in any answer


def test_g10_planner_default_and_windows(server, proj, monkeypatch):
    running(monkeypatch)  # the context window is not refused during a run
    app, svc = make_app(server, proj)
    path = proj / "ai" / "config.yaml"

    async def go(client):
        out = {}
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "new"})
        old = (await r.json())["session"]["id"]
        await client.post(f"/api/chat/sessions/{old}/settings", headers=post_headers(), json={"model": f"omlx/{M8}"})
        r = await client.post("/api/chat/planner-default", headers=post_headers(), json={"model": f"omlx/{M6}"})
        out["planner"] = (r.status, await r.json())
        r = await client.post("/api/chat/planner-default", headers=post_headers(), json={"model": "omlx/nope"})
        out["planner_bad"] = r.status
        r = await client.get(f"/api/chat/sessions/{old}", headers=headers())
        out["old_model"] = (await r.json())["session"]["model"]
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "new"})
        new_id = (await r.json())["session"]["id"]
        r = await client.get(f"/api/chat/model?session={new_id}", headers=headers())
        out["new_model"] = (await r.json())["model"]
        for value in (0, -1, True, "8", 1.5):
            r = await client.post("/api/chat/context-window", headers=post_headers(), json={"model": "omlx/x", "window": value})
            out[f"bad{value!r}"] = (r.status, (await r.json()).get("field"))
        r = await client.post("/api/chat/context-window", headers=post_headers(), json={"model": "nope/x", "window": 5})
        out["provider_bad"] = r.status
        r = await client.post("/api/chat/context-window", headers=post_headers(), json={"model": "omlx/unloaded", "window": 50000})
        out["set"] = (r.status, await r.json(), binding.read_config(proj)["context"]["model_context_windows"].get("unloaded"))
        r = await client.get("/api/chat/model?model=omlx/unloaded", headers=headers())
        info = await r.json()
        out["info"] = (info["window"], info["window_source"], info["window_entry"])
        r = await client.post("/api/chat/context-window", headers=post_headers(), json={"model": "omlx/unloaded", "window": None})
        out["clear"] = (r.status, await r.json(), path.read_text())
        return out

    out = with_client(app, go)
    assert out["planner"][0] == 200 and out["planner"][1]["planner_default"] == f"omlx/{M6}"
    assert binding.read_config(proj)["webui"]["planner"] == {"provider": "omlx", "model": M6}
    assert out["planner_bad"] == 400
    assert out["old_model"] == {"provider": "omlx", "model": M8}
    assert out["new_model"] == M6
    for value in (0, -1, True, "8", 1.5):
        assert out[f"bad{value!r}"] == (400, "window"), value
    assert out["provider_bad"] == 400
    assert out["set"] == (200, {"model": "omlx/unloaded", "window_entry": 50000}, 50000)
    assert out["info"] == (50000, "ai/config.yaml", 50000)
    status, body, text = out["clear"]
    assert status == 200 and body["window_entry"] is None and "unloaded" not in text


def test_g10_window_cache_cleared(server, proj, monkeypatch):
    running(monkeypatch, "idle")
    app, svc = make_app(server, proj)

    async def go(client):
        first = await svc.window("omlx", "plain-model")
        await client.post("/api/chat/context-window", headers=post_headers(), json={"model": "omlx/plain-model", "window": 999})
        return first, await svc.window("omlx", "plain-model")

    assert with_client(app, go) == (8192, 999)


def test_g10_models_carry_checked(server, proj):
    app, _ = make_app(server, proj)

    async def go(client):
        r = await client.get("/api/chat/models", headers=headers())
        return await r.json()

    listing = with_client(app, go)
    for p in listing["providers"]:
        assert re.fullmatch(r"\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d[+-]\d\d:\d\d", p["checked"]), p


# --- G11 (FR-06 to FR-08): static checks ---

def _function(text: str, name: str) -> str:
    start = text.index(f"function {name}(")
    following = re.search(r"\n  (?:/\*|function |async function )", text[start + 1:])
    return text[start:start + 1 + following.start()] if following else text[start:]


def test_g11_settings_model_tab():
    text = (STATIC / "chat-settings.js").read_text()
    assert "change-b5ecda1f" in text.split("*/")[0]
    for heading in ("'Planner (this session)'", "'Worker (engine)'", "'Reviewer (engine)'"):
        assert heading in text
    section = _function(text, "roleSection")
    assert "post('/api/chat/roles', { role, model: pick.value })" in section
    assert "'An engine run is in progress; roles cannot be changed.'" in section
    assert "'Saving writes a roles: block to ai/config.yaml.'" in section
    assert "roles.engine_running" in section and "pick.value === key" in section
    assert "post('/api/chat/planner-default', { model: key })" in _function(text, "plannerSection")
    assert "roles.planner_default === key" in _function(text, "plannerSection")
    win = _function(text, "windowField")
    assert win.count("post('/api/chat/context-window'") == 2 and "window: null" in win
    assert "'Context window (fallback)'" in win
    line = _function(text, "providerLine")
    assert "p.checked" in line and "checked ${" in line and "reachable" in line
    assert "get('/api/chat/models?refresh=1')" in line
    picker = _function(text, "modelPicker")
    assert "o.title = m;" in picker and "optgroup" in picker
    assert "import { runBusy, afterInteraction } from '/static/busy.js';" in text
    assert text.count("runBusy(") >= 5
    assert "configChanged" in text and "innerHTML" not in text


def test_g11_chat_picker_and_css():
    chat = (STATIC / "chat.js").read_text()
    assert "change-b5ecda1f" in chat.split("*/")[0]
    assert "o.title = m;" in _function(chat, "renderPickers")
    assert "if (areas.includes('config')) settings.configChanged();" in chat
    css = (STATIC / "app.css").read_text()
    assert "change-b5ecda1f" in css.split("*/")[0]
    rule = re.search(r"\.ctool select\{([^}]*)\}", css).group(1)
    assert "min-width:0" in rule and not re.search(r"max-width:\s*\d+px", rule) and not re.search(r"(?<!-)width:\s*\d+px", rule)
    assert re.search(r"\.csec\{[^}]*\}", css)


def test_g11_new_routes_need_token():
    """Every new POST is under the security middleware (no per-route bypass)."""
    src = (REPO / "ai" / "webui" / "src" / "server.py").read_text()
    for route in ("/api/chat/roles", "/api/chat/planner-default", "/api/chat/context-window"):
        assert f'app.router.add_post("{route}"' in src
    assert "change-b5ecda1f" in src.split('"""')[1]
