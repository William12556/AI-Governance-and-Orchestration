"""Chat settings drawer services and routes (change-b6ea5352; prompt-b6ea5352 T1 to T9, T12).

No network and no model: providers are stubs or built without a request,
the oMLX admin API is chat_support.StubAdmin on a free 127.0.0.1 port and
the MCP client is a stub. T10 is in test_webui_plugins.py, T11 in
test_webui_screens.py.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
from pathlib import Path

import pytest

from chat_support import (CONFIG, PLANNER_MODEL, LoopLag, StubAdmin, StubProvider, factory_for,
                          text_reply, tool_reply)
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from fixture_project import A, B
from chat import binding, context, omlx_admin, profiles, runner, sessions, tools
from manifest import load_manifest, locate_manifest
from providers import REDACTED, SAMPLING_KEYS

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
ORIGIN = f"http://{HOST_HEADER}"
PLANNER = "software-engineering planner"
SECRET = "sk-omlx-secret-do-not-leak-91c2"
LITERAL = "omlx-literal-key-not-shown-55d0"
LAG_LIMIT = 0.2


def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(CONFIG)
    return r


def write_profiles(root: Path, text: str) -> Path:
    path = root / "ai" / "chat" / "profiles.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def make_app(server, root, provider=None, factory=None):
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory or factory_for(provider or StubProvider())
    svc.window_query = lambda m, u: None
    return app, svc


async def wait_idle(svc, timeout: float = 5.0) -> None:
    deadline = asyncio.get_running_loop().time() + timeout
    while svc.running:
        assert asyncio.get_running_loop().time() < deadline, "reply did not finish"
        await asyncio.sleep(0.01)


# --- T1 (FR-01): project profiles read and validated ---

VALID = """\
profiles:
  - name: Reviewer
    prompt: "Review strictly."
    sampling: {temperature: 0.2, max_tokens: 2048}
  - name: Terse
    prompt: null
"""


def test_t1_project_profiles_listed_after_planner(root):
    write_profiles(root, VALID)
    svc = runner.ChatService(root, lambda t, d: None)
    available, error = svc.profiles()
    assert error is None
    assert [(p.name, p.kind, p.read_only) for p in available] == [
        ("System Default", "system", True), (PLANNER, "planner", True),
        ("Reviewer", "project", False), ("Terse", "project", False)]
    assert available[2].prompt == "Review strictly." and available[2].sampling == {"temperature": 0.2, "max_tokens": 2048}
    assert available[3].prompt is None and available[3].sampling == {}
    assert profiles.default_profile(available).name == PLANNER


def test_t1_missing_file_means_no_project_profiles(root):
    svc = runner.ChatService(root, lambda t, d: None)
    available, error = svc.profiles()
    assert [p.name for p in available] == ["System Default", PLANNER] and error is None


@pytest.mark.parametrize("text, field", [
    ("- a\n", "file"),
    ("profiles: {name: x}\n", "profiles"),
    ("profiles: [x]\n", "profiles[0]"),
    ("profiles: [{name: ''}]\n", "profiles[0].name"),
    ("profiles: [{name: " + "n" * 61 + "}]\n", "profiles[0].name"),
    ("profiles: [{name: A}, {name: A}]\n", "profiles[1].name"),
    ("profiles: [{name: System Default}]\n", "profiles[0].name"),
    ("profiles: [{name: Custom Parameters}]\n", "profiles[0].name"),
    (f"profiles: [{{name: {PLANNER}}}]\n", "profiles[0].name"),
    ("profiles: [{name: A, prompt: 3}]\n", "profiles[0].prompt"),
    ("profiles: [{name: A, colour: red}]\n", "profiles[0].colour"),
    ("profiles: [{name: A, sampling: [1]}]\n", "profiles[0].sampling"),
    ("profiles: [{name: A, sampling: {seed: 1}}]\n", "profiles[0].sampling.seed"),
    ("profiles: [{name: A, sampling: {temperature: x}}]\n", "profiles[0].sampling.temperature"),
    ("profiles: [{name: A, sampling: {temperature: 2.1}}]\n", "profiles[0].sampling.temperature"),
    ("profiles: [{name: A, sampling: {temperature: -0.1}}]\n", "profiles[0].sampling.temperature"),
    ("profiles: [{name: A, sampling: {top_p: 0}}]\n", "profiles[0].sampling.top_p"),
    ("profiles: [{name: A, sampling: {top_p: 1.01}}]\n", "profiles[0].sampling.top_p"),
    ("profiles: [{name: A, sampling: {presence_penalty: -2.5}}]\n", "profiles[0].sampling.presence_penalty"),
    ("profiles: [{name: A, sampling: {frequency_penalty: 2.5}}]\n", "profiles[0].sampling.frequency_penalty"),
    ("profiles: [{name: A, sampling: {max_tokens: 0}}]\n", "profiles[0].sampling.max_tokens"),
    ("profiles: [{name: A, sampling: {max_tokens: 1.5}}]\n", "profiles[0].sampling.max_tokens"),
    ("profiles: [{name: A, sampling: {max_tokens: 1000001}}]\n", "profiles[0].sampling.max_tokens"),
    ("profiles: [{name: A, sampling: {temperature: true}}]\n", "profiles[0].sampling.temperature"),
], ids=["not-mapping", "not-list", "entry-not-mapping", "empty-name", "long-name", "duplicate",
        "system-default", "custom", "planner-name", "prompt-type", "unknown-field", "sampling-type",
        "sampling-key", "value-type", "temperature-high", "temperature-low", "top-p-zero", "top-p-high",
        "presence", "frequency", "max-tokens-zero", "max-tokens-fraction", "max-tokens-high", "bool"])
def test_t1_invalid_project_profiles(root, text, field):
    write_profiles(root, text)
    svc = runner.ChatService(root, lambda t, d: None)
    available, error = svc.profiles()
    assert [p.name for p in available] == ["System Default", PLANNER]  # the others stay available
    assert error.startswith("Project profiles: ai/chat/profiles.yaml: ")
    assert f"ai/chat/profiles.yaml: {field}: " in error, error


def test_t1_boundaries_accepted(root):
    write_profiles(root, "profiles:\n  - name: " + "n" * 60 + "\n    sampling: {temperature: 0, top_p: 1, "
                   "presence_penalty: -2, frequency_penalty: 2, max_tokens: 1000000}\n")
    available, error = runner.ChatService(root, lambda t, d: None).profiles()
    assert error is None and available[-1].sampling == {
        "temperature": 0, "top_p": 1, "presence_penalty": -2, "frequency_penalty": 2, "max_tokens": 1000000}


# --- T2 (FR-01): add, save, rename, delete through the route ---

def test_t2_profile_operations(server, root, monkeypatch):
    app, svc = make_app(server, root)
    written: list[str] = []
    original = profiles.write_atomic

    def recording(path, data):
        written.append(str(path))
        original(path, data)

    monkeypatch.setattr(profiles, "write_atomic", recording)
    svc.store.create("new-0000aaa1", profile="Alpha")
    svc.store.create("new-0000aaa2", profile="Beta")
    svc.store.create("new-0000aaa3", profile=PLANNER)

    async def go(client):
        out = {}

        async def op(name, body, hdrs=None):
            r = await client.post("/api/chat/profiles", headers=hdrs or post_headers(), json=body)
            out[name] = (r.status, await r.json())

        await op("add-a", {"action": "add", "name": "Alpha", "prompt": "Be brief.", "sampling": {"temperature": 0.5}})
        await op("add-b", {"action": "add", "name": "Beta"})
        await op("add-dup", {"action": "add", "name": "Alpha"})
        await op("add-bad", {"action": "add", "name": "Gamma", "sampling": {"top_p": 2}})
        await op("save-a", {"action": "save", "name": "Alpha", "prompt": "Be very brief.",
                            "sampling": {"temperature": 0.7, "max_tokens": 100}})
        out["after-save"] = (root / "ai" / "chat" / "profiles.yaml").read_text()
        await op("rename-a", {"action": "rename", "name": "Alpha", "new_name": "Alpha 2"})
        await op("rename-taken", {"action": "rename", "name": "Alpha 2", "new_name": "Beta"})
        await op("delete-b", {"action": "delete", "name": "Beta"})
        await op("save-planner", {"action": "save", "name": PLANNER, "prompt": "x"})
        await op("delete-system", {"action": "delete", "name": "System Default"})
        await op("rename-custom", {"action": "rename", "name": "Custom Parameters", "new_name": "Mine"})
        await op("unknown", {"action": "delete", "name": "Nope"})
        await op("bad-action", {"action": "copy", "name": "Alpha 2"})
        await op("no-token", {"action": "add", "name": "Delta"}, headers(**{"Origin": ORIGIN}))
        r = await client.post("/api/chat/profiles", headers=post_headers(), data="[1]")
        out["not-object"] = r.status
        return out

    out = with_client(app, go)
    assert out["add-a"][0] == 200 and [p["name"] for p in out["add-a"][1]["profiles"]] == [
        "System Default", PLANNER, "Alpha"]
    assert out["add-b"][0] == 200
    assert out["add-dup"][0] == 400 and out["add-dup"][1]["field"] == "name"
    assert out["add-bad"][0] == 400 and out["add-bad"][1]["field"] == "sampling.top_p"
    assert out["save-a"][0] == 200
    alpha = next(p for p in out["save-a"][1]["profiles"] if p["name"] == "Alpha")
    assert alpha == {"name": "Alpha", "prompt": "Be very brief.", "sampling": {"temperature": 0.7, "max_tokens": 100},
                     "read_only": False, "kind": "project"}
    assert out["after-save"].splitlines()[0] == profiles.PROJECT_FILE_HEADER.strip()
    assert "change-b6ea5352" in out["after-save"].splitlines()[0] and "GUI" in out["after-save"].splitlines()[0]
    assert out["rename-a"][0] == 200 and "Alpha 2" in [p["name"] for p in out["rename-a"][1]["profiles"]]
    assert out["rename-taken"][0] == 400 and out["rename-taken"][1]["field"] == "new_name"
    assert out["delete-b"][0] == 200
    assert [p["name"] for p in out["delete-b"][1]["profiles"]] == ["System Default", PLANNER, "Alpha 2"]
    for name in ("save-planner", "delete-system", "rename-custom"):
        assert out[name][0] == 400 and "read-only" in out[name][1]["error"], out[name]
    assert out["unknown"][0] == 404 and out["bad-action"][0] == 400 and out["bad-action"][1]["field"] == "action"
    assert out["no-token"][0] == 403 and out["not-object"] == 400

    entries = {e["id"]: e for e in svc.store.entries()}
    assert entries["new-0000aaa1"]["profile"] == "Alpha 2"     # renamed
    assert entries["new-0000aaa2"]["profile"] == PLANNER        # deleted: the default profile
    assert entries["new-0000aaa3"]["profile"] == PLANNER
    path = root / "ai" / "chat" / "profiles.yaml"
    assert written and all(w == str(path) for w in written) and len(written) == 5
    data = __import__("yaml").safe_load(path.read_text())
    assert data == {"profiles": [{"name": "Alpha 2", "prompt": "Be very brief.",
                                  "sampling": {"temperature": 0.7, "max_tokens": 100}}]}


def test_t2_invalid_file_refuses_changes(server, root):
    write_profiles(root, "profiles: [{name: A}, {name: A}]\n")
    app, svc = make_app(server, root)

    async def go(client):
        r = await client.post("/api/chat/profiles", headers=post_headers(), json={"action": "add", "name": "B"})
        g = await client.get("/api/chat/profiles", headers=headers())
        return r.status, await r.json(), await g.json()

    status, body, listing = with_client(app, go)
    assert status == 409 and body["field"] == "file" and "profiles[1].name" in body["error"]
    assert listing["error"].startswith("Project profiles: ai/chat/profiles.yaml: profiles[1].name")
    assert [p["name"] for p in listing["profiles"]] == ["System Default", PLANNER]


# --- T3 (FR-02): accepted sampling fields per provider kind ---

def test_t3_accepted_fields(server, root):
    (root / "ai" / "config.yaml").write_text(CONFIG.replace("providers:\n", """providers:
  mis: {kind: mistral, base_url: "https://api.mistral.ai/v1", api_key_env: NOT_SET_B6EA}
  ant: {kind: anthropic, api_key_env: NOT_SET_B6EA}
  other: {kind: groq, base_url: "https://example.invalid/v1"}
""", 1))
    app, svc = make_app(server, root)

    async def go(client):
        r = await client.get("/api/chat/profiles", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    every = list(SAMPLING_KEYS)
    assert status == 200 and body["accepted"] == {"mis": every, "ant": [], "other": every, "local": every}
    assert body["custom"] == {"name": "Custom Parameters", "kind": "custom", "read_only": False}
    assert binding.accepted_sampling("omlx") == every and binding.accepted_sampling(None) == every


# --- T4 (FR-03): Custom Parameters and the tool round limit per session ---

def test_t4_session_settings(server, root):
    gate = asyncio.Event()
    provider = StubProvider(script=[text_reply("held"), text_reply("Custom answer.")])
    app, svc = make_app(server, root, provider)

    async def go(client):
        out = {}

        async def settings(name, body, session="project"):
            r = await client.post(f"/api/chat/sessions/{session}/settings", headers=post_headers(), json=body)
            out[name] = (r.status, await r.json())

        await settings("custom", {"custom": {"prompt": "CUSTOM PROMPT", "sampling": {"temperature": 1.1}},
                                  "max_rounds": 3})
        for name, body in [("rounds-0", {"max_rounds": 0}), ("rounds-33", {"max_rounds": 33}),
                           ("rounds-bool", {"max_rounds": True}), ("rounds-text", {"max_rounds": "3"}),
                           ("temp", {"custom": {"sampling": {"temperature": 5}}}),
                           ("prompt", {"custom": {"prompt": 3}}), ("extra", {"custom": {"seed": 1}}),
                           ("unknown", {"colour": 1}), ("empty", {})]:
            await settings(name, body)
        await settings("missing", {"max_rounds": 2}, "new-deadbeef")
        r = await client.post("/api/chat/sessions/project/settings", headers=headers(**{"Origin": ORIGIN}),
                              json={"max_rounds": 2})
        out["no-token"] = r.status
        provider.gate = gate
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(), json={"content": "first"})
        assert r.status == 202
        await settings("running", {"max_rounds": 2})
        gate.set()
        await wait_idle(svc)
        provider.gate = None
        r = await client.post("/api/chat/sessions/project/messages", headers=post_headers(),
                              json={"content": "with custom", "profile": "Custom Parameters"})
        assert r.status == 202
        await wait_idle(svc)
        out["view"] = await (await client.get("/api/chat/sessions/project", headers=headers())).json()
        await settings("clear", {"custom": None, "max_rounds": None})
        return out

    out = with_client(app, go)
    assert out["custom"][0] == 200
    session = out["custom"][1]["session"]
    assert session["custom"] == {"prompt": "CUSTOM PROMPT", "sampling": {"temperature": 1.1}} and session["max_rounds"] == 3
    expected_fields = {"rounds-0": "max_rounds", "rounds-33": "max_rounds", "rounds-bool": "max_rounds",
                       "rounds-text": "max_rounds", "temp": "custom.sampling.temperature",
                       "prompt": "custom.prompt", "extra": "custom.seed", "unknown": "colour"}
    for name, fld in expected_fields.items():
        assert out[name][0] == 400 and out[name][1]["field"] == fld, (name, out[name])
    assert out["empty"][0] == 400
    assert out["missing"][0] == 404 and out["no-token"] == 403
    assert out["running"][0] == 409
    sent = provider.calls[-1]
    assert sent["sampling"] == {"temperature": 1.1}
    assert sent["messages"][0] == {"role": "system", "content": "CUSTOM PROMPT"}
    assert out["view"]["session"]["profile"] == "Custom Parameters"
    assert out["view"]["events"][-1]["profile"] == "Custom Parameters"
    cleared = out["clear"][1]["session"]
    assert out["clear"][0] == 200 and "custom" not in cleared and "max_rounds" not in cleared
    index = json.loads((root / "ai" / "chat" / "sessions" / "index.json").read_text())
    stored = next(e for e in index["sessions"] if e["id"] == "project")
    assert "custom" not in stored and "max_rounds" not in stored


def test_t4_custom_without_values(root):
    svc = runner.ChatService(root, lambda t, d: None)
    entry, _ = svc.store.create("new-0000ccc1")
    chosen = svc._profile("Custom Parameters", entry)
    assert chosen.kind == "custom" and chosen.prompt is None and chosen.sampling == {}


def test_t4_max_rounds_limits_tool_rounds(root):
    """A stub model calling a tool every round stops after the session's max_rounds."""

    def step(offered):
        if offered:
            return tool_reply("work_status", {"uuid": B}, call_id=f"c{len(provider.calls):08d}")
        return text_reply("Final answer.")

    provider = StubProvider(default=step)

    async def go():
        svc = runner.ChatService(root, lambda t, d: None)
        svc.providers.factory = factory_for(provider)
        svc.window_query = lambda m, u: None
        await svc.settings("project", {"max_rounds": 2})
        await svc.start("project", "Where does B stand?")
        while svc.running:
            await asyncio.sleep(0.01)
        await svc.close()
        return svc

    svc = asyncio.run(go())
    assert len(provider.calls) == 3
    assert all(c["tools"] for c in provider.calls[:2]) and provider.calls[2]["tools"] is None
    assert "tool round limit of 2" in provider.calls[2]["messages"][-1]["content"]
    events, _ = svc.store.read_events("project")
    assert sum(1 for e in events if e.get("role") == "tool") == 2


# --- T5 (FR-04): model information ---

T5_CONFIG = """\
providers:
  om:
    kind: omlx
    base_url: "{base}?token=abc"
    api_key: "{literal}"
  mis: {{kind: mistral, base_url: "https://api.mistral.ai/v1", api_key_env: B6EA_MISTRAL_KEY}}
  kc: {{kind: mistral, base_url: "https://user:pw@api.mistral.ai/v1", api_key_keychain: b6ea-service}}
roles:
  worker: {{provider: om, model: m-worker}}
  reviewer: {{provider: mis, model: m-review}}
webui:
  planner: {{provider: om, model: m-worker}}
context:
  model_context_windows:
    m-config: 12345
"""


def t5_app(server, root, admin):
    (root / "ai" / "config.yaml").write_text(T5_CONFIG.format(base=admin.base_url, literal=LITERAL))
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.window_query = lambda m, u: 65536 if m == "m-live" else None
    return app, svc


def test_t5_model_information(server, root, monkeypatch):
    monkeypatch.setenv("B6EA_MISTRAL_KEY", SECRET)
    with StubAdmin(models=[{"id": "m-worker", "loaded": True, "is_loading": False},
                           {"id": "m-live", "loaded": False, "is_loading": True},
                           {"id": "m-config", "loaded": False, "is_loading": False}]) as admin:
        app, svc = t5_app(server, root, admin)

        async def go(client):
            out = {}
            for name, query in [("default", "session=project"), ("live", "model=om/m-live&session=project"),
                                ("config", "model=om/m-config"), ("mistral", "model=mis/m-review&session=project"),
                                ("keychain", "model=kc/m-x"), ("absent", "model=om/m-absent"),
                                ("unknown-session", "session=new-deadbeef"), ("bad", "model=nope")]:
                r = await client.get(f"/api/chat/model?{query}", headers=headers())
                out[name] = (r.status, await r.json(), await r.text())
            return out

        out = with_client(app, go)
        requests = list(admin.requests)

    status, info, _ = out["default"]
    assert status == 200
    assert info["provider"] == "om" and info["kind"] == "omlx" and info["model"] == "m-worker"
    assert info["endpoint"] == admin.base_url  # no query
    assert info["key_source"] == "literal value in ai/config.yaml"
    assert (info["window"], info["window_source"]) == (32768, "default")
    assert info["context"]["window"] == 32768 and info["context"]["estimate"] > 0
    assert info["roles"] == ["worker"] and info["load"] == {"state": "loaded", "error": None}
    live = out["live"][1]
    assert (live["window"], live["window_source"]) == (65536, "oMLX") and live["load"]["state"] == "loading"
    config = out["config"][1]
    assert (config["window"], config["window_source"]) == (12345, "ai/config.yaml")
    assert config["load"]["state"] == "unloaded" and config["context"] is None and config["roles"] == []
    mistral = out["mistral"][1]
    assert mistral["key_source"] == "environment variable B6EA_MISTRAL_KEY" and mistral["load"] is None
    assert mistral["roles"] == ["reviewer"] and mistral["endpoint"] == "https://api.mistral.ai/v1"
    keychain = out["keychain"][1]
    assert keychain["key_source"] == "Keychain service b6ea-service" and keychain["endpoint"] == "https://api.mistral.ai/v1"
    assert out["absent"][1]["load"]["state"] == "unknown" and "does not list" in out["absent"][1]["load"]["error"]
    assert out["unknown-session"][0] == 404 and out["bad"][0] == 400
    for _, _, text in out.values():
        assert SECRET not in text and LITERAL not in text and "pw@" not in text
    # the literal key is sent to oMLX as a Bearer key, never returned
    assert all(auth == f"Bearer {LITERAL}" for _, _, auth in requests)


def test_t5_key_source_order_and_legacy_roles(monkeypatch):
    monkeypatch.delenv("B6EA_UNSET", raising=False)
    monkeypatch.setenv("B6EA_SET", "value")
    config = {"providers": {
        "both-set": {"kind": "mistral", "api_key_env": "B6EA_SET", "api_key_keychain": "svc"},
        "both-unset": {"kind": "mistral", "api_key_env": "B6EA_UNSET", "api_key_keychain": "svc"},
        "env-unset": {"kind": "mistral", "api_key_env": "B6EA_UNSET"},
        "none": {"kind": "omlx", "base_url": "http://127.0.0.1:1/v1"}}}
    assert binding.key_source(config, "both-set") == "environment variable B6EA_SET"
    assert binding.key_source(config, "both-unset") == "Keychain service svc"
    assert binding.key_source(config, "env-unset") == "environment variable B6EA_UNSET"
    assert binding.key_source(config, "none") == "none"
    legacy = {"omlx": {"base_url": "http://127.0.0.1:1/v1", "default_model": "m-default", "reviewer_model": "m-rev"}}
    assert binding.key_source(legacy, "omlx") == "none"
    assert binding.key_source({"omlx": {**legacy["omlx"], "api_key": "k"}}, "omlx") == "literal value in ai/config.yaml"
    assert binding.engine_roles(legacy) == {"worker": ("omlx", "m-default"), "reviewer": ("omlx", "m-rev")}
    assert binding.roles_of(legacy, "omlx", "m-default") == ["worker"]
    assert binding.roles_of(legacy, "omlx", "m-rev") == ["reviewer"]
    both = {"omlx": {"base_url": "x", "default_model": "m"}}
    assert binding.roles_of(both, "omlx", "m") == ["worker", "reviewer"]
    assert binding.engine_roles({"roles": "bad"}) == {} and binding.engine_roles({}) == {}
    assert context.context_window({}, "m", "omlx", lambda: 4096) == 4096  # change-0ba10345 (FR-03)


# --- T6 (FR-05): load and unload against a stub oMLX admin server ---

OMLX_ENV_CONFIG = """\
providers:
  om: {{kind: omlx, base_url: "{base}", api_key_env: B6EA_OMLX_KEY}}
  mis: {{kind: mistral, base_url: "https://api.mistral.ai/v1", api_key_env: B6EA_OMLX_KEY}}
webui:
  planner: {{provider: om, model: m1}}
"""


def omlx_app(server, root, admin, config=OMLX_ENV_CONFIG):
    (root / "ai" / "config.yaml").write_text(config.format(base=admin.base_url))
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.window_query = lambda m, u: None
    return app, svc


def test_t6_load_and_unload(server, root, monkeypatch):
    monkeypatch.setenv("B6EA_OMLX_KEY", SECRET)
    with StubAdmin(models=[{"id": "m1", "loaded": False, "is_loading": False}]) as admin:
        admin.answers = {
            ("unload", "m-busy"): (202, {"status": "unloading"}),
            ("unload", "m-not-loaded"): (400, {"detail": "Model m-not-loaded is not loaded"}),
            ("load", "m-unknown"): (404, {"detail": "Model not found"}),
            ("load", "m-loading"): (409, {"detail": "Model is already loading"}),
            ("load", "m-fail"): (500, {"detail": f"load failed with key {SECRET}"}),
        }
        app, svc = omlx_app(server, root, admin)

        async def go(client):
            out = {}
            for name, action, model in [("load", "load", "om/m1"), ("unload", "unload", "om/m1"),
                                        ("unload-202", "unload", "om/m-busy"),
                                        ("not-loaded", "unload", "om/m-not-loaded"),
                                        ("unknown", "load", "om/m-unknown"), ("loading", "load", "om/m-loading"),
                                        ("fail", "load", "om/m-fail"), ("mistral", "load", "mis/m"),
                                        ("bad", "load", "nope"), ("slash", "load", "om/org/model a")]:
                r = await client.post(f"/api/chat/model/{action}", headers=post_headers(), json={"model": model})
                out[name] = (r.status, await r.json(), await r.text())
            r = await client.post("/api/chat/model/load", headers=headers(**{"Origin": ORIGIN}), json={"model": "om/m1"})
            out["no-token"] = r.status
            return out

        out = with_client(app, go)
        requests = list(admin.requests)

    assert out["load"][:2] == (200, {"state": "loaded", "error": None})
    assert out["unload"][:2] == (200, {"state": "unloaded", "error": None})
    assert out["unload-202"][:2] == (200, {"state": "unloading", "error": None})
    assert out["not-loaded"][:2] == (400, {"error": "oMLX: 400 Model m-not-loaded is not loaded"})
    assert out["unknown"][:2] == (404, {"error": "oMLX: 404 Model not found"})
    assert out["loading"][:2] == (409, {"error": "oMLX: 409 Model is already loading"})
    assert out["fail"][0] == 502 and out["fail"][1]["error"] == f"oMLX: 500 load failed with key {REDACTED}"
    assert out["mistral"][0] == 400 and out["mistral"][1]["field"] == "model"
    assert out["bad"][0] == 400 and out["no-token"] == 403
    assert out["slash"][0] == 200
    for _, _, text in [v for v in out.values() if isinstance(v, tuple)]:
        assert SECRET not in text
    paths = [p for m, p, _ in requests if m == "POST"]
    assert "/admin/api/models/m1/load" in paths and "/admin/api/models/m1/unload" in paths
    assert "/admin/api/models/org%2Fmodel%20a/load" in paths  # the model id is URL-quoted
    assert all(auth == f"Bearer {SECRET}" for _, _, auth in requests)


def test_t6_bearer_only_with_a_key_and_unreachable():
    with StubAdmin(models=[{"id": "m1", "loaded": True}]) as admin:
        assert omlx_admin.admin_root(admin.base_url + "/") == f"http://127.0.0.1:{admin.port}"
        omlx_admin.models(admin.base_url, "")
        omlx_admin.load(admin.base_url, "", "m1")
        omlx_admin.unload(admin.base_url, "k-1", "m1")
        requests = list(admin.requests)
        port = admin.port
    assert [auth for _, _, auth in requests] == [None, None, "Bearer k-1"]
    with pytest.raises(omlx_admin.OMLXAdminError) as exc:
        omlx_admin.models(f"http://127.0.0.1:{port}/v1", "")  # stopped: nothing listens
    assert exc.value.status is None and "not reachable" in str(exc.value)


# --- T7 (FR-05): unload refused while a running engine uses the model ---

ROLE_CONFIG = """\
providers:
  om: {{kind: omlx, base_url: "{base}"}}
roles:
  worker: {{provider: om, model: m-worker}}
  reviewer: {{provider: om, model: m-review}}
webui:
  planner: {{provider: om, model: m-worker}}
"""


def write_run_record(root: Path, running: bool) -> None:
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (state / "run.json").write_text(json.dumps({
        "pid": os.getpid(), "started": "2026-12-07T10:00:00+00:00",
        "ended": None if running else "2026-12-07T10:05:00+00:00"}))


@pytest.mark.parametrize("model, running, status", [
    ("m-worker", True, 409), ("m-other", True, 200), ("m-worker", False, 200)],
    ids=["bound-running", "not-bound", "engine-idle"])
def test_t7_unload_and_engine_state(server, root, model, running, status):
    write_run_record(root, running)
    with StubAdmin() as admin:
        app, svc = omlx_app(server, root, admin, ROLE_CONFIG)

        async def go(client):
            r = await client.post("/api/chat/model/unload", headers=post_headers(), json={"model": f"om/{model}"})
            return r.status, await r.json()

        got, body = with_client(app, go)
        posted = [p for m, p, _ in admin.requests if m == "POST"]
    assert got == status, body
    if status == 409:
        assert body == {"error": "Unload refused: a running engine uses m-worker as worker"}
        assert posted == []  # oMLX is not asked
    else:
        assert body == {"state": "unloaded", "error": None} and posted == [f"/admin/api/models/{model}/unload"]


# --- T8 (FR-06, FR-11): tool list and tool schemas in the estimate ---

class StubMCPClient:
    """Connects to the servers named in connected; offers one read-only tool."""

    connected = ("fs",)

    def __init__(self, servers: dict, timeout: float) -> None:
        self._sessions = {n: object() for n in servers if n in self.connected}

    async def connect(self) -> None:
        pass

    async def close(self) -> None:
        pass

    def get_openai_tools(self, readonly: bool = False) -> list[dict]:
        assert readonly is True
        return [{"type": "function", "function": {"name": "fs_read", "description": "Read one file",
                                                  "parameters": {"type": "object", "properties": {}}}}]


def test_t8_tool_list(server, root):
    (root / "ai" / "config.yaml").write_text(CONFIG + "mcp_servers:\n  fs: {command: x}\n  git: {command: y}\n")
    app, svc = make_app(server, root)
    svc.mcp.factory = StubMCPClient

    async def go(client):
        await client.post("/api/chat/sessions/project/settings", headers=post_headers(), json={"max_rounds": 5})
        r = await client.get("/api/chat/tools?session=project", headers=headers())
        m = await client.get("/api/chat/tools?session=new-deadbeef", headers=headers())
        return r.status, await r.json(), m.status

    status, body, missing = with_client(app, go)
    assert status == 200 and missing == 404 and body["max_rounds"] == 5
    assert [(t["name"], t["source"]) for t in body["tools"]] == [
        ("fs_read", "mcp"), ("work_status", "gui"), ("read_template", "gui"), ("read_guide", "gui"),
        ("propose_commit_message", "gui"),  # change-4ada53af (operator decision 2026-12-19)
        ("propose_task_entry", "gui"),  # change-af917615 FR-05
        ("propose_dispositions", "gui"),  # change-af917615 FR-06
        ("propose_audit_index", "gui"),  # change-af917615 FR-07
        ("assess_approval", "gui"), ("propose_document", "gui")]
    assert body["tools"][0]["description"] == "Read one file" and all(t["description"] for t in body["tools"])
    assert body["notice"] == "Only the GUI tools are offered: MCP servers not connected: git (see the GUI's terminal output)"
    assert [t["function"]["name"] for t in svc._offered][0] == "fs_read"  # kept for the estimate


def test_t8_default_round_limit(root):
    svc = runner.ChatService(root, lambda t, d: None)

    async def go():
        listing = await svc.tool_list("project")
        await svc.close()
        return listing

    listing = asyncio.run(go())
    assert listing["max_rounds"] == tools.MAX_ROUNDS and listing["notice"] is None
    assert [t["name"] for t in listing["tools"]] == list(tools.GUI_TOOL_NAMES)


def test_t8_estimate_counts_tool_schemas(root):
    schemas = [{"type": "function", "function": {"name": "x" * 37, "description": "d" * 101, "parameters": {}}}]
    events = [{"type": "message", "role": "user", "content": "hello there", "time": "t"}]
    without = context.build(None, "BLOCK", events, 100000)
    with_tools = context.build(None, "BLOCK", events, 100000, schemas)
    extra = -(-len(json.dumps(schemas)) // 4)
    assert with_tools["estimate"] - without["estimate"] == extra == context.estimate_tool_tokens(schemas)
    assert context.build(None, "BLOCK", events, 100000, None)["estimate"] == without["estimate"]
    # the schemas count toward the reduction: a window the messages alone fit is exceeded with them
    long_events = [{"type": "message", "role": "user", "content": "a" * 400, "time": "t1"},
                   {"type": "message", "role": "assistant", "content": "b" * 400, "time": "t2"},
                   {"type": "message", "role": "user", "content": "c", "time": "t3"}]
    big = [{"type": "function", "function": {"name": "t", "description": "z" * 1600, "parameters": {}}}]
    window = 400
    assert context.build(None, "B", long_events, window)["summarised"] == 0
    assert context.build(None, "B", long_events, window, big)["summarised"] > 0

    # context_use counts the GUI tool schemas before any ToolSet was built, then the last one kept
    svc = runner.ChatService(root, lambda t, d: None)
    svc.window_query = lambda m, u: None
    gui = tools.ToolSet(root, MANIFEST, None).offered
    entry = svc.entry("project")
    plain = svc._build("project", entry, svc._profile(None, entry), 32768, None)["estimate"]
    use = asyncio.run(svc.context_use("project", None))
    assert use["estimate"] == plain + context.estimate_tool_tokens(gui)
    svc._offered = schemas
    assert asyncio.run(svc.context_use("project", None))["estimate"] == plain + extra


def test_t8_runner_passes_offered_schemas(root, monkeypatch):
    seen: list = []
    original = context.build

    def recording(prompt, block, events, window, tools_=None):
        seen.append(tools_)
        return original(prompt, block, events, window, tools_)

    monkeypatch.setattr(context, "build", recording)
    provider = StubProvider(script=[tool_reply("work_status", {"uuid": B}), text_reply("ok")])

    async def go():
        svc = runner.ChatService(root, lambda t, d: None)
        svc.providers.factory = factory_for(provider)
        svc.window_query = lambda m, u: None
        await svc.settings("project", {"max_rounds": 1})
        await svc.start("project", "hi")
        while svc.running:
            await asyncio.sleep(0.01)
        await svc.close()

    asyncio.run(go())
    assert [bool(s) for s in seen] == [True, False]  # round 1 offers tools; the final round none
    assert [t["function"]["name"] for t in seen[0]] == list(tools.GUI_TOOL_NAMES)


# --- T9 (FR-09): new session titles ---

def test_t9_new_session_titles(root):
    store = sessions.SessionStore(root)
    entry, _ = store.create(sessions.new_id())
    assert re.fullmatch(r"New session \d{4}-\d{2}-\d{2} \d{2}:\d{2}", entry["title"])
    sid = entry["id"]
    store.append(sid, {"type": "error", "text": "before any message"})
    assert store.get(sid)["title"] == entry["title"]
    long_line = "Plan the " + "x" * 80
    store.append(sid, {"type": "message", "role": "user", "content": f"\n   \n  {long_line}  \nsecond line"})
    title = store.get(sid)["title"]
    assert title == long_line[:59] + "…" and len(title) == 60
    store.append(sid, {"type": "message", "role": "assistant", "content": "answer"})
    store.append(sid, {"type": "message", "role": "user", "content": "A later question"})
    assert store.get(sid)["title"] == title

    other, _ = store.create(sessions.new_id())
    store.append(other["id"], {"type": "message", "role": "user", "content": "\n\nShort one\nmore"})
    assert store.get(other["id"])["title"] == "Short one"
    exact, _ = store.create(sessions.new_id())
    store.append(exact["id"], {"type": "message", "role": "user", "content": "y" * 60})
    assert store.get(exact["id"])["title"] == "y" * 60

    item, _ = store.create(f"item-{A}", title=f"{A} Alpha title")
    store.append(f"item-{A}", {"type": "message", "role": "user", "content": "Item question"})
    project, _ = store.create("project")
    store.append("project", {"type": "message", "role": "user", "content": "Project question"})
    assert store.get(f"item-{A}")["title"] == f"{A} Alpha title"
    assert store.get("project")["title"] == "Project"


def test_t9_new_session_route_title(server, root):
    app, svc = make_app(server, root, StubProvider(script=[text_reply("ok")]))

    async def go(client):
        r = await client.post("/api/chat/sessions", headers=post_headers(), json={"kind": "new"})
        sid = (await r.json())["session"]["id"]
        first = (await r.json())["session"]["title"]
        r = await client.post(f"/api/chat/sessions/{sid}/messages", headers=post_headers(),
                              json={"content": "What blocks item B?"})
        await wait_idle(svc)
        view = await (await client.get(f"/api/chat/sessions/{sid}", headers=headers())).json()
        return first, view["session"]["title"]

    first, after = with_client(app, go)
    assert first.startswith("New session ") and after == "What blocks item B?"


# --- T12: load runs off the event loop ---

def test_t12_load_off_loop(server, root):
    with StubAdmin(delay=0.5) as admin:
        app, svc = omlx_app(server, root, admin, ROLE_CONFIG)

        async def go(client):
            async with LoopLag() as lag:
                r = await client.post("/api/chat/model/load", headers=post_headers(), json={"model": "om/m-worker"})
                body = await r.json()
            return r.status, body, lag.largest

        status, body, largest = with_client(app, go)
    assert status == 200 and body == {"state": "loaded", "error": None}
    assert largest < LAG_LIMIT, f"event loop blocked for {largest:.3f} s"


# --- change-0ba10345 (prompt-0ba10345 E6): GET /api/chat/model, live window of any kind ---------

E6_CONFIG = """\
providers:
  api: {kind: openai_compatible, base_url: "http://127.0.0.1:9/v1", api_key_env: E6_UNUSED}
webui:
  planner: {provider: api, model: m-api}
context:
  context_window: 16384
"""


class _LiveStub(StubProvider):
    def __init__(self, live):
        super().__init__(models=["m-api"])
        self.kind = "openai_compatible"
        self.live = live
        self.asked: list[str] = []

    def live_context_window(self, model):
        self.asked.append(model)
        return self.live


def _e6(server, root, provider, window_query=None):
    (root / "ai" / "config.yaml").write_text(E6_CONFIG)
    app = server.create_app(root, TOKEN, PORT)
    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(provider)
    if window_query is not None:
        svc.window_query = window_query

    async def go(client):
        r = await client.get("/api/chat/model?session=project", headers=headers())
        return r.status, await r.json()

    return with_client(app, go)


def test_e6_provider_window_through_the_provider_instance(server, root):
    stub = _LiveStub(131072)
    status, info = _e6(server, root, stub)
    assert status == 200 and info["kind"] == "openai_compatible" and info["model"] == "m-api"
    assert (info["window"], info["window_source"]) == (131072, "provider")
    assert "m-api" in stub.asked


def test_e6_window_query_raising_gives_configuration_value(server, root):
    def boom(model, provider_name):
        raise RuntimeError("no window")

    status, info = _e6(server, root, _LiveStub(131072), window_query=boom)
    assert status == 200
    assert (info["window"], info["window_source"]) == (16384, "ai/config.yaml")


def test_e6_provider_without_value_gives_configuration_value(server, root):
    status, info = _e6(server, root, _LiveStub(None))
    assert status == 200 and (info["window"], info["window_source"]) == (16384, "ai/config.yaml")
