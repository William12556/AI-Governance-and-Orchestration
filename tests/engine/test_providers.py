"""Tests for providers.py and its orchestrator wiring (change-53c6f252, design-14e05e35 §3.0, §4.0).

Keychain key source: issue-7d953510, change-7d953510 (FR-04-07). The security
binary is never run: subprocess.run and sys.platform are monkeypatched.

No network, API key or model is used: providers get fake clients, and role
bindings use a stub factory unless the test targets make_provider itself.
"""

import argparse
import asyncio
import json
import logging
import re
import subprocess
from types import SimpleNamespace

import pytest

import providers as P

ID_RE = re.compile(r"^[A-Za-z0-9]{9}$")


def _openai_response(content="", tool_calls=None, choices=True, usage=None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls)
    if not choices:
        return SimpleNamespace(choices=[], usage=usage)
    return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=None)], usage=usage)


def _native_call(name, arguments, call_id="abcDEF123"):
    return SimpleNamespace(id=call_id, function=SimpleNamespace(name=name, arguments=arguments))


# --- tool call IDs (FR-04-09) ------------------------------------------------

def test_tool_call_id_is_nine_alphanumeric_characters():
    ids = {P.new_tool_call_id() for _ in range(50)}
    assert all(ID_RE.match(i) for i in ids)
    assert len(ids) > 1


# --- OpenAI-compatible normalisation ------------------------------------------

def test_native_tool_calls_keep_id_and_parse_arguments():
    c = P.OpenAICompatProvider.normalise(_openai_response(
        "", [_native_call("read_file", json.dumps({"path": "a.py"}))]))
    assert [(t.id, t.name, t.arguments) for t in c.tool_calls] == [("abcDEF123", "read_file", {"path": "a.py"})]
    assert c.finish_reason == "tool_calls"


def test_native_tool_call_without_id_gets_generated_id_and_bad_json_is_empty():
    c = P.OpenAICompatProvider.normalise(_openai_response(
        "", [_native_call("write_file", "{not json", call_id=None)]))
    assert ID_RE.match(c.tool_calls[0].id)
    assert c.tool_calls[0].arguments == {}


def test_plain_text_tool_call_is_parsed_with_generated_id():
    c = P.OpenAICompatProvider.normalise(_openai_response(
        '[TOOL_CALLS]read_file[ARGS]{"path": "src/x.py"}'))
    assert len(c.tool_calls) == 1
    assert c.tool_calls[0].name == "read_file"
    assert c.tool_calls[0].arguments == {"path": "src/x.py"}
    assert ID_RE.match(c.tool_calls[0].id)


def test_tool_call_inside_reasoning_block_is_not_dispatched():
    c = P.OpenAICompatProvider.normalise(_openai_response(
        '<think>[TOOL_CALLS]read_file[ARGS]{"path": "x"}</think>All done.'))
    assert c.tool_calls == []
    assert "All done." in c.text


def test_response_without_choices_raises_provider_error():
    with pytest.raises(P.ProviderError):
        P.OpenAICompatProvider.normalise(_openai_response(choices=False))


def test_usage_is_normalised():
    c = P.OpenAICompatProvider.normalise(_openai_response(
        "hi", usage=SimpleNamespace(prompt_tokens=10, completion_tokens=3)))
    assert c.usage == {"input_tokens": 10, "output_tokens": 3}


def test_complete_passes_max_tokens_only_when_set():
    seen = []

    async def create(**kw):
        seen.append(kw)
        return _openai_response("ok")

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    prov = P.OpenAICompatProvider(kind="openai_compatible", base_url="u", client=client)
    asyncio.run(prov.complete("m", [{"role": "user", "content": "x"}], None))
    asyncio.run(prov.complete("m", [{"role": "user", "content": "x"}], None, 100))
    assert "max_tokens" not in seen[0] and seen[1]["max_tokens"] == 100


def _models_client(ids):
    async def list_models():
        return SimpleNamespace(data=[SimpleNamespace(id=i) for i in ids])
    return SimpleNamespace(models=SimpleNamespace(list=list_models))


def test_readiness_omlx_accepts_unlisted_model():
    prov = P.OpenAICompatProvider(kind="omlx", base_url="u", client=_models_client(["other"]))
    asyncio.run(prov.await_ready("m", timeout=1, interval=0))


def test_readiness_openai_compatible_requires_listed_model():
    prov = P.OpenAICompatProvider(kind="openai_compatible", base_url="u", client=_models_client(["other"]))
    with pytest.raises(P.ProviderError):
        asyncio.run(prov.await_ready("devstral-latest", timeout=1, interval=0))
    ok = P.OpenAICompatProvider(kind="openai_compatible", base_url="u", client=_models_client(["m"]))
    asyncio.run(ok.await_ready("m", timeout=1, interval=0))


def test_live_context_window_only_for_omlx(monkeypatch):
    monkeypatch.setattr(P, "query_omlx_context_window", lambda m, u: 4096)
    assert P.OpenAICompatProvider(kind="omlx", base_url="u", client=object()).live_context_window("m") == 4096
    # change-0ba10345 (FR-02): openai_compatible has a live query (Models API), stubbed here
    monkeypatch.setattr(P, "query_models_api_context_window", lambda u, k, m, redact=None: 8192)
    assert P.OpenAICompatProvider(kind="openai_compatible", base_url="u", client=object()).live_context_window("m") == 8192


# --- Anthropic conversion -------------------------------------------------------

def test_anthropic_messages_conversion():
    msgs = [
        {"role": "system", "content": "sys A"},
        {"role": "system", "content": "sys B"},
        {"role": "user", "content": "task"},
        {"role": "assistant", "content": "reading",
         "tool_calls": [{"id": "t1", "type": "function",
                         "function": {"name": "read", "arguments": json.dumps({"path": "a"})}},
                        {"id": "t2", "type": "function",
                         "function": {"name": "read", "arguments": json.dumps({"path": "b"})}}]},
        {"role": "tool", "content": "A", "tool_call_id": "t1"},
        {"role": "tool", "content": "", "tool_call_id": "t2"},
        {"role": "user", "content": "go on"},
    ]
    system, out = P.to_anthropic_messages(msgs)
    assert [b["text"] for b in system] == ["sys A", "sys B"]
    assert "cache_control" in system[-1] and "cache_control" not in system[0]
    assert [m["role"] for m in out] == ["user", "assistant", "user"]
    uses = [b for b in out[1]["content"] if b["type"] == "tool_use"]
    assert [(u["id"], u["input"]) for u in uses] == [("t1", {"path": "a"}), ("t2", {"path": "b"})]
    results = [b for b in out[2]["content"] if b["type"] == "tool_result"]
    assert [r["tool_use_id"] for r in results] == ["t1", "t2"]
    assert results[1]["content"] == "(empty)"
    assert out[2]["content"][-1] == {"type": "text", "text": "go on"}


def test_anthropic_tools_conversion():
    tools = [{"type": "function", "function": {"name": "a", "description": "A", "parameters": {"type": "object"}}},
             {"type": "function", "function": {"name": "b", "description": "B", "parameters": None}}]
    out = P.to_anthropic_tools(tools, strict=True)
    assert out[0]["input_schema"] == {"type": "object"} and out[0]["strict"] is True
    assert out[1]["input_schema"]["type"] == "object"
    assert "cache_control" in out[1] and "cache_control" not in out[0]
    assert "strict" not in P.to_anthropic_tools(tools, strict=False)[0]


def test_anthropic_response_conversion():
    resp = SimpleNamespace(
        content=[SimpleNamespace(type="thinking", thinking="plan"),
                 SimpleNamespace(type="text", text="ok"),
                 SimpleNamespace(type="tool_use", id="toolu_1", name="read", input={"path": "a"})],
        stop_reason="tool_use", usage=SimpleNamespace(input_tokens=5, output_tokens=2))
    c = P.from_anthropic_response(resp)
    assert c.text == "ok" and c.reasoning_content == "plan"
    assert [(t.id, t.name, t.arguments) for t in c.tool_calls] == [("toolu_1", "read", {"path": "a"})]
    assert c.finish_reason == "tool_calls"
    assert c.usage == {"input_tokens": 5, "output_tokens": 2}


def test_anthropic_complete_request_shape():
    seen = {}

    async def create(**kw):
        seen.update(kw)
        return SimpleNamespace(content=[SimpleNamespace(type="text", text="done")],
                               stop_reason="end_turn", usage=None)

    prov = P.AnthropicProvider(max_tokens=1234, strict_tools=True,
                               client=SimpleNamespace(messages=SimpleNamespace(create=create)))
    tools = [{"type": "function", "function": {"name": "a", "description": "", "parameters": {"type": "object"}}}]
    c = asyncio.run(prov.complete("claude-x", [{"role": "system", "content": "s"},
                                               {"role": "user", "content": "u"}], tools))
    assert c.text == "done" and c.finish_reason == "stop"
    assert seen["max_tokens"] == 1234 and seen["model"] == "claude-x"
    assert seen["system"][0]["text"] == "s" and seen["tools"][0]["name"] == "a"
    assert seen["messages"] == [{"role": "user", "content": [{"type": "text", "text": "u"}]}]


# --- role bindings (FR-04-01, FR-04-08) -----------------------------------------

def _stub_factory(created):
    def factory(name, cfg):
        created.append(name)
        return SimpleNamespace(name=name, cfg=cfg)
    return factory


def _args(**kw):
    base = dict(model=None, worker_model=None, reviewer_model=None)
    base.update(kw)
    return argparse.Namespace(**base)


LEGACY = {"omlx": {"base_url": "http://x/v1", "api_key": "local",
                   "default_model": "devstral", "reviewer_model": "magistral"}}


def test_legacy_binding_uses_omlx_block_for_both_roles():
    created = []
    b = P.build_role_bindings(LEGACY, _args(), factory=_stub_factory(created))
    assert (b["worker"].provider_name, b["worker"].model) == ("omlx", "devstral")
    assert (b["reviewer"].provider_name, b["reviewer"].model) == ("omlx", "magistral")
    assert b["worker"].provider is b["reviewer"].provider and created == ["omlx"]


def test_legacy_cli_precedence_matches_previous_behaviour():
    b = P.build_role_bindings(LEGACY, _args(model="m2"), factory=_stub_factory([]))
    assert b["worker"].model == "m2" and b["reviewer"].model == "magistral"
    b = P.build_role_bindings(LEGACY, _args(reviewer_model="r3"), factory=_stub_factory([]))
    assert b["reviewer"].model == "r3"


ROLES = {
    "providers": {"omlx": {"kind": "omlx", "base_url": "http://x/v1"},
                  "mistral": {"kind": "openai_compatible", "base_url": "https://api.mistral.ai/v1",
                              "api_key_env": "MISTRAL_API_KEY"}},
    "roles": {"worker": {"provider": "omlx", "model": "devstral"},
              "reviewer": {"provider": "mistral", "model": "mistral-medium-2604"}},
}


def test_roles_bind_each_role_to_its_provider():
    b = P.build_role_bindings(ROLES, _args(), factory=_stub_factory([]))
    assert (b["worker"].provider_name, b["worker"].model) == ("omlx", "devstral")
    assert (b["reviewer"].provider_name, b["reviewer"].model) == ("mistral", "mistral-medium-2604")


def test_roles_cli_precedence():
    b = P.build_role_bindings(ROLES, _args(model="m", reviewer_model="r"), factory=_stub_factory([]))
    assert b["worker"].model == "m" and b["reviewer"].model == "r"


@pytest.mark.parametrize("config,fragment", [
    ({"loop": {}}, "roles: block or the legacy omlx: block"),
    ({"roles": {"worker": {"provider": "x", "model": "m"}, "reviewer": {"provider": "x", "model": "m"}}},
     "provider 'x' is not defined"),
    ({"providers": {"p": {"kind": "omlx", "base_url": "u"}},
      "roles": {"worker": {"provider": "p"}, "reviewer": {"provider": "p", "model": "m"}}},
     "roles.worker.model"),
])
def test_binding_errors_name_the_key(config, fragment):
    with pytest.raises(P.ConfigError):
        P.build_role_bindings(config, _args(), factory=_stub_factory([]))
    try:
        P.build_role_bindings(config, _args(), factory=_stub_factory([]))
    except P.ConfigError as e:
        assert fragment in str(e)


def test_missing_api_key_variable_is_named(monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    try:
        P.make_provider("mistral", ROLES["providers"]["mistral"])
        assert False, "expected ConfigError"
    except P.ConfigError as e:
        assert "MISTRAL_API_KEY" in str(e)


def test_literal_api_key_rejected_for_remote_providers():
    with pytest.raises(P.ConfigError):
        P.make_provider("m", {"kind": "openai_compatible", "base_url": "u", "api_key": "secret"})
    with pytest.raises(P.ConfigError):
        P.make_provider("m", {"kind": "unknown"})


def test_make_provider_reads_key_from_environment(monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", "k")
    prov = P.make_provider("mistral", ROLES["providers"]["mistral"])
    assert prov.kind == "openai_compatible" and prov.base_url == "https://api.mistral.ai/v1"


# --- orchestrator wiring ---------------------------------------------------------

def test_context_window_per_role(orch):
    config = {"context": {"model_context_windows": {"devstral": 262144, "magistral": 40960}}}
    assert orch.resolve_context_window("devstral", config, live_query=None) == 262144
    assert orch.resolve_context_window("magistral", config, live_query=None) == 40960
    # change-0ba10345 (FR-01; operator decision 2026-12-16): the live value is used before the per-model entry
    assert orch.resolve_context_window("magistral", config, live_query=lambda m: 1000) == 1000
    assert orch.resolve_context_window("x", {}, live_query=None) == 32768


# --- change-86c958dd (prompt-86c958dd D1 to D4): context-window tier order ----------------------
# engine_log: the fixture defined below (captures the 'engine' logger)

def _lines(caplog):
    return [(r.levelname, r.getMessage()) for r in caplog.records]


_CW_CONFIG = {"context": {"model_context_windows": {"magistral": 40960}}}


def test_d1_per_model_entry_before_live_query(orch, engine_log):
    # change-0ba10345 (FR-01): the per-model entry is tier 2, used when the live query gives nothing
    assert orch.resolve_context_window("magistral", _CW_CONFIG, live_query=lambda m: None) == 40960
    assert ("INFO", "context window: 40960 (tier 2: config per-model entry for magistral)") \
        in _lines(engine_log)


def test_d2_live_query_without_entry(orch, engine_log):
    assert orch.resolve_context_window("devstral", _CW_CONFIG, live_query=lambda m: 1000) == 1000
    assert ("INFO", "context window: 1000 (tier 1: live provider Models API)") in _lines(engine_log)


def test_d3_global_override_wins(orch, engine_log):
    # change-0ba10345 (FR-01): live, then per-model, then global
    config = {"context": {"context_window": 8192, "model_context_windows": {"magistral": 40960}}}
    assert orch.resolve_context_window("magistral", config, live_query=lambda m: 1000) == 1000
    assert orch.resolve_context_window("magistral", config, live_query=None) == 40960
    assert orch.resolve_context_window("devstral", config, live_query=None) == 8192


def test_d4_unresolved_lists_tiers_2_and_3(orch, engine_log):
    # change-0ba10345 (FR-01): tier 4 is the default 32768; tiers 1 to 3 listed in order
    assert orch.resolve_context_window("devstral", _CW_CONFIG, live_query=lambda m: None) == 32768
    (warning,) = [msg for lvl, msg in _lines(engine_log) if lvl == "WARNING"]
    assert "tier 2 (per-model entry): no entry for 'devstral'" in warning
    assert "tier 1 (live provider Models API): null or failed" in warning
    assert warning.index("tier 1") < warning.index("tier 2")


def test_d4_unresolved_without_live_query(orch, engine_log):
    assert orch.resolve_context_window("devstral", _CW_CONFIG, live_query=None) == 32768
    (warning,) = [msg for lvl, msg in _lines(engine_log) if lvl == "WARNING"]
    assert "tier 1 (live query): not available for this provider" in warning


# --- change-86c958dd (prompt-86c958dd A3; live check P-01): HTTP 404 is not retried -------------

def test_a3_http_404_is_not_retried(orch, log, project):
    class NotFound(Exception):
        status_code = 404

    calls = {"n": 0}

    class Missing:
        async def complete(self, model, messages, tools, max_tokens=None):
            calls["n"] += 1
            # the text the OpenAI SDK gives (live check P-01)
            raise NotFound("Error code: 404 - Model 'no-such-model' not found")

    state = project / "ai" / "state"
    with pytest.raises(RuntimeError, match="404"):
        asyncio.run(orch._completion_with_retry(Missing(), "m", [], None, log, str(state),
                                                initial_backoff=0))
    assert calls["n"] == 1
    blocked = (state / "BLOCKED.md").read_text()
    assert "Completion call failed with HTTP 404 (not retried)." in blocked


def test_completion_retry_recovers_from_provider_error(orch, log, project):
    calls = {"n": 0}

    class Flaky:
        async def complete(self, model, messages, tools, max_tokens=None):
            calls["n"] += 1
            if calls["n"] < 2:
                raise P.ProviderError("completion response contains no choices")
            return P.Completion(text="ok")

    c = asyncio.run(orch._completion_with_retry(Flaky(), "m", [], None, log,
                                                str(project / "ai" / "state"), initial_backoff=0))
    assert c.text == "ok" and calls["n"] == 2


def test_completion_retry_blocks_after_persistent_error(orch, log, project):
    class Broken:
        async def complete(self, model, messages, tools, max_tokens=None):
            raise P.ProviderError("completion response contains no choices")

    state = project / "ai" / "state"
    with pytest.raises(RuntimeError):
        asyncio.run(orch._completion_with_retry(Broken(), "m", [], None, log, str(state),
                                                max_retries=2, initial_backoff=0))
    assert "no choices" in (state / "BLOCKED.md").read_text()


class _ScriptedProvider:
    def __init__(self, script):
        self.script = list(script)
        self.seen = []

    async def complete(self, model, messages, tools, max_tokens=None):
        self.seen.append([dict(m) for m in messages])
        return self.script.pop(0)


class _MCP:
    def get_openai_tools(self, readonly=False):
        return [{"type": "function", "function": {"name": "read_file", "description": "", "parameters": {"type": "object"}}}]

    async def call_tool(self, name, arguments):
        return "contents"


def test_run_phase_uses_provider_tool_call_ids(orch, log, project):
    prov = _ScriptedProvider([
        P.Completion(text="", tool_calls=[P.ToolCall("aB3dE5gH7", "read_file", {"path": "x"})]),
        P.Completion(text="final summary"),
    ])
    rc, final, _ = asyncio.run(orch.run_phase(
        prov, _MCP(), "m", {"instructions": "w {{TOOLS}}"}, "task", 3,
        str(project / "ai" / "state"), log, phase_label="WORKER", project_root=str(project)))
    assert rc == 0 and final == "final summary"
    second = prov.seen[1]
    assert second[2]["tool_calls"][0]["id"] == "aB3dE5gH7"
    assert second[3]["role"] == "tool" and second[3]["tool_call_id"] == "aB3dE5gH7"


def test_run_loop_gives_reviewer_its_own_provider_and_window(orch, log, project, monkeypatch):
    seen = {}

    async def fake_run_phase(client, mcp, model, recipe, task, max_iter, state_dir, log, **kw):
        seen[kw["phase_label"]] = (client, model, kw["context_window"])
        if kw["phase_label"] == "WORKER":
            (project / "ai" / "state" / "work-summary.txt").write_text("done")
            return 0, "done", set()
        (project / "ai" / "state" / "review-result.txt").write_text("SHIP")
        return 0, "SHIP", set()

    monkeypatch.setattr(orch, "run_phase", fake_run_phase)
    monkeypatch.setattr(orch, "_run_syntax_gate", lambda state_dir, log, root="": "")
    monkeypatch.setattr(orch, "_run_pytest_gate", lambda state_dir, log, root: "")
    asyncio.run(orch.run_loop("W", None, "wm", "rm", {}, {}, "task", 1, 2,
                              str(project / "ai" / "state"), log, context_window=100,
                              project_root=str(project), reviewer_client="R",
                              reviewer_context_window=50))
    assert seen["WORKER"] == ("W", "wm", 100)
    assert seen["REVIEWER"] == ("R", "rm", 50)


def test_main_async_stops_on_configuration_error(orch, project):
    config = project / "config.yaml"
    config.write_text("loop:\n  state_dir: ai/state/fresh\n")
    args = argparse.Namespace(config=str(config), mode="loop", task="implement x", model=None,
                              worker_model=None, reviewer_model=None, max_iterations=None,
                              duration=None)
    assert asyncio.run(orch.main_async(args)) == 1
    assert not (project / "ai" / "state" / "fresh").exists()


# --- Anthropic-compatible local endpoint (change-43091424) -------------------------

def test_anthropic_custom_base_url_readiness_accepts_unlisted_model():
    async def list_models():
        return SimpleNamespace(data=[SimpleNamespace(id="other")])

    seen = []
    prov = P.AnthropicProvider(base_url="http://127.0.0.1:8000",
                               client=SimpleNamespace(models=SimpleNamespace(list=list_models)))
    asyncio.run(prov.await_ready("devstral", timeout=1, interval=0, echo=seen.append))
    assert "not listed" in seen[0]


def test_anthropic_without_base_url_requires_retrievable_model():
    class NotFound(Exception):
        status_code = 404

    async def retrieve(model):
        raise NotFound("missing")

    prov = P.AnthropicProvider(client=SimpleNamespace(models=SimpleNamespace(retrieve=retrieve)))
    with pytest.raises(P.ProviderError):
        asyncio.run(prov.await_ready("claude-x", timeout=1, interval=0))


def test_literal_key_accepted_only_for_local_endpoints():
    assert P._api_key("a", {"kind": "anthropic", "base_url": "http://127.0.0.1:8000", "api_key": "local"},
                      "anthropic") == "local"
    assert P._api_key("a", {"kind": "anthropic", "base_url": "http://localhost:8000", "api_key": "x"},
                      "anthropic") == "x"
    with pytest.raises(P.ConfigError):
        P._api_key("a", {"kind": "anthropic", "base_url": "https://api.example.com", "api_key": "x"},
                   "anthropic")
    with pytest.raises(P.ConfigError):
        P._api_key("a", {"kind": "anthropic", "api_key": "x"}, "anthropic")


def test_make_provider_passes_base_url_to_anthropic(monkeypatch):
    captured = {}

    class FakeAnthropic:
        def __init__(self, **kw):
            captured.update(kw)

    import types
    import sys as _sys
    monkeypatch.setitem(_sys.modules, "anthropic", types.SimpleNamespace(AsyncAnthropic=FakeAnthropic))
    prov = P.make_provider("local", {"kind": "anthropic", "base_url": "http://127.0.0.1:8000",
                                     "api_key": "local", "strict_tools": False})
    assert prov.base_url == "http://127.0.0.1:8000" and prov.strict_tools is False
    # change-711a57d5 (M-06): the client is also built with timeout and max_retries=0.
    assert captured == {"api_key": "local", "base_url": "http://127.0.0.1:8000",
                        "timeout": P.DEFAULT_REQUEST_TIMEOUT_SECONDS, "max_retries": 0}


# --- Keychain key source (issue-7d953510, change-7d953510) ---------------------------

SECRET = "sk-test-SECRET-7d953510"
SERVICE = "ai-go-mistral"
REMOTE = {"kind": "openai_compatible", "base_url": "https://api.mistral.ai/v1"}


class _FakeRun:
    """Stand-in for subprocess.run that records its calls."""

    def __init__(self, stdout=SECRET + "\n", returncode=0, stderr="", exc=None):
        self.stdout, self.returncode, self.stderr, self.exc = stdout, returncode, stderr, exc
        self.calls = []

    def __call__(self, argv, **kw):
        self.calls.append((argv, kw))
        if self.exc is not None:
            raise self.exc
        return subprocess.CompletedProcess(argv, self.returncode, self.stdout, self.stderr)


@pytest.fixture
def keychain(monkeypatch):
    """Pretend to be macOS and replace subprocess.run; never runs the real security binary."""
    def install(**kw):
        fake = _FakeRun(**kw)
        monkeypatch.setattr(P.sys, "platform", "darwin")
        monkeypatch.setattr(P.subprocess, "run", fake)
        return fake
    return install


@pytest.fixture
def engine_log(caplog, monkeypatch):
    """Capture INFO records of the 'engine' logger once, whatever its propagation setting."""
    caplog.set_level(logging.INFO, logger="engine")
    monkeypatch.setattr(P.log, "propagate", False)
    P.log.addHandler(caplog.handler)
    yield caplog
    P.log.removeHandler(caplog.handler)


def _assert_secret_absent(records):
    for r in records:
        assert SECRET not in r.getMessage()
        assert SECRET not in str(r.msg)
        assert all(SECRET not in str(a) for a in (r.args or ()))


def _source_lines(records):
    return [r.getMessage() for r in records if "key source" in r.getMessage()]


def test_keychain_t1_env_wins_and_security_not_called(keychain, engine_log, monkeypatch):
    fake = keychain()
    monkeypatch.setenv("MISTRAL_API_KEY", "env-value")
    pcfg = dict(REMOTE, api_key_env="MISTRAL_API_KEY", api_key_keychain=SERVICE)
    assert P._api_key("mistral", pcfg, "openai_compatible") == "env-value"
    assert fake.calls == []
    assert _source_lines(engine_log.records) == ["providers.mistral: key source env:MISTRAL_API_KEY"]


def test_keychain_t2_used_when_env_unset(keychain, engine_log, monkeypatch):
    keychain()
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    pcfg = dict(REMOTE, api_key_env="MISTRAL_API_KEY", api_key_keychain=SERVICE)
    assert P._api_key("mistral", pcfg, "openai_compatible") == SECRET
    assert _source_lines(engine_log.records) == [f"providers.mistral: key source keychain:{SERVICE}"]
    _assert_secret_absent(engine_log.records)  # T14


def test_keychain_t3_only_source_and_command(keychain, engine_log):
    fake = keychain()
    assert P._api_key("mistral", dict(REMOTE, api_key_keychain=SERVICE), "openai_compatible") == SECRET
    (argv, kw), = fake.calls
    assert argv == ["/usr/bin/security", "find-generic-password", "-s", SERVICE, "-w"]
    assert kw["timeout"] == 10 and kw["check"] is False
    assert kw["capture_output"] is True and kw["text"] is True
    _assert_secret_absent(engine_log.records)  # T14


def test_keychain_t4_trailing_newline_stripped(keychain):
    keychain(stdout="secret\n")
    assert P._keychain_secret("mistral", SERVICE) == "secret"


def test_keychain_t5_nonzero_exit_omits_output(keychain):
    keychain(returncode=44, stdout=SECRET, stderr="The specified item could not be found")
    with pytest.raises(P.ConfigError) as ei:
        P._keychain_secret("mistral", SERVICE)
    msg = str(ei.value)
    assert "exit 44" in msg and SERVICE in msg and "providers.mistral.api_key_keychain" in msg
    assert "could not be found" not in msg and SECRET not in msg


def test_keychain_t6_timeout_is_not_chained(keychain):
    exc = subprocess.TimeoutExpired(["/usr/bin/security"], 10, output=SECRET, stderr=SECRET)
    keychain(exc=exc)
    with pytest.raises(P.ConfigError) as ei:
        P._keychain_secret("mistral", SERVICE)
    err = ei.value
    assert "timed out" in str(err) and SERVICE in str(err)
    assert err.__cause__ is None and err.__suppress_context__ is True
    assert SECRET not in str(err)


def test_keychain_t7_empty_output(keychain):
    keychain(stdout="\n")
    with pytest.raises(P.ConfigError, match="empty"):
        P._keychain_secret("mistral", SERVICE)


def test_keychain_t8_macos_only(monkeypatch):
    calls = []
    monkeypatch.setattr(P.sys, "platform", "linux")
    monkeypatch.setattr(P.subprocess, "run", lambda *a, **k: calls.append(a))
    with pytest.raises(P.ConfigError, match="macOS only"):
        P._api_key("mistral", dict(REMOTE, api_key_keychain=SERVICE), "openai_compatible")
    assert calls == []


def test_keychain_t9_security_missing(keychain):
    keychain(exc=FileNotFoundError(2, "No such file or directory"))
    with pytest.raises(P.ConfigError, match="not available") as ei:
        P._keychain_secret("mistral", SERVICE)
    assert ei.value.__cause__ is None and ei.value.__suppress_context__ is True


@pytest.mark.parametrize("bad", ["", 123, None])
@pytest.mark.parametrize("env_set", [False, True])
def test_keychain_t10_invalid_service_rejected(bad, env_set, keychain, monkeypatch):
    fake = keychain()
    if env_set:
        monkeypatch.setenv("MISTRAL_API_KEY", "env-value")
    else:
        monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    pcfg = dict(REMOTE, api_key_env="MISTRAL_API_KEY", api_key_keychain=bad)
    with pytest.raises(P.ConfigError) as ei:
        P._api_key("mistral", pcfg, "openai_compatible")
    assert str(ei.value) == "providers.mistral.api_key_keychain: must be a non-empty string"
    assert fake.calls == []


def test_keychain_t11_no_key_source_message():
    with pytest.raises(P.ConfigError) as ei:
        P._api_key("mistral", dict(REMOTE), "openai_compatible")
    assert str(ei.value) == ("providers.mistral: api_key_env or api_key_keychain is required "
                             "for kind openai_compatible")


def test_keychain_t12_wins_over_literal_key_on_remote_endpoint(keychain):
    keychain()
    pcfg = dict(REMOTE, api_key="literal", api_key_keychain=SERVICE)
    assert P._api_key("mistral", pcfg, "openai_compatible") == SECRET


def test_keychain_t13_make_provider_passes_key(keychain, engine_log, monkeypatch):
    import openai

    captured = {}

    class FakeAsyncOpenAI:
        def __init__(self, **kw):
            captured.update(kw)

    keychain()
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.setattr(openai, "AsyncOpenAI", FakeAsyncOpenAI)
    prov = P.make_provider("mistral", dict(REMOTE, api_key_keychain=SERVICE))
    assert isinstance(prov, P.OpenAICompatProvider) and isinstance(prov.client, FakeAsyncOpenAI)
    # change-711a57d5 (M-06): the client is also built with timeout and max_retries=0.
    assert captured == {"base_url": REMOTE["base_url"], "api_key": SECRET,
                        "timeout": P.DEFAULT_REQUEST_TIMEOUT_SECONDS, "max_retries": 0}
    _assert_secret_absent(engine_log.records)  # T14


def test_keychain_t14_secret_absent_from_logs(keychain, engine_log, monkeypatch):
    """T14 aggregate: T2, T3 and T13 paths in one run; no record carries the secret."""
    import openai

    keychain()
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.setattr(openai, "AsyncOpenAI", lambda **kw: object())
    P._api_key("a", dict(REMOTE, api_key_env="MISTRAL_API_KEY", api_key_keychain=SERVICE),
               "openai_compatible")
    P._api_key("b", dict(REMOTE, api_key_keychain=SERVICE), "openai_compatible")
    P.make_provider("c", dict(REMOTE, api_key_keychain=SERVICE))
    assert len(_source_lines(engine_log.records)) == 3
    _assert_secret_absent(engine_log.records)


def test_keychain_t15_undecodable_output_is_not_chained(keychain):
    exc = UnicodeDecodeError("utf-8", SECRET.encode() + b"\xff", len(SECRET), len(SECRET) + 1,
                             "invalid start byte")
    keychain(exc=exc)
    with pytest.raises(P.ConfigError) as ei:
        P._keychain_secret("mistral", SERVICE)
    err = ei.value
    assert "not valid text" in str(err) and SERVICE in str(err)
    assert err.__cause__ is None and err.__suppress_context__ is True
    assert SECRET not in str(err)


def _undecodable():
    return UnicodeDecodeError("utf-8", SECRET.encode() + b"\xff", len(SECRET), len(SECRET) + 1,
                              "invalid start byte")


@pytest.mark.parametrize("make_exc", [
    lambda: subprocess.TimeoutExpired(["/usr/bin/security"], 10, output=SECRET, stderr=SECRET),
    lambda: FileNotFoundError(2, "No such file or directory"),
    _undecodable,
], ids=["timeout", "missing", "undecodable"])
def test_keychain_t16_errors_carry_no_context(make_exc, keychain):
    keychain(exc=make_exc())
    with pytest.raises(P.ConfigError) as ei:
        P._keychain_secret("mistral", SERVICE)
    err = ei.value
    assert err.__context__ is None
    assert err.__cause__ is None and err.__suppress_context__ is True
    assert SECRET not in str(err)


def test_keychain_t17_make_provider_passes_key_to_anthropic(keychain, engine_log, monkeypatch):
    captured = {}

    class FakeAnthropic:
        def __init__(self, **kw):
            captured.update(kw)

    import types
    import sys as _sys
    keychain()
    monkeypatch.setitem(_sys.modules, "anthropic", types.SimpleNamespace(AsyncAnthropic=FakeAnthropic))
    prov = P.make_provider("anthropic", {"kind": "anthropic", "api_key_keychain": SERVICE})
    assert isinstance(prov, P.AnthropicProvider)
    assert captured["api_key"] == SECRET
    assert _source_lines(engine_log.records) == [f"providers.anthropic: key source keychain:{SERVICE}"]
    _assert_secret_absent(engine_log.records)


def test_keychain_t18_empty_env_variable_counts_as_unset(keychain, engine_log, monkeypatch):
    fake = keychain()
    monkeypatch.setenv("MISTRAL_API_KEY", "")
    pcfg = dict(REMOTE, api_key_env="MISTRAL_API_KEY", api_key_keychain=SERVICE)
    assert P._api_key("mistral", pcfg, "openai_compatible") == SECRET
    assert _source_lines(engine_log.records) == [f"providers.mistral: key source keychain:{SERVICE}"]
    fake.calls.clear()
    with pytest.raises(P.ConfigError) as ei:
        P._api_key("mistral", dict(REMOTE, api_key_env="MISTRAL_API_KEY"), "openai_compatible")
    assert str(ei.value) == "providers.mistral: environment variable MISTRAL_API_KEY is not set"
    assert fake.calls == []


# --- key source record reaches the run log (change-7d953510 iteration 4, FR-I) -------

ENV_ONLY = {
    "providers": {"mistral": dict(REMOTE, api_key_env="MISTRAL_API_KEY")},
    "roles": {"worker": {"provider": "mistral", "model": "mistral-medium-2604"},
              "reviewer": {"provider": "mistral", "model": "mistral-medium-2604"}},
}
ENV_SOURCE_LINE = "providers.mistral: key source env:MISTRAL_API_KEY"


def _fake_openai(monkeypatch):
    import openai
    monkeypatch.setattr(openai, "AsyncOpenAI", lambda **kw: object())


def _engine_logger_state():
    logger = logging.getLogger("engine")
    return list(logger.handlers), logger.level


def test_keychain_t19_bindings_capture_key_source_record(orch, monkeypatch):
    monkeypatch.setenv("MISTRAL_API_KEY", SECRET)
    _fake_openai(monkeypatch)
    monkeypatch.setattr(logging.getLogger("engine"), "level", logging.NOTSET)
    before = _engine_logger_state()
    bindings, records = orch._resolve_bindings_capturing(ENV_ONLY, _args())
    assert set(bindings) == {"worker", "reviewer"}
    assert [r.getMessage() for r in records] == [ENV_SOURCE_LINE]
    _assert_secret_absent(records)
    assert _engine_logger_state() == before


def test_keychain_t20_logger_restored_on_configuration_error(orch, monkeypatch):
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    monkeypatch.setattr(logging.getLogger("engine"), "level", logging.NOTSET)
    before = _engine_logger_state()
    with pytest.raises(P.ConfigError) as ei:
        orch._resolve_bindings_capturing(ENV_ONLY, _args())
    assert str(ei.value) == "providers.mistral: environment variable MISTRAL_API_KEY is not set"
    assert _engine_logger_state() == before


def test_keychain_t21_key_source_record_written_to_run_log(orch, monkeypatch, tmp_path):
    logger = logging.getLogger("engine")
    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "level", logger.level)
    monkeypatch.setattr(logger, "propagate", logger.propagate)
    monkeypatch.setenv("MISTRAL_API_KEY", SECRET)
    _fake_openai(monkeypatch)
    _, records = orch._resolve_bindings_capturing(ENV_ONLY, _args())
    state_dir = tmp_path / "state"
    log = orch.setup_logging(str(state_dir))
    for record in records:
        log.handle(record)
    for handler in list(log.handlers):
        handler.flush()
        handler.close()
    (log_file,) = state_dir.glob("engine_*.LOG")
    text = log_file.read_text()
    assert ENV_SOURCE_LINE in text
    assert SECRET not in text


# --- main_async writes the key source record to the run log (iteration 5, FR-J) ------

class _StopAfterStart(Exception):
    """Raised in place of recipe selection to stop main_async after 'engine start'."""


def test_keychain_t22_main_async_writes_key_source_before_engine_start(orch, project, monkeypatch):
    import yaml

    logger = logging.getLogger("engine")
    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "level", logger.level)
    monkeypatch.setattr(logger, "propagate", logger.propagate)
    monkeypatch.setenv("MISTRAL_API_KEY", SECRET)
    _fake_openai(monkeypatch)

    def stop(state_dir):
        raise _StopAfterStart

    monkeypatch.setattr(orch, "_select_recipe_set", stop)
    config = project / "config.yaml"
    config.write_text(yaml.safe_dump(dict(ENV_ONLY, loop={"state_dir": "ai/state/t22", "max_iterations": 1})))
    args = argparse.Namespace(config=str(config), mode="loop", task="check the key source line",
                              model=None, worker_model=None, reviewer_model=None,
                              max_iterations=None, duration=None)
    try:
        with pytest.raises(_StopAfterStart):
            asyncio.run(orch.main_async(args))
    finally:
        for handler in list(logger.handlers):
            handler.flush()
            handler.close()
    (log_file,) = (project / "ai" / "state" / "t22").glob("engine_*.LOG")
    lines = log_file.read_text().splitlines()
    source = [i for i, line in enumerate(lines) if ENV_SOURCE_LINE in line]
    start = [i for i, line in enumerate(lines) if "engine start" in line]
    assert source and start
    assert source[0] < start[0]
    assert not any(SECRET in line for line in lines)


# --- change-0ba10345 (prompt-0ba10345 E1 to E4): provider value first; Models API window ------

@pytest.mark.parametrize("live,entry,glob,expected", [
    (1000, 40960, 8192, 1000), (1000, None, 8192, 1000), (1000, 40960, None, 1000), (1000, None, None, 1000),
    (None, 40960, 8192, 40960), (None, None, 8192, 8192), (None, 40960, None, 40960),
    (None, None, None, 32768),
    (0, None, 8192, 8192), (-1, 40960, None, 40960), (True, None, None, 32768),
    ("1000", None, 8192, 8192), (1.5, None, None, 32768),
])
def test_e1_tier_order(orch, live, entry, glob, expected):
    ctx = {}
    if entry is not None:
        ctx["model_context_windows"] = {"m": entry}
    if glob is not None:
        ctx["context_window"] = glob
    assert orch.resolve_context_window("m", {"context": ctx}, live_query=lambda m: live) == expected
    assert P.DEFAULT_CONTEXT_WINDOW == 32768


def test_e1_legacy_query_is_tier_1(orch, monkeypatch):
    monkeypatch.setattr(orch, "_query_omlx_context_window", lambda m, u: 1000)
    config = {"omlx": {"base_url": "http://x/v1"}, "context": {"context_window": 8192}}
    assert orch.resolve_context_window("m", config) == 1000


def test_e2_log_lines(orch, engine_log, monkeypatch):
    monkeypatch.setattr(P, "query_omlx_context_window", lambda m, u: 1000)
    omlx = P.OpenAICompatProvider(kind="omlx", base_url="u", client=object())
    orch.resolve_context_window("m", {}, live_query=omlx.live_context_window)
    orch.resolve_context_window("m", {}, live_query=lambda m: 2000, kind="openai_compatible")
    config = {"context": {"model_context_windows": {"m": 40960}, "context_window": 8192}}
    orch.resolve_context_window("m", config, live_query=None)
    orch.resolve_context_window("x", config, live_query=None)
    orch.resolve_context_window("x", {}, live_query=lambda m: None, kind="omlx")
    lines = _lines(engine_log)
    assert ("INFO", "context window: 1000 (tier 1: live oMLX admin query)") in lines
    assert ("INFO", "context window: 2000 (tier 1: live provider Models API)") in lines
    assert ("INFO", "context window: 40960 (tier 2: config per-model entry for m)") in lines
    assert ("INFO", "context window: 8192 (tier 3: config global context_window)") in lines
    (warning,) = [msg for lvl, msg in lines if lvl == "WARNING"]
    assert "tier 1 (live oMLX admin query): null or failed" in warning
    assert "tier 2 (per-model entry): no entry for 'x'" in warning
    assert "tier 3 (global context_window): null" in warning
    assert "default of 32768 tokens" in warning


class _Resp:
    def __init__(self, body: bytes):
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return self.body


_E3_KEY = "sk-mistral-e3-do-not-leak-7731"


def _e3(monkeypatch, outcome, key=_E3_KEY, model="mistral/medium 3.5"):
    """change-8e6618ed (FR-02): the query opens through build_opener(_NoRedirect); the stub replaces it."""
    seen = {}

    def urlopen(req, timeout=None):
        seen.update(url=req.full_url, headers=dict(req.header_items()), timeout=timeout)
        if isinstance(outcome, Exception):
            raise outcome
        return _Resp(outcome)

    def build_opener(*handlers):
        seen["handlers"] = handlers
        return SimpleNamespace(open=urlopen)

    monkeypatch.setattr(P.urllib.request, "build_opener", build_opener)
    monkeypatch.setattr(P.urllib.request, "urlopen",
                        lambda *a, **k: pytest.fail("default opener used (change-8e6618ed FR-02)"))
    prov = P.OpenAICompatProvider(kind="openai_compatible", base_url="https://api.example/v1/",
                                  client=SimpleNamespace(api_key=key), secret=key)
    return prov.live_context_window(model), seen


@pytest.mark.parametrize("outcome,expected", [
    (b'{"id": "m", "max_context_length": 262144}', 262144),
    (b'{"id": "m"}', None),
    (b'{"max_context_length": 0}', None),
    (b'{"max_context_length": "262144"}', None),
    (b'{"max_context_length": true}', None),
    (b'[1, 2]', None),
    (b'not json', None),
])
def test_e3_models_api_window(monkeypatch, engine_log, outcome, expected):
    value, seen = _e3(monkeypatch, outcome)
    assert value == expected
    assert seen["url"] == "https://api.example/v1/models/mistral%2Fmedium%203.5"
    assert seen["timeout"] == 10
    assert seen["headers"]["Authorization"] == f"Bearer {_E3_KEY}"
    assert seen["headers"]["Accept"] == "application/json"
    assert all(_E3_KEY not in r.getMessage() for r in engine_log.records)


@pytest.mark.parametrize("error", [
    P.urllib.error.HTTPError("https://api.example/v1/models/m", 401, f"Unauthorized {_E3_KEY}", {}, None),
    TimeoutError(f"timed out with {_E3_KEY}"),
])
def test_e3_failures_are_redacted(monkeypatch, engine_log, error):
    value, _ = _e3(monkeypatch, error)
    assert value is None
    (warning,) = [r.getMessage() for r in engine_log.records if r.levelname == "WARNING"]
    assert warning.startswith("live context window query failed for mistral/medium 3.5: ")
    # change-8e6618ed (FR-01): the type name and HTTP status only, no exception text
    assert warning.endswith(("HTTPError (HTTP 401)", "TimeoutError"))
    assert _E3_KEY not in warning


def test_e3_no_bearer_without_key(monkeypatch):
    value, seen = _e3(monkeypatch, b'{"max_context_length": 131072}', key="")
    assert value == 131072 and "Authorization" not in seen["headers"]


def test_e4_omlx_and_anthropic_unchanged(monkeypatch):
    calls = []
    monkeypatch.setattr(P, "query_omlx_context_window", lambda m, u: calls.append((m, u)) or 4096)
    monkeypatch.setattr(P, "query_models_api_context_window",
                        lambda *a, **k: pytest.fail("Models API queried for kind omlx"))
    assert P.OpenAICompatProvider(kind="omlx", base_url="http://x/v1", client=object()).live_context_window("m") == 4096
    assert calls == [("m", "http://x/v1")]
    assert P.AnthropicProvider(client=object()).live_context_window("claude-x") is None


# --- change-8e6618ed: remediation of audit-0ba10345 (H1 to H3, H7, H8) --------

import http.server  # noqa: E402
import threading  # noqa: E402
import urllib.error  # noqa: E402
from contextlib import contextmanager  # noqa: E402


@pytest.fixture
def debug_log(caplog, monkeypatch):
    """Capture every record of the 'engine' logger, DEBUG included (change-8e6618ed)."""
    caplog.set_level(logging.DEBUG, logger="engine")
    monkeypatch.setattr(P.log, "propagate", False)
    monkeypatch.setattr(P.log, "level", logging.DEBUG)
    P.log.addHandler(caplog.handler)
    yield caplog
    P.log.removeHandler(caplog.handler)


def _assert_no_leak(records, key, *texts):
    """No record holds the key, its repr, 'Bearer' or any of texts (change-8e6618ed FR-01)."""
    assert records
    for r in records:
        msg = r.getMessage()
        for needle in (key, repr(key), repr(key)[1:-1], "Bearer", *texts):
            assert needle not in msg, (needle, msg)


@pytest.mark.parametrize("key", [_E3_KEY + "\r", _E3_KEY + "\n", "sk-in\x00ner-7731", "sk-del\x7f-7731"])
def test_h1_key_with_control_character_skipped(monkeypatch, debug_log, key):
    """H1 (FR-01): no request; one fixed WARNING; no key in any record."""
    value, seen = _e3(monkeypatch, b'{"max_context_length": 4096}', key=key)
    assert value is None
    assert seen == {}  # the stubbed opener was not built or called
    warnings = [r.getMessage() for r in debug_log.records if r.levelname == "WARNING"]
    assert warnings == ["live context window query skipped for mistral/medium 3.5: "
                        "the key contains a control character"]
    _assert_no_leak(debug_log.records, key)


@pytest.mark.parametrize("error,name", [
    (urllib.error.HTTPError("https://api.example/v1/models/m", 401,
                            f"Unauthorized Bearer {_E3_KEY}", {}, None), "HTTPError (HTTP 401)"),
    (TimeoutError(f"timed out Bearer {_E3_KEY}"), "TimeoutError"),
    (urllib.error.URLError(f"refused Bearer {_E3_KEY}"), "URLError"),
    (b"not json", "JSONDecodeError"),
    (ValueError(f"Invalid header value b'Bearer {_E3_KEY}'"), "ValueError"),
])
def test_h2_failure_logs_type_only(monkeypatch, debug_log, error, name):
    """H2 (FR-01): WARNING holds the type name (and status); no key, 'Bearer' or exception message."""
    value, _ = _e3(monkeypatch, error)
    assert value is None
    (warning,) = [r.getMessage() for r in debug_log.records if r.levelname == "WARNING"]
    assert warning == f"live context window query failed for mistral/medium 3.5: {name}"
    message = str(error) if isinstance(error, Exception) else "Expecting value"
    _assert_no_leak(debug_log.records, _E3_KEY, message, "Unauthorized", "timed out", "refused")


class _Recorder(http.server.BaseHTTPRequestHandler):
    """Local HTTP handler: records requests; answers per the server's 'answer' attribute."""

    def do_GET(self):  # noqa: N802
        self.server.requests.append((self.path, self.headers.get("Authorization")))
        status, headers, body = self.server.answer
        self.send_response(status)
        for k, v in headers.items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@contextmanager
def _server(answer):
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), _Recorder)
    srv.requests, srv.answer = [], answer
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    try:
        yield srv, f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()


@pytest.fixture
def no_proxy(monkeypatch):
    """Local servers are reached directly whatever the container's proxy settings."""
    for var in ("http_proxy", "HTTP_PROXY", "https_proxy", "HTTPS_PROXY", "all_proxy", "ALL_PROXY"):
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("no_proxy", "*")
    monkeypatch.setenv("NO_PROXY", "*")


@pytest.mark.parametrize("status", [302, 307])
def test_h3_redirect_refused(debug_log, no_proxy, status):
    """H3 (FR-02): a 3xx is a failure; the redirect target receives no request."""
    body = b'{"max_context_length": 4096}'
    with _server((200, {"Content-Type": "application/json"}, body)) as (second, second_url):
        with _server((status, {"Location": f"{second_url}/v1/models/m"}, b"")) as (first, first_url):
            value = P.query_models_api_context_window(f"{first_url}/v1", _E3_KEY, "m")
    assert value is None
    assert first.requests == [("/v1/models/m", f"Bearer {_E3_KEY}")]
    assert second.requests == []
    (warning,) = [r.getMessage() for r in debug_log.records if r.levelname == "WARNING"]
    assert warning == f"live context window query failed for m: HTTPError (HTTP {status})"
    _assert_no_leak(debug_log.records, _E3_KEY)


def test_h7_literal_key_bearer_and_no_key_at_debug(debug_log, no_proxy):
    """H7 (FR-05, audit R4, R6): a literal key has no secret; the bearer is the client key; no record holds it."""
    key = "sk-literal-h7-do-not-leak-5512"
    with _server((200, {"Content-Type": "application/json"}, b'{"max_context_length": 65536}')) as (srv, url):
        prov = P.make_provider("local", {"kind": "openai_compatible", "base_url": f"{url}/v1", "api_key": key})
        assert prov._secret == ""  # a literal key is not a secret
        assert prov.live_context_window("m") == 65536
    assert srv.requests == [("/v1/models/m", f"Bearer {key}")]
    assert any(r.levelname == "DEBUG" for r in debug_log.records)
    for r in debug_log.records:
        assert key not in r.getMessage()


def test_h8_legacy_path_label(orch, engine_log, monkeypatch):
    """H8 (FR-05, audit E2): the legacy path (no live_query) is labelled the oMLX admin query."""
    monkeypatch.setattr(orch, "_query_omlx_context_window", lambda m, u: 1000)
    assert orch.resolve_context_window("m", {"omlx": {"base_url": "http://x/v1"}}) == 1000
    assert ("INFO", "context window: 1000 (tier 1: live oMLX admin query)") in _lines(engine_log)
