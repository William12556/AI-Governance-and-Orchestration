"""
The append-only check of audit-report.md and the tool create with append true
(change-78bead3c FR-04; prompt-78bead3c R4).

run_loop runs with a scripted model and an MCP stub that writes, or appends,
as filesystem-mcp's create does; no network, no model.
"""

from __future__ import annotations

import asyncio

import pytest

import providers as P

REPORT = "ai/state/audit-report.md"
HEAD = "# Audit Report\n"
ENTRY_1 = "\n---\n## src/a.py :: f  [iteration 1]\n- No findings.\n"
ENTRY_2 = "\n---\n## src/b.py :: g  [iteration 2]\n- No findings.\n"
REFUSAL = (f"Error: This write would discard {len(HEAD.strip())} characters of existing audit-report.md "
           "findings. audit-report.md is append-only — use the edit tool, or create with append true and a "
           "leading line break, or include the full existing content before your new entry.")


@pytest.fixture
def check(orch, project):
    """check(tool, arguments, report) -> the result of the check for a report with this text."""
    def go(tool, arguments, report=HEAD):
        state = project / "ai" / "state"
        (state / "audit-report.md").write_text(report)
        return orch._validate_audit_report_write(tool, arguments, str(state))
    return go


def _entry(**more):
    return {"path": REPORT, "content": ENTRY_1, **more}


@pytest.mark.parametrize("more,passes", [
    ({"append": True}, True),
    ({"append": False}, False),
    ({"append": "true"}, False),
    ({"append": 1}, False),
    ({"append": None}, False),
    ({"append": [True]}, False),
    ({}, False),
], ids=["true", "false", "str", "one", "null", "list", "missing"])
def test_r4_only_the_boolean_true_passes(check, more, passes):
    assert check("create", {"files": [_entry(**more)]}) == (None if passes else REFUSAL)


def test_r4_an_entry_named_by_file_path(check):
    entry = {"file_path": REPORT, "content": ENTRY_1}
    assert check("create", {"files": [entry]}) == REFUSAL
    assert check("create", {"files": [{**entry, "append": True}]}) is None


@pytest.mark.parametrize("first,second", [(True, False), (False, True)])
def test_r4_two_entries_and_one_of_them_overwrites(check, first, second):
    assert check("create", {"files": [_entry(append=first), _entry(append=second)]}) == REFUSAL


def test_r4_two_entries_that_append(check):
    assert check("create", {"files": [_entry(append=True), _entry(append=True)]}) is None


def test_r4_append_of_another_file_does_not_count(check):
    other = {"path": "ai/state/work-summary.txt", "content": "x", "append": True}
    assert check("create", {"files": [other, _entry()]}) == REFUSAL


@pytest.mark.parametrize("arguments", [
    {"append": True, "files": [_entry()]},
    {"append": True, **_entry()},
    {"files": [_entry(append=True)], **_entry()},
], ids=["beside files", "flat", "flat beside an entry that appends"])
def test_r4_append_at_the_top_level_does_not_count(check, arguments):
    assert check("create", arguments) == REFUSAL


@pytest.mark.parametrize("tool", ["write", "write_file", "create_file"])
def test_r4_the_other_write_tools_are_checked_as_before(check, tool):
    assert check(tool, {"files": [_entry(append=True)]}) == REFUSAL
    assert check(tool, _entry(append=True)) == REFUSAL
    assert check(tool, {"path": REPORT, "content": HEAD + ENTRY_1}) is None


@pytest.mark.parametrize("tool", ["edit", "edit_file"])
def test_r4_the_edit_tools_are_not_checked(check, tool):
    assert check(tool, {"path": REPORT, "edits": [{"oldText": "x", "newText": "y"}]}) is None


@pytest.mark.parametrize("more", [{}, {"append": True}, {"append": False}])
@pytest.mark.parametrize("report", ["", "\n \n"], ids=["empty", "blank"])
def test_r4_an_empty_report_takes_every_write(check, more, report):
    assert check("create", {"files": [_entry(**more)]}, report) is None


# --- through run_loop ---

class _MCP:
    """create writes each entry of files, or appends it when its append is true; no edit tool."""

    def get_openai_tools(self, readonly=False):
        name = "read_text" if readonly else "create"
        return [{"type": "function", "function": {"name": name, "description": "",
                                                  "parameters": {"type": "object"}}}]

    async def call_tool(self, name, arguments):
        assert name == "create"
        for entry in arguments["files"]:
            with open(entry["path"], "a" if entry.get("append") is True else "w") as fh:
                fh.write(entry["content"])
        return "ok"


class _Model:
    """Returns the scripted completions in order and keeps the tool results it was sent."""

    def __init__(self, steps):
        self.steps, self.results = list(steps), {}

    async def complete(self, model, messages, tools, max_tokens=None):
        self.results.update({m["tool_call_id"]: m["content"] for m in messages if m["role"] == "tool"})
        return self.steps.pop(0)


def _create(call_id, *files):
    return P.Completion(text="", tool_calls=[P.ToolCall(call_id, "create", {"files": list(files)})])


def test_r4_an_audit_worker_appends_twice(orch, project, log):
    state = project / "ai" / "state"
    (state / "audit-report.md").write_text(HEAD)
    (state / "audit-index.md").write_text("- [ ] src/a.py\n- [ ] src/b.py\n")

    def done(ticked):
        return [{"path": "ai/state/audit-index.md", "content": ticked},
                {"path": "ai/state/work-summary.txt", "content": "One item audited."},
                {"path": "ai/state/work-complete.txt", "content": "done"}]

    first, second = ({"path": REPORT, "content": text} for text in (ENTRY_1, ENTRY_2))
    worker = _Model([  # work-complete.txt ends the worker phase
        _create("call00001", first),                       # refused: overwrites the report
        _create("call00002", {**first, "append": True}, *done("- [x] src/a.py\n- [ ] src/b.py\n")),
        _create("call00003", {**second, "append": True}, *done("- [x] src/a.py\n- [x] src/b.py\n")),
    ])
    reviewer = _Model([P.Completion(text="REVISE"), P.Completion(text="SHIP")])
    rc = asyncio.run(orch.run_loop(
        worker, _MCP(), "w", "r", {"instructions": ""}, {"instructions": ""}, "audit", 3, 6, str(state), log,
        project_root=str(project), reviewer_client=reviewer, gates=["reviewer"]))
    assert rc == 0 and worker.steps == [] and reviewer.steps == []
    assert (state / "audit-report.md").read_text() == HEAD + ENTRY_1 + ENTRY_2
    # run_phase adds its own hint after the refusal (F26)
    assert worker.results["call00001"].startswith(REFUSAL)
