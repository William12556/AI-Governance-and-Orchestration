"""Message content as a list of chunks (change-c174aa0a FR-02, FR-03; prompt-c174aa0a C1 to C5).

No network: the OpenAI client is a stub yielding recorded chunks. The chunk
forms are those of issue-c174aa0a, analysis.technical_notes (1).
"""

from __future__ import annotations

import asyncio
import copy
import json
import logging
from types import SimpleNamespace

import pytest

import providers as P
from test_stream_atomic import RECORDED, _chunk, _Client, _tc

SECRET = "private words of the operator"


def _text(text, **keys):
    return {"type": "text", "text": text, **keys}


def _thinking(*texts, **keys):
    return {"type": "thinking", "thinking": [_text(t) for t in texts], **keys}


def _stream(contents, usage=True, extra=()):
    chunks = [_chunk(content=c) for c in contents] + list(extra)
    if usage:
        chunks.append(_chunk(choices=False, usage=SimpleNamespace(prompt_tokens=12, completion_tokens=3)))

    async def go():
        provider = P.OpenAICompatProvider(kind="openai_compatible", client=_Client(chunks))
        return [e async for e in provider.stream("m", [], None)]
    return asyncio.run(go())


def _normalise(content, tool_calls=None, **fields):
    message = SimpleNamespace(content=content, tool_calls=tool_calls, **fields)
    return P.OpenAICompatProvider.normalise(
        SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=None)], usage=None))


def _deltas(events):
    return [(e.kind, e.text) for e in events if e.kind in ("text", "reasoning")]


def _warnings(caplog):
    return [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]


class _Dumped:
    """A chunk object with model_dump, as the SDK's pydantic models have."""

    def __init__(self, **fields):
        self.__dict__.update(fields)

    def model_dump(self, mode="python"):
        assert mode == "json"
        return {k: [i.model_dump(mode=mode) for i in v] if isinstance(v, list) else v
                for k, v in vars(self).items()}


REPLY = [[_thinking("Check ")], [_thinking("the files.")],
         [_thinking(closed=True), _text("I will ")], "read ", "them."]
NATIVE = [_thinking("Check the files.", closed=True), _text("I will read them.")]


# --- C1 (FR-02, FR-03) ---

def test_c1_stream_of_thinking_and_text():
    events = _stream(REPLY)
    assert _deltas(events) == [("reasoning", "Check "), ("reasoning", "the files."),
                               ("text", "I will "), ("text", "read "), ("text", "them.")]
    assert all(type(e.text) is str for e in events)
    assert [e.kind for e in events][-1] == "done" and len(events) == 6
    assert events[-1].native == NATIVE
    assert all(e.native is None for e in events[:-1])
    assert json.loads(json.dumps(events[-1].native)) == NATIVE
    assert events[-1].usage == {"input_tokens": 12, "output_tokens": 3}


def test_c1_stream_with_tool_call_and_reasoning_content_first():
    """delta.reasoning_content comes before the content of the same delta; native only on done."""
    events = _stream([[_text("a")]], extra=[
        _chunk(content=[_thinking("t")], reasoning="r"),
        _chunk(tool_calls=[_tc(0, id="c1", name="read_file", arguments="{}")])])
    assert _deltas(events) == [("text", "a"), ("reasoning", "r"), ("reasoning", "t")]
    assert [e.kind for e in events][-2:] == ["tool_call", "done"]
    assert events[-2].native is None and events[-1].native == [_text("a"), _thinking("t")]


def test_c1_statistics_start_with_the_first_event(monkeypatch):
    """first_delta is set by a thinking chunk, not by an empty one."""
    clock = iter([0.0, 5.0, 10.0])  # start, first event, end
    monkeypatch.setattr(P, "time", SimpleNamespace(monotonic=lambda: next(clock)))
    events = _stream([[_thinking()], [_thinking("t")]])
    assert _deltas(events) == [("reasoning", "t")]
    assert events[-1].stats["duration_s"] == 10.0 and events[-1].stats["tokens_per_s"] == 0.6


# --- C2 (FR-02) ---

def test_c2_string_stream_is_unchanged():
    async def go():
        return [e async for e in P.OpenAICompatProvider(client=_Client(RECORDED)).stream("m", [], None)]
    events = asyncio.run(go())
    assert [(e.kind, e.text) for e in events] == [
        ("reasoning", "Think "), ("reasoning", "first."), ("text", "Hello"), ("text", " world"),
        ("tool_call", ""), ("done", "")]
    assert all(e.native is None for e in events)


def test_c2_string_reply_is_unchanged():
    c = _normalise("Hello <think>x</think>", reasoning_content="Because.")
    assert (c.text, c.reasoning_content, c.native) == ("Hello <think>x</think>", "Because.", None)
    for empty in (None, ""):
        c = _normalise(empty)
        assert (c.text, c.reasoning_content, c.native, c.tool_calls) == ("", None, None, [])
    assert P.Completion("t", [], "stop", None, None).native is None
    assert P.StreamEvent("done", "", None, "stop", None, None).native is None


# --- C3 (FR-02, FR-03) ---

def test_c3_reply_with_chunks_and_tool_call():
    call = SimpleNamespace(id="abcDEF123", function=SimpleNamespace(name="read_file", arguments='{"path": "a"}'))
    c = _normalise([_thinking("Check ", "it."), _text("I will "), "read."], [call], reasoning_content="not used")
    assert c.text == "I will read." and c.reasoning_content == "Check it."
    assert c.tool_calls == [P.ToolCall("abcDEF123", "read_file", {"path": "a"})]
    assert c.finish_reason == "tool_calls"
    assert c.native == [_thinking("Check ", "it."), _text("I will read.")]


@pytest.mark.parametrize("make", [lambda **f: SimpleNamespace(**f), lambda **f: _Dumped(**f)],
                         ids=["vars", "model_dump"])
def test_c3_chunks_as_objects(make):
    content = [make(type="thinking", thinking=[make(type="text", text="Check.")]), make(type="text", text="Yes.")]
    c = _normalise(content)
    assert (c.text, c.reasoning_content) == ("Yes.", "Check.")
    assert c.native == [_thinking("Check."), _text("Yes.")]
    assert _stream([content])[-1].native == c.native


def test_c3_thinking_as_string_and_skipped_items():
    c = _normalise([{"type": "thinking", "thinking": "Plain."}, _text("Yes.")], reasoning_content=None)
    assert (c.text, c.reasoning_content) == ("Yes.", "Plain.")
    assert c.native == [{"type": "thinking", "thinking": "Plain."}, _text("Yes.")]
    mixed = [{"type": "thinking", "thinking": ["a", _text("b"), {"type": "reference"}, 7, {"text": 8}]}]
    assert P.content_parts(mixed) == [("reasoning", "ab", mixed[0])]


def test_c3_message_reasoning_is_kept_without_thinking():
    assert _normalise([_text("Yes.")], reasoning_content="Because.").reasoning_content == "Because."


def test_c3_plain_text_tool_call():
    marker = '[TOOL_CALLS]read_file[ARGS]{"path": "a.py"}'
    c = _normalise([_thinking("Check."), _text(marker)])
    assert [(t.name, t.arguments) for t in c.tool_calls] == [("read_file", {"path": "a.py"})]
    assert c.native == [_thinking("Check."), _text(marker)]
    c = _normalise([_thinking(marker), _text("Done.")])
    assert c.tool_calls == [] and c.text == "Done." and c.reasoning_content == marker


# --- C4 (FR-02, FR-03) ---

def _both(content):
    """(text, native) of one content value, streamed and as a complete reply."""
    events = _stream([content])
    yield "".join(e.text for e in events if e.kind == "text"), events[-1].native
    c = _normalise(content)
    yield c.text, c.native


def test_c4_unknown_type_is_logged_once_and_kept(caplog):
    ref = {"type": "reference", "reference_ids": [1], "title": SECRET}
    content = [_text("a"), ref, _text("b"), ref, _text("c")]
    for text, native in _both(content):
        assert text == "abc" and native == content
        assert _warnings(caplog) == ["content chunk of type 'reference' is not shown"]
        caplog.clear()


def test_c4_warned_once_over_all_deltas(caplog):
    ref = {"type": "reference", "title": SECRET}
    events = _stream([[ref], [ref], [{"type": "image_url", "image_url": SECRET}], "x"])
    assert events[-1].native == [ref, ref, {"type": "image_url", "image_url": SECRET}, _text("x")]
    assert _warnings(caplog) == ["content chunk of type 'reference' is not shown",
                                 "content chunk of type 'image_url' is not shown"]


@pytest.mark.parametrize("content, name", [
    ({"type": "text", "text": SECRET}, "text"), ({"text": SECRET}, "dict"), (7, "int"),
    ((SECRET,), "tuple")])
def test_c4_content_of_another_python_type(caplog, content, name):
    for text, native in _both(content):
        assert text == "" and native is None
        assert _warnings(caplog) == [f"content chunk of type {name!r} is not shown"]
        caplog.clear()


def test_c4_long_type_is_cut(caplog):
    chunk = {"type": "x" * 41, "value": SECRET}
    for text, native in _both([chunk]):
        assert text == "" and native == [chunk]
        assert _warnings(caplog) == [f"content chunk of type {'x' * 40!r} is not shown"]
        caplog.clear()


@pytest.mark.parametrize("chunk, shown", [
    ({"type": "text", "text": "a", "extra": {SECRET}}, []),
    ({"type": "audio", "data": object()}, ["content chunk of type 'audio' is not shown"]),
    (7, ["content chunk of type 'int' is not shown"])], ids=["set", "object", "no-fields"])
def test_c4_content_that_json_cannot_write(caplog, chunk, shown):
    for text, native in _both([chunk, _text("b")]):
        assert text in ("ab", "b") and native is None
        assert _warnings(caplog) == shown + ["the original content of a reply is not kept: TypeError"]
        assert SECRET not in caplog.text
        caplog.clear()


def test_c4_chunks_without_a_value(caplog):
    content = [{"type": "text"}, {"type": "text", "text": 5}, {"type": "thinking"},
               {"type": "thinking", "thinking": 5}, _text("")]
    assert [(kind, text) for kind, text, _ in P.content_parts(content)] == [
        ("text", ""), ("text", ""), ("reasoning", ""), ("reasoning", ""), ("text", "")]
    assert _deltas(_stream([content])) == [] and _normalise(content).text == ""
    assert _warnings(caplog) == []


# --- FR-03 assembling ---

def test_native_joins_only_adjacent_chunks():
    ref = {"type": "reference", "reference_ids": [1]}
    contents = ["", [_thinking("a", n=1)], None, [_thinking("b", n=2), _text(""), _thinking("c")],
                [_text("d", k=1)], "e", [_text("", k=2)], [ref], [ref], [_text("f")], [_thinking("g")]]
    assert P.native_content(contents) == [
        _thinking("abc", n=2), _text("de", k=2), ref, ref, _text("f"), _thinking("g")]
    assert P.native_content(["a", None, "b"]) is None


@pytest.mark.parametrize("content", [[], [_text("")]], ids=["empty-list", "empty-text"])
def test_native_is_none_when_nothing_remains(caplog, content):
    """report-c174aa0a Q-01: an empty assembled list is no native content."""
    assert list(_both(content)) == [("", None), ("", None)]
    assert _warnings(caplog) == []


# --- C5 (FR-03) ---

def test_c5_received_chunks_are_not_modified():
    stream, reply = copy.deepcopy(REPLY), [c for part in REPLY[:3] for c in part]
    before = copy.deepcopy(reply)
    native = _stream(stream)[-1].native
    assert native == NATIVE and stream == REPLY
    c = _normalise(reply)
    assert c.native == [_thinking("Check the files.", closed=True), _text("I will ")] and reply == before
