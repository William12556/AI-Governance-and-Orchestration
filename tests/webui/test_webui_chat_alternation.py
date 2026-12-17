"""
Tests of change-16b7d8f8 (prompt-16b7d8f8 T1 to T8; live check LC4-02): a
NO_REPLY assistant message in the request between a tool result and an
operator message that follows it directly.
"""

from __future__ import annotations

import copy

from chat import context


def _m(role: str, content: str, n: int, **kw) -> dict:
    return {"type": "message", "role": role, "content": content,
            "time": f"2026-12-17T10:0{n}:00+00:00", **kw}


def _call(n: int, *ids: str) -> dict:
    return _m("assistant", "", n, tool_calls=[{"id": i, "name": "work_status", "arguments": {}} for i in ids])


def _result(n: int, call_id: str, content: str = "status") -> dict:
    return _m("tool", content, n, tool_call_id=call_id, name="work_status")


def _error(n: int) -> dict:
    return {"type": "error", "message": "ProviderError: 503", "time": f"2026-12-17T10:0{n}:00+00:00"}


def _no_reply() -> dict:
    return {"role": "assistant", "content": context.NO_REPLY}


def _roles(messages: list[dict]) -> list[str]:
    return [m["role"] for m in messages]


def _failed_round() -> list[dict]:
    """user, assistant tool call, its result, error event, user (issue-16b7d8f8 test_data)."""
    return [_m("user", "Q.", 0), _call(1, "c1"), _result(2, "c1"), _error(3), _m("user", "Next.", 4)]


def mistral_alternation(messages: list[dict]) -> bool:
    """
    The alternation rule of the Mistral-family chat templates: system
    messages, role tool messages and assistant messages with tool_calls are
    left out; the remaining messages must alternate user and assistant,
    starting with user.
    """
    rest = [m["role"] for m in messages
            if m["role"] not in ("system", "tool") and not (m["role"] == "assistant" and m.get("tool_calls"))]
    return all(role == ("user" if i % 2 == 0 else "assistant") for i, role in enumerate(rest))


def test_t1_placeholder_after_unanswered_tool_round():
    """T1 (FR-01): NO_REPLY between the tool result and the operator message; events unchanged."""
    events = _failed_round()
    before = copy.deepcopy(events)
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert _roles(messages) == ["system", "user", "assistant", "tool", "assistant", "user"]
    assert messages[2].get("tool_calls")
    assert messages[4] == _no_reply()
    assert events == before


def test_t1_placeholder_event():
    """FR-01: the placeholder event carries the marker and the time of the tool event before it."""
    history = [(e, context.to_openai(e)) for e in _failed_round() if context.to_openai(e)]
    out = context._answered(history)
    event, message = out[3]
    assert message == _no_reply()
    assert event[context.NO_REPLY_MARK] is True
    assert event["role"] == "assistant" and event["time"] == "2026-12-17T10:02:00+00:00"
    assert len(out) == len(history) + 1


def test_t2_placeholder_after_missing_result():
    """T2 (FR-01): a call without a stored result: MISSING_RESULT, then NO_REPLY."""
    events = [_m("user", "Q.", 0), _call(1, "c1"), _m("user", "Next.", 2)]
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert _roles(messages) == ["system", "user", "assistant", "tool", "assistant", "user"]
    assert messages[3]["content"] == context.MISSING_RESULT
    assert messages[4] == _no_reply()


def test_t3_complete_tool_round_no_placeholder():
    """T3 (FR-01): a tool round with its answer gets no NO_REPLY."""
    events = [_m("user", "Q.", 0), _call(1, "c1"), _result(2, "c1"), _m("assistant", "Answer.", 3),
              _m("user", "Next.", 4)]
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert _roles(messages) == ["system", "user", "assistant", "tool", "assistant", "user"]
    assert _no_reply() not in messages


def test_t4_round_in_progress_no_placeholder():
    """T4 (FR-01): a last tool message (round in progress) gets no NO_REPLY."""
    events = [_m("user", "Q.", 0), _call(1, "c1"), _result(2, "c1")]
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert messages[-1]["role"] == "tool"
    assert _no_reply() not in messages


def test_t5_one_placeholder_before_merged_operator_messages():
    """T5 (FR-01, change-0ba10345 FR-04): one NO_REPLY, then one merged operator message."""
    events = [_m("user", "Q.", 0), _call(1, "c1"), _result(2, "c1"), _m("user", "A", 3), _error(4),
              _m("user", "B", 5)]
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert _roles(messages) == ["system", "user", "assistant", "tool", "assistant", "user"]
    assert messages[4] == _no_reply()
    assert messages[5] == {"role": "user", "content": "A\n\nB"}


def test_t6_result_without_call_no_placeholder():
    """T6 (FR-01, change-fba779c0): a result without its call is left out; no NO_REPLY; merge."""
    events = [_m("user", "Q.", 0), _result(1, "c1"), _m("user", "Next.", 2)]
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert messages[1:] == [{"role": "user", "content": "Q.\n\nNext."}]


def test_two_results_one_placeholder():
    """Edge case (FR-01): two results of one assistant message: one NO_REPLY after the second."""
    events = [_m("user", "Q.", 0), _call(1, "c1", "c2"), _result(2, "c1"), _result(3, "c2"),
              _m("user", "Next.", 4)]
    messages = context.build(None, "B", events, 10 ** 6)["messages"]
    assert _roles(messages) == ["system", "user", "assistant", "tool", "tool", "assistant", "user"]
    assert messages.count(_no_reply()) == 1


def test_t7_placeholder_summarised_with_its_round():
    """T7 (FR-02): the cut passes the placeholder, which gives no summary line."""
    long = "y" * 400
    events = _failed_round()
    events[2] = _result(2, "c1", "Status. " + "r" * 3000)
    events += [_m("assistant", "Answer. " + long, 5), _m("user", "Last. " + long, 6)]
    built = context.build(None, "B", events, 1000)
    messages = built["messages"]
    assert built["summarised"] >= 4
    assert _no_reply() not in messages
    summary = messages[1]["content"]
    assert summary.startswith("Earlier messages of this session")
    assert context.NO_REPLY not in summary
    called = set()
    for m in messages:
        if m["role"] == "assistant":
            called |= {c["id"] for c in m.get("tool_calls") or []}
        if m["role"] == "tool":
            assert m["tool_call_id"] in called
    assert messages[-1] == {"role": "user", "content": "Last. " + long}


def test_t8_mistral_alternation_rule(monkeypatch):
    """T8 (FR-01): the solax-modbus sequence passes the Mistral rule only with the placeholder."""
    events = _failed_round()
    assert mistral_alternation(context.build(None, "B", events, 10 ** 6)["messages"])
    monkeypatch.setattr(context, "_answered", lambda history: history)
    assert not mistral_alternation(context.build(None, "B", events, 10 ** 6)["messages"])
