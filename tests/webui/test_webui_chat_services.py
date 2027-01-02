"""Planner chat services (change-e534ddb0; prompt-e534ddb0 T3, T4, T6, T7, T8).

No network and no model: providers are stubs; the MCP client is the real
MCPClient class with a stub session, never connected to a server.

change-fede76db (FR-06; audit-c618f79d O-02): test_t7_context_for_item_session
compares the summary lines exactly (K12).
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from chat_support import (CONFIG, PLANNER_MODEL, StubModels, StubProvider, factory_for,
                          text_reply, tool_reply)
from webui_support import REPO

import fixture_project as fx
from fixture_project import B
from chat import binding, context, profiles, runner, sessions, tools
from manifest import load_manifest, locate_manifest
from providers import REDACTED, ConfigError, OpenAICompatProvider

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
MODEL_DIR = Path(MANIFEST.model_dir)


# --- T3 (FR-02) ---

def test_t3_repository_planner_profile():
    p = profiles.planner_profile(MANIFEST)
    assert p is not None and p.read_only is True and p.kind == "planner"
    assert p.name == "software-engineering planner"
    assert p.prompt.startswith("You are the planner") and p.sampling == {}  # change-c174aa0a (FR-01)
    names = [x.name for x in profiles.profiles(MANIFEST)]
    assert names == ["System Default", "software-engineering planner"]
    assert profiles.default_profile(profiles.profiles(MANIFEST)).name == "software-engineering planner"
    assert profiles.system_default().prompt is None and profiles.system_default().sampling == {}


def _model_dir(tmp_path: Path, text: str) -> SimpleNamespace:
    d = tmp_path / "model"
    d.mkdir()
    (d / "planner-profile.yaml").write_text(text)
    return SimpleNamespace(model_dir=str(d))


VALID = (MODEL_DIR / "planner-profile.yaml").read_text()


@pytest.mark.parametrize("text, field", [
    (VALID.replace('name: "software-engineering planner"\n', ""), "name"),
    ("name: x\nsampling: {temperature: 0.1}\n", "prompt"),
    ("name: x\nprompt_file: ../outside.md\n", "prompt_file"),
    # change-c174aa0a (FR-01): the shipped profile has no sampling block
    (VALID + "\nsampling:\n  top_p: 0.95\n  nope: 1\n", "sampling.nope"),
    (VALID + "\nsampling:\n  temperature: x\n", "sampling.temperature"),
], ids=["no-name", "no-prompt", "prompt-file-outside", "sampling-key", "sampling-value"])
def test_t3_invalid_profiles(tmp_path, text, field):
    (tmp_path / "outside.md").write_text("outside\n")
    m = _model_dir(tmp_path, text)
    with pytest.raises(profiles.ProfileError) as info:
        profiles.planner_profile(m)
    message = str(info.value)
    assert "planner-profile.yaml" in message and f": {field}:" in message


def test_t3_prompt_file_inside_and_missing_profile(tmp_path):
    m = _model_dir(tmp_path, "name: x\nprompt_file: p.md\n")
    (Path(m.model_dir) / "p.md").write_text("From file.\n")
    assert profiles.planner_profile(m).prompt == "From file.\n"
    (Path(m.model_dir) / "planner-profile.yaml").unlink()
    assert profiles.planner_profile(m) is None
    assert [p.name for p in profiles.profiles(m)] == ["System Default"]


# --- T4 (FR-03) ---

def test_t4_bindings():
    with_providers = {"providers": {"mistral": {"kind": "openai_compatible", "base_url": "u"}},
                      "webui": {"planner": {"provider": "mistral", "model": "m-large"}}}
    assert binding.planner_binding(with_providers) == {"provider": "mistral", "model": "m-large"}
    legacy = {"omlx": {"base_url": "u", "default_model": "dev-8bit"}}
    assert binding.planner_binding(legacy) == {"provider": "omlx", "model": "dev-8bit"}
    legacy_planner = {"omlx": {"base_url": "u"}, "webui": {"planner": {"provider": "omlx", "model": "x"}}}
    assert binding.planner_binding(legacy_planner) == {"provider": "omlx", "model": "x"}
    assert binding.planner_binding({}) is None
    with pytest.raises(ConfigError, match="provider 'nowhere' is not defined"):
        binding.planner_binding({"webui": {"planner": {"provider": "nowhere", "model": "x"}}})


def test_t4_no_planner_message_and_error_in_chat(tmp_path):
    (tmp_path / "ai").mkdir()
    p = binding.Providers(tmp_path)
    assert p.planner() == (None, "No planner model configured (webui.planner in ai/config.yaml).")
    (tmp_path / "ai" / "config.yaml").write_text("webui:\n  planner: {provider: ghost, model: x}\n")
    b, notice = p.planner()
    assert b is None and "ghost" in notice


def test_t4_models(tmp_path):
    key = "sk-remote-secret-42"
    (tmp_path / "ai").mkdir()
    (tmp_path / "ai" / "config.yaml").write_text(
        "providers:\n"
        "  local: {kind: omlx, base_url: 'http://127.0.0.1:9/v1'}\n"
        "  remote: {kind: openai_compatible, base_url: 'https://api.invalid/v1', api_key_env: X}\n"
        "  claude: {kind: anthropic, api_key_env: Y}\n"
        "webui:\n  planner: {provider: local, model: not-listed}\n")
    local = StubProvider(models=["b-model", "a-model"])
    failing = SimpleNamespace(models=StubModels(error=RuntimeError(f"connection refused, key {key}")))
    remote = OpenAICompatProvider(kind="openai_compatible", client=failing, secret=key)
    made = []

    def factory(name, pcfg):
        made.append(name)
        return {"local": local, "remote": remote}[name]

    ticks = iter([0.0, 1.0, 100.0])
    p = binding.Providers(tmp_path, factory=factory, clock=lambda: next(ticks))
    result = asyncio.run(p.models())
    by = {e["name"]: e for e in result["providers"]}
    assert by["local"]["models"] == ["not-listed", "a-model", "b-model"] and by["local"]["usable"]
    assert by["remote"]["models"] == [] and key not in by["remote"]["error"]
    assert REDACTED in by["remote"]["error"]
    assert by["claude"]["usable"] is False and "anthropic" in by["claude"]["reason"]
    assert result["planner"] == "local/not-listed" and result["notice"] is None
    assert "claude" not in made
    assert asyncio.run(p.models()) is result          # cached within 60 s
    assert asyncio.run(p.models()) is not result      # recomputed after 60 s
    assert made.count("local") == 1                   # provider instance kept
    assert binding.find_model(result, "local/a-model") is not None
    assert binding.find_model(result, "claude/x") is None and binding.find_model(result, "junk") is None


# --- T6 (FR-05) ---

def test_t6_append_read_and_truncated_line(tmp_path):
    store = sessions.SessionStore(tmp_path)
    store.append("project", {"type": "message", "role": "user", "content": "one", "time": "2026-12-04T10:00:00+00:00"})
    store.append("project", {"type": "message", "role": "assistant", "content": "two", "time": "2026-12-04T10:00:05+00:00"})
    store.append("project", {"type": "error", "text": "x", "time": "2026-12-04T10:00:06+00:00"})
    events, warnings = store.read_events("project")
    assert [e.get("content", e.get("text")) for e in events] == ["one", "two", "x"] and warnings == []
    assert store.get("project")["messages"] == 2

    path = tmp_path / "ai" / "chat" / "sessions" / "project.jsonl"
    with open(path, "ab") as f:
        f.write(b'{"type": "message", "role": "user", "cont')   # crash mid-write
    events, warnings = store.read_events("project")
    assert len(events) == 3 and len(warnings) == 1 and "line 4" in warnings[0]
    store.append("project", {"type": "message", "role": "user", "content": "after crash"})
    events, warnings = store.read_events("project")
    assert events[-1]["content"] == "after crash" and len(warnings) == 1


@pytest.mark.parametrize("damage", ["missing", "corrupt"])
def test_t6_index_rebuilt(tmp_path, damage):
    store = sessions.SessionStore(tmp_path)
    store.append("item-aaaaaaa1", {"type": "message", "role": "user", "content": "a", "time": "2026-12-04T09:00:00+00:00",
                                   "model": {"provider": "local", "model": "m"}, "profile": "P"})
    store.append("item-aaaaaaa1", {"type": "message", "role": "assistant", "content": "b", "time": "2026-12-04T09:01:00+00:00"})
    store.append("item-aaaaaaa1", {"type": "message", "role": "tool", "content": "t", "time": "2026-12-04T09:02:00+00:00"})
    store.append("new-0123abcd", {"type": "message", "role": "user", "content": "c", "time": "2026-12-04T11:00:00+00:00"})
    index = tmp_path / "ai" / "chat" / "sessions" / "index.json"
    if damage == "missing":
        index.unlink()
    else:
        index.write_text('{"sessions": [ {"id": ')
    entries = {e["id"]: e for e in store.list()}
    assert entries["item-aaaaaaa1"]["messages"] == 2
    assert entries["item-aaaaaaa1"]["last_use"] == "2026-12-04T09:02:00+00:00"
    assert entries["item-aaaaaaa1"]["kind"] == "item" and entries["item-aaaaaaa1"]["uuid"] == "aaaaaaa1"
    assert entries["new-0123abcd"]["messages"] == 1 and entries["new-0123abcd"]["kind"] == "new"
    assert [e["id"] for e in store.list()] == ["new-0123abcd", "item-aaaaaaa1"]
    assert json.loads(index.read_text())["sessions"]


def test_t6_ids_and_create(tmp_path):
    store = sessions.SessionStore(tmp_path)
    assert not (tmp_path / "ai" / "chat").exists()
    entry, created = store.create("item-bbbbbbb2", title="bbbbbbb2 Beta", profile="P", model=None)
    again, created_again = store.create("item-bbbbbbb2")
    assert created and not created_again and again == entry
    assert sessions.valid_id(sessions.new_id())
    for bad in ("../x", "item-XYZ", "new-1", "projects"):
        assert not sessions.valid_id(bad)
        with pytest.raises(ValueError):
            store.path(bad)


# --- T7 (FR-06) ---

def test_t7_context_for_item_session(tmp_path):
    root = fx.build(tmp_path / "proj", MANIFEST)
    (root / "ai" / "context.md").write_text("Project GTach. Raspberry Pi display.\n")
    item = context.item_status(root, MANIFEST, B)
    block = context.context_block(root, MANIFEST, item)
    assert f"Governance model: {MANIFEST.name} {MANIFEST.version}" in block
    assert "Project GTach. Raspberry Pi display." in block
    assert f"Work item {B} Beta title" in block and "Current stage: implement" in block
    assert "Next action: Engine: run the loop" in block and f"prompt-{B}-beta.md" in block

    def msg(role, content, minute):
        return {"type": "message", "role": role, "content": content, "time": f"2026-12-04T10:{minute:02d}:00+00:00"}

    long = "x" * 1200
    events = [msg("user", f"First question. {long}", 0), msg("assistant", f"First answer. {long}", 1),
              {"type": "error", "text": "ignored", "time": "t"},
              msg("user", f"Second question. {long}", 2), msg("assistant", f"Second answer. {long}", 3),
              msg("user", f"Last question. {long}", 4)]
    built = context.build("SYSTEM PROMPT", block, events, 1000)
    messages = built["messages"]
    assert messages[0] == {"role": "system", "content": "SYSTEM PROMPT"}
    assert messages[1] == {"role": "system", "content": block}
    summary = messages[2]["content"].splitlines()[1:]
    # change-c618f79d (FR-01): the cut stops only on an operator message, so it
    # passes "Second answer" (the request no longer continues with it)
    # change-fede76db (FR-06; audit-c618f79d O-02): compared exactly, so the
    # change-16b7d8f8 cut (3 lines) fails
    assert messages[2]["role"] == "system" and summary == [
        "user 2026-12-04T10:00:00+00:00: First question.",
        "assistant 2026-12-04T10:01:00+00:00: First answer.",
        "user 2026-12-04T10:02:00+00:00: Second question.",
        "assistant 2026-12-04T10:03:00+00:00: Second answer."]
    assert built["summarised"] == len(summary) == 4
    assert built["estimate"] == context.estimate_tokens(messages) <= 0.8 * 1000 < context.estimate_tokens(
        context.build("SYSTEM PROMPT", block, events, 10 ** 9)["messages"])
    assert messages[-1] == {"role": "user", "content": f"Last question. {long}"}
    assert built["window"] == 1000

    # still over the limit after every earlier message is replaced: the last user message stays
    huge = events[:-1] + [msg("user", "Last question. " + "y" * 5000, 4)]
    over = context.build("SYSTEM PROMPT", block, huge, 1000)
    assert over["summarised"] == 4 and over["estimate"] > 800
    assert over["messages"][-1] == {"role": "user", "content": "Last question. " + "y" * 5000}
    assert over["messages"][2]["content"].splitlines()[1:] == [
        "user 2026-12-04T10:00:00+00:00: First question.",
        "assistant 2026-12-04T10:01:00+00:00: First answer.",
        "user 2026-12-04T10:02:00+00:00: Second question.",
        "assistant 2026-12-04T10:03:00+00:00: Second answer."]

    small = context.build(None, "B", events[:2], 100000)
    assert [m["role"] for m in small["messages"]] == ["system", "user", "assistant"] and small["summarised"] == 0


def test_t7_window_sources():
    config = {"context": {"model_context_windows": {"m": 4096}}}
    # change-0ba10345 (FR-03): the live value of any kind first, then configuration, then the default
    assert context.context_window(config, "m", "omlx", lambda: 99) == 99
    assert context.context_window(config, "m", "omlx", lambda: None) == 4096
    assert context.context_window({}, "m", "omlx", lambda: 8192) == 8192
    assert context.context_window({}, "m", "openai_compatible", lambda: 8192) == 8192
    assert context.context_window({}, "m", "omlx", lambda: None) == 32768


def test_t7_tool_results_replaced_with_their_call():
    events = [{"type": "message", "role": "user", "content": "q " * 600, "time": "t1"},
              {"type": "message", "role": "assistant", "content": "", "time": "t2",
               "tool_calls": [{"id": "c1", "name": "read_file", "arguments": {"path": "a"}}]},
              {"type": "message", "role": "tool", "tool_call_id": "c1", "name": "read_file",
               "content": "r " * 600, "time": "t3"},
              {"type": "message", "role": "user", "content": "last", "time": "t4"}]
    built = context.build(None, "B", events, 400)
    roles = [m["role"] for m in built["messages"]]
    assert "tool" not in roles and roles[-1] == "user"
    assert "assistant t2: called read_file" in built["messages"][1]["content"]


# --- T8 (FR-07) ---

class _Session:
    def __init__(self):
        self.calls = []

    async def call_tool(self, name, arguments):
        self.calls.append((name, arguments))
        return SimpleNamespace(content=[SimpleNamespace(text=f"{name} ok")])


def _mcp_client():
    from mcp_client import MCPClient
    client = MCPClient({})
    session = _Session()
    for name in ("read_file", "write_file"):
        client._tools[name] = {"server": "fs", "description": name, "input_schema": {"type": "object"}}
    client._sessions["fs"] = session
    return client, session


def test_t8_offered_tools_and_call_time_refusal(tmp_path):
    root = fx.build(tmp_path / "proj", MANIFEST)
    client, session = _mcp_client()
    ts = tools.ToolSet(root, MANIFEST, client)
    assert sorted(ts.names) == ["assess_approval", "propose_audit_index",  # change-af917615 FR-07
                               "propose_commit_message",  # change-4ada53af (operator decision 2026-12-19)
                               "propose_dispositions", "propose_document", "propose_task_entry", "read_file", "read_guide", "read_template",
                               "work_status"]
    assert "write_file" not in json.dumps(ts.offered)

    result = asyncio.run(ts.dispatch("write_file", {"path": "x", "content": "y"}))
    assert result.startswith("Error: tool 'write_file' is not offered") and session.calls == []
    assert asyncio.run(ts.dispatch("read_file", {"path": "a"})) == "read_file ok"
    assert session.calls == [("read_file", {"path": "a"})]

    guides = sorted(tools.guide_files(root, MANIFEST))
    assert guides and "guide-audit-loop.md" in guides
    for bad in ("../x", "/etc/passwd", str(MODEL_DIR / "doc" / "guide-audit-loop.md"), "guide-audit-loop"):
        assert asyncio.run(ts.dispatch("read_guide", {"name": bad})).startswith("Error: unknown guide")
    text = asyncio.run(ts.dispatch("read_guide", {"name": "guide-audit-loop.md"}))
    assert text == tools.truncate((MODEL_DIR / "doc" / "guide-audit-loop.md").read_text())

    kind = sorted(MANIFEST.documents)[0]
    assert asyncio.run(ts.dispatch("read_template", {"kind": kind})).startswith(
        Path(MANIFEST.documents[kind].template).read_text()[:50])
    status = json.loads(asyncio.run(ts.dispatch("work_status", {"uuid": B})))
    assert status["uuid"] == B and status["current_stage"] == "implement"
    assert [i["uuid"] for i in json.loads(asyncio.run(ts.dispatch("work_status", {})))["items"]] == ["aaaaaaa1", B]


def test_t8_truncation_and_substitution():
    assert tools.truncate("a" * 25000).startswith("a" * 20000)
    assert "[truncated: 5000 of 25000 characters omitted]" in tools.truncate("a" * 25000)
    servers = {"fs": {"command": "{PROJECT_ROOT}/bin/x", "args": ["-y", "{PROJECT_ROOT}"], "env": {"P": "{PROJECT_ROOT}/p"}}}
    out = tools.substitute_project_root(servers, "/proj")
    assert out["fs"] == {"command": "/proj/bin/x", "args": ["-y", "/proj"], "env": {"P": "/proj/p"}}
    assert servers["fs"]["args"] == ["-y", "{PROJECT_ROOT}"]


def test_t8_mcp_failure_offers_gui_tools_and_reports_once(tmp_path):
    class Failing:
        def __init__(self, servers, timeout):
            self._sessions, self.closed = {}, False

        async def connect(self):
            pass   # MCPClient reports failed servers only in its output

        async def close(self):
            self.closed = True

    async def go():
        m = tools.MCPTools(tmp_path, factory=Failing)
        client = await m.ensure({"mcp_servers": {"fs": {"command": "x"}}})
        notices = [m.take_notice(), m.take_notice()]
        absent = tools.MCPTools(tmp_path, factory=Failing)
        none = await absent.ensure({})
        await m.close()
        return client, notices, none, absent.take_notice()

    client, notices, none, absent_notice = asyncio.run(go())
    assert client is None and none is None and absent_notice is None
    assert notices[0] and "fs" in notices[0] and notices[1] is None


def test_t8_round_limit(tmp_path):
    """FR-07: after 8 tool rounds the model is asked without tools (the 9th call)."""
    root = fx.build(tmp_path / "proj", MANIFEST)
    (root / "ai" / "config.yaml").write_text(CONFIG)

    def step(offered):
        if offered and len(provider.calls) <= 12:
            return tool_reply("work_status", {"uuid": B}, call_id=f"c{len(provider.calls):08d}")
        return text_reply("Final answer.")

    provider = StubProvider(default=step)

    async def go():
        svc = runner.ChatService(root, lambda t, d: None)
        svc.providers.factory = factory_for(provider)
        svc.window_query = lambda m, u: None
        await svc.start("project", "Where does B stand?")
        while svc.running:
            await asyncio.sleep(0.01)
        await svc.close()
        return svc

    svc = asyncio.run(go())
    assert len(provider.calls) == 9
    assert all(c["tools"] for c in provider.calls[:8]) and provider.calls[8]["tools"] is None
    assert "tool round limit of 8" in provider.calls[8]["messages"][-1]["content"]
    events, _ = svc.store.read_events("project")
    assert sum(1 for e in events if e.get("role") == "tool") == 8
    assert events[-1]["role"] == "assistant" and events[-1]["content"] == "Final answer."


# --- change-6f872f37 (audit-e534ddb0 F-01, O-02, O-03) ---

def test_6f872f37_t3_failed_construction_remembered(tmp_path):
    """FR-02: a ConfigError of the factory is remembered for FAILURE_TTL while the configuration is unchanged."""
    (tmp_path / "ai").mkdir()
    config = tmp_path / "ai" / "config.yaml"
    config.write_text(CONFIG)
    made = []

    def failing(name, pcfg):
        made.append(name)
        raise ConfigError(f"provider '{name}': no key in the Keychain (attempt {len(made)})")

    now = [0.0]
    p = binding.Providers(tmp_path, factory=failing, clock=lambda: now[0])
    texts = []
    for _ in range(2):
        with pytest.raises(ConfigError) as info:
            p.provider("local")
        texts.append(str(info.value))
    assert len(made) == 1 and texts[0] == texts[1] and "attempt 1" in texts[0]

    now[0] = binding.FAILURE_TTL + 1                       # expired
    with pytest.raises(ConfigError, match="attempt 2"):
        p.provider("local")
    assert len(made) == 2

    config.write_text(CONFIG.replace('base_url: "http://127.0.0.1:9/v1"',
                                     'base_url: "http://127.0.0.1:9/v1"\n    request_timeout_seconds: 5'))
    with pytest.raises(ConfigError, match="attempt 3"):  # configuration changed
        p.provider("local")
    assert len(made) == 3

    p.invalidate()
    with pytest.raises(ConfigError, match="attempt 4"):  # invalidate() clears it
        p.provider("local")
    assert len(made) == 4

    def broken(name, pcfg):                               # other exceptions are not cached
        made.append(name)
        raise RuntimeError("transient")

    p2 = binding.Providers(tmp_path, factory=broken, clock=lambda: 0.0)
    for _ in range(2):
        with pytest.raises(RuntimeError):
            p2.provider("local")
    assert len(made) == 6

    built = []
    stub = StubProvider()
    p3 = binding.Providers(tmp_path, factory=lambda n, c: built.append(n) or stub, clock=lambda: 0.0)
    assert p3.provider("local") is stub and p3.provider("local") is stub and built == ["local"]


def test_6f872f37_t4_item_title_restored(tmp_path, monkeypatch):
    """FR-03: open_item restores '<uuid> <title>' after a rebuilt index titled the session with its uuid."""
    root = fx.build(tmp_path / "proj", MANIFEST)
    (root / "ai" / "config.yaml").write_text(CONFIG)
    svc = runner.ChatService(root, lambda t, d: None)
    sid = sessions.item_id(B)
    svc.store.create(sid, title="A")
    index = root / "ai" / "chat" / "sessions" / "index.json"
    index.unlink()
    assert svc.store.get(sid)["title"] == B                # rebuilt from the session file
    expected = f"{B} {context.item_status(root, MANIFEST, B)['title']}"
    entry, created = svc.open_item(B)
    assert not created and entry["title"] == expected and svc.store.get(sid)["title"] == expected

    writes = []
    original = sessions.write_atomic
    monkeypatch.setattr(sessions, "write_atomic", lambda *a, **k: (writes.append(a[0]), original(*a, **k))[1])
    same, created = svc.store.create(sid)
    assert same["title"] == expected and not created
    again, created = svc.store.create(sid, title=expected)
    assert again == same and not created
    assert writes == []
    asyncio.run(svc.close())


def _unpaired_events() -> list[dict]:
    return [{"type": "message", "role": "user", "content": "q " * 600, "time": "t1"},
            {"type": "message", "role": "assistant", "content": "", "time": "t2",
             "tool_calls": [{"id": "c1", "name": "read_file", "arguments": {"path": "a"}},
                            {"id": "c2", "name": "read_file", "arguments": {"path": "b"}}]},
            {"type": "message", "role": "tool", "tool_call_id": "c1", "name": "read_file",
             "content": "r " * 600, "time": "t3"},
            {"type": "message", "role": "user", "content": "last", "time": "t4"}]


def test_6f872f37_t5_placeholder_for_unpaired_call(tmp_path):
    """FR-04: a tool call without a result gets a placeholder in the request only."""
    store = sessions.SessionStore(tmp_path)
    for e in _unpaired_events():
        store.append("project", e)
    path = tmp_path / "ai" / "chat" / "sessions" / "project.jsonl"
    before = path.read_bytes()
    events, _ = store.read_events("project")
    messages = context.build(None, "B", events, 10 ** 9)["messages"]
    roles = [(m["role"], m.get("tool_call_id")) for m in messages]
    # change-16b7d8f8 (FR-01): NO_REPLY between the tool results and the operator message
    assert roles == [("system", None), ("user", None), ("assistant", None), ("tool", "c1"),
                     ("tool", "c2"), ("assistant", None), ("user", None)]
    assert messages[4] == {"role": "tool", "tool_call_id": "c2", "content": context.MISSING_RESULT}
    assert path.read_bytes() == before

    paired = _unpaired_events()
    paired.insert(3, {"type": "message", "role": "tool", "tool_call_id": "c2", "name": "read_file",
                      "content": "s", "time": "t3"})
    expected = [{"role": "system", "content": "B"}] + [context.to_openai(e) for e in paired]
    expected.insert(-1, {"role": "assistant", "content": context.NO_REPLY})  # change-16b7d8f8 (FR-01)
    assert context.build(None, "B", paired, 10 ** 9)["messages"] == expected


def test_6f872f37_t6_placeholder_cut_with_its_call():
    """FR-04: under a summary cut no tool message of the request lacks its assistant tool call."""
    built = context.build(None, "B", _unpaired_events(), 400)
    assert built["summarised"] >= 2
    called = set()
    for m in built["messages"]:
        if m["role"] == "assistant":
            called |= {c["id"] for c in m.get("tool_calls") or []}
        if m["role"] == "tool":
            assert m["tool_call_id"] in called
    assert built["messages"][-1] == {"role": "user", "content": "last"}


# --- change-0ba10345 (prompt-0ba10345 E5, E7): window order and request merge -------------------

@pytest.mark.parametrize("kind,live_source", [("omlx", "oMLX"), ("openai_compatible", "provider")])
def test_e5_window_source_order(kind, live_source):
    both = {"context": {"model_context_windows": {"m": 40960}, "context_window": 8192}}
    glob = {"context": {"context_window": 8192}}
    assert context.context_window_source(both, "m", kind, lambda: 1000) == (1000, live_source)
    assert context.context_window_source(both, "m", kind, lambda: None) == (40960, "ai/config.yaml")
    assert context.context_window_source(both, "m", kind, None) == (40960, "ai/config.yaml")
    assert context.context_window_source(glob, "m", kind, lambda: None) == (8192, "ai/config.yaml")
    assert context.context_window_source({}, "m", kind, lambda: None) == (32768, "default")
    for bad in (0, -1, True, "1000"):
        assert context.context_window_source(glob, "m", kind, lambda b=bad: b) == (8192, "ai/config.yaml")
    assert context.DEFAULT_WINDOW == 32768
    assert context.context_window(both, "m", kind, lambda: 1000) == 1000


def _m(role, content, n, **kw):
    return {"type": "message", "role": role, "content": content, "time": f"2026-12-16T10:0{n}:00+00:00", **kw}


def test_e7_adjacent_user_messages_merged():
    events = [_m("user", "first", 0), _m("user", "second", 1), _m("assistant", "answer", 2),
              _m("user", "third", 3), _m("user", "fourth", 4)]
    before = json.dumps(events)
    built = context.build(None, "B", events, 100000)
    assert built["messages"][1:] == [{"role": "user", "content": "first\n\nsecond"},
                                     {"role": "assistant", "content": "answer"},
                                     {"role": "user", "content": "third\n\nfourth"}]
    assert json.dumps(events) == before  # the session events are unchanged
    assert built["estimate"] == context.estimate_tokens(built["messages"])


def test_e7_tool_message_prevents_merge():
    events = [_m("user", "q", 0),
              _m("assistant", "", 1, tool_calls=[{"id": "c1", "name": "work_status", "arguments": {}}]),
              _m("tool", "status", 2, tool_call_id="c1", name="work_status"),
              _m("user", "next", 3)]
    # change-16b7d8f8 (FR-01): the NO_REPLY assistant message precedes the operator message.
    # change-c618f79d (FR-02): in the request, that NO_REPLY message is what separates the
    # two operator messages; _merged's own tool-round rule is tested directly by R6
    # (test_webui_chat_alternation.py)
    roles = [m["role"] for m in context.build(None, "B", events, 100000)["messages"]]
    assert roles == ["system", "user", "assistant", "tool", "assistant", "user"]
    # an interrupted call: MISSING_RESULT, then NO_REPLY, which separates the two operator messages
    roles = [m["role"] for m in context.build(None, "B", events[:2] + events[3:], 100000)["messages"]]
    assert roles == ["system", "user", "assistant", "tool", "assistant", "user"]


def test_e7_merged_message_is_last_user_and_one_summary_line():
    long = "x" * 2000
    events = [_m("user", "Old one. more", 0), _m("user", "Old two.", 1), _m("assistant", "Old answer. " + long, 2),
              _m("user", "Last A. " + long, 3), _m("user", "Last B.", 4)]
    built = context.build(None, "B", events, 1000)
    assert built["summarised"] == 2
    assert built["messages"][-1] == {"role": "user", "content": f"Last A. {long}\n\nLast B."}
    # change-8e6618ed (FR-03): one summary line per message of the merged entry
    assert built["messages"][1]["content"].splitlines()[1:] == [
        "user 2026-12-16T10:00:00+00:00: Old one.",
        "user 2026-12-16T10:01:00+00:00: Old two.",
        "assistant 2026-12-16T10:02:00+00:00: Old answer."]


# --- change-8e6618ed: remediation of audit-0ba10345 (H4 to H6) ---

def _accepted(pid, n, path):
    return {"type": "decision", "proposal": pid, "state": "accepted", "path": path,
            "time": f"2026-12-16T10:0{n}:00+00:00"}


def test_h4_merged_entry_one_summary_line_per_message():
    """H4 (FR-03): A's and B's lines in order, then the answer's; the last operator message stays."""
    long = "x" * 2000
    events = [_m("user", "Alpha first. more", 0), _accepted("p-00000001", 1, "a.md"),
              _m("user", "Beta second. more", 2), _m("assistant", "Ans. " + long, 3),
              _m("user", "Last. " + long, 4)]
    built = context.build(None, "B", events, 1000)
    assert built["summarised"] == 2
    assert built["messages"][1]["content"].splitlines()[1:] == [
        "user 2026-12-16T10:00:00+00:00: Alpha first.",
        "user 2026-12-16T10:02:00+00:00: Beta second.",
        "assistant 2026-12-16T10:03:00+00:00: Ans."]
    assert built["messages"][-1] == {"role": "user", "content": "Last. " + long}


def test_h4_three_merged_messages_three_summary_lines():
    """Edge case (FR-03): a merged entry of three operator messages gives three summary lines."""
    long = "x" * 4000
    events = [_m("user", "One.", 0), _m("user", "Two.", 1), _m("user", "Three.", 2),
              _m("assistant", "Ans. " + long, 3), _m("user", "Last.", 4)]
    built = context.build(None, "B", events, 1000)
    assert built["messages"][1]["content"].splitlines()[1:] == [
        "user 2026-12-16T10:00:00+00:00: One.",
        "user 2026-12-16T10:01:00+00:00: Two.",
        "user 2026-12-16T10:02:00+00:00: Three.",
        "assistant 2026-12-16T10:03:00+00:00: Ans."]
    assert built["messages"][-1] == {"role": "user", "content": "Last."}


def test_h5_merged_last_operator_message_not_summarised():
    """H5 (FR-05, audit M1): the request ends with the merged operator message, not summarised."""
    long = "y" * 4000
    events = [_m("user", "Q.", 0), _m("assistant", "A.", 1), _m("user", long, 2), _m("user", "d", 3)]
    built = context.build(None, "B", events, 1000)
    assert built["summarised"] == 2
    assert built["messages"][-1] == {"role": "user", "content": long + "\n\nd"}


def test_h6_decision_prefix_of_merged_second_message():
    """H6 (FR-05, audit M3): 'A', blank line, the decision line, blank line, 'B'."""
    events = [_m("user", "A", 0), _accepted("p-00000002", 1, "b.md"), _m("user", "B", 2)]
    messages = context.build(None, "B", events, 100000)["messages"]
    assert messages[-1] == {"role": "user", "content": "A\n\nProposal p-00000002 accepted: b.md\n\nB"}

