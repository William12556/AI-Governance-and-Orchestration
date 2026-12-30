"""Original content of a list reply in the planner chat (change-c174aa0a FR-01, FR-04, FR-05;
prompt-c174aa0a C6 to C8, C10, C11).

No network and no model: the provider is a stub. The first request of the
planner profile through the route (C11) is asserted in
test_webui_chat_routes.test_t9_message_reply_with_tool_round.
"""

from __future__ import annotations

import asyncio
import copy
import json

import pytest

from chat_support import CONFIG, OTHER_MODEL, PLANNER_MODEL, StubProvider, factory_for, text_reply, tool_reply
from webui_support import REPO

import fixture_project as fx
from fixture_project import B
from chat import context, profiles, runner
from manifest import load_manifest, locate_manifest
from providers import SAMPLING_KEYS, StreamEvent

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
TWO_PROVIDERS = CONFIG.replace("webui:\n", """\
  second:
    kind: omlx
    base_url: "http://127.0.0.1:9/v1"
webui:
""", 1)
TARGET = {"provider": "local", "model": PLANNER_MODEL}
SAME, OTHER, SECOND = f"local/{PLANNER_MODEL}", f"local/{OTHER_MODEL}", f"second/{PLANNER_MODEL}"


def _native(thinking: str, text: str | None = None) -> list[dict]:
    out: list[dict] = [{"type": "thinking", "thinking": [{"type": "text", "text": thinking}]}]
    return out + ([{"type": "text", "text": text}] if text is not None else [])


def _with(events: list[StreamEvent], native, *, text: str = "", reasoning: str = "") -> list[StreamEvent]:
    """A scripted reply whose done event carries native, with text and reasoning deltas before it."""
    events[-1].native = native
    extra = [StreamEvent("reasoning", reasoning)] if reasoning else []
    return extra + ([StreamEvent("text", text)] if text else []) + events


ROUND = _native("Look at B.", "I will look.")
ANSWER = _native("B is fine.", "B stands at implement.")


def _script() -> list:
    return [_with(tool_reply("work_status", {"uuid": B}), copy.deepcopy(ROUND), text="I will look.",
                  reasoning="Look at B."),
            _with(text_reply("B stands at implement.", reasoning="B is fine."), copy.deepcopy(ANSWER))]


@pytest.fixture
def root(tmp_path):
    r = fx.build(tmp_path / "proj", MANIFEST)
    (r / "ai" / "config.yaml").write_text(TWO_PROVIDERS)
    return r


def _chat(root, provider, questions, after=None):
    """Send (text, model key[, profile]) in turn to the Project session; (service, stored events, result of after)."""
    async def go():
        svc = runner.ChatService(root, lambda t, d: None)
        svc.providers.factory = factory_for(provider)
        svc.window_query = lambda m, u: None
        for text, model, *profile in questions:
            await svc.start("project", text, model, *profile)
            while svc.running:
                await asyncio.sleep(0.01)
        result = await after(svc) if after else None
        await svc.close()
        return svc, result

    svc, result = asyncio.run(go())
    return svc, svc.store.read_events("project")[0], result


def _assistants(call: dict) -> list[dict]:
    return [m for m in call["messages"] if m["role"] == "assistant"]


# --- C6 (FR-04) ---

def test_c6_native_is_stored_and_sent_to_the_same_model(root):
    provider = StubProvider(script=_script())

    async def use(svc):
        return [await svc.context_use("project", key) for key in (SAME, OTHER)]

    _, events, (same, other) = _chat(root, provider, [("Where is B?", SAME), ("And now?", SAME)], use)
    first, second, third = provider.calls
    assert _assistants(first) == []
    sent = _assistants(second)
    assert [m["content"] for m in sent] == [ROUND]
    assert sent[0]["tool_calls"] == [{"id": "call00001", "type": "function", "function": {
        "name": "work_status", "arguments": json.dumps({"uuid": B})}}]
    assert _assistants(third) == [sent[0], {"role": "assistant", "content": ANSWER}]

    stored = [e for e in events if e.get("role") == "assistant"]
    assert [(e["content"], e["reasoning"], e.get("native")) for e in stored] == [
        ("I will look.", "Look at B.", ROUND), ("B stands at implement.", "B is fine.", ANSWER),
        ("done", None, None)]
    assert "native" not in stored[2]
    assert list(stored[0])[:8] == ["type", "role", "content", "reasoning", "stats", "model", "profile", "native"]
    # the context indicator counts what the next request to that model holds: 'Look at B.' and 'B is fine.'
    assert same["estimate"] - other["estimate"] == 5


def test_c6_provider_without_the_attribute(root):
    """A done event without native works and stores no key."""
    class Old(StubProvider):
        async def stream(self, *args, **kwargs):
            async for event in super().stream(*args, **kwargs):
                del event.__dict__["native"]
                if event.kind == "done":
                    class Done:
                        kind, stats = "done", event.stats
                    event = Done()
                yield event

    _, events, _ = _chat(root, Old(script=[text_reply("Hello.")]), [("Hi", SAME)])
    assert events[-1]["content"] == "Hello." and "native" not in events[-1]


# --- C7 (FR-04) ---

def test_c7_another_model_or_provider_gets_the_text(root):
    provider = StubProvider(script=_script())
    _chat(root, provider, [("Where is B?", SAME), ("Q2", OTHER), ("Q3", SECOND), ("Q4", SAME)])
    text = ["I will look.", "B stands at implement."]
    assert [c["model"] for c in provider.calls[2:]] == [OTHER_MODEL, PLANNER_MODEL, PLANNER_MODEL]
    assert [m["content"] for m in _assistants(provider.calls[2])] == text
    assert [m["content"] for m in _assistants(provider.calls[3])] == text + ["done"]
    assert [m["content"] for m in _assistants(provider.calls[4])] == [ROUND, ANSWER, "done", "done"]
    assert all(_assistants(c)[0]["tool_calls"] for c in provider.calls[2:])


# --- C8 (FR-04) ---

def _event(content="Text.", **keys) -> dict:
    return {"type": "message", "role": "assistant", "content": content, "model": dict(TARGET), "time": "t", **keys}


@pytest.mark.parametrize("keys", [{}, {"native": "Text."}, {"native": {"type": "text", "text": "Text."}},
                                  {"native": []}, {"native": [{"type": "text", "text": "Text."}, "x"]},
                                  {"native": ANSWER, "model": None}],
                         ids=["none", "string", "dict", "empty", "with-string", "no-model"])
def test_c8_text_is_sent_without_usable_native(keys):
    event = _event(**keys)
    before = copy.deepcopy(event)
    assert context.to_openai(event, TARGET) == {"role": "assistant", "content": "Text."}
    assert event == before


def test_c8_native_needs_a_target():
    event = _event(native=ANSWER)
    assert context.to_openai(event) == {"role": "assistant", "content": "Text."}
    assert context.to_openai(event, TARGET) == {"role": "assistant", "content": ANSWER}
    assert context.build(None, "B", [event], 10 ** 6)["messages"][-1]["content"] == "Text."


def test_c8_thinking_only_reply(root):
    """Without a tool call: the error event as before and NO_REPLY in the next request."""
    native = _native("Hm.")
    done = text_reply("")[-1:]
    provider = StubProvider(script=[_with(done, native, reasoning="Hm.")])
    _, events, _ = _chat(root, provider, [("Q", SAME), ("Again", SAME)])
    assert events[1]["content"] == "" and events[1]["native"] == native
    assert events[2]["type"] == "error" and events[2]["text"] == runner.NO_ANSWER_EMPTY
    assert _assistants(provider.calls[1]) == [{"role": "assistant", "content": context.NO_REPLY}]


def test_c8_thinking_only_with_tool_call(root):
    native = _native("Look.")
    provider = StubProvider(script=[_with(tool_reply("work_status", {"uuid": B}), native, reasoning="Look.")])
    _chat(root, provider, [("Q", SAME)])
    [message] = _assistants(provider.calls[1])
    assert message["content"] == native and message["tool_calls"][0]["id"] == "call00001"


# --- C10 (FR-05) ---

def test_c10_estimate_counts_text_and_thinking():
    native = _native("t" * 400, "x" * 81)
    assert context.estimate_tokens([{"role": "assistant", "content": native}]) == 121  # 481 / 4, rounded up
    # rounded once over all messages, as for strings
    assert context.estimate_tokens([{"content": "a" * 5}, {"content": [{"type": "text", "text": "b" * 4}]},
                                    {"content": None}]) == 3
    assert context.estimate_tokens([{"content": "a" * 5}, {"content": "b" * 4}]) == 3


def test_c10_build_summarises_because_of_the_thinking():
    events = [{"type": "message", "role": "user", "content": "First.", "time": "t0"},
              _event("Answer.", native=_native("t" * 4000, "Answer.")),
              {"type": "message", "role": "user", "content": "Last.", "time": "t1"}]
    built = context.build(None, "B", events, 1000, target=TARGET)
    assert built["summarised"] == 2 and built["estimate"] < 800
    assert built["messages"][1]["content"].splitlines()[1:] == ["user t0: First.", "assistant t: Answer."]
    assert context.build(None, "B", events, 1000)["summarised"] == 0


# --- C11 (FR-01) ---

def test_c11_planner_profile_sends_no_sampling_value(root):
    profile = profiles.planner_profile(MANIFEST)
    assert profile.sampling == {} and not set(profile.sampling) & set(SAMPLING_KEYS)
    (root / "ai" / "chat").mkdir(parents=True, exist_ok=True)
    (root / "ai" / "chat" / "profiles.yaml").write_text(
        "profiles:\n  - name: Warm\n    prompt: Be brief.\n    sampling: {temperature: 0.7}\n")
    provider = StubProvider()
    _chat(root, provider, [("Q", SAME, profile.name), ("Q", SAME, "Warm")])
    assert [c["sampling"] for c in provider.calls] == [None, {"temperature": 0.7}]
