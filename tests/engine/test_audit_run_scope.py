"""Audit runs: the worker's write scope and the archived report's marker
(change-6a18c2a1 FR-02, FR-04; prompt-6a18c2a1 A2, A3 and the archive part of A5).

main_async runs with scripted providers and an MCP stub that writes the files
it is asked to write; no network, no model.
"""

import argparse
import asyncio
import logging

import pytest
import yaml

import providers as P

AUDIT_TASK = "# Audit task 1a2b3c4d\n\nAudit target: project\n"
PROMPT = """# Prompt

```yaml
prompt_info:
  id: "prompt-1a2b3c4d"
deliverable:
  files:
    - { path: "src/a.py", content: "modified" }
```
"""
TARGETS = ("src/a.py", "ai/task.md", "ai/workspace/audit/audit-1a2b3c4d-report.md", "ai/state/audit-report.md")
OLD = "old\n"
NEW = "new\n"


class _Provider:
    """Returns the scripted completions in order."""

    def __init__(self, steps):
        self.steps = list(steps)

    async def await_ready(self, model, **kw):
        pass

    def live_context_window(self, model):
        return None

    async def complete(self, model, messages, tools, max_tokens=None):
        return self.steps.pop(0)


class _WritingMCP:
    """write_file writes the file; every dispatched call is recorded."""

    def __init__(self):
        self.written = []

    async def connect(self):
        pass

    def get_openai_tools(self, readonly=False):
        name = "read_file" if readonly else "write_file"
        return [{"type": "function", "function": {"name": name, "description": "",
                                                  "parameters": {"type": "object"}}}]

    async def call_tool(self, name, arguments):
        self.written.append(arguments["path"])
        with open(arguments["path"], "w") as f:
            f.write(arguments["content"])
        return "ok"

    async def close(self):
        pass


@pytest.fixture
def engine_logger(monkeypatch):
    logger = logging.getLogger("engine")
    monkeypatch.setattr(logger, "handlers", [])
    monkeypatch.setattr(logger, "level", logger.level)
    monkeypatch.setattr(logger, "propagate", logger.propagate)
    yield logger
    for handler in list(logger.handlers):
        handler.close()


@pytest.fixture
def run(orch, project, monkeypatch, engine_logger):
    """run(task, audit, mode) -> (refused targets, engine log, run_loop's write scope or None)."""
    for rel in TARGETS[:3]:
        (project / rel).parent.mkdir(parents=True, exist_ok=True)
        (project / rel).write_text(OLD)
    config = project / "config.yaml"
    config.write_text(yaml.safe_dump({
        "omlx": {"base_url": "http://127.0.0.1:8000/v1", "api_key": "local", "default_model": "m"},
        "loop": {"state_dir": "ai/state", "max_iterations": 1, "phase_max_iterations": 8,
                 "mcp_error_threshold": 9}}))

    def go(task, audit=True, mode="worker"):
        state = project / "ai" / "state"
        if audit:
            (state / "audit-index.md").write_text("- [ ] src/a.py\n")
        steps = [P.Completion(text="", tool_calls=[P.ToolCall(f"call0000{i}", "write_file",
                                                              {"path": rel, "content": NEW})])
                 for i, rel in enumerate(TARGETS)] + [P.Completion(text="done")] * 4
        mcp = _WritingMCP()
        provider = _Provider(steps)
        bindings = {r: P.Binding(r, "stub", provider, "m") for r in ("worker", "reviewer")}
        monkeypatch.setattr(orch, "_resolve_bindings_capturing", lambda config, args: (bindings, []))
        monkeypatch.setattr(orch, "MCPClient", lambda servers, **kw: mcp)
        seen = {}
        real_phase = orch.run_phase

        async def recording_phase(*a, **kw):
            seen.setdefault("scope", kw.get("write_scope"))
            return await real_phase(*a, **kw)

        monkeypatch.setattr(orch, "run_phase", recording_phase)
        args = argparse.Namespace(config=str(config), mode=mode, task=task, model=None, worker_model=None,
                                  reviewer_model=None, max_iterations=None, duration=None)
        asyncio.run(orch.main_async(args))
        for handler in list(engine_logger.handlers):
            handler.flush()
        (log_file,) = state.glob("engine_*.LOG")
        return [t for t in TARGETS if t not in mcp.written], log_file.read_text(), seen["scope"]
    return go


def _task(project, text, name="audit-1a2b3c4d-task.md"):
    path = project / "ai" / "state" / name
    path.write_text(text)
    return str(path)


def _contents(project):
    return [(project / rel).read_text() for rel in TARGETS]


# --- A2 (FR-04): an audit run whose task is no T03 prompt ---

@pytest.mark.parametrize("mode", ["worker", "loop"])
def test_a2_audit_worker_writes_only_in_the_state_folder(project, run, mode):
    refused, log, scope = run(_task(project, AUDIT_TASK), mode=mode)
    assert refused == list(TARGETS[:3])
    assert _contents(project)[:3] == [OLD] * 3 and _contents(project)[3] == NEW
    assert log.count("reason=outside the declared scope") == 3
    for rel in TARGETS[:3]:
        assert f"write rejected tool=write_file path={rel} reason=outside the declared scope" in log
    assert "write scope: ai/state/" in log and "write scope: project root" not in log
    assert scope.describe() == "ai/state/"


# --- A3 (FR-04): the other three cases ---

def test_a3_same_task_without_the_audit_index(project, run):
    refused, log, scope = run(_task(project, AUDIT_TASK), audit=False)
    # change-9dac8a16 (FR-02; operator decision 2026-12-22): the audit records are refused here too
    assert refused == [TARGETS[2]] and scope is None
    assert _contents(project) == [NEW, NEW, OLD, NEW]
    assert "write scope: project root (task is not a T03 prompt)" in log


def test_a3_t03_prompt_with_the_audit_index(project, run):
    refused, log, scope = run(_task(project, PROMPT, "prompt-1a2b3c4d-x.md"))
    assert "src/a.py" not in refused and (project / "src" / "a.py").read_text() == NEW
    assert refused == list(TARGETS[1:3])
    assert {p.rsplit("/", 1)[-1] for p in scope.files} == {"a.py"} and len(scope.prefixes) > 1


def test_a3_inline_task_text_with_the_audit_index(project, run):
    refused, log, scope = run("audit the project")
    assert refused == list(TARGETS[:3])
    assert _contents(project) == [OLD] * 3 + [NEW]
    assert scope.describe() == "ai/state/" and "write scope: ai/state/" in log


# --- A5 (FR-02): the archive removes the GUI's marker from model text ---

def _archive(orch, project, data):
    """(archived report, warnings) of _archive_audit_artifacts for a report of these bytes."""
    state = project / "ai" / "state"
    (state / "audit-report.md").write_bytes(data)
    (state / "audit-index.md").write_text("- [x] src/a.py\n")
    records = []
    log = logging.getLogger("engine-test-archive-marker")
    log.propagate = False
    log.handlers = [logging.Handler()]
    log.handlers[0].emit = records.append
    orch._archive_audit_artifacts(str(state), "audit-1a2b3c4d-task.md", log, project_root=str(project))
    assert (state / "audit-report.md").read_bytes() == data  # the state file is not changed
    archived = project / "ai" / "workspace" / "audit" / "audit-1a2b3c4d-report.md"
    return archived.read_bytes(), [r.getMessage() for r in records if r.levelno == logging.WARNING]


@pytest.mark.parametrize("prefix", ["aigo-gui:", "AIGO-GUI:", "Aigo-Gui:"])
def test_a5_marker_removed_from_the_archive(orch, project, prefix):
    marker = orch.S.DISPOSITIONS_MARKER.replace("aigo-gui:", prefix)
    text = f"# Report\r\n{marker}\n```yaml\ndispositions:\n- id: F-1\n```\nsee {prefix}x\n"
    archived, warnings = _archive(orch, project, text.encode())
    assert archived == text.replace(prefix, "removed-marker:").encode()
    assert b"aigo-gui:" not in archived.lower()
    assert len(warnings) == 1 and "audit-1a2b3c4d-report.md" in warnings[0]


@pytest.mark.parametrize("data", [b"# Report\r\naigo-gui without the colon\n", b"\xff\xfe not UTF-8\n"])
def test_a5_other_report_is_byte_identical(orch, project, data):
    assert _archive(orch, project, data) == (data, [])


def test_a5_invalid_utf8_with_the_marker(orch, project):
    archived, warnings = _archive(orch, project, b"\xff\xfe " + orch.S.DISPOSITIONS_MARKER.encode() + b"\n")
    assert archived == b"\xff\xfe <!-- removed-marker: recorded dispositions -->\n" and len(warnings) == 1
