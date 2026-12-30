"""
Request messages of a planner reply (design-7d400678 §8.2; change-e534ddb0).

A request is assembled, without a model call (NFR-06), as:

1. the profile's system prompt (none for System Default);
2. a second system message, the context block: governance model name and
   version, ai/context.md if present (first CONTEXT_MD_CHARS characters),
   and for a work-item session the item's current stage, next action,
   missing entries and document paths from services/items;
3. the session's messages.

Size: tokens are estimated as characters / 4. The window is the provider's
live value (oMLX settings.max_context_window, the Models API's
max_context_length), else context.model_context_windows[<model>], else
context.context_window from ai/config.yaml, else DEFAULT_WINDOW
(change-0ba10345, FR-03). When the estimate
exceeds LIMIT of the window, the oldest messages are replaced, oldest first,
by one line each ('<role> <time>: <first sentence>') in one system message;
the last user message and everything after it are never replaced. An
assistant message with tool calls is replaced together with its tool
results, so no tool result loses its call.

A tool call without a stored result (a reply interrupted between the call
and its result) is given a placeholder result, MISSING_RESULT, in the
request only; the session file is not changed (change-6f872f37,
audit-e534ddb0 O-03).

change-fba779c0 (FR-02): build() is given the visible events only. A tool
result whose call is not directly before it (its assistant message deleted)
is left out of the request, so no tool result is sent without its call.

change-b6ea5352 (FR-11): the offered tool schemas count in the estimate
(json.dumps of the schemas, characters / 4, rounded up); (FR-04)
context_window_source names the branch the window came from.

change-22173e83 (FR-03, FR-08): a proposal event is not sent (the model has
the tool result already stored with its call); an accepted or rejected
decision is sent as one system line ('Proposal p-.. accepted: <path>' or
'Proposal p-.. rejected: <reason>'); a superseded decision is not sent (it
is written during a tool round, between a call and its result). A session
linked to a work item gets that item's context block (runner.py).

change-b93e1a9b (FR-05): a decision is no longer sent as a system message.
The decision lines between two operator messages are put, one per line and
in order, at the start of the next operator message's content, followed by
a blank line. A decision after the last operator message goes to the start
of that message only when its time is before the message's; otherwise it
waits for the next operator message. A line the operator message already
starts with (the rejection message of reject) is not repeated.

change-6e97d1c0 (FR-09): review, assessment and approval events are not
sent as system messages either. An approval result is one line
('Approval of <stage> of <uuid>: approved' or '...: failed: <reason>',
reviews.context_line) placed like a decision line at the start of the next
operator message. A review event adds no line (the operator message that
requests the assessment names the review); an assessment adds none (the
model has its tool result).

change-81d5b289: the context block of a work-item session adds the engine
result of a run that names the item and the stages that need approval
(FR-05); when that run shipped and a stage without evidence needs approval,
the state folder's work-summary.txt and awaiting-approval.md, each at most
EVIDENCE_CHARS characters (FR-06); the approve.py commands of the Missing
lines are replaced by a pointer to Review and approve (FR-07 (a)). A
supersede event adds no line, and the review request message (origin
review) is sent as an operator message.

change-0ba10345: the window order is the engine's (FR-03): live value of any
provider kind, per-model entry, global context.context_window,
DEFAULT_WINDOW (providers.DEFAULT_CONTEXT_WINDOW). build() merges adjacent
operator messages of the request into one, contents joined by a blank line
(FR-04; chat templates that require alternating roles); the session file is
unchanged.

change-8e6618ed (FR-03): a merged entry keeps the events of all its
messages, first first; when it is summarised, each event gives its own
summary line, in order.

change-16b7d8f8 (FR-01, FR-02; live check LC4-02): a tool result followed
directly by an operator message (a reply that failed after its tool round)
is followed in the request by one assistant message, NO_REPLY, because
chat templates of the Mistral family check alternation without tool calls
and results. The placeholder is summarised together with its tool round
and gives no summary line. The session file is unchanged.

change-c618f79d (FR-01; audit-16b7d8f8 F-01, O-07): the summarisation cut
stops only on an operator message (role user, a merged entry included), so
a summarised request continues with an operator message and never with an
assistant message, a tool call or a NO_REPLY placeholder. The last operator
message and everything after it are still never replaced.

change-3a3db5d6 (FR-01): the text of the latest project summary (event
type summary) since the last operator message is put at the start of the
next operator message, after the decision and approval lines. An earlier
summary of that stretch, and a summary no operator message follows, is not
sent. A summary never gives a message of its own.

change-78bead3c (FR-02): a stored reply without text and tool calls is sent
as NO_REPLY; providers refuse an assistant message that holds neither.

change-c174aa0a (FR-04): a reply that came as a list of content chunks has
the key native in its event. build(target=...) sends native as the content of
that message when the event's provider and model are those of the request;
another provider or model gets the text. (FR-05) estimate_tokens counts the
text and the thinking of such a list.
"""

from __future__ import annotations

import datetime
import json
import re
from pathlib import Path
from typing import Any, Callable

import engine_control
import paths
import plainfiles
import stages
from providers import DEFAULT_CONTEXT_WINDOW, content_parts
from services import items as items_service

from chat import proposals, reviews

CONTEXT_MD_CHARS = 8000
DEFAULT_WINDOW = DEFAULT_CONTEXT_WINDOW  # change-0ba10345 (FR-03): the shared constant
LIMIT = 0.8
SUMMARY_CHARS = 200
EVIDENCE_CHARS = 8000  # change-81d5b289 (FR-06): per state folder file
EVIDENCE_FILES = ("work-summary.txt", "awaiting-approval.md")
APPROVE_POINTER = "(the operator approves with Review and approve in the GUI)"  # change-81d5b289 (FR-07 (a))
_APPROVE_HINTS = (re.compile(r"review and re-approve \(python ai/engine/src/approve\.py [0-9a-f]{8} \S+\)"),
                  re.compile(r"\(python ai/engine/src/approve\.py [0-9a-f]{8} \S+\)"))
MISSING_RESULT = "Error: no result was recorded for this tool call (the reply was interrupted)."
_SENTENCE = re.compile(r"(?<=[.!?])\s")
MERGED_EVENTS = "_merged_events"  # change-8e6618ed (FR-03): events of a merged history entry
NO_REPLY = "(no reply: the reply ended after its tool results)"  # change-16b7d8f8 (FR-01)
NO_REPLY_MARK = "_no_reply"  # change-16b7d8f8 (FR-02): marks the event of a NO_REPLY entry


# --- window ---

def _positive(value: Any) -> int | None:
    """value when it is a positive int (bool excluded), else None."""
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


def context_window(config: dict, model: str, kind: str | None,
                   live: Callable[[], int | None] | None) -> int:
    """
    The context window of model in the context_window_source order
    (change-0ba10345, FR-03); returns the window only.
    """
    return context_window_source(config, model, kind, live)[0]


def context_window_source(config: dict, model: str, kind: str | None,
                          live: Callable[[], int | None] | None) -> tuple[int, str]:
    """
    (window, source) of model (change-b6ea5352, FR-04; order change-0ba10345,
    FR-03): live() when it returns a positive int, source 'oMLX' for kind
    omlx and 'provider' otherwise; context.model_context_windows[model],
    source 'ai/config.yaml'; context.context_window when a positive int,
    source 'ai/config.yaml'; DEFAULT_WINDOW, source 'default'.
    """
    if live is not None:
        value = _positive(live())
        if value is not None:
            return value, "oMLX" if kind == "omlx" else "provider"
    ctx = config.get("context") if isinstance(config.get("context"), dict) else {}
    windows = ctx.get("model_context_windows")
    if isinstance(windows, dict):
        value = _positive(windows.get(model))
        if value is not None:
            return value, "ai/config.yaml"
    value = _positive(ctx.get("context_window"))
    if value is not None:
        return value, "ai/config.yaml"
    return DEFAULT_WINDOW, "default"


def estimate_tokens(messages: list[dict]) -> int:
    """
    Characters of content and tool calls / 4, rounded up. Of a content list
    the text and the thinking text count (change-c174aa0a, FR-05).
    """
    chars = 0
    for m in messages:
        chars += sum(len(text) for _, text, _ in content_parts(m.get("content")))
        if m.get("tool_calls"):
            chars += len(json.dumps(m["tool_calls"]))
    return -(-chars // 4)


def estimate_tool_tokens(tools: list[dict] | None) -> int:
    """json.dumps of the offered tool schemas / 4, rounded up; 0 without tools (change-b6ea5352, FR-11)."""
    if not tools:
        return 0
    return -(-len(json.dumps(tools)) // 4)


# --- context block ---

def _evidence(project_root: str | Path, manifest: Any, item: dict) -> dict[str, str | None] | None:
    """
    {name: text or None (absent)} of the state folder's EVIDENCE_FILES when
    the item's engine status is ship and its approvals hold a stage without
    evidence, else None (change-81d5b289, FR-06). Read-only, errors='replace'.
    change-ee853b77 (FR-01): NOT_READ for a link, a file in a linked folder
    and no regular file.
    """
    engine = item.get("engine") or {}
    if engine.get("status") != "ship":
        return None
    if not any(not manifest.stage(s).evidence for s in item.get("approvals") or []):
        return None
    folder = paths.state_dir(project_root)
    out: dict[str, str | None] = {}
    for name in EVIDENCE_FILES:
        try:
            data = engine_control.read_state_file(folder / name, project_root)
            out[name] = data.decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        except plainfiles.NotPlainError:
            out[name] = engine_control.NOT_READ
        except OSError:
            out[name] = None
    return out


def item_status(project_root: str | Path, manifest: Any, uuid: str,
                hub: Any = None) -> dict[str, Any] | None:
    """
    The work item as services/items gives it, plus missing (stage report
    entries) and evidence (change-81d5b289, FR-06: _evidence); None if unknown.
    """
    if hub is not None:
        found = items_service.find(items_service.cached_items(project_root, hub, lambda: manifest), uuid)
    else:
        found = items_service.item(project_root, manifest, uuid)
    if found is None:
        return None
    report = stages.scan(str(project_root), manifest)
    work_item = report.work_items.get(uuid)
    return {**found, "missing": list(work_item.missing) if work_item else [],
            "evidence": _evidence(project_root, manifest, found)}


def _missing_line(entry: str) -> str:
    """A Missing line with approve.py commands replaced by APPROVE_POINTER (change-81d5b289, FR-07 (a))."""
    for pattern in _APPROVE_HINTS:
        entry = pattern.sub(APPROVE_POINTER, entry)
    return entry


def _next_action_text(next_action: dict | None) -> str:
    if not next_action:
        return ""
    who, what = next_action.get("who") or "", next_action.get("what") or ""
    return f"{who}: {what}" if who else what


def context_block(project_root: str | Path, manifest: Any, item: dict | None) -> str:
    """The second system message (design §8.2 item 2)."""
    lines = ["Context computed by the GUI from the project files (no model call).",
             f"Governance model: {manifest.name} {manifest.version}"]
    context_md = Path(project_root) / "ai" / "context.md"
    if context_md.is_file():
        try:
            text = context_md.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
        if text:
            lines += ["", "Project context (ai/context.md):", text[:CONTEXT_MD_CHARS]]
            if len(text) > CONTEXT_MD_CHARS:
                lines.append(f"[ai/context.md truncated after {CONTEXT_MD_CHARS} characters]")
    if item is not None:
        title = f" {item['title']}" if item.get("title") else ""
        lines += ["", f"Work item {item['uuid']}{title}",
                  f"Current stage: {item.get('current_stage') or 'complete'}",
                  f"Next action: {_next_action_text(item.get('next_action'))}"]
        engine = item.get("engine")  # change-81d5b289 (FR-05)
        if engine:
            lines.append(f"Engine: {engine.get('status')} (rc {engine.get('rc')}), run of this work item")
        if item.get("approvals"):
            lines.append(f"Approvals pending: {', '.join(item['approvals'])}")
        if item.get("missing"):
            lines.append("Missing:")
            lines += [f"- {_missing_line(m)}" for m in item["missing"]]  # change-81d5b289 (FR-07 (a))
        if item.get("documents"):
            lines.append("Documents:")
            lines += [f"- {d['path']} ({d['stage']}{', closed' if d.get('closed') else ''})"
                      for d in item["documents"]]
        evidence = item.get("evidence")  # change-81d5b289 (FR-06)
        if evidence:
            lines += ["", "Engine run evidence (state folder):"]
            for name in EVIDENCE_FILES:
                text = evidence.get(name)
                if text is None:
                    lines.append(f"{name}: absent")
                    continue
                lines += [f"{name}:", text[:EVIDENCE_CHARS]]
                if len(text) > EVIDENCE_CHARS:
                    lines.append(f"[{name} truncated after {EVIDENCE_CHARS} characters]")
    return "\n".join(lines)


# --- history ---

def _native(event: dict, target: dict | None) -> list[dict] | None:
    """
    event's native content when it can be sent to target {provider, model}:
    the event has the same provider and model, native is a non-empty list of
    dicts, and the event has tool calls or text; else None
    (change-c174aa0a, FR-04).
    """
    native, model = event.get("native"), event.get("model")
    if target is None or not isinstance(model, dict):
        return None
    if model.get("provider") != target.get("provider") or model.get("model") != target.get("model"):
        return None
    if not isinstance(native, list) or not native or not all(isinstance(chunk, dict) for chunk in native):
        return None
    if not event.get("tool_calls") and not (event.get("content") or "").strip():
        return None
    return native


def to_openai(event: dict, target: dict | None = None) -> dict | None:
    """
    One session message event as an OpenAI chat message; None for other
    events, decisions included (change-b93e1a9b, FR-05: decision_prefixes).
    change-78bead3c (FR-02): an assistant event without tool calls and text
    has the content NO_REPLY; the event is not changed.
    change-c174aa0a (FR-04): target is the {provider, model} of the request;
    an assistant event of the same target is sent with its native content.
    """
    if event.get("type") != "message":
        return None
    role = event.get("role")
    if role == "user":
        return {"role": "user", "content": event.get("content") or ""}
    if role == "assistant":
        out: dict[str, Any] = {"role": "assistant", "content": event.get("content") or ""}
        calls = event.get("tool_calls") or []
        if calls:
            out["tool_calls"] = [{"id": c["id"], "type": "function",
                                  "function": {"name": c["name"],
                                               "arguments": json.dumps(c.get("arguments") or {})}}
                                 for c in calls]
        elif not out["content"].strip():
            out["content"] = NO_REPLY  # change-78bead3c (FR-02)
        native = _native(event, target)
        if native is not None:
            out["content"] = native  # change-c174aa0a (FR-04)
        return out
    if role == "tool":
        return {"role": "tool", "tool_call_id": event.get("tool_call_id") or "",
                "content": event.get("content") or ""}
    return None


def first_sentence(text: str) -> str:
    line = next((ln.strip() for ln in (text or "").splitlines() if ln.strip()), "")
    sentence = _SENTENCE.split(line, maxsplit=1)[0]
    return sentence[:SUMMARY_CHARS] + ("…" if len(sentence) > SUMMARY_CHARS else "")


def _time(value: Any) -> datetime.datetime | None:
    try:
        stamp = datetime.datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return stamp if stamp.tzinfo is not None else stamp.astimezone()


def decision_prefixes(events: list[dict]) -> dict[int, list[str]]:
    """
    index in events of an operator message -> the decision lines put at the
    start of its content (change-b93e1a9b, FR-05). Lines between two
    operator messages go to the second; lines after the last one go to it
    only when their time is before its time. A line the message's content
    already starts with is left out (reject's own message names its proposal).
    change-6e97d1c0 (FR-09): approval result lines are placed the same way.
    change-3a3db5d6 (FR-01): then the text of the latest summary event of
    that stretch.
    """
    by_id = reviews.reviews_by_id(events)
    out: dict[int, list[str]] = {}
    waiting: list[tuple[str, dict]] = []
    last_user: int | None = None
    summary: str | None = None  # change-3a3db5d6 (FR-01): the latest since the last operator message
    for i, e in enumerate(events):
        if e.get("type") in ("decision", "approval"):
            line = (proposals.context_line(e) if e["type"] == "decision"
                    else reviews.context_line(e, by_id))
            if line:
                waiting.append((line, e))
        elif e.get("type") == "summary" and isinstance(e.get("text"), str):
            summary = e["text"]
        elif e.get("type") == "message" and e.get("role") == "user":
            out[i] = [line for line, _ in waiting] + ([summary] if summary else [])
            waiting, summary = [], None
            last_user = i
    if waiting and last_user is not None:
        when = _time(events[last_user].get("time"))
        late = [line for line, d in waiting
                if when is not None and (t := _time(d.get("time"))) is not None and t < when]
        out[last_user] = out[last_user] + late
    for i in out:
        content = events[i].get("content") or ""
        out[i] = [line for line in out[i] if not content.startswith(line)]
    return {k: v for k, v in out.items() if v}


def summary_line(event: dict) -> str:
    """'<role> <time>: <first sentence>' for one message event."""
    role, stamp = event.get("role") or "?", event.get("time") or "?"
    text = first_sentence(event.get("content") or "")
    if not text and event.get("tool_calls"):
        text = "called " + ", ".join(c.get("name", "?") for c in event["tool_calls"])
    if role == "tool" and event.get("name"):
        text = f"{event['name']} result: {text}"
    return f"{role} {stamp}: {text}"


def _paired(history: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    """
    history with a placeholder tool result after the results of an assistant
    message for each of its tool calls that has no role tool message among
    the messages directly following it (change-6f872f37, audit-e534ddb0 O-03).
    The placeholder event has role tool, so the reduction loop replaces it
    with its call like a stored result. A role tool message that does not
    follow an assistant message with tool calls is left out (change-fba779c0,
    FR-02: its call was deleted).
    """
    out: list[tuple[dict, dict]] = []
    i = 0
    while i < len(history):
        event, message = history[i]
        i += 1
        if message.get("role") == "tool":
            continue  # change-fba779c0: a result without its call
        out.append((event, message))
        calls = message.get("tool_calls") if message.get("role") == "assistant" else None
        if not calls:
            continue
        answered = set()
        while i < len(history) and history[i][1].get("role") == "tool":
            out.append(history[i])
            answered.add(history[i][1].get("tool_call_id"))
            i += 1
        for call in calls:
            if call["id"] not in answered:
                placeholder = {"role": "tool", "tool_call_id": call["id"], "content": MISSING_RESULT}
                name = call.get("function", {}).get("name")
                out.append(({"type": "message", "role": "tool", "tool_call_id": call["id"],
                             "name": name, "content": MISSING_RESULT, "time": event.get("time")},
                            placeholder))
    return out


def _answered(history: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    """
    history with one assistant NO_REPLY entry after each role tool message
    whose next message has role user (change-16b7d8f8, FR-01). Nothing is
    added after a last tool message (a tool round in progress) or one
    followed by any other role. The placeholder event carries NO_REPLY_MARK
    and the time of the tool event before it; the given entries are not
    modified.
    """
    out: list[tuple[dict, dict]] = []
    for i, (event, message) in enumerate(history):
        out.append((event, message))
        if (message.get("role") == "tool" and i + 1 < len(history)
                and history[i + 1][1].get("role") == "user"):
            out.append(({"type": "message", "role": "assistant", "content": NO_REPLY,
                         "time": event.get("time"), NO_REPLY_MARK: True},
                        {"role": "assistant", "content": NO_REPLY}))
    return out


def _merged(history: list[tuple[dict, dict]]) -> list[tuple[dict, dict]]:
    """
    history with adjacent role user messages merged into one, contents joined
    by a blank line (change-0ba10345, FR-04; live check LC3-01). A tool,
    assistant or system message between two user messages prevents the
    merge. The session file is not changed.

    change-8e6618ed (FR-03): the event of a merged entry is a copy of its
    first message's event with MERGED_EVENTS, the list of the events of all
    its messages (first first); _entry_events gives that list.
    """
    out: list[tuple[dict, dict]] = []
    for event, message in history:
        if (message.get("role") == "user" and out and out[-1][1].get("role") == "user"):
            first_event, first = out[-1]
            merged_event = {**first_event, MERGED_EVENTS: _entry_events(first_event) + [event]}
            out[-1] = (merged_event, {**first, "content": (first.get("content") or "") + "\n\n"
                                      + (message.get("content") or "")})
            continue
        out.append((event, message))
    return out


def _entry_events(event: dict) -> list[dict]:
    """The events of a history entry: MERGED_EVENTS of a merged entry, else [event] (change-8e6618ed FR-03)."""
    return list(event.get(MERGED_EVENTS) or [event])


def build(system_prompt: str | None, block: str, events: list[dict], window: int,
          tools: list[dict] | None = None, target: dict | None = None) -> dict[str, Any]:
    """
    {messages, estimate, window, summarised}: the request messages within
    LIMIT of window where the history allows it. The estimate includes the
    tool schemas offered with the request (change-b6ea5352, FR-11). target:
    the {provider, model} of the request, for to_openai (change-c174aa0a, FR-04).
    """
    tool_tokens = estimate_tool_tokens(tools)
    head: list[dict] = []
    if system_prompt:
        head.append({"role": "system", "content": system_prompt})
    head.append({"role": "system", "content": block})
    prefixes = decision_prefixes(events)  # change-b93e1a9b (FR-05)

    def message(i: int, e: dict) -> dict | None:
        m = to_openai(e, target)
        if m is not None and i in prefixes:
            m = {**m, "content": "\n".join(prefixes[i]) + "\n\n" + (m.get("content") or "")}
        return m

    # change-16b7d8f8 (FR-01): _answered between _paired and _merged
    history = _merged(_answered(_paired([(e, m) for i, e in enumerate(events)
                                         if (m := message(i, e)) is not None])))
    last_user = max((i for i, (e, _) in enumerate(history) if e.get("role") == "user"), default=-1)

    def assemble(cut: int) -> list[dict]:
        out = list(head)
        if cut:
            # change-8e6618ed (FR-03): one line per event of a merged entry
            # change-16b7d8f8 (FR-02): a NO_REPLY entry gives no summary line
            lines = [summary_line(x) for e, _ in history[:cut] if not e.get(NO_REPLY_MARK)
                     for x in _entry_events(e)]
            out.append({"role": "system",
                        "content": "Earlier messages of this session, one line each:\n" + "\n".join(lines)})
        out += [m for _, m in history[cut:]]
        return out

    cut = 0
    messages = assemble(cut)
    while estimate_tokens(messages) + tool_tokens > LIMIT * window and cut < last_user:
        cut += 1
        # change-c618f79d (FR-01): the cut stops only on an operator message, so
        # the request continues with one (Mistral alternation starts with user);
        # a tool result is replaced with its call and a NO_REPLY placeholder with
        # its tool round, as before. The message role is checked, so a merged
        # operator entry counts as an operator entry.
        while cut < last_user and history[cut][1].get("role") != "user":
            cut += 1
        messages = assemble(cut)
    return {"messages": messages, "estimate": estimate_tokens(messages) + tool_tokens, "window": window,
            "summarised": cut}
