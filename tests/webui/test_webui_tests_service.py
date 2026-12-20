"""Test runner service of the web GUI (change-c33c9452 FR-01, FR-02).

V1 to V9 of prompt-c33c9452: test targets from ai/config.yaml and the
built-in target, runs of stub prepare, run and collect scripts, statuses,
the pytest summary, refusals, cancel and timeout, the records under
<state_dir>/tests/ and the engine reset, {targets} and {python}.

R1 to R3 and R5 of prompt-6a770fc6 (change-6a770fc6 FR-01, FR-03): long
output lines, '\\r' progress output, exceptions during a run, and targets
starting with '@'.
"""

from __future__ import annotations

import asyncio
import json
import os
import signal
import sys
import time
from pathlib import Path

import pytest
import yaml

from webui_support import REPO

from services import tests as tests_service
from services.tests import TestRunError


def write_config(root: Path, webui: dict | None) -> None:
    (root / "ai").mkdir(parents=True, exist_ok=True)
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump({"webui": webui} if webui is not None else {}))


def stub(root: Path, name: str, lines: list[str], code: int = 0, sleep: float = 0.0) -> str:
    """A stub command script: prints lines, sleeps, exits with code."""
    body = ["import sys, time"]
    body += [f"print({line!r}, flush=True)" for line in lines]
    if sleep:
        body.append(f"time.sleep({sleep})")
    body.append(f"sys.exit({code})")
    (root / name).write_text("\n".join(body) + "\n")
    return name


def target(name: str = "t", prepare: str = "", run: str = "", collect: str = "",
           levels: list[str] | None = None, **extra) -> dict:
    return {"name": name, "prepare": prepare, "run": run, "collect": collect,
            "levels": levels or ["targeted", "full suite"], **extra}


@pytest.fixture
def root(tmp_path: Path) -> Path:
    r = tmp_path / "proj"
    (r / "ai" / "state").mkdir(parents=True)
    return r


@pytest.fixture(autouse=True)
def engine_idle(monkeypatch):
    """The engine is idle unless a test says otherwise."""
    monkeypatch.setattr(tests_service, "engine_running", lambda _root: False)


class Events:
    def __init__(self) -> None:
        self.items: list[tuple[str, dict]] = []

    def __call__(self, event_type: str, data) -> None:
        self.items.append((event_type, data))

    def lines(self) -> list[str]:
        return [line for t, d in self.items if t == "tests.output" for line in d["lines"]]


def run(root: Path, *args, events: Events | None = None, **kw) -> dict:
    runner = tests_service.Runner(root, events or Events())
    return asyncio.run(runner.run(*args, **kw))


# --- V1 (FR-01) ---

def test_v1_builtin_when_absent(root):
    write_config(root, {"port": 8731})
    got = tests_service.targets(root)
    assert got["builtin"] is True and got["errors"] == []
    assert [(t["name"], t["prepare"], t["run"], t["collect"], t["levels"]) for t in got["targets"]] == [
        ("local", "", "{python} -m pytest -q {targets}", "", ["targeted", "integration", "full suite"])]


def test_v1_builtin_without_config_file(tmp_path):
    assert tests_service.targets(tmp_path)["builtin"] is True


def test_v1_builtin_when_empty(root):
    write_config(root, {"test_targets": []})
    got = tests_service.targets(root)
    assert got["builtin"] is True and [t["name"] for t in got["targets"]] == ["local"]


def test_v1_configured_list_replaces_builtin(root):
    write_config(root, {"test_targets": [target("unit", run="x"), target("device", run="y", levels=["system"],
                                                                          location="ssh: root@host")]})
    got = tests_service.targets(root)
    assert got["builtin"] is False and got["errors"] == []
    assert [t["name"] for t in got["targets"]] == ["unit", "device"]
    assert got["targets"][1]["location"] == "ssh: root@host"
    assert got["targets"][0]["timeout_seconds"] == 3600


def test_v1_invalid_entries_listed_not_offered(root):
    write_config(root, {"test_targets": [target("ok", run="x"), {"name": "norun", "levels": ["a"]},
                                         {"name": "nolevels2", "run": "x", "levels": []}]})
    got = tests_service.targets(root)
    assert [t["name"] for t in got["targets"]] == ["ok"]
    assert "norun: run: required: a non-empty command" in got["errors"]
    assert "nolevels2: levels: must be a non-empty list of strings" in got["errors"]
    assert len(got["errors"]) == 2


def test_v1_more_rules(root):
    write_config(root, {"test_targets": [{"run": "x", "levels": ["a"]}, target("dup", run="x"),
                                         target("dup", run="y"), target("to", run="x", timeout_seconds=0)]})
    got = tests_service.targets(root)
    assert [t["name"] for t in got["targets"]] == ["dup"]
    assert got["errors"] == ["0: name: must be a non-empty string", "dup: name: used by an earlier target",
                             "to: timeout_seconds: must be a positive integer"]


# --- V2 (FR-02) ---

def test_v2_pass_runs_all_steps_in_order(root):
    stub(root, "prep.py", ["prep 1"])
    stub(root, "runit.py", ["run 1", "run 2"])
    stub(root, "coll.py", ["coll 1"])
    write_config(root, {"test_targets": [target(prepare="{python} prep.py", run="{python} runit.py {targets}",
                                                collect="{python} coll.py")]})
    events = Events()
    rec = run(root, "aaaaaaa1", "t", "targeted", [], events=events)
    assert rec["status"] == "pass" and rec["uuid"] == "aaaaaaa1"
    lines = [ln for ln in events.lines() if not ln.startswith("$ ")]
    assert lines == ["prep 1", "run 1", "run 2", "coll 1"]
    assert events.items[-1][1]["ended"] is True and events.items[-1][1]["status"] == "pass"
    stored = json.loads((root / "ai" / "state" / "tests" / f"{rec['id']}.json").read_text())
    assert stored["exit_codes"] == {"prepare": 0, "run": 0, "collect": 0}
    assert stored["commands"]["run"] == [sys.executable, "runit.py"]
    assert stored["commands"]["prepare"] == [sys.executable, "prep.py"]
    assert stored["ended"] and stored["started"] and stored["status"] == "pass"
    assert stored["id"].startswith("t-") and len(stored["id"]) == 10
    assert "run 2" in stored["output"]


def test_v2_output_events_are_batched(root, monkeypatch):
    stub(root, "many.py", [f"line {i}" for i in range(50)])
    write_config(root, {"test_targets": [target(run="{python} many.py")]})
    events = Events()
    run(root, None, "t", "targeted", [], events=events)
    assert len(events.items) < 50
    assert [ln for ln in events.lines() if ln.startswith("line")] == [f"line {i}" for i in range(50)]


# --- V3 (FR-02) ---

def test_v3_run_fails_collect_still_runs(root):
    stub(root, "bad.py", ["F"], code=1)
    stub(root, "coll.py", ["collected"])
    write_config(root, {"test_targets": [target(run="{python} bad.py", collect="{python} coll.py")]})
    events = Events()
    rec = run(root, None, "t", "targeted", [], events=events)
    assert rec["status"] == "fail"
    assert rec["exit_codes"] == {"run": 1, "collect": 0}
    assert "collected" in events.lines()


def test_v3_prepare_fails_nothing_else(root):
    stub(root, "bad.py", ["P"], code=1)
    stub(root, "runit.py", ["RUN"])
    write_config(root, {"test_targets": [target(prepare="{python} bad.py", run="{python} runit.py",
                                                collect="{python} runit.py")]})
    events = Events()
    rec = run(root, None, "t", "targeted", [], events=events)
    assert rec["status"] == "error" and rec["exit_codes"] == {"prepare": 1}
    assert "RUN" not in events.lines()


def test_v3_collect_fails_after_pass(root):
    stub(root, "ok.py", ["ok"])
    stub(root, "bad.py", ["c"], code=2)
    write_config(root, {"test_targets": [target(run="{python} ok.py", collect="{python} bad.py")]})
    rec = run(root, None, "t", "targeted", [])
    assert rec["status"] == "error" and rec["exit_codes"] == {"run": 0, "collect": 2}


def test_v3_collect_fails_after_fail_stays_fail(root):
    stub(root, "bad.py", ["c"], code=1)
    write_config(root, {"test_targets": [target(run="{python} bad.py", collect="{python} bad.py")]})
    assert run(root, None, "t", "targeted", [])["status"] == "fail"


def test_v3_missing_executable_is_error(root):
    write_config(root, {"test_targets": [target(run="no-such-command-c33c9452 x")]})
    rec = run(root, None, "t", "targeted", [])
    assert rec["status"] == "error" and "could not start" in rec["message"]


# --- V4 (FR-02) ---

def test_v4_summary_parsing():
    assert tests_service.parse_counts(["x", "== 3 passed, 1 failed, 2 skipped in 0.5s =="]) == {
        "passed": 3, "failed": 1, "errors": 0, "skipped": 2}
    assert tests_service.parse_counts(["1 error"]) == {"passed": 0, "failed": 0, "errors": 1, "skipped": 0}
    assert tests_service.parse_counts(["2 passed", "later: 4 passed, 2 errors in 1s"]) == {
        "passed": 4, "failed": 0, "errors": 2, "skipped": 0}
    assert tests_service.parse_counts(["no summary here"]) is None


def test_v4_counts_in_record(root):
    stub(root, "fake.py", ["==== 3 passed, 1 failed, 2 skipped in 0.5s ===="], code=1)
    write_config(root, {"test_targets": [target(run="{python} fake.py")]})
    rec = run(root, None, "t", "targeted", [])
    assert rec["counts"] == {"passed": 3, "failed": 1, "errors": 0, "skipped": 2}


# --- V5 (FR-02) ---

def test_v5_refusals(root, monkeypatch):
    stub(root, "slow.py", ["s"], sleep=30)
    write_config(root, {"test_targets": [target(run="{python} slow.py")]})

    async def go():
        runner = tests_service.Runner(root, Events())
        runner.start(None, "t", "targeted", [])
        with pytest.raises(TestRunError, match="a test run is in progress"):
            runner.start(None, "t", "targeted", [])
        await runner.cancel()

    asyncio.run(go())

    runner = tests_service.Runner(root, Events())
    with pytest.raises(TestRunError, match="unknown test target: nope") as e:
        runner.start(None, "nope", "targeted", [])
    assert e.value.status == 409
    with pytest.raises(TestRunError, match="unknown level for t: system"):
        runner.start(None, "t", "system", [])
    monkeypatch.setattr(tests_service, "engine_running", lambda _root: True)
    with pytest.raises(TestRunError, match="an engine run is in progress"):
        runner.start(None, "t", "targeted", [])
    assert runner.record is None and runner.task is None  # nothing started


def test_v5_engine_state_running_refuses(root, monkeypatch):
    """The real engine_running reads engine_control.engine_state (stubbed)."""
    monkeypatch.undo()
    monkeypatch.setattr(tests_service.engine_control, "engine_state", lambda _d: {"status": "running"})
    write_config(root, {})
    with pytest.raises(TestRunError, match="engine run"):
        tests_service.Runner(root, Events()).start(None, "local", "full suite", [])


# --- V6 (FR-02) ---

def test_v6_cancel_ends_the_process_group(root):
    # the child starts a grandchild in the same process group and records its pid
    (root / "tree.py").write_text(
        "import subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'],\n"
        "                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
        "open('grandchild.pid', 'w').write(str(p.pid))\n"
        "print('started', flush=True)\n"
        "time.sleep(60)\n")
    write_config(root, {"test_targets": [target(run="{python} tree.py", collect="{python} tree.py")]})

    async def go():
        runner = tests_service.Runner(root, Events())
        runner.start(None, "t", "targeted", [])
        for _ in range(200):
            if (root / "grandchild.pid").exists() and "started" in runner.output:
                break
            await asyncio.sleep(0.05)
        rec = await runner.cancel()
        return rec, runner.active

    t0 = time.monotonic()
    rec, active = asyncio.run(go())
    pid = int((root / "grandchild.pid").read_text())
    try:
        assert rec["status"] == "cancelled" and active is None
        assert "collect" not in rec["exit_codes"]
        assert time.monotonic() - t0 < 20
        for _ in range(100):  # the grandchild has the same process group: it is ended too
            try:
                os.kill(pid, 0)
            except ProcessLookupError:
                break
            time.sleep(0.05)
        else:
            pytest.fail("the grandchild survived the cancel")
    finally:
        try:
            os.kill(pid, signal.SIGKILL)
        except ProcessLookupError:
            pass


def test_v6_timeout(root):
    stub(root, "slow.py", ["s"], sleep=30)
    write_config(root, {"test_targets": [target(run="{python} slow.py", timeout_seconds=1)]})
    t0 = time.monotonic()
    rec = run(root, None, "t", "targeted", [])
    assert rec["status"] == "error" and "timeout" in rec["message"]
    assert time.monotonic() - t0 < 15


# --- V7 (FR-02) ---

def test_v7_engine_reset_keeps_test_records(root):
    stub(root, "ok.py", ["ok"])
    write_config(root, {"test_targets": [target(run="{python} ok.py")]})
    rec = run(root, None, "t", "targeted", [])
    state = root / "ai" / "state"
    (state / "task.md").write_text("x")
    engine_src = str(REPO / "ai" / "engine" / "src")
    added = engine_src not in sys.path
    if added:
        sys.path.append(engine_src)
    try:
        import orchestrator
        assert orchestrator.reset_state(str(state)) == 0
    finally:
        if added:
            sys.path.remove(engine_src)
    assert not (state / "task.md").exists()
    assert (state / "tests" / f"{rec['id']}.json").is_file()


# --- V8 (FR-02) ---

def test_v8_targets_with_space_one_argument_each(root):
    (root / "tests" / "a dir").mkdir(parents=True)
    (root / "tests" / "a dir" / "test_x.py").write_text("")
    (root / "tests" / "test_y.py").write_text("")
    argv = tests_service.substitute("{python} -m pytest -q {targets}", "/py", ["tests/a dir/test_x.py",
                                                                              "tests/test_y.py"])
    assert argv == ["/py", "-m", "pytest", "-q", "tests/a dir/test_x.py", "tests/test_y.py"]
    assert tests_service.substitute("{python} -m pytest -q {targets}", "/p y/python", []) == [
        "/p y/python", "-m", "pytest", "-q"]
    assert tests_service.substitute("", "/py", ["x"]) == []
    # through a run: the argument list in the record
    (root / "echo.py").write_text("import sys\nprint(len(sys.argv) - 1, flush=True)\n")
    write_config(root, {"test_targets": [target(run="{python} echo.py {targets}")]})
    rec = run(root, None, "t", "targeted", ["tests/a dir/test_x.py", "tests/test_y.py"])
    assert rec["commands"]["run"][-2:] == ["tests/a dir/test_x.py", "tests/test_y.py"]
    assert "2" in rec["output"]


def test_v8_python_rule(root, monkeypatch):
    write_config(root, {})
    assert tests_service.python(root) == sys.executable
    write_config(root, {"python": "/opt/py/bin/python"})
    assert tests_service.python(root) == "/opt/py/bin/python"
    monkeypatch.setenv("HOME", "/home/someone")
    write_config(root, {"python": "~/.venvs/ael/bin/python"})
    assert tests_service.python(root) == "/home/someone/.venvs/ael/bin/python"
    write_config(root, {"python": "/opt/py/bin/python", "test_targets": [target(run="{python} -V")]})
    rec = tests_service.commands(tests_service.find_target(root, "t"), tests_service.python(root), [])
    assert rec["run"] == ["/opt/py/bin/python", "-V"]


def test_v8_targets_validation(root):
    (root / "tests").mkdir()
    (root / "tests" / "test_a.py").write_text("")
    assert tests_service.validate_targets(root, ["tests/test_a.py", " ", "tests"]) == ["tests/test_a.py", "tests"]
    (root / "-k").write_text("")  # exists: refused for its leading '-'
    for bad in ("../x", "/etc", "-k", "tests/missing.py", "tests/../tests"):
        with pytest.raises(TestRunError) as e:
            tests_service.validate_targets(root, [bad])
        assert e.value.status == 400 and e.value.field == "targets"
    with pytest.raises(TestRunError):
        tests_service.validate_targets(root, "tests")


# --- V9 (FR-02) ---

def test_v9_record_without_ended_is_interrupted(root):
    folder = root / "ai" / "state" / "tests"
    folder.mkdir(parents=True)
    (folder / "t-0000000a.json").write_text(json.dumps({"id": "t-0000000a", "uuid": "aaaaaaa1", "status": "running",
                                                         "started": "2026-12-19T10:00:00+00:00", "ended": None}))
    (folder / "t-0000000b.json").write_text(json.dumps({"id": "t-0000000b", "uuid": "bbbbbbb2", "status": "pass",
                                                         "started": "2026-12-19T11:00:00+00:00",
                                                         "ended": "2026-12-19T11:01:00+00:00", "output": ["x"]}))
    (folder / "junk.json").write_text("{")
    listed = tests_service.runs(root)
    assert [(r["id"], r["status"]) for r in listed] == [("t-0000000b", "pass"), ("t-0000000a", "interrupted")]
    assert "output" not in listed[0]
    assert [r["id"] for r in tests_service.runs(root, uuid="aaaaaaa1")] == ["t-0000000a"]
    assert tests_service.runs(root, active_id="t-0000000a")[1]["status"] == "running"
    assert tests_service.read_run(root, "t-0000000b")["output"] == ["x"]
    assert tests_service.read_run(root, "../x") is None


# --- R1 to R3, R5 (change-6a770fc6 FR-01, FR-03) ---

def group_gone(pid: int, wait: float = 5.0) -> bool:
    """True when the process group pid has no process left (waits up to wait s)."""
    end = time.monotonic() + wait
    while time.monotonic() < end:
        try:
            os.killpg(pid, 0)
        except ProcessLookupError:
            return True
        time.sleep(0.05)
    return False


def long_line_script(root: Path, name: str) -> str:
    """Prints a 70,000-byte line, then 'ok', records its pid (= its process group) and exits 1."""
    (root / name).write_text(
        "import os, sys\n"
        f"open({name + '.pid'!r}, 'w').write(str(os.getpid()))\n"
        "sys.stdout.write('x' * 70000 + '\\n')\n"
        "print('ok', flush=True)\n"
        "sys.exit(1)\n")
    return name


@pytest.mark.parametrize("step", ["run", "prepare"])
def test_r1_long_output_line(root, step):
    long_line_script(root, "long.py")
    stub(root, "after.py", ["after"])
    write_config(root, {"test_targets": [target(**{step: "{python} long.py"},
                                                **({"run": "{python} after.py"} if step == "prepare" else {}))]})
    events = Events()
    rec = run(root, None, "t", "targeted", [], events=events)
    if step == "run":
        assert rec["status"] == "fail" and rec["exit_codes"] == {"run": 1}
    else:
        assert rec["status"] == "error" and rec["exit_codes"] == {"prepare": 1}
        assert rec["message"] == "prepare: exit status 1" and "after" not in events.lines()
    cut = "x" * tests_service.MAX_LINE + " [line cut]"
    assert cut in rec["output"] and cut in events.lines()
    assert "ok" in rec["output"]
    assert all(len(line) <= tests_service.MAX_LINE + len(" [line cut]") for line in rec["output"])
    assert group_gone(int((root / "long.py.pid").read_text()))
    stored = json.loads((root / "ai" / "state" / "tests" / f"{rec['id']}.json").read_text())
    assert stored["status"] == rec["status"] and stored["ended"]


def test_r1_line_splitter_bounds():
    split = tests_service.LineSplitter()
    out = []
    for _ in range(10):  # one 655,360-character line in chunks
        out += split.feed("y" * 65536)
        assert len(split.pending) <= tests_service.MAX_LINE + 65536
    out += split.feed("tail\nnext")
    out += split.end()
    assert out == ["y" * tests_service.MAX_LINE + " [line cut]", "next"]


def test_r2_carriage_return_progress(root):
    # 200 KB of '\r' progress updates without a newline, then a final line
    (root / "prog.py").write_text(
        "import sys\n"
        "for i in range(20000):\n"
        "    sys.stdout.write(f'progress {i:5d}\\r')\n"
        "sys.stdout.write('done\\r\\n')\n"
        "sys.stdout.flush()\n")
    write_config(root, {"test_targets": [target(run="{python} prog.py")]})
    rec = run(root, None, "t", "targeted", [])
    assert rec["status"] == "pass" and rec["exit_codes"] == {"run": 0}
    assert rec["output"][-2:] == ["progress 19999", "done"]
    assert "" not in rec["output"]  # '\r\n' is one line end
    assert all(len(line) <= tests_service.MAX_LINE for line in rec["output"])


def test_r2_split_across_chunks_and_utf8():
    split = tests_service.LineSplitter()
    assert split.feed("a\r") == ["a"]
    assert split.feed("\nb\rc") == ["b"]  # '\r' then '\n' in the next chunk: one line end
    assert split.end() == ["c"]
    # a multi-byte character split between two chunks is decoded whole
    import codecs
    decoder = codecs.getincrementaldecoder("utf-8")(errors="replace")
    data = "\u00e9t\u00e9\n".encode()
    text = decoder.decode(data[:1]) + decoder.decode(data[1:]) + decoder.decode(b"", final=True)
    assert tests_service.LineSplitter().feed(text) == ["\u00e9t\u00e9"]


def test_r2_utf8_across_read_chunks(root, monkeypatch):
    monkeypatch.setattr(tests_service, "READ_CHUNK", 1)
    stub(root, "u.py", ["\u00e9t\u00e9 \u2713"])
    write_config(root, {"test_targets": [target(run="{python} u.py")]})
    rec = run(root, None, "t", "targeted", [])
    assert rec["status"] == "pass" and "\u00e9t\u00e9 \u2713" in rec["output"]


class FailingStdout:
    """A process's stdout whose second read raises error."""

    def __init__(self, real, error: Exception) -> None:
        self.real, self.error, self.calls = real, error, 0

    async def read(self, n: int) -> bytes:
        self.calls += 1
        if self.calls == 2:
            raise self.error
        return await self.real.read(n)


def tree_script(root: Path) -> None:
    """A command that starts a grandchild in its process group, records both pids and waits."""
    (root / "tree.py").write_text(
        "import os, subprocess, sys, time\n"
        "p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'],\n"
        "                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)\n"
        "open('tree.pid', 'w').write(f'{os.getpid()} {p.pid}')\n"
        "print('started', flush=True)\n"
        "time.sleep(60)\n")


@pytest.mark.parametrize("error", [OSError(5, "Input/output error"), RuntimeError("boom\nsecond line")])
def test_r3_exception_during_a_command(root, monkeypatch, error):
    tree_script(root)
    stub(root, "coll.py", ["collected"])
    write_config(root, {"test_targets": [target(run="{python} tree.py", collect="{python} coll.py")]})
    real = asyncio.create_subprocess_exec

    async def patched(*args, **kw):
        proc = await real(*args, **kw)
        proc.stdout = FailingStdout(proc.stdout, error)
        return proc

    monkeypatch.setattr(tests_service.asyncio, "create_subprocess_exec", patched)

    async def go():
        runner = tests_service.Runner(root, Events())
        rec = await asyncio.wait_for(runner.run(None, "t", "targeted", []), 30)
        return rec, runner

    rec, runner = asyncio.run(go())
    pid, grandchild = map(int, (root / "tree.pid").read_text().split())
    try:
        assert rec["status"] == "error"
        first = str(error).splitlines()[0]
        assert rec["message"] == f"run: {type(error).__name__}: {first}"
        assert "collect" not in rec["exit_codes"] and "collected" not in rec["output"]
        assert "run" in rec["exit_codes"]
        assert group_gone(pid)
        stored = json.loads((root / "ai" / "state" / "tests" / f"{rec['id']}.json").read_text())
        assert stored["status"] == "error" and stored["ended"] and stored["message"] == rec["message"]
        assert runner.active is None and runner._proc is None
    finally:
        for p in (pid, grandchild):
            try:
                os.kill(p, signal.SIGKILL)
            except ProcessLookupError:
                pass
    # the runner is idle: a new run starts and ends normally
    monkeypatch.undo()
    monkeypatch.setattr(tests_service, "engine_running", lambda _root: False)
    stub(root, "ok.py", ["ok"])
    write_config(root, {"test_targets": [target(run="{python} ok.py")]})
    assert asyncio.run(runner.run(None, "t", "targeted", []))["status"] == "pass"


class Abort(BaseException):
    """An exception that is neither an Exception nor a cancel (KeyboardInterrupt-like)."""


def test_r3_base_exception_never_ends_with_pass(root, monkeypatch):
    stub(root, "ok.py", ["ok"])
    write_config(root, {"test_targets": [target(run="{python} ok.py")]})
    real = asyncio.create_subprocess_exec

    async def patched(*args, **kw):
        proc = await real(*args, **kw)
        proc.stdout = FailingStdout(proc.stdout, Abort("stop"))
        return proc

    monkeypatch.setattr(tests_service.asyncio, "create_subprocess_exec", patched)
    runner = tests_service.Runner(root, Events())

    async def go():
        runner.start(None, "t", "targeted", [])
        with pytest.raises(Abort):
            await runner.task

    asyncio.run(go())
    stored = json.loads((root / "ai" / "state" / "tests" / f"{runner.record['id']}.json").read_text())
    assert stored["status"] == "error" and stored["ended"]
    assert stored["message"] == "run: Abort: stop"


def test_r3_exception_before_the_process_starts(root, monkeypatch):
    write_config(root, {"test_targets": [target(run="{python} -V")]})

    async def broken(*_args, **_kw):
        raise ValueError("bad argument")

    monkeypatch.setattr(tests_service.asyncio, "create_subprocess_exec", broken)
    rec = run(root, None, "t", "targeted", [])
    assert rec["status"] == "error" and rec["message"] == "run: ValueError: bad argument"


def test_r5_targets_starting_with_at(root):
    (root / "@args").write_text("-k\nx\n")
    (root / "args").write_text("-k\nx\n")
    (root / "marker.py").write_text("open('ran.txt', 'w').write('x')\n")
    write_config(root, {"test_targets": [target(run="{python} marker.py {targets}")]})
    with pytest.raises(TestRunError) as e:
        tests_service.validate_targets(root, ["@args"])
    assert e.value.status == 400 and e.value.field == "targets"
    assert e.value.message == "targets: @args: must not start with @"
    runner = tests_service.Runner(root, Events())
    with pytest.raises(TestRunError) as e:
        runner.start(None, "t", "targeted", ["args", "@args"])
    assert e.value.status == 400 and e.value.field == "targets"
    assert runner.record is None and runner.task is None and not (root / "ran.txt").exists()
    assert tests_service.validate_targets(root, ["args"]) == ["args"]
