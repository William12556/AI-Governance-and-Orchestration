"""
Findings of audit-ee853b77 against the RC1 gate, engine and core part
(change-9981cccd FR-01, FR-02; prompt-9981cccd J1, J2, J6 to J8). The web GUI
part (J1 of the chat, J3 to J5) is in tests/webui/test_webui_rc1_addresses.py.

L1 to L3: findings of audit-9981cccd (change-0c72a526 FR-01, FR-02;
prompt-0c72a526).

No network beyond a stub server on this machine, no model; the keys and
tokens are dummies.
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import json
import logging
import os
import random
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
import yaml

import engine_control
import gates
import plainfiles
import providers as P
from test_audit_run_scope import _WritingMCP
from test_rc1_gate_engine import anthropic_provider, engine, openai_provider  # noqa: F401 - fixture

KINDS = ["openai_compatible", "omlx", "anthropic"]

# --- J1 (FR-02; audit-ee853b77 F-03, O-01): a server that repeats parts of its address ---

DUMMY = "Zq9"  # in each credential part of the address; in no other text
PLAIN = {"param": "Zq9a:p@ram", "query": "Zq9b:qu@ry", "fragment": "Zq9c:fr@gm"}
ENCODED = {name: text.replace(":", "%3A").replace("@", "%40") for name, text in PLAIN.items()}
ECHOES = {  # what the error text of the server holds: of the request, or a part in either form
    "nothing": lambda path: "no such thing",
    "path": lambda path: f"cannot serve {path} here",
    "items": lambda path: " ".join(f"token={v} is unknown," for v in (*PLAIN.values(), *ENCODED.values())),
    "values": lambda path: "; ".join((*PLAIN.values(), *ENCODED.values())),
}


class _Failing(BaseHTTPRequestHandler):
    """Answers status with the text of echo; the model list only when server.lists is off."""

    def _answer(self):
        if length := int(self.headers.get("Content-Length") or 0):
            self.rfile.read(length)
        self.server.paths.append(self.path)
        status, body = self.server.status, {"error": {"message": self.server.echo(self.path)}}
        if self.server.lists and self.command == "GET":
            status, body = 200, {"data": [{"id": "m", "type": "model"}], "has_more": False}
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    do_GET = do_POST = _answer  # noqa: N815

    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def failing():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Failing)
    srv.status, srv.echo, srv.lists, srv.paths = 404, ECHOES["nothing"], False, []
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    yield srv
    srv.shutdown()
    srv.server_close()


def provider_at(srv, kind: str, parts: dict[str, str]):
    """A provider as make_provider builds it, with parts in its address."""
    if kind == "anthropic":
        pytest.importorskip("anthropic")
    url = (f"http://127.0.0.1:{srv.server_address[1]}/v1;token={parts['param']}"
           f"?token={parts['query']}&x=1#token={parts['fragment']}")
    return P.make_provider("p", {"kind": kind, "base_url": url, "api_key": "local"})


@pytest.mark.parametrize("parts", [PLAIN, ENCODED], ids=["plain", "encoded"])
@pytest.mark.parametrize("kind", KINDS)
def test_j1_the_calls_of_a_provider(failing, kind, parts):
    provider = provider_at(failing, kind, parts)
    host = f"127.0.0.1:{failing.server_address[1]}"

    async def calls():
        echoed: list[str] = []
        with pytest.raises(TimeoutError) as late:
            await provider.await_ready("m", timeout=0.02, interval=0.03, echo=echoed.append)
        with pytest.raises(Exception) as refused:
            await provider.complete("m", [{"role": "user", "content": "x"}], None)
        assert refused.value.status_code == failing.status
        out = [str(late.value), *echoed, "".join(traceback.format_exception(late.value)),
               provider.redact(str(refused.value)),
               provider.redact("".join(traceback.format_exception(refused.value)))]
        if kind != "anthropic":
            with pytest.raises(P.ProviderError) as broken:
                async for _ in provider.stream("m", [{"role": "user", "content": "x"}], None):
                    pass
            out += [str(broken.value), "".join(traceback.format_exception(broken.value))]
        return out

    for status in (404, 401, 500):
        for name, echo in ECHOES.items():
            failing.status, failing.echo, failing.lists, failing.paths = status, echo, False, []
            texts = asyncio.run(calls())
            assert [p for p in failing.paths if DUMMY in p]  # the server was asked with the parts
            for text in texts:
                assert DUMMY not in text, (status, name)
                assert str(status) in text
                assert P.REDACTED in text or name == "nothing", (status, name)
            if kind == "anthropic":  # the message's own address
                assert f"http://{host}/v1 " in texts[0] and f"http://{host}/v1 " in texts[1]


@pytest.mark.parametrize("lists", [False, True], ids=["await_ready", "complete"])
@pytest.mark.parametrize("status", [404, 401, 500])
@pytest.mark.parametrize("kind", KINDS)
def test_j1_the_outputs_of_a_run(failing, engine, orch, monkeypatch, capsys, kind, status, lists):  # noqa: F811
    monkeypatch.setattr(orch, "_completion_with_retry",
                        functools.partial(orch._completion_with_retry, initial_backoff=0.0))
    monkeypatch.setattr(orch, "MCPClient", lambda *a, **kw: _WritingMCP())
    failing.status, failing.lists, failing.paths = status, lists, []
    failing.echo = lambda path: " | ".join(echo(path) for echo in ECHOES.values())
    rc, log_text, blocked, detail = engine(provider_at(failing, kind, PLAIN))
    console = capsys.readouterr()
    assert rc == 1 and [p for p in failing.paths if DUMMY in p]
    texts = {"log": log_text, "BLOCKED.md": blocked, "detail": detail, "console": console.out + console.err}
    assert not [name for name, text in texts.items() if DUMMY in text]
    assert str(status) in log_text and str(status) in blocked and P.REDACTED in blocked
    assert ("Traceback" in blocked) is lists


# --- J2 (FR-02): one pass, longest first ---

@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
def test_j2_overlapping_parts_and_a_secret(make):
    R = P.REDACTED
    provider = make("http://h/v1;p=abcdef?k=abcdefgh&key=KEY-REDACTED&n=API-#frag", secret="abcdefghij")
    assert provider.redact("abcdefghij abcdefgh abcdef k=abcdefgh key=KEY-REDACTED") == f"{R} {R} {R} {R} {R}"
    assert provider.redact("p=abcdef and API- and frag") == f"{R} and {R} and {R}"
    # a part that is a piece of REDACTED is not looked for in a replacement, also in a second pass
    once = provider.redact("the key abcdefghij")
    assert once == f"the key {R}" and provider.redact(once) == once
    # the longest one first: the whole query is one replacement
    assert provider.redact("?k=abcdefgh&key=KEY-REDACTED&n=API-#frag") == f"?{R}#{R}"


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
@pytest.mark.parametrize("url", ["http://h:8000/v1?k=v", "http://h:8000/v1", "", "http://h/v1;?#", "http://h/v1;;a=?&&=#="])
def test_j2_an_address_without_credential_parts(make, url):
    text = f"error at {url}/models: k=v, %, \\1 \\g<0> and /v1"
    assert make(url).redact(text) == text


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
@pytest.mark.parametrize("url", ["http://[::1/v1?k=abcdef", "http://h:port/v1;t=abcdef", "abcdef;abcdef#abcdef",
                                 "http://h\u2100/v1?k=abcdef", "http://h/v1?k=%ff%zz\ud800&t=abcdef"])
def test_j2_an_address_that_cannot_be_parsed(make, url):
    assert make(url).redact("a value abcdef here") == f"a value {P.REDACTED} here"
    assert make("", sdk=url).redact("a value abcdef here") == f"a value {P.REDACTED} here"


# --- L1, L2 (change-0c72a526 FR-01; audit-9981cccd F-01): occurrences that overlap ---

R = P.REDACTED
KEY_ID, KEY_REST = "KEYID123", ".SECRETdummy"  # a key of the form id.secret; a dummy
SECRET = KEY_ID + KEY_REST

OVERLAPS = [  # what follows the address, secret key, error text, its redacted form
    # audit-9981cccd section 5.2
    (f"?key={KEY_ID}", SECRET, f"Incorrect API key={SECRET}", f"Incorrect API {R}"),
    (f";key={KEY_ID}", SECRET, f"bad ;key={SECRET}", f"bad ;{R}"),
    ("?k=KEYI", SECRET, f"k={SECRET}", R),
    (f"?key={KEY_ID}", SECRET, f"Incorrect API key: {SECRET}.", f"Incorrect API key: {R}."),
    (f"?key={SECRET}", SECRET, f"key={SECRET}, {SECRET}", f"{R}, {R}"),
    (f"?key={SECRET}-more", SECRET, f"key={SECRET}, {SECRET}, key={SECRET}-more", f"key={R}, {R}, {R}"),
    ("?t=ID12", SECRET, f"the key {SECRET}", f"the key {R}"),
    ("?t=before", SECRET, f"the key before{SECRET}", f"the key {R}{R}"),
    # further overlaps
    ("?k=abcdefgh", "abcdefghij", "k=abcdefghij", R),
    ("?t=ghij-tail", "abcdefghij", "no abcdefghij-tail here", f"no {R} here"),
    ("?k=abcdefgh#ij-tail", "abcdefghij", "k=abcdefghij-tail", R),
    ("?a=left-mid&b=mid-right", "", "a left-mid-right b", f"a {R} b"),
    ("?t=abcab", "", "a abcabcabcab b", f"a {R} b"),
    ("", "abcab", "a abcabcab b", f"a {R} b"),
    ("?t=xx-API", "", f"xx-API-KEY-REDACTED and {R}", f"{R} and {R}"),
    # occurrences that only touch
    ("?t=abcd#wxyz", "", "a abcdwxyz b", f"a {R}{R} b"),
    ("?t=abcd", "", "a abcdabcd b", f"a {R}{R} b"),
]


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
@pytest.mark.parametrize("tail, secret, text, expected", OVERLAPS)
def test_l1_overlapping_occurrences(make, tail, secret, text, expected):
    for provider in (make(f"http://h/v1{tail}", secret=secret), make("", secret=secret, sdk=f"http://h/v1{tail}")):
        once = provider.redact(text)
        assert once == expected
        assert provider.redact(once) == once


def _marked(text: str, forms: list[str]) -> tuple[str, str]:
    """The uncovered characters of text, and its redacted form: each character is marked on its own."""
    covered, joined = [False] * len(text), [False] * len(text)  # joined: one occurrence holds the one before too
    for form in forms:
        for at in range(len(text)):
            if text.startswith(form, at):
                for i in range(at, at + len(form)):
                    covered[i] = True
                    joined[i] = joined[i] or i > at
    return ("".join(c for c, hit in zip(text, covered) if not hit),
            "".join(c if not hit else "" if same else R for c, hit, same in zip(text, covered, joined)))


@pytest.mark.parametrize("make", [openai_provider, anthropic_provider])
def test_l1_random_texts(make):
    rnd = random.Random(20261223)

    def some(least: int, most: int) -> str:
        return "".join(rnd.choices("abc", k=rnd.randint(least, most)))

    left = 0
    for _ in range(5000):
        param, first, second, fragment = (some(4, 7) for _ in range(4))
        secret = some(2, 9)
        text = "".join(rnd.choice((some(0, 9), param, first, second, fragment, secret, R)) for _ in range(7))
        rest, expected = _marked(text, [param, first, second, fragment, secret, R])
        redacted = make(f"http://h/v1;{param}?{first}&x={second}#{fragment}", secret=secret).redact(text)
        assert redacted.replace(R, "") == rest, (text, secret)
        assert redacted == expected, (text, secret)
        left += bool(rest)
    assert left > 1000  # the texts are not covered as a whole


@pytest.mark.parametrize("lists", [False, True], ids=["await_ready", "complete"])
@pytest.mark.parametrize("kind", KINDS)
def test_l2_the_key_after_its_beginning_in_the_address(failing, engine, monkeypatch, capsys, orch, kind, lists):  # noqa: F811
    if kind == "anthropic":
        pytest.importorskip("anthropic")
    monkeypatch.setattr(orch, "MCPClient", lambda *a, **kw: _WritingMCP())
    monkeypatch.setenv("L2_KEY", SECRET)
    failing.status, failing.lists, failing.paths = 401, lists, []
    failing.echo = lambda path: f"Incorrect API key={SECRET}"
    rc, log_text, blocked, detail = engine(P.make_provider("p", {
        "kind": kind, "base_url": f"http://127.0.0.1:{failing.server_address[1]}/v1?key={KEY_ID}",
        "api_key_env": "L2_KEY"}))
    console = capsys.readouterr()
    assert rc == 1 and [p for p in failing.paths if f"key={KEY_ID}" in p]
    texts = {"log": log_text, "BLOCKED.md": blocked, "detail": detail, "console": console.out + console.err}
    for name, text in texts.items():
        text = "".join(text.split())  # the console wraps its lines
        assert KEY_ID not in text and KEY_REST not in text, name
    assert f"Incorrect API {R}" in log_text and f"Incorrect API {R}" in blocked


# --- J6 (FR-01; audit-ee853b77 F-02, O-03): state files that are links ---

MARK = "text-of-the-target"
TARGET = f"- [ ] {MARK}\n{MARK}.py src/a.py SHIP\naigo-gui: {MARK}\n"
STATE = "ai/state"
WARNING = "state file {} is a link or no regular file; not read"


def call(name: str = "write_file", **arguments) -> P.Completion:
    """One tool call; link: the state files that the project code turns into links during it."""
    return P.Completion(text="", tool_calls=[P.ToolCall("call00001", name, arguments)])


def say(text: str) -> P.Completion:
    return P.Completion(text=text)


class _Recording:
    """A provider with scripted answers that records what it is asked."""

    def __init__(self, steps):
        self.steps, self.asked = list(steps), []

    async def await_ready(self, model, **kw):
        pass

    def live_context_window(self, model):
        return None

    async def complete(self, model, messages, tools, max_tokens=None):
        self.asked.append(json.dumps(messages))
        return self.steps.pop(0)


class Run:
    """main_async in project with scripted roles; the results of the last run as attributes."""

    def __init__(self, orch, project: Path, outside: Path, monkeypatch, capsys):
        self.orch, self.project, self.outside = orch, project, outside
        self.monkeypatch, self.capsys, self.targets, self.written = monkeypatch, capsys, [], []
        self.state = project / STATE

    def link(self, name: str) -> Path:
        """The state file name as a link to a new file outside with MARK."""
        target = self.outside / f"target-{len(self.targets)}"
        target.write_text(TARGET)
        self.targets.append(target)
        (self.state / name).unlink(missing_ok=True)
        (self.state / name).symlink_to(target)
        return target

    async def _call_tool(self, name, arguments):
        if "content" in arguments:
            self.written.append(arguments["path"])
            if not os.path.islink(arguments["path"]):
                Path(arguments["path"]).write_text(arguments["content"])
        for linked in arguments.get("link", ()):
            self.link(linked)
        for made in arguments.get("make", ()):
            (self.state / made).write_text("")
        return "ok"

    def __call__(self, worker, reviewer=(), mode="loop", task="a text task", **loop):
        config = self.project / "config.yaml"
        config.write_text(yaml.safe_dump({
            "omlx": {"base_url": "http://127.0.0.1:9/v1", "api_key": "local", "default_model": "m"},
            "loop": {"state_dir": STATE, "max_iterations": 1, "phase_max_iterations": 4, **loop}}))
        mcp = _WritingMCP()
        mcp.call_tool = self._call_tool
        roles = {"worker": _Recording(worker), "reviewer": _Recording(reviewer)}
        bindings = {r: P.Binding(r, "stub", p, "m") for r, p in roles.items()}
        self.monkeypatch.setattr(self.orch, "_resolve_bindings_capturing", lambda config, args: (bindings, []))
        self.monkeypatch.setattr(self.orch, "MCPClient", lambda servers, **kw: mcp)
        logging.getLogger("engine").handlers[:] = []
        self.capsys.readouterr()
        before = set(Path(self.state).parent.resolve().rglob("engine_*.LOG")) | set(self.state.glob("engine_*.LOG"))
        self.rc = asyncio.run(self.orch.main_async(argparse.Namespace(
            config=str(config), mode=mode, task=task, model=None, worker_model=None, reviewer_model=None,
            max_iterations=None, duration=None)))
        for handler in logging.getLogger("engine").handlers:
            handler.close()
        console = self.capsys.readouterr()
        self.console = console.out + console.err
        logs = set(self.state.glob("engine_*.LOG")) - before
        self.log = "".join(p.read_text() for p in logs)
        self.asked = {r: p.asked for r, p in roles.items()}
        return self

    def review_task(self) -> str:
        """What the reviewer is asked first, without its recipe."""
        return json.loads(self.asked["reviewer"][0])[1]["content"]

    def check(self, *names: str) -> None:
        """MARK in no output and no target changed; one warning in the log for each of names."""
        archives = [p.read_text() for d in ("ai/workspace/audit", "logs") for p in (self.project / d).glob("*")]
        state = [p.read_text() for p in self.state.iterdir() if p.is_file() and not p.is_symlink()]
        for text in (self.log, self.console, *self.asked["worker"], *self.asked["reviewer"], *archives, *state):
            assert MARK not in text
        assert [t.read_text() for t in self.targets] == [TARGET] * len(self.targets)
        for name in names:
            assert self.log.count(WARNING.format(name)) == 1, name
        assert self.log.count("WARNING state file ") == len(names)


@pytest.fixture
def go(orch, project, tmp_path_factory, monkeypatch, capsys):
    return Run(orch, project, tmp_path_factory.mktemp("outside"), monkeypatch, capsys)


def archived(project: Path) -> list[str]:
    return sorted(p.name for p in (project / "ai/workspace/audit").glob("*"))


def test_j6_the_audit_index(go):
    go.link("audit-index.md")
    (go.state / "audit-report.md").write_text("# Findings\n")
    go([say("done")], [say("SHIP")], task="audit 1a2b3c4d")
    go.check("audit-index.md")
    # change-0c72a526 (FR-02): no SHIP while the index is not read
    assert go.rc == 1 and "recipe set: audit" in go.log and archived(go.project) == []


def test_j6_the_audit_report(orch, go):
    (go.state / "audit-index.md").write_text("- [x] src/a.py\n")
    go.link("audit-report.md")
    report = str(go.state / "audit-report.md")
    assert orch._validate_audit_report_write("write_file", {"path": report, "content": "x"}, str(go.state)) is None
    go([call(path=NOTES, content="x"), say("done")], [say("SHIP")])
    go.check("audit-report.md")
    assert go.rc == 0 and archived(go.project) == [] and not (go.project / "ai/workspace/audit").exists()


@pytest.mark.parametrize("task", [None, f"{STATE}/task.md"])
def test_j6_the_task(go, task):
    go.link("task.md")
    go([say("done")], [say("SHIP")], task=task)
    go.check(*(["task.md"] if task is None else []))
    assert go.rc == 1 and go.asked == {"worker": [], "reviewer": []}
    assert ("no task provided" if task is None else WARNING.format("task.md")) in " ".join(go.console.split())


@pytest.mark.parametrize("mode", ["loop", "worker"])
def test_j6_a_stop(go, mode):
    go([call(path="src/a.py", content="a = 1\n", link=["STOP"]), say("done")], mode=mode)
    go.check("STOP")
    assert go.rc == 4 and "Requested by: unknown\n" in (go.state / "STOPPED.md").read_text()
    assert not os.path.lexists(go.state / "STOP")


def test_j6_the_request_of_a_linked_stop(orch, go):
    target = go.link("STOP")
    os.utime(target, (1, 1))
    entry = os.lstat(go.state / "STOP").st_mtime
    assert orch.stop_requested(str(go.state)) == {"requester": "unknown", "text": "", "mtime": entry}
    orch._remove_stale_stop(str(go.state), entry - 1, logging.getLogger("engine"))
    assert (go.state / "STOP").is_symlink()  # its own time counts, not the target's
    orch._remove_stale_stop(str(go.state), entry + 1, logging.getLogger("engine"))
    assert not os.path.lexists(go.state / "STOP") and target.read_text() == TARGET


NOTES = f"{STATE}/notes.txt"  # a write that is no deliverable


@pytest.mark.parametrize("mode", ["loop", "worker"])
def test_j6_a_blocked_run(go, mode):
    """A tracked work item: the engine would also name the stage to return to in the file."""
    task = go.project / "prompt-1a2b3c4d-x.md"
    task.write_text("# Prompt\n")
    step = call(path=NOTES, content="x", link=["BLOCKED.md"])
    go([step, say("done")] if mode == "loop" else [step] * 4, mode=mode, task=str(task))
    go.check("BLOCKED.md")
    assert go.rc == 1 and go.asked["reviewer"] == [] and (go.state / "BLOCKED.md").is_symlink()
    if mode == "loop":
        assert f"BLOCKED:\n{engine_control.NOT_READ}\n" in go.log and engine_control.NOT_READ in go.console


def test_j6_the_stage_to_return_to(orch, go):
    """The run is over; BLOCKED.md became a link afterwards (a worker run, or a failed review)."""
    go.link("BLOCKED.md")
    stage = argparse.Namespace(on_blocked="change")
    records = _records()
    orch._annotate_blocked_return(str(go.state), stage, "1a2b3c4d", 0, logging.getLogger("engine"))
    assert go.targets[0].read_text() == TARGET
    assert [r.getMessage() for r in records] == [WARNING.format("BLOCKED.md")]


def _records() -> list[logging.LogRecord]:
    """The records of the engine's logger from now on."""
    handler, records = logging.Handler(), []
    handler.emit = records.append
    logger = logging.getLogger("engine")
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    return records


def test_j6_the_feedback_of_a_review(go):
    go([say("done")], [call("read_file", path="src/a.py", link=["review-feedback.txt"]), say("REVISE")])
    go.check("review-feedback.txt")
    assert go.rc == 1


@pytest.mark.parametrize("exit_by", ["work-complete", "limit"])
def test_j6_a_work_summary_is_replaced_by_the_observed_writes(go, exit_by):
    """Without the manifest the gates would have nothing to check, and SHIP would pass."""
    step = call(path="src/a.py", content="def broken(:\n", link=["work-summary.txt"],
                make=["work-complete.txt"] if exit_by == "work-complete" else [])
    go([step] * 4, [say("SHIP")])
    go.check()
    summary = (go.state / "work-summary.txt").read_text()
    assert not (go.state / "work-summary.txt").is_symlink() and str(go.project / "src/a.py") in summary
    assert go.rc == 1 and "[SYNTAX GATE: FAIL]" in go.review_task() and not (go.state / ".complete").exists()


def test_j6_a_work_summary_without_an_observed_write(go):
    go([call(path=NOTES, content="x", link=["work-summary.txt"], make=["work-complete.txt"])], [say("SHIP")])
    go.check("work-summary.txt")
    assert "syntax gate: work-summary.txt is a link or no regular file; not read" in go.log
    assert "[SYNTAX GATE" not in go.review_task() and "[DELIVERABLES]" not in go.review_task()


def test_j6_the_appended_manifest(orch, go):
    go.link("work-summary.txt")
    written = go.project / "src" / "a.py"
    written.write_text("")
    records = _records()
    assert orch._append_observed_manifest(str(go.state), {str(written)}, "done", logging.getLogger("engine")) is False
    assert go.targets[0].read_text() == TARGET
    assert [r.getMessage() for r in records] == ["state file work-summary.txt is a link; nothing appended"]
    (go.state / "work-summary.txt").unlink()
    (go.state / "work-summary.txt").write_text("done")
    assert orch._append_observed_manifest(str(go.state), {str(written)}, "done", logging.getLogger("engine")) is True
    assert (go.state / "work-summary.txt").read_text().startswith("done\n\nORCHESTRATOR-APPENDED MANIFEST")


def test_j6_the_log_of_the_run(orch, go, monkeypatch):
    """The engine opens its log for appending: a link with this name is replaced."""
    class Clock(orch.datetime.datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 12, 23, 10, 0, 0, tzinfo=tz)
    monkeypatch.setattr(orch.datetime, "datetime", Clock)
    go.link("engine_20261223-100000.LOG")
    logging.getLogger("engine").handlers[:] = []
    orch.setup_logging(str(go.state)).info("a line")
    assert go.targets[0].read_text() == TARGET
    assert "a line" in (go.state / "engine_20261223-100000.LOG").read_text()


def test_j6_a_reader_and_its_edge_cases(orch, go, monkeypatch):
    path = go.state / "review-feedback.txt"
    records = _records()
    assert orch.read_state(str(go.state), path.name) == "" and records == []  # absent: no warning
    path.write_bytes(b" one\r\ntwo\rthree \xff\n")
    assert orch.read_state(str(go.state), path.name) == "one\ntwo\nthree \ufffd"
    real, tries = plainfiles.open_plain, []

    def replaced(p):  # another process replaces the file during the first open
        tries.append(p)
        if len(tries) == 1:
            raise plainfiles.NotPlainError("replaced while it was opened")
        return real(p)

    monkeypatch.setattr(plainfiles, "open_plain", replaced)
    assert orch.read_state(str(go.state), path.name).startswith("one") and len(tries) == 2 and records == []
    monkeypatch.undo()
    path.unlink()
    path.symlink_to(go.outside / "missing")  # a dangling link, and a folder
    (go.state / "task.md").mkdir()
    for _ in range(2):
        assert orch.read_state(str(go.state), path.name) == "" == orch.read_state(str(go.state), "task.md")
    assert [r.getMessage() for r in records] == [WARNING.format(path.name), WARNING.format("task.md")]
    assert not (go.outside / "missing").exists()


def test_j6_windows_line_ends_and_invalid_utf8_in_a_summary(orch, go):
    (go.project / "src" / "a.py").write_text("a = 1\n")
    (go.state / "work-summary.txt").write_bytes(b"\xff\r\n  src/a.py\r\n")
    log = logging.getLogger("engine")
    assert orch._extract_deliverables(str(go.state), log) == {str(go.project / "src" / "a.py")}
    assert gates.syntax_check(str(go.state), log, str(go.project))[1] == 1


# --- J7 (FR-01): the copies into the archives ---

def test_j7_earlier_logs(orch, go, capsys):
    data = b"\xff one\r\n" * 5
    log = go.state / "engine_1.LOG"
    log.write_bytes(data)
    log.chmod(0o640)
    os.utime(log, (1_700_000_000, 1_700_000_001))
    go.link("engine_2.LOG")
    (go.state / "engine_3.LOG").write_text("three")
    (go.state / "engine_4.LOG").write_text("four")
    (go.state / "engine_5.LOG").symlink_to(go.outside / "missing-source")
    (go.state / "folder.log").mkdir()
    out = go.project / "logs"
    out.mkdir()
    (out / "engine_3.LOG").symlink_to(go.outside / "missing")
    (out / "engine_4.LOG").write_text("archived before")
    notes: list[str] = []
    assert orch.archive_prior_logs(str(go.state), str(out), notes=notes) == 1
    assert sorted(os.listdir(out)) == ["engine_1.LOG", "engine_3.LOG", "engine_4.LOG"]
    copy = out / "engine_1.LOG"
    assert copy.read_bytes() == data and copy.stat().st_mtime == 1_700_000_001
    assert copy.stat().st_mode & 0o777 == 0o640
    assert not (go.outside / "missing").exists() and (out / "engine_4.LOG").read_text() == "archived before"
    assert notes == [f"log archive: {WARNING.format(n)}" for n in ("engine_2.LOG", "engine_5.LOG")]
    console = " ".join(capsys.readouterr().out.split())
    assert all(note in console for note in notes) and MARK not in console
    assert "could not copy" not in console


def test_j7_the_warnings_of_earlier_logs_are_in_the_log_of_the_run(go):
    go.link("engine_2.LOG")
    go([say("done")], [say("SHIP")], log_archive_dir="logs")
    assert go.rc == 0 and list((go.project / "logs").iterdir()) == []
    assert go.log.count(f"log archive: {WARNING.format('engine_2.LOG')}") == 1 and MARK not in go.log


def _archive_audit(orch, go):
    records = _records()
    orch._archive_audit_artifacts(str(go.state), "audit-1a2b3c4d-task.md", logging.getLogger("engine"),
                                  project_root=str(go.project))
    return [r.getMessage() for r in records if r.levelno == logging.WARNING]


def test_j7_an_audit(orch, go):
    folder = go.project / "ai/workspace/audit"
    for name, data in (("audit-index.md", b"- [x] a\r\n\xff"), ("audit-report.md", b"# Findings\r\n\xff")):
        (go.state / name).write_bytes(data)
        os.utime(go.state / name, (1_700_000_000, 1_700_000_001))
    assert _archive_audit(orch, go) == []
    for name in ("index", "report"):
        copy = folder / f"audit-1a2b3c4d-{name}.md"
        assert copy.read_bytes() == (go.state / f"audit-{name}.md").read_bytes()
        assert copy.stat().st_mtime == 1_700_000_001
        copy.unlink()
        copy.symlink_to(go.outside / f"missing-{name}")  # a dangling link takes the name
    _archive_audit(orch, go)
    assert archived(go.project) == [f"audit-1a2b3c4d-{n}.md" for n in ("index-2", "index", "report-2", "report")]
    assert not list(go.outside.iterdir())


@pytest.mark.parametrize("linked, kept", [("audit-index.md", ["audit-1a2b3c4d-report.md"]), ("audit-report.md", [])])
def test_j7_a_linked_part_of_an_audit(orch, go, linked, kept):
    for name in ("audit-index.md", "audit-report.md"):
        (go.state / name).write_text("text\n")
    go.link(linked)
    warnings = _archive_audit(orch, go)
    assert archived(go.project) == kept and go.targets[0].read_text() == TARGET
    assert warnings.count(WARNING.format(linked)) == 1 and not [w for w in warnings if str(go.outside) in w]


def test_j7_a_destination_that_appears_meanwhile(orch, go):
    """The write itself refuses a name that is taken."""
    dst = go.project / "taken"
    dst.symlink_to(go.outside / "missing")
    (go.state / "engine_1.LOG").write_text("one")
    with pytest.raises(FileExistsError):
        orch._write_new(str(dst), b"one", str(go.state / "engine_1.LOG"))
    assert not (go.outside / "missing").exists()


# --- J8 (FR-01): a state folder that is a link ---

def audit_state(state: Path) -> None:
    (state / "engine_1.LOG").write_text("an earlier log")
    (state / "audit-index.md").write_text("- [x] src/a.py\n")
    (state / "audit-report.md").write_text("# Findings\n")


AUDIT_COPIES = ["audit-1a2b3c4d-index.md", "audit-1a2b3c4d-report.md"]
NO_ARCHIVE = "is or passes through a link; nothing is copied into an archive"


def audit_run(go, **loop):
    return go([say("done")], [say("SHIP")], task=str(go.project / "audit-1a2b3c4d-task.md"),
              **{"log_archive_dir": "logs", **loop})


@pytest.mark.parametrize("logs", ["logs", None])
@pytest.mark.parametrize("linked", [STATE, "ai"])
def test_j8_a_linked_state_folder(go, linked, logs):
    (go.project / "audit-1a2b3c4d-task.md").write_text("# Audit\n")
    audit_state(go.state)
    (go.project / linked).rename(go.outside / "moved")
    (go.project / linked).symlink_to(go.outside / "moved")
    audit_run(go, log_archive_dir=logs)
    assert go.rc == 0 and (go.state / ".complete").exists() and "SHIPPED" in go.log
    assert archived(go.project) == [] and not (go.project / "logs").exists()
    assert go.log.count(NO_ARCHIVE) == 1 and "WARNING state file" not in go.log


@pytest.mark.parametrize("case", ["linked root", "outside"])
def test_j8_a_state_folder_that_is_archived(orch, go, monkeypatch, case):
    if case == "linked root":
        (go.outside / "root").symlink_to(go.project)
        go.project = go.outside / "root"
        go.state = go.project / STATE
        monkeypatch.chdir(go.project)
        loop = {}
    else:
        go.state = go.outside / "state"
        go.state.mkdir()
        loop = {"state_dir": str(go.state)}
    (go.project / "audit-1a2b3c4d-task.md").write_text("# Audit\n")
    audit_state(go.state)
    audit_run(go, **loop)
    assert go.rc == 0 and NO_ARCHIVE not in go.log
    assert archived(go.project) == AUDIT_COPIES and (go.project / "logs" / "engine_1.LOG").read_text() == "an earlier log"
    # the same with the root as the caller writes it
    assert orch.archive_prior_logs(str(go.state), str(go.project / "more"), project_root=str(go.project)) >= 1


def test_j8_without_a_project_root(orch, go):
    """Existing calls keep their meaning: without the root the folder is not checked."""
    audit_state(go.state)
    go.state.rename(go.outside / "moved")
    go.state.symlink_to(go.outside / "moved")
    assert orch.archive_prior_logs(str(go.state), str(go.project / "logs")) == 1
    orch._archive_audit_artifacts(str(go.state), "audit-1a2b3c4d-task.md", logging.getLogger("engine"))
    assert archived(go.project) == AUDIT_COPIES


# --- L3 (change-0c72a526 FR-02; audit-9981cccd F-02): no SHIP while the audit index is not read ---

INDEX = "audit-index.md"
CHECKED = f"- [x] {MARK}\n"
NOT_READ = "audit-index.md is a link or no regular file and is not read"


def refused(go, line: str) -> None:
    """The run ended without SHIP because of the index; line: the start of its line on the console."""
    go.check(INDEX)
    assert go.rc == 1 and not (go.state / ".complete").exists() and archived(go.project) == []
    feedback = (go.state / "review-feedback.txt").read_text()
    assert feedback.startswith(NOT_READ) and "SHIPPED" not in go.log
    console = " ".join(go.console.split())
    assert f"{line}: {INDEX} is not read" in console and "item count changed" not in console + go.log
    assert not [t for t in (feedback, go.log, "".join(go.console.split())) if str(go.outside) in t]


@pytest.mark.parametrize("text", [TARGET, CHECKED, f"{MARK}\n", None], ids=["open", "checked", "no items", "folder"])
def test_l3_from_the_start(go, text):
    target = go.outside / "index"
    if text is None:
        (go.state / INDEX).mkdir()
    else:
        target.write_text(text)
        (go.state / INDEX).symlink_to(target)
    (go.state / "audit-report.md").write_text("# Findings\n")
    go([say("done")], [say("SHIP")])
    refused(go, "audit scope lock")
    assert "recipe set: audit" in go.log and (text is None or target.read_text() == text)


@pytest.mark.parametrize("before", [CHECKED.replace(MARK, "src/a.py"), None], ids=["audit", "loop"])
@pytest.mark.parametrize("phase, line", [("work", "audit scope lock"), ("review", "audit SHIP gate")])
def test_l3_during_the_run(go, before, phase, line):
    """The link appears in an audit run in place of the index, or in a loop run."""
    if before:
        (go.state / INDEX).write_text(before)
        (go.state / "audit-report.md").write_text("# Findings\n")
    step = call("read_file" if phase == "review" else "write_file", path=NOTES, link=[INDEX])
    go([step, say("done")] if phase == "work" else [say("done")],
       [say("SHIP")] if phase == "work" else [step, say("SHIP")])
    refused(go, line)
    assert f"recipe set: {'audit' if before else 'loop'}" in go.log
    assert len(go.asked["reviewer"]) == (0 if phase == "work" else 2)


def test_l3_the_index_is_replaced_by_a_regular_file(orch, go):
    log = logging.getLogger("engine")
    go.link(INDEX)
    assert [orch._check_audit_scope(str(go.state), n, log) for n in (None, 1)] == [orch._INDEX_NOT_READ] * 2
    (go.state / INDEX).unlink()
    (go.state / INDEX).write_text("- [ ] a\n- [ ] b\n")
    assert [orch._check_audit_scope(str(go.state), n, log) for n in (None, 2)] == [None, None]
    assert "item count changed from 1 to 2" in orch._check_audit_scope(str(go.state), 1, log)


@pytest.mark.parametrize("index, rc, recipes", [
    ("- [x] src/a.py\n", 0, "audit"), ("- [ ] src/a.py\n", 1, "audit"), (None, 0, "loop"), ("dangling", 0, "loop")])
def test_l3_every_other_state_has_the_effect_it_had(go, index, rc, recipes):
    if index == "dangling":
        (go.state / INDEX).symlink_to(go.outside / "missing")
    elif index:
        (go.state / INDEX).write_text(index)
    go([say("done")], [say("SHIP")])
    assert go.rc == rc and (go.state / ".complete").exists() is (rc == 0)
    assert f"recipe set: {recipes}" in go.log and NOT_READ not in go.log
    assert len(archived(go.project)) == (2 if recipes == "audit" and rc == 0 else 0)
    if rc:
        assert (go.state / "review-feedback.txt").read_text().startswith("Coverage incomplete: 1 item(s)")
