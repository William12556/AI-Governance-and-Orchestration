"""
Tests of change-16b7d8f8 (prompt-16b7d8f8 T1 to T8; live check LC4-02): a
NO_REPLY assistant message in the request between a tool result and an
operator message that follows it directly.

change-c618f79d (prompt-c618f79d R1 to R7; audit-16b7d8f8 F-01, F-02, O-07):
the summarisation cut stops only on an operator message (FR-01); two
unanswered rounds and _merged on a tool round (FR-02).
"""

from __future__ import annotations

import copy
import random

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


# --- change-c618f79d (prompt-c618f79d R1 to R7) ---

LONG = "x" * 2000


def _first_counted(messages: list[dict]) -> dict:
    """The first non-system message of a request."""
    return next(m for m in messages if m["role"] != "system")


def _calls_precede_results(messages: list[dict]) -> bool:
    """Every tool message follows, through tool messages only, the assistant message with its call."""
    ids: set[str] = set()
    for m in messages:
        if m["role"] == "tool":
            if m["tool_call_id"] not in ids:
                return False
        elif m["role"] == "assistant" and m.get("tool_calls"):
            ids = {c["id"] for c in m["tool_calls"]}
        else:
            ids = set()
    return True


def _p1(result: str = "status") -> list[dict]:
    """audit-16b7d8f8 P1: user of 2,000 characters, assistant tool call, result, error, user."""
    return [_m("user", LONG, 0), _call(1, "c1"), _result(2, "c1", result), _error(3), _m("user", "Next.", 4)]


def test_r1_unanswered_round_cut_starts_with_operator_message():
    """
    R1 (FR-01, F-01): P1 at window 600, and P1 with a 600-character result
    (audit §6.1 'P1, larger result', the probe that is cut at 700) at windows
    600 and 700: the request continues with the operator message.
    """
    for result, window in (("status", 600), ("r" * 600, 600), ("r" * 600, 700)):
        built = context.build(None, "B", _p1(result), window)
        messages = built["messages"]
        assert built["summarised"] > 0
        assert _first_counted(messages) == {"role": "user", "content": "Next."}
        assert mistral_alternation(messages)
        assert _calls_precede_results(messages)


def test_r2_retry_merged_into_last_operator_message():
    """R2 (FR-01, F-01): P1, error, retry at window 600: as R1, the retry merged into the last operator message."""
    events = _p1() + [_error(5), _m("user", "Again, please answer.", 6)]
    built = context.build(None, "B", events, 600)
    messages = built["messages"]
    assert built["summarised"] > 0
    assert _first_counted(messages) == {"role": "user", "content": "Next.\n\nAgain, please answer."}
    assert messages[-1] == _first_counted(messages)
    assert mistral_alternation(messages)


def test_r3_plain_answer_not_first_after_cut():
    """R3 (FR-01, O-07): audit P2 (user, assistant, user) at window 600."""
    events = [_m("user", LONG, 0), _m("assistant", "Answer.", 1), _m("user", "Next.", 2)]
    built = context.build(None, "B", events, 600)
    messages = built["messages"]
    assert built["summarised"] > 0
    assert _first_counted(messages)["role"] == "user"
    assert mistral_alternation(messages)


def test_r4_answered_round_not_first_after_cut():
    """R4 (FR-01, O-07): audit P3 (user, assistant tool call, tool, assistant, user) at window 600."""
    events = [_m("user", LONG, 0), _call(1, "c1"), _result(2, "c1"), _m("assistant", "Answer.", 3),
              _m("user", "Next.", 4)]
    built = context.build(None, "B", events, 600)
    messages = built["messages"]
    assert built["summarised"] > 0
    assert _first_counted(messages)["role"] == "user"
    assert mistral_alternation(messages)
    assert _calls_precede_results(messages)


def test_r5_two_unanswered_rounds_two_placeholders():
    """R5 (FR-02, audit A9): two unanswered rounds: two NO_REPLY messages, each before an operator message."""
    events = [_m("user", "Q.", 0), _call(1, "c1"), _result(2, "c1"), _error(3), _m("user", "Again.", 4),
              _call(5, "c2"), _result(6, "c2"), _error(7), _m("user", "Once more.", 8)]
    built = context.build(None, "B", events, 10 ** 6)
    messages = built["messages"]
    assert built["summarised"] == 0
    places = [i for i, m in enumerate(messages) if m == _no_reply()]
    assert len(places) == 2
    assert all(messages[i + 1]["role"] == "user" for i in places)
    assert mistral_alternation(messages)


def test_r6_merged_keeps_operator_messages_apart_across_tool_round():
    """R6 (FR-02, audit A7): _merged on user, assistant (tool call), tool, user returns four entries."""
    events = [_m("user", "Q.", 0), _call(1, "c1"), _result(2, "c1"), _m("user", "Next.", 3)]
    history = [(e, context.to_openai(e)) for e in events]
    out = context._merged(history)
    assert len(out) == 4
    assert [m["role"] for _, m in out] == ["user", "assistant", "tool", "user"]
    assert out[0][1] == {"role": "user", "content": "Q."}
    assert out[3][1] == {"role": "user", "content": "Next."}


def _session(rng: random.Random) -> list[dict]:
    """
    A random session of exchanges: one or two operator messages (an error
    event between them is a retry), then a reply of zero to two tool rounds
    (the last of which may be unanswered: results missing, or no answer
    after them) and an optional answer, and an optional error event.
    """
    events: list[dict] = []
    n = 0
    ids = 0

    def text(prefix: str) -> str:
        return f"{prefix} {n}. " + "t" * rng.randint(0, 1500)

    for exchange in range(rng.randint(1, 6)):
        for k in range(rng.randint(1, 2)):
            if k:
                events.append(_error(n))
            events.append(_m("user", text("Operator"), n))
            n += 1
        if exchange == 0 or rng.random() < 0.85:
            rounds = rng.randint(0, 2)
            unanswered = False
            for r in range(rounds):
                calls = [f"c{ids + j}" for j in range(rng.randint(1, 2))]
                ids += len(calls)
                events.append(_call(n, *calls))
                n += 1
                last = r == rounds - 1
                unanswered = last and rng.random() < 0.5
                for call in calls:
                    if unanswered and rng.random() < 0.4:
                        continue  # a result that was never recorded
                    events.append(_result(n, call, text("Result")))
                    n += 1
            if not unanswered and rng.random() < 0.9:
                events.append(_m("assistant", text("Answer"), n))
                n += 1
            if rng.random() < 0.3:
                events.append(_error(n))
    return events


def test_r7_property_cut_starts_with_operator_message():
    """R7 (FR-01): seeded sessions at windows 400, 800, 1,600 and 100,000."""
    rng = random.Random(16)
    cuts = 0
    for _ in range(500):
        events = _session(rng)
        before = copy.deepcopy(events)
        last = [e for e in events if e.get("type") == "message" and e["role"] == "user"][-1]["content"]
        for window in (400, 800, 1600, 100000):
            built = context.build(None, "B", events, window)
            messages = built["messages"]
            cuts += built["summarised"] > 0
            assert _first_counted(messages)["role"] == "user", (window, events)
            assert mistral_alternation(messages), (window, events)
            assert _calls_precede_results(messages), (window, events)
            assert any(m["role"] == "user" and m["content"].endswith(last) for m in messages), (window, events)
        assert events == before
    assert cuts > 0
