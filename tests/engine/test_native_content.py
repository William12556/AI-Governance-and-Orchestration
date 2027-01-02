"""Original content of a list reply in the engine loop (change-c174aa0a FR-04, FR-05;
prompt-c174aa0a C9, C10). Providers and MCP client are stubs; no network."""

import asyncio
import copy
from types import SimpleNamespace

import providers as P
from test_loop_robustness import _MCP, _Script

NATIVE = [{"type": "thinking", "thinking": [{"type": "text", "text": "Read first."}]},
          {"type": "text", "text": "I will read it."}]
FINAL = [{"type": "thinking", "thinking": [{"type": "text", "text": "All read."}]},
         {"type": "text", "text": "Changed src/a.py."}]


def _run(orch, project, log, steps, cap=10):
    script = _Script(steps)
    rc, text, _ = asyncio.run(orch.run_phase(
        script, _MCP(["read_file"]), "m", {"instructions": ""}, "task", 5, str(project / "ai" / "state"), log,
        phase_label="WORKER", project_root=str(project), max_tool_calls_per_iter=cap))
    return rc, text, script.seen, (project / "ai" / "state" / "work-summary.txt").read_text()


def _calls(n=1):
    return [P.ToolCall(f"aaaaaaaa{i}", "read_file", {"path": f"src/{i}.py"}) for i in range(n)]


# --- C9 (FR-04) ---

def test_c9_history_carries_native_and_everything_else_the_text(orch, project, log):
    before = copy.deepcopy(NATIVE)
    rc, text, seen, summary = _run(orch, project, log, [
        P.Completion("I will read it.", _calls(), "tool_calls", None, "Read first.", NATIVE),
        P.Completion("Changed src/a.py.", [], "stop", None, "All read.", FINAL)])
    assert rc == 0 and text == "Changed src/a.py."
    assert summary.startswith("Changed src/a.py.") and "thinking" not in summary and "All read." not in summary
    assistant = seen[1][2]
    assert assistant["role"] == "assistant" and assistant["content"] == before == NATIVE
    assert [c["id"] for c in assistant["tool_calls"]] == ["aaaaaaaa0"]
    assert seen[1][3]["role"] == "tool"


def test_c9_final_message_carries_native(orch, project, log, monkeypatch):
    """The branch without tool calls: the appended message holds native too."""
    lists = []

    class Keeping(_Script):
        async def complete(self, model, messages, tools, max_tokens=None):
            lists.append(messages)  # the engine's own list, seen after the phase
            return await super().complete(model, messages, tools, max_tokens)

    monkeypatch.setitem(globals(), "_Script", Keeping)
    _run(orch, project, log, [P.Completion("Changed src/a.py.", native=FINAL)])
    assert lists[0][-1] == {"role": "assistant", "content": FINAL}


def test_c9_provider_without_the_attribute(orch, project, log):
    def reply(text, calls):
        return SimpleNamespace(text=text, tool_calls=calls, finish_reason="stop", usage=None, reasoning_content=None)

    rc, text, seen, summary = _run(orch, project, log, [reply("Reading.", _calls()), reply("Done.", [])])
    assert rc == 0 and text == "Done." and summary.startswith("Done.")
    assert seen[1][2]["content"] == "Reading."


def test_c9_text_reply_and_tool_call_cap(orch, project, log):
    """native None sends the text; the cap shortens tool_calls and leaves native."""
    _, _, seen, _ = _run(orch, project, log, [P.Completion("Reading.", _calls()), P.Completion("Done.")])
    assert seen[1][2]["content"] == "Reading."
    _, _, seen, _ = _run(orch, project, log, [P.Completion("I will read it.", _calls(3), native=NATIVE),
                                              P.Completion("Done.")], cap=2)
    assert seen[1][2]["content"] == NATIVE and len(seen[1][2]["tool_calls"]) == 2


def test_c9_tool_calls_only_with_an_empty_list(orch, project, log):
    """report-c174aa0a Q-01: the content [] of a reply with tool calls only gives the content ''."""
    call = SimpleNamespace(id="aaaaaaaa0", function=SimpleNamespace(name="read_file", arguments='{"path": "a"}'))
    reply = P.OpenAICompatProvider.normalise(SimpleNamespace(usage=None, choices=[SimpleNamespace(
        finish_reason="tool_calls", message=SimpleNamespace(content=[], tool_calls=[call]))]))
    _, _, seen, _ = _run(orch, project, log, [reply, P.Completion("Done.")])
    assert seen[1][2]["content"] == "" and seen[1][2]["tool_calls"][0]["id"] == "aaaaaaaa0"


# --- C10 (FR-05) ---

def test_c10_estimate_counts_text_and_thinking(orch):
    content = [{"type": "thinking", "thinking": [{"type": "text", "text": "t" * 400}]},
               {"type": "text", "text": "x" * 80}, {"type": "reference", "text": "r" * 4000}]
    assert orch.estimate_tokens([{"role": "assistant", "content": content}]) == 120


def test_c10_estimate_of_strings_and_plain_text_blocks_is_unchanged(orch):
    blocks = [{"type": "text", "text": "a" * 7}, {"type": "text", "text": "b" * 9}]
    assert orch.estimate_tokens([{"role": "user", "content": blocks}]) == 7 // 4 + 9 // 4 == 3
    assert orch.estimate_tokens([{"role": "user", "content": "a" * 11}, {"role": "user", "content": None},
                                 {"role": "user", "content": ""}]) == 2
