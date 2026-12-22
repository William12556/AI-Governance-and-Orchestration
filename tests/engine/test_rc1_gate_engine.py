"""
Findings of audit-9dac8a16 against the RC1 gate, engine and core part
(change-ee853b77 FR-01, FR-02, FR-05; prompt-ee853b77 H1, H7 and the core and
engine-mcp part of H4 to H6). The web GUI part is in
tests/webui/test_webui_rc1_gate.py.

No network beyond a refused connection on this machine, no model; the keys
are dummies.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
from pathlib import Path

import pytest
import yaml

import engine_control
import providers as P
from test_audit_run_scope import _Provider, _WritingMCP
from test_engine_mcp import FakePopen, proj, server  # noqa: F401 - fixture

KEY = "KEY0dummy"

# --- H1 (FR-02; audit-9dac8a16 F-02): a provider that is not ready ---

ADDRESSES = {  # base_url of R10 with a credential -> what a message shows of it
    f"user:{KEY}@host:8000/v1": "host:8000/v1",
    f"{KEY}@host/v1": "host/v1",
    f"https:/u:{KEY}@h/v1": "h/v1",
    f"https:///u:{KEY}@h/v1": "h/v1",
    f"https://h/v1;token={KEY}": "https://h/v1",
    f"https://h/v1;token={KEY}/x": "https://h/v1",
    f"omlx.local/v1;token={KEY}": "omlx.local/v1",
    f"omlx.local/v1;u=a@b;token={KEY}": "<url>",
    f"https://h;token={KEY}/v1": "<url>",
    f"https://h;t=a@{KEY}/v1": "<url>",
    f"http://u:{KEY}@127.0.0.1:9/v1?k={KEY}#{KEY}": "http://127.0.0.1:9/v1",
    f"http://u:{KEY}@h:port/v1": "<url>",
    f"http://u:{KEY}@[::1/v1": "<url>",
    f"http://u:{KEY}@/v1": "http:///v1",
    f"http://u:{KEY}@h:8000/v1/": "http://h:8000/v1",
}


class _Client:
    """An SDK client whose model list raises error, or lists another model."""

    def __init__(self, error: Exception | None = None, base_url: str = ""):
        self.models, self.error, self.base_url = self, error, base_url

    async def list(self):
        if self.error is not None:
            raise self.error
        return argparse.Namespace(data=[argparse.Namespace(id="another")])


def openai_provider(url, error=None, secret="", sdk=""):
    return P.OpenAICompatProvider(kind="openai_compatible", base_url=url, client=_Client(error, sdk), secret=secret)


def anthropic_provider(url, error=None, secret="", sdk=""):
    return P.AnthropicProvider(base_url=url, client=_Client(error, sdk), secret=secret)


def not_ready(provider, timeout) -> tuple[str, list[str]]:
    """The text of the exception and the echo lines."""
    echoed: list[str] = []
    with pytest.raises((P.ProviderError, TimeoutError)) as e:
        asyncio.run(provider.await_ready("m", timeout=timeout, interval=0.01, echo=echoed.append))
    return str(e.value), echoed


@pytest.mark.parametrize("url", list(ADDRESSES))
def test_h1_a_model_that_is_not_listed(url):
    message, _ = not_ready(openai_provider(url), 1)
    assert message == f"model 'm' is not available at {P._log_url(url)}"
    assert ADDRESSES[url] in message and KEY not in message


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
@pytest.mark.parametrize("url", list(ADDRESSES))
def test_h1_an_exception_that_quotes_the_address(url, make):
    bare = url.rstrip("/")
    error = OSError(f"no answer from {url} ({bare}), {bare}/ and {bare}/models")
    for timeout in (0, 0.03):
        message, echoed = not_ready(make(url, error), timeout)
        assert len(echoed) >= (1 if timeout else 0)
        for text in (message, *echoed):
            assert KEY not in text and "no answer from " in text
            quoted = text.split("no answer from ")[1]
            assert quoted.count(ADDRESSES[url]) == 4 and quoted.endswith(f"{ADDRESSES[url]}/models")
    if make is anthropic_provider:  # the message's own address
        assert message.startswith(f"endpoint {P._log_url(url)} not reachable after ")
        assert echoed[0].startswith(f"waiting for {P._log_url(url)} (attempt 1, ")


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
def test_h1_the_key_of_the_provider_in_its_address(make):
    """redact() runs first and changes the address that the exception quotes."""
    url = f"http://account:{KEY}@h:8000/v1"
    message, _ = not_ready(make(url, OSError(f"refused by {url}/models with {KEY}"), secret=KEY), 0)
    assert KEY not in message and "account" not in message
    assert message.endswith(f"refused by http://h:8000/v1/models with {P.REDACTED}")


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
def test_h1_the_form_of_the_sdk_client(make):
    sdk = f"http://u:{KEY}%20b@h/v1/"
    message, _ = not_ready(make(f"HTTP://u:{KEY} b@H/v1", OSError(f"no answer from {sdk}models"), sdk=sdk), 0)
    assert KEY not in message and message.endswith("no answer from http://h/v1/models")


@pytest.mark.parametrize("kind", ["openai_compatible", "omlx", "anthropic"])
def test_h1_a_refused_connection(kind):
    if kind == "anthropic":
        pytest.importorskip("anthropic")
    provider = P.make_provider("p", {"kind": kind, "base_url": f"http://u:{KEY}@127.0.0.1:9/v1?k={KEY}",
                                     "api_key": "local"})
    for timeout in (0, 0.03):
        message, echoed = not_ready(provider, timeout)
        assert not [t for t in (message, *echoed) if KEY in t]


@pytest.mark.parametrize("kind", ["openai_compatible", "omlx", "anthropic"])
@pytest.mark.parametrize("url", [f"http://u:{KEY}/x@127.0.0.1:9/v1", f"http://127.0.0.1:9;{KEY}/v1",
                                 f"http://u:{KEY}@h\u2100/v1"])
def test_h1_an_address_the_sdk_refuses(kind, url, monkeypatch):
    """The SDK's own text quotes a part of the address ('Invalid port: ...')."""
    if kind == "anthropic":
        pytest.importorskip("anthropic")
    monkeypatch.setenv("H1_KEY", "local")
    for key in ({"api_key": "local"}, {"api_key_env": "H1_KEY"}):
        try:
            P.make_provider("p", {"kind": kind, "base_url": url, **key})
        except P.ConfigError as e:
            assert str(e).startswith("providers.p") and KEY not in str(e)
            assert e.__cause__ is None and e.__context__ is None


@pytest.fixture
def engine(orch, project, monkeypatch, engine_logger_state):
    """run(provider) -> (rc, engine log, BLOCKED.md, blocked detail): main_async with this provider in both roles."""
    config = project / "config.yaml"
    config.write_text(yaml.safe_dump({
        "omlx": {"base_url": "http://127.0.0.1:9/v1", "api_key": "local", "default_model": "m"},
        "readiness": {"timeout_seconds": 0.03, "poll_interval_seconds": 0.01},
        "loop": {"state_dir": "ai/state", "max_iterations": 1}}))
    state = project / "ai" / "state"

    def go(provider):
        bindings = {r: P.Binding(r, "local", provider, "m") for r in ("worker", "reviewer")}
        monkeypatch.setattr(orch, "_resolve_bindings_capturing", lambda config, args: (bindings, []))
        rc = asyncio.run(orch.main_async(argparse.Namespace(
            config=str(config), mode="worker", task="a text task", model=None, worker_model=None,
            reviewer_model=None, max_iterations=None, duration=None)))
        return (rc, "".join(p.read_text() for p in state.glob("engine_*.LOG")), (state / "BLOCKED.md").read_text(),
                engine_control.engine_state(state)["blocked_detail"])
    return go


@pytest.mark.parametrize("make, error", [
    (openai_provider, None), (openai_provider, OSError("no answer from {url}/")),
    (anthropic_provider, OSError("no answer from {url}"))], ids=["not-listed", "openai", "anthropic"])
def test_h1_the_outputs_of_a_run(engine, capsys, make, error):
    url = f"http://u:{KEY}@host.invalid:8000/v1"
    if error is not None:
        error = OSError(str(error).format(url=url))
    rc, log_text, blocked, detail = engine(make(url, error))
    console = capsys.readouterr()
    texts = (log_text, blocked, detail, console.out, console.err)
    assert rc == 1 and not [t for t in texts if KEY in t]
    for text in (log_text, blocked, detail, "".join(console.out.split())):
        assert "host.invalid:8000/v1" in text


# --- H4 to H6 (FR-01; audit-9dac8a16 F-01): links in the state folder; core and engine-mcp ---

MARK = "text-of-the-target"
STARTED = "2026-12-22T10:00:00+00:00"
STATE_NAMES = ("run.json", "mcp-run.json", "BLOCKED.md", "STOPPED.md", "work-summary.txt", "awaiting-approval.md")


def state_files(folder: Path, kind: str) -> Path:
    """The state files of a run of this kind, all with MARK, in folder."""
    folder.mkdir(parents=True, exist_ok=True)
    live = kind == "live"
    run = {"pid": os.getpid() if live else 2 ** 22 + 5, "mode": "loop", "started": STARTED,
           "ended": None if live else STARTED, "rc": None if live else 7,
           "task_file": f"/{MARK}/prompt-1a2b3c4d-{MARK}.md"}
    if kind == "stopped":
        run["stopped"] = MARK
    launch = {"run_id": MARK, "pid": run["pid"], "mode": "loop", "task": MARK, "log_path": MARK, "access_token": MARK}
    texts = {"run.json": json.dumps(run), "mcp-run.json": json.dumps(launch), "iteration.txt": "3",
             **{name: MARK for name in STATE_NAMES[2:]}, "context-budget.md": "Estimated tokens at task start: 9 (77.5%)"}
    if kind == "shipped":
        texts[".complete"] = MARK
    for name, text in texts.items():
        if name == "BLOCKED.md" and kind == "shipped":
            continue
        (folder / name).write_text(text)
    return folder


STATUS = {"live": "running", "blocked": "blocked", "stopped": "stopped", "shipped": "ship"}


@pytest.mark.parametrize("linked", ["ai/runtime", "ai"])
@pytest.mark.parametrize("kind", list(STATUS))
def test_h5_a_linked_state_folder(proj, tmp_path_factory, kind, linked):  # noqa: F811
    outside = tmp_path_factory.mktemp("outside")
    state = proj / "ai" / "runtime"
    state_files(state, kind)
    (proj / linked).rename(outside / "moved")
    (proj / linked).symlink_to(outside / "moved")
    got = engine_control.engine_state(state, project_root=proj)
    assert (got["status"], got["iteration"], got["rc"]) == (STATUS[kind], 3, None if kind == "live" else 7)
    assert got["task_file"] is None and got["task_ref"] is None and got["has_run_record"] is True
    assert got["blocked_detail"] == (engine_control.NOT_READ if kind == "blocked" else None)
    assert got.get("stopped_detail") == (engine_control.NOT_READ if kind == "stopped" else None)
    assert engine_control.read_launch_record(state, project_root=proj) == {}
    assert engine_control.read_budget(state, project_root=proj) == {
        "present": True, "status": "unknown", "initial_pct": None}
    status = server.engine_status(str(proj))
    assert MARK not in json.dumps(got) + status
    assert json.loads(status)["pid_alive"] is (kind == "live")
    # without the project root, for the refusals: as before
    assert (engine_control.live_run(state) == os.getpid()) is (kind == "live")
    assert engine_control.engine_state(state)["task_ref"] == f"prompt-1a2b3c4d-{MARK}.md"


@pytest.mark.parametrize("word", ["requested", "forced"])
def test_h5_the_kind_of_a_stop_is_shown(proj, tmp_path_factory, word):  # noqa: F811
    outside = state_files(tmp_path_factory.mktemp("outside"), "stopped")
    run = json.loads((outside / "run.json").read_text())
    (outside / "run.json").write_text(json.dumps({**run, "stopped": word}))
    (proj / "ai" / "runtime").symlink_to(outside)
    assert engine_control.engine_state(proj / "ai" / "runtime", project_root=proj)["stopped"] == word


@pytest.mark.parametrize("name", STATE_NAMES)
@pytest.mark.parametrize("kind", list(STATUS))
def test_h4_a_linked_state_file(proj, tmp_path_factory, kind, name):  # noqa: F811
    state = state_files(proj / "ai" / "runtime", kind)
    outside = state_files(tmp_path_factory.mktemp("outside"), kind)
    for path in state.iterdir():  # the files of the project have other words
        path.write_text(path.read_text().replace(MARK, "own"))
    (state / name).unlink(missing_ok=True)
    (state / name).symlink_to(outside / name)
    got = engine_control.engine_state(state, project_root=proj)
    launch = engine_control.read_launch_record(state, project_root=proj)
    assert MARK not in json.dumps([got, launch]) + server.engine_status(str(proj))
    if name == "run.json":  # present and not valid
        assert got["has_run_record"] is False and got["rc"] is None
    if name == "mcp-run.json":  # absent
        assert launch == {} and "run_id" not in json.loads(server.engine_status(str(proj)))
    assert engine_control._valid_record(state)[0] is True


def test_h6_start_replaces_a_linked_launch_record(proj, tmp_path_factory, monkeypatch):  # noqa: F811
    monkeypatch.setattr(engine_control.subprocess, "Popen", FakePopen)
    target = tmp_path_factory.mktemp("outside") / "target.json"
    target.write_text(MARK)
    state = proj / "ai" / "runtime"
    state.mkdir()
    launch = state / "mcp-run.json"
    launch.symlink_to(target)
    record, _ = engine_control.start(proj, mode="reviewer", task="review", worker_model="wm")
    assert target.read_text() == MARK and not launch.is_symlink()
    assert json.loads(launch.read_text()) == record and tuple(record) == engine_control.LAUNCH_FIELDS
    assert engine_control.live_run(state, pid_alive=lambda pid: pid == record["pid"]) == record["pid"]


@pytest.mark.parametrize("where", ["root through a link", "outside", "outside through a link"])
def test_h6_texts_of_other_folders_are_shown(proj, tmp_path_factory, where):  # noqa: F811
    outside = tmp_path_factory.mktemp("outside")
    root, state = proj, outside / "state"
    if where.startswith("root"):
        root = outside / "link"
        root.symlink_to(proj)
        state = root / "ai" / "runtime"
    state_files(state, "blocked")
    if where.endswith("outside through a link"):
        (outside / "link").symlink_to(state)
        state = outside / "link"
    if state.is_relative_to(outside) and root == proj:
        (proj / "ai" / "config.yaml").write_text(yaml.safe_dump({"loop": {"state_dir": str(state)}}))
    got = engine_control.engine_state(state, project_root=root)
    assert got["blocked_detail"] == MARK and got["task_ref"] == f"prompt-1a2b3c4d-{MARK}.md"
    assert engine_control.read_launch_record(state, project_root=root)["task"] == MARK
    assert json.loads(server.engine_status(str(root)))["task"] == MARK
    assert engine_control.read_budget(state, project_root=root)["initial_pct"] == 77.5


# --- H7 (FR-05; audit-9dac8a16 O-01): only an audit run archives an audit report ---

@pytest.mark.parametrize("rc", [0, 1])
@pytest.mark.parametrize("audit", [False, True])
def test_h7_archive_after_an_audit_run_only(orch, project, monkeypatch, engine_logger_state, audit, rc):
    config = project / "config.yaml"
    config.write_text(yaml.safe_dump({
        "omlx": {"base_url": "http://127.0.0.1:9/v1", "api_key": "local", "default_model": "m"},
        "loop": {"state_dir": "ai/state", "max_iterations": 1}}))
    state = project / "ai" / "state"
    task = state / "audit-1a2b3c4d-task.md"
    task.write_text("# Task\n")
    if audit:
        (state / "audit-index.md").write_text("- [ ] src/a.py\n")

    async def shipped(*args, **kwargs):
        """The loop run; its worker writes a report and, in an ordinary run, an index as well."""
        (state / "audit-report.md").write_text("## src/a.py :: load\n- No findings.\n")
        (state / "audit-index.md").write_text("- [x] src/a.py\n")
        return rc

    provider = _Provider([])
    monkeypatch.setattr(orch, "_resolve_bindings_capturing", lambda config, args: (
        {r: P.Binding(r, "stub", provider, "m") for r in ("worker", "reviewer")}, []))
    monkeypatch.setattr(orch, "MCPClient", lambda servers, **kw: _WritingMCP())
    monkeypatch.setattr(orch, "run_loop", shipped)
    got = asyncio.run(orch.main_async(argparse.Namespace(
        config=str(config), mode="loop", task=str(task), model=None, worker_model=None, reviewer_model=None,
        max_iterations=None, duration=None)))
    assert got == rc and (state / "audit-report.md").exists()
    folder = project / "ai" / "workspace" / "audit"
    names = sorted(p.name for p in folder.iterdir()) if folder.exists() else []
    assert names == (["audit-1a2b3c4d-index.md", "audit-1a2b3c4d-report.md"] if audit and rc == 0 else [])
