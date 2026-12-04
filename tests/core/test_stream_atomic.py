"""providers.stream() and atomic.write_atomic (change-e534ddb0; prompt-e534ddb0 T1, T2, T5).

No network: the OpenAI client is a stub yielding recorded chunks.
"""

from __future__ import annotations

import asyncio
import os
import stat
from types import SimpleNamespace

import pytest

import atomic
import providers as P

KEY = "sk-secret-0123456789abcdef"


# --- stubs ---

def _chunk(content=None, reasoning=None, tool_calls=None, finish=None, usage=None, choices=True):
    if not choices:
        return SimpleNamespace(choices=[], usage=usage)
    delta = SimpleNamespace(content=content, tool_calls=tool_calls)
    if reasoning is not None:
        delta.reasoning_content = reasoning
    return SimpleNamespace(choices=[SimpleNamespace(delta=delta, finish_reason=finish)], usage=usage)


def _tc(index, id=None, name=None, arguments=None):
    return SimpleNamespace(index=index, id=id, function=SimpleNamespace(name=name, arguments=arguments))


class _Stream:
    def __init__(self, chunks, error=None):
        self.chunks, self.error = chunks, error

    def __aiter__(self):
        return self._gen()

    async def _gen(self):
        for c in self.chunks:
            yield c
        if self.error:
            raise self.error


class _Client:
    def __init__(self, chunks=(), error=None, create_error=None):
        self.calls = []
        self._chunks, self._error, self._create_error = list(chunks), error, create_error
        self.chat = SimpleNamespace(completions=SimpleNamespace(create=self._create))

    async def _create(self, **kwargs):
        self.calls.append(kwargs)
        if self._create_error:
            raise self._create_error
        return _Stream(self._chunks, self._error)


RECORDED = [
    _chunk(reasoning="Think "),
    _chunk(reasoning="first."),
    _chunk(content="Hello"),
    _chunk(content=" world"),
    _chunk(tool_calls=[_tc(0, id="call_ABC12", name="read_file", arguments='{"pa')]),
    _chunk(tool_calls=[_tc(0, arguments='th": "src/')]),
    _chunk(tool_calls=[_tc(0, arguments='a.py"}')], finish="tool_calls"),
    _chunk(choices=False, usage=SimpleNamespace(prompt_tokens=120, completion_tokens=30)),
]


def _collect(provider, *args, **kwargs):
    async def go():
        return [e async for e in provider.stream(*args, **kwargs)]
    return asyncio.run(go())


# --- T1 ---

def test_t1_stream_events_in_order():
    """FR-01: deltas in order, one assembled tool call, done with finish_reason, usage and stats."""
    client = _Client(RECORDED)
    provider = P.OpenAICompatProvider(kind="omlx", client=client)
    events = _collect(provider, "m", [{"role": "user", "content": "x"}], [{"type": "function"}],
                      sampling={"temperature": 0.3, "top_p": 0.9, "nope": 1, "max_tokens": 50})
    assert [(e.kind, e.text) for e in events[:4]] == [
        ("reasoning", "Think "), ("reasoning", "first."), ("text", "Hello"), ("text", " world")]
    calls = [e for e in events if e.kind == "tool_call"]
    assert len(calls) == 1
    assert calls[0].tool_call == P.ToolCall(id="call_ABC12", name="read_file", arguments={"path": "src/a.py"})
    done = events[-1]
    assert done.kind == "done" and events.index(calls[0]) == len(events) - 2
    assert done.finish_reason == "tool_calls"
    assert done.usage == {"input_tokens": 120, "output_tokens": 30}
    assert done.stats["prompt_tokens"] == 120 and done.stats["completion_tokens"] == 30
    assert done.stats["duration_s"] >= 0 and "tokens_per_s" in done.stats
    sent = client.calls[0]
    assert sent["stream"] is True and sent["stream_options"] == {"include_usage": True}
    assert sent["temperature"] == 0.3 and sent["top_p"] == 0.9 and sent["max_tokens"] == 50
    assert "nope" not in sent


def test_t1_tool_call_without_id_gets_generated_id_and_finish_defaults():
    chunks = [_chunk(tool_calls=[_tc(0, name="list_dir", arguments="{}")]),
              _chunk(tool_calls=[_tc(1, name="read_file", arguments="{bad")])]
    events = _collect(P.OpenAICompatProvider(client=_Client(chunks)), "m", [], None)
    calls = [e.tool_call for e in events if e.kind == "tool_call"]
    assert [c.name for c in calls] == ["list_dir", "read_file"]
    assert all(len(c.id) == 9 and c.id.isalnum() for c in calls)
    assert calls[1].arguments == {}
    assert events[-1].finish_reason == "tool_calls" and events[-1].usage is None


def test_t1_text_only_stream_finishes_stop_and_complete_unchanged():
    """complete() still requests stream False (FR-01: complete() unchanged)."""
    events = _collect(P.OpenAICompatProvider(client=_Client([_chunk(content="ok")])), "m", [], None)
    assert [e.kind for e in events] == ["text", "done"] and events[-1].finish_reason == "stop"

    seen = {}

    async def create(**kwargs):
        seen.update(kwargs)
        message = SimpleNamespace(content="done", tool_calls=None)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason="stop")], usage=None)

    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    result = asyncio.run(P.OpenAICompatProvider(client=client).complete("m", [], None))
    assert result.text == "done" and seen["stream"] is False and "stream_options" not in seen


# --- T2 ---

@pytest.mark.parametrize("where", ["create", "iteration"])
def test_t2_stream_error_is_redacted(where):
    """NFR-02: the provider's key never appears in the ProviderError."""
    error = RuntimeError(f"401 unauthorised for key {KEY}")
    client = _Client([_chunk(content="a")], error=error) if where == "iteration" else _Client(create_error=error)
    provider = P.OpenAICompatProvider(client=client, secret=KEY)
    with pytest.raises(P.ProviderError) as info:
        _collect(provider, "m", [], None)
    assert KEY not in str(info.value) and P.REDACTED in str(info.value)
    assert info.value.__cause__ is None and info.value.__context__ is None  # unchained


def test_t2_anthropic_stream_not_supported():
    provider = P.AnthropicProvider(client=SimpleNamespace())
    with pytest.raises(P.ProviderError, match="streaming is not supported for kind anthropic"):
        provider.stream("m", [], None)


# --- T5 ---

def test_t5_write_atomic_new_file(tmp_path):
    target = tmp_path / "index.json"
    atomic.write_atomic(target, '{"a": 1}\n')
    assert target.read_text() == '{"a": 1}\n'
    umask = os.umask(0)
    os.umask(umask)
    assert stat.S_IMODE(target.stat().st_mode) == 0o666 & ~umask
    atomic.write_atomic(target, b"bytes")
    assert target.read_bytes() == b"bytes"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["index.json"]


def test_t5_write_atomic_keeps_mode(tmp_path):
    target = tmp_path / "x.txt"
    target.write_text("old")
    os.chmod(target, 0o640)
    atomic.write_atomic(target, "new")
    assert target.read_text() == "new"
    assert stat.S_IMODE(target.stat().st_mode) == 0o640


def test_t5_write_atomic_failure_leaves_no_temporary_file(tmp_path, monkeypatch):
    target = tmp_path / "x.txt"
    target.write_text("old")

    def boom(src, dst):
        raise OSError("replace failed")

    monkeypatch.setattr(atomic.os, "replace", boom)
    with pytest.raises(OSError, match="replace failed"):
        atomic.write_atomic(target, "new")
    assert target.read_text() == "old"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["x.txt"]
