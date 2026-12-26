"""
Findings of audit-9dac8a16 against the RC1 gate, web GUI part (change-ee853b77
FR-01 to FR-04, FR-06, FR-07; prompt-ee853b77 H2 to H6, H8, H9 and the screen
part of H1; H10 by the operator's decision of 2026-12-23).
H1, H7 and the engine-mcp part are in tests/engine/test_rc1_gate_engine.py.

No network, no model, no engine process; the keys are dummies.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import threading
from pathlib import Path

import pytest
import yaml

import atomic
import docs
import engine_control
import fixture_project as fx
import providers
import stages
from chat import context, reviews
from chat_support import StubProvider, factory_for
from manifest import ManifestError, load_manifest
from proposal_support import MANIFEST
from services import audits as audits_service
from services import help as help_service
from services import status as status_service
from test_webui_audits import ENGINE_REL, T08_REL, chat_app, post
from test_webui_audits import root as audit_root  # noqa: F401 - fixture
from test_webui_engine_screen import app_and_routes, post_headers  # noqa: F401 - fixture
from test_webui_engine_screen import root as engine_root  # noqa: F401 - fixture
from test_webui_hardening_services import engine_app, write  # noqa: F401 - fixture
from test_webui_rc1_completion_shell import shell, shell_gets
from test_webui_rc1_remediation import KEYS, RUN, both, keyed  # noqa: F401 - fixtures
from test_webui_settings import needs_node
from test_webui_trace import ITEM, render, say, served  # noqa: F401 - fixture
from test_webui_trace import root as trace_root  # noqa: F401 - fixture
from webui_support import PORT, REPO, TOKEN, headers, with_client

KEY = "KEY0dummy"
UNREADABLE, NO_ENTRY = audits_service.UNREADABLE, audits_service.NO_ENTRY
NOWHERE = "(no location)"


# --- H1 (FR-02; audit-9dac8a16 F-02): the blocked detail on the Engine screen ---

def test_h1_the_engine_screen_shows_no_credential(server, audit_root):  # noqa: F811
    class Client:
        def __init__(self):
            self.models = self

        async def list(self):
            return argparse.Namespace(data=[])

    provider = providers.OpenAICompatProvider(
        kind="openai_compatible", base_url=f"http://u:{KEY}@h.invalid:8000/v1?k={KEY}", client=Client())
    with pytest.raises(providers.ProviderError) as e:
        asyncio.run(provider.await_ready("m"))
    state = audit_root / "ai" / "state"
    state.mkdir(exist_ok=True)
    (state / "BLOCKED.md").write_text(f"# BLOCKED\n\nworker provider 'p' not ready: {e.value}\n")
    app, _ = chat_app(server, audit_root)

    async def go(client):
        out = []
        for path in ("/api/engine/", "/api/dashboard/"):
            r = await client.get(path, headers=headers())
            out.append((r.status, await r.text()))
        return out

    answers = with_client(app, go)
    assert [s for s, _ in answers] == [200, 200] and not [t for _, t in answers if KEY in t]
    assert "is not available at http://h.invalid:8000/v1" in answers[0][1]


# --- H2 (FR-03; audit-9dac8a16 F-03): a finding that stands only on a heading line ---

FIELDS = "- **Type:** security\n- **Location:** line 3\n- **Description:** A key.\n- **Severity:** high\n"
CLEAN = "## src/a.py :: load\n- No findings.\n"
HIGH = ("high", "src/a.py :: load, line 3", "A key.")


def bare(location: str) -> tuple[str, str, str]:
    return ("unknown", location, UNREADABLE)


def listed(text: str) -> list[tuple[str, str, str]]:
    found = audits_service.engine_findings(text)
    assert [f["id"] for f in found] == [f"F-{n}" for n in range(1, len(found) + 1)]
    return [(f["severity"], f["location"], f["text"]) for f in found]


@pytest.mark.parametrize("text, expected", [
    (f"{CLEAN}\n### High: SQL injection in src/b.py login()\n", [bare("High: SQL injection in src/b.py login()")]),
    (f"{CLEAN}#1 High: a\n#2 High: b\n", [bare("1 High: a"), bare("2 High: b")]),
    (f"## src/a.py :: load\n{FIELDS}\n### High: b\n", [HIGH, bare("High: b")]),
    (f"### High: b\n## src/a.py :: load\n{FIELDS}", [bare("High: b"), HIGH]),
    (f"# Audit report\n\n---\n## src/a.py :: load\n{FIELDS}", [HIGH]),
    (f"# Audit report\n\n---\n{CLEAN}", []),
    (f"## Findings\n## src/a.py :: load\n{FIELDS}", [HIGH]),
    (f"## FINDINGS\n---\n{CLEAN}", []),
    (f"{CLEAN}## Group\n### Item\nThe text.\n", [bare("Item")]),
    (f"{CLEAN}## Group\n### Item\n", [bare("Item")]),
    (f"{CLEAN}## Group\n### Item\n## Other\n---\n", [bare("Item"), bare("Other")]),
    (f"{CLEAN}## High: b\n---\nThe text.\n", [bare(NOWHERE)]),
    (f"{CLEAN}#\n##\n", []),
    (f"{CLEAN}## High: b\n#\n", [bare("High: b")]),
    (f"{CLEAN}## (no location)\n", [bare(NOWHERE)]),
    ("# Audit report\n## High: a\n## High: b\n", [("unknown", NOWHERE, NO_ENTRY)]),
    (f"## High: a\n---\n{FIELDS}", [("high", f"{NOWHERE}, line 3", "A key.")]),
], ids=["after-clean", "numbers", "last", "first", "title", "title-clean", "findings", "findings-upper", "group-text",
        "group", "group-and-next", "divider-text", "bare", "before-bare", "words-of-no-location", "headings-only",
        "divider-fields"])
def test_h2_headings_without_text(text, expected):
    assert listed(text) == expected


def test_h2_close_waits_for_the_heading(audit_root):  # noqa: F811
    root = audit_root
    (root / ENGINE_REL).write_text(f"# Audit report\n\n---\n{CLEAN}\n### High: SQL injection in src/b.py login()\n")
    view = audits_service.report(root, ENGINE_REL)
    assert view["open"] == ["F-1"] and view["counts"]["unknown"] == 1
    with pytest.raises(audits_service.AuditError) as e:
        audits_service.close(root, ENGINE_REL)
    assert e.value.status == 409
    view = audits_service.dispose(root, ENGINE_REL, "F-1", "none", "Read by the operator.")
    assert view["open"] == [] and len(view["findings"]) == 1  # the recorded block changes nothing
    audits_service.close(root, ENGINE_REL)


# --- H3 (FR-03; audit-9dac8a16 F-03): a key that a T08 record repeats ---

def record(findings: str) -> str:
    return f"# Audit\n\n```yaml\naudit_info:\n  id: \"audit-x\"\n{findings}```\n\nText.\n"


def repeats(root: Path, findings: str) -> list[tuple[str, str]]:
    """(id, text) of the entries for repeated keys, after the record's other findings."""
    (root / T08_REL).write_text(record(findings))
    found = audits_service.report(root, T08_REL)["findings"]
    texts = [(f["id"], f["text"]) for f in found if f["text"].startswith("The record repeats")]
    assert all((f["severity"], f["location"]) == ("unknown", NOWHERE) for f in found[len(found) - len(texts):])
    assert [(f["id"], f["text"]) for f in found[len(found) - len(texts):]] == texts
    return texts


def said(key: str, line: int) -> str:
    return (f"The record repeats the key '{key}' (line {line} of its yaml block); only the last value is read. "
            "See the document.")


@pytest.mark.parametrize("findings, expected", [
    ("findings:\n  high:\n    - {id: H-1, description: A}\n  high: []\n", [("F-1", said("high", 6))]),
    ("findings:\n  high:\n    - {id: H-1, description: A}\nfindings:\n  low:\n    - {id: L-1, description: B}\n",
     [("F-2", said("findings", 6))]),
    ("findings:\n  high:\n    - id: H-1\n      description: A\n      description: B\n",
     [("F-2", said("description", 7))]),
    ("findings:\n  high: [A]\n  \"high\": []\n", [("F-1", said("high", 5))]),
    ("findings:\n  high: [A]\n  high: [B]\n  high: []\nfindings_note: x\naudit_info: {id: audit-x}\n",
     [("F-1", said("high", 5)), ("F-2", said("high", 6)), ("F-3", said("audit_info", 8))]),
    ("findings:\n  high:\n    - {id: H-1, description: A}\n    - {id: H-2, description: B}\n  low: [{id: L-1}]\n", []),
    ("findings: &all\n  - {id: H-1, description: A}\n  - *all\n", []),
    ("findings:\n  low: &one [{id: L-1, id: L-2}]\n  info: *one\n", [("F-3", said("id", 4))]),
], ids=["severity", "findings", "entry", "quoted", "three", "different-mappings", "alias-to-itself", "alias-twice"])
def test_h3_repeated_keys(audit_root, findings, expected):  # noqa: F811
    assert repeats(audit_root, findings) == expected


def test_h3_a_long_key_and_a_key_with_line_breaks(audit_root):  # noqa: F811
    long = "k" * 300
    assert repeats(audit_root, f"{long}: 1\n{long}: 2\n") == [("F-1", said("k" * 80, 4))]
    assert repeats(audit_root, '"a\\n\\u0007 b": 1\n"a\\n\\u0007 b": 2\n') == [("F-1", said("a b", 4))]


@pytest.mark.parametrize("text", ["", "no block", "```yaml\n```\n", "```yaml\na: [\n```\n", "```yaml\na: 1\n---\na: 2\n```\n",
                                  "```yaml\n" + "[" * 5000 + "\n```\n", "```yaml\njust text\n```\n"])
def test_h3_a_text_without_a_readable_block(text):
    assert docs.repeated_keys(text) == []


def test_h3_close_waits_for_the_repeated_key(server, audit_root):  # noqa: F811
    root = audit_root
    (root / T08_REL).write_text(record("findings:\n  high:\n    - {id: H-1, description: A}\n  high: []\n"))
    app, _ = chat_app(server, root)

    async def go(client):
        out = []
        for path, more in (("close", {}), ("dispose", {"finding": "F-1", "action": "none", "reason": "Read."}),
                           ("close", {})):
            out.append(await post(client, f"/api/audits/{path}", {"report": T08_REL, **more}))
        return out

    answers = with_client(app, go)
    assert [s for s, _ in answers] == [409, 200, 200], answers
    assert "F-1" in answers[0][1]["error"]


# --- H4 to H6 (FR-01; audit-9dac8a16 F-01): links in the state folder ---

MARK = "text-of-the-target"
STARTED = "2026-12-22T10:00:00+00:00"
STATUS = {"live": "running", "blocked": "blocked", "stopped": "stopped", "shipped": "ship"}
RECORDS = ("run.json", "mcp-run.json", "BLOCKED.md", "STOPPED.md")
VIEWS = ("/api/engine/", "/api/dashboard/", "/api/items/")
PID = os.getpid()  # a live process


@pytest.fixture
def root(request) -> Path:
    """The project of the imported fixtures 'app_and_routes' (engine) and 'served' (trace)."""
    return request.getfixturevalue("trace_root" if "served" in request.fixturenames else "engine_root")


def state_files(folder: Path, kind: str, word: str = MARK) -> Path:
    """The state files of a run of this kind for work item B, all with word, in folder."""
    folder.mkdir(parents=True, exist_ok=True)
    live = kind == "live"
    run = {"pid": PID if live else 2 ** 22 + 5, "mode": "loop", "started": STARTED,
           "ended": None if live else STARTED, "rc": None if live else 7,
           "task_file": f"/{word}/prompt-{fx.B}-{word}.md"}
    if kind == "stopped":
        run["stopped"] = word
    launch = {"run_id": word, "pid": run["pid"], "mode": "loop", "task": f"{word}/prompt-{fx.B}-{word}.md",
              "log_path": word, "access_token": word, "overrides": {"worker": word, "access_token": word}}
    texts = {"run.json": json.dumps(run), "mcp-run.json": json.dumps(launch), "iteration.txt": "3",
             "STOPPED.md": word, "work-summary.txt": word, "awaiting-approval.md": word,
             "context-budget.md": f"{word}\nEstimated tokens at task start: 9 (77.5%)"}
    if kind == "blocked":
        texts["BLOCKED.md"] = word
    if kind == "shipped":
        texts[".complete"] = word
    for name, text in texts.items():
        (folder / name).write_text(text)
    return folder


def planner_texts(root: Path) -> str:
    """What a request to the planner and a review hold of item B's engine run."""
    found = context.item_status(root, MANIFEST, fx.B)
    shipped = {**found, "engine": {"status": "ship", "rc": 0}, "approvals": ["accept"]}
    evidence = context._evidence(root, MANIFEST, shipped)
    return json.dumps([context.context_block(root, MANIFEST, found), evidence,
                       context.context_block(root, MANIFEST, {**shipped, "evidence": evidence}),
                       reviews.build_review(root, MANIFEST, shipped, "accept", False)])


def views(app, root: Path) -> list:
    async def go(client):
        out = []
        for path in VIEWS:
            r = await client.get(path, headers=headers())
            out.append((r.status, await r.text()))
        r = await client.post("/api/chat/summary", json={}, headers=post_headers())
        return [*out, (r.status, await r.text())]
    return with_client(app, go)


@pytest.mark.parametrize("name", [*RECORDS, "all"])
@pytest.mark.parametrize("kind", list(STATUS))
def test_h4_linked_state_files(both, tmp_path_factory, kind, name):  # noqa: F811
    root, app = both
    outside = state_files(tmp_path_factory.mktemp("outside"), kind)
    state = state_files(root / "ai" / "state", kind, "own")
    for path in list(state.iterdir()):
        if name in ("all", path.name) and (outside / path.name).exists():
            path.unlink()
            path.symlink_to(outside / path.name)
    answers = views(app, root)
    assert [s for s, _ in answers] == [200] * 4
    assert not [t for _, t in answers if MARK in t] and MARK not in planner_texts(root)
    view = json.loads(answers[0][1])
    if name in ("mcp-run.json", "all"):
        assert view["record"] == {} and view["overrides"] == {}
    if name in ("run.json", "all"):
        assert view["engine"]["has_run_record"] is False
    elif name != "BLOCKED.md":
        assert view["engine"]["status"] == STATUS[kind] and "own" in view["engine"]["task_ref"]


@pytest.mark.parametrize("linked", ["ai/state", "ai"])
@pytest.mark.parametrize("kind", list(STATUS))
def test_h5_linked_state_folder(both, tmp_path_factory, kind, linked):  # noqa: F811
    root, app = both
    state_files(root / "ai" / "state", kind)
    outside = tmp_path_factory.mktemp("outside") / "moved"
    (root / linked).rename(outside)
    (root / linked).symlink_to(outside)
    answers = views(app, root)
    assert [s for s, _ in answers] == [200] * 4
    assert not [t for _, t in answers if MARK in t] and MARK not in planner_texts(root)
    for _, text in answers[:2]:
        engine = json.loads(text)["engine"]
        assert (engine["status"], engine["iteration"], engine["rc"]) == (STATUS[kind], 3, None if kind == "live" else 7)
        assert engine["task_ref"] is None and engine["task_file"] is None
    view = json.loads(answers[0][1])
    assert view["record"] == {} and view["budget"] == {"present": True, "status": "unknown", "initial_pct": None}
    assert json.loads(answers[1][1])["budget"] == view["budget"]
    if kind in ("blocked", "stopped"):
        assert view["engine"][f"{kind}_detail"] == engine_control.NOT_READ


def test_h5_a_run_that_starts_and_ends_during_the_read(both):  # noqa: F811
    """Edge case of prompt-ee853b77: files that come, change and go while the status is read give no error."""
    root, _ = both
    state = state_files(root / "ai" / "state", "live")
    texts = {p.name: p.read_text() for p in state.iterdir()}
    done = threading.Event()

    def run() -> None:
        while not done.is_set():
            for name, text in texts.items():
                atomic.write_atomic(state / name, text)
            for name in texts:
                (state / name).unlink()

    writer = threading.Thread(target=run)
    writer.start()
    try:
        for _ in range(300):
            found = engine_control.engine_state(state, project_root=root)
            assert found["status"] in ("idle", "running", "ended", "unknown")
            assert engine_control.read_launch_record(state, project_root=root).get("run_id") in (None, MARK)
            assert engine_control.read_budget(state, project_root=root)["initial_pct"] in (None, 77.5)
            assert all(v in (None, texts[n], "") for n, v in context._evidence(
                root, MANIFEST, {"engine": {"status": "ship"}, "approvals": ["accept"]}).items())
    finally:
        done.set()
        writer.join()


@pytest.mark.parametrize("linked", [False, True])
def test_h5_no_item_belongs_to_a_run_that_is_not_read(server, both, tmp_path_factory, linked):  # noqa: F811
    """The task of the run ties it to an item, in the list and for a review; a linked folder gives no task."""
    root, app = both
    state = state_files(root / "ai" / "state", "shipped")
    if linked:
        outside = tmp_path_factory.mktemp("outside") / "moved"
        state.rename(outside)
        state.symlink_to(outside)
    svc = app[server.CHAT_KEY]
    _, approvals = svc._approvals_of(MANIFEST, stages.scan(str(root), MANIFEST), fx.B)

    async def go(client):
        return await (await client.get("/api/items/", headers=headers())).json()

    item = next(i for i in with_client(app, go)["items"] if i["uuid"] == fx.B)
    assert item["engine"] == (None if linked else {"status": "ship", "rc": 7})
    assert ("accept" in item["approvals"], "accept" in approvals) == (not linked, not linked)


@pytest.mark.parametrize("linked", ["ai/state", "ai"])
def test_h5_refusals_during_a_live_run(server, both, tmp_path_factory, linked):  # noqa: F811
    root, app = both
    state_files(root / "ai" / "state", "live")
    outside = tmp_path_factory.mktemp("outside") / "moved"
    (root / linked).rename(outside)
    (root / linked).symlink_to(outside)

    async def go(client):
        return [await post(client, path, body) for path, body in (
            ("/api/engine/start", {"uuid": fx.B}), ("/api/tests/run", RUN),
            ("/api/chat/roles", {"role": "worker", "model": "local/m-2"}))]

    svc = app[server.CHAT_KEY]
    svc.providers.factory = factory_for(StubProvider(models=["m-2"]))
    answers = with_client(app, go)
    assert [s for s, _ in answers] == [409, 409, 409], answers
    assert all("running" in b["error"] or "in progress" in b["error"] for _, b in answers)


def test_h4_evidence(audit_root, tmp_path_factory):  # noqa: F811
    root = audit_root
    outside = state_files(tmp_path_factory.mktemp("outside"), "shipped")
    state = state_files(root / "ai" / "state", "shipped", "own")
    item = {"uuid": fx.B, "engine": {"status": "ship", "rc": 0}, "approvals": ["accept"]}
    own = {name: "own" for name in reviews.EVIDENCE_FILES}
    assert context._evidence(root, MANIFEST, item) == own
    bound = reviews.binding_of(root, MANIFEST, item, "accept")
    for name in reviews.EVIDENCE_FILES:
        (state / name).unlink()
        assert context._evidence(root, MANIFEST, item) == {**own, name: None}
        (state / name).symlink_to(outside / name)
        assert context._evidence(root, MANIFEST, item) == {**own, name: engine_control.NOT_READ}
        assert reviews.changed({"binding": bound}, reviews.binding_of(root, MANIFEST, item, "accept")) \
            == "engine evidence changed"
        (state / name).unlink()
        (state / name).mkdir()  # no regular file
        assert context._evidence(root, MANIFEST, item) == {**own, name: engine_control.NOT_READ}
        (state / name).rmdir()
        (state / name).write_text("own")
    # the same content behind a linked folder counts as changed; a folder outside the project is read
    state.rename(outside / "moved")
    state.symlink_to(outside / "moved")
    assert context._evidence(root, MANIFEST, item) == {name: engine_control.NOT_READ for name in own}
    assert reviews.changed({"binding": bound}, reviews.binding_of(root, MANIFEST, item, "accept")) \
        == "engine evidence changed"
    config = yaml.safe_load((root / "ai" / "config.yaml").read_text())
    config["loop"] = {"state_dir": str(outside / "moved")}
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump(config))
    assert context._evidence(root, MANIFEST, item) == own
    assert reviews.changed({"binding": bound}, reviews.binding_of(root, MANIFEST, item, "accept")) is None


@pytest.mark.parametrize("overrides, shown", [
    ({"worker": "m-9", "reviewer": {"x": MARK}, "access_token": MARK}, {"worker": "m-9"}), ([MARK], {})])
def test_h4_the_known_fields_of_the_launch_record(both, overrides, shown):  # noqa: F811
    root, app = both
    write(root, "ai/state/mcp-run.json", json.dumps({
        "pid": PID, "mode": "loop", "task": 5, "access_token": MARK, "overrides": overrides}))
    status, text = views(app, root)[0]
    view = json.loads(text)
    assert status == 200 and MARK not in text and view["overrides"] == shown
    assert view["record"] == {"pid": PID, "mode": "loop", "task": 5, **({"overrides": shown} if shown else {})}


@pytest.mark.parametrize("where", ["root through a link", "outside"])
def test_h6_texts_of_other_folders_are_shown(server, engine_root, tmp_path_factory, where):  # noqa: F811
    outside = tmp_path_factory.mktemp("outside")
    root, state = engine_root, outside / "state"
    if where.startswith("root"):
        root = outside / "link"
        root.symlink_to(engine_root)
        state = root / "ai" / "state"
    else:
        config = yaml.safe_load((root / "ai" / "config.yaml").read_text()) or {}
        config["loop"] = {"state_dir": str(state)}
        (root / "ai" / "config.yaml").write_text(yaml.safe_dump(config))
    state_files(state, "blocked")
    answers = views(server.create_app(root, TOKEN, PORT), root)
    engine, dashboard = (json.loads(answers[n][1])["engine"] for n in (0, 1))
    assert engine["blocked_detail"] == dashboard["blocked_detail"] == MARK
    assert engine["task_ref"] == f"prompt-{fx.B}-{MARK}.md" and json.loads(answers[0][1])["record"]["run_id"] == MARK


# --- H8 (FR-04; audit-9dac8a16 F-04): a configured key as the name of a JSON key ---

def spelled(key: str) -> str:
    """key as JSON may write it: every character as an escape."""
    return "".join(f"\\u{ord(c):04x}" for c in key)


@pytest.mark.parametrize("arguments", [
    '{"%s": 1}', '{"path": "a.md", "%s": {"x": 2}}', '{"path": "a.md", "content": {"x": [{"in %s": 3}]}}',
    '[{"%s": {"%s": 4}}]'], ids=["alone", "top-level", "nested", "both"])
def test_h8_a_key_as_a_name_in_tool_arguments(keyed, arguments):  # noqa: F811
    svc, root, _ = keyed
    svc.store.create(ITEM)
    calls = [arguments.replace("%s", form(key)) for key in KEYS
             for form in (spelled, lambda k: json.dumps(k)[1:-1])]
    assert all(json.loads(c) for c in calls)
    say(svc.store, ITEM, "assistant", "I write.", tool_calls=[
        {"id": f"call-{n}", "name": "write_file", "arguments": a} for n, a in enumerate(calls)])
    got = render(svc, session=ITEM)
    text = (root / got["rendered"][0]["path"]).read_text(encoding="utf-8")
    forms = [f(k) for k in KEYS for f in (str, spelled, lambda k: json.dumps(k)[1:-1])]
    assert not [f for f in forms if f in text] and "dummy" not in text and spelled("dummy") not in text
    assert text.count(providers.REDACTED) >= len(calls)


# --- H9 (FR-06; report-3a3db5d6 §1.0 item 2): the manifest explains the register's keywords ---

def test_h9_the_installed_manifest_explains_each_keyword():
    statuses = MANIFEST.task_register.statuses
    texts = MANIFEST.help["statuses"]
    assert len(statuses) == 5 and all(texts.get(s) for s in statuses)
    controls = help_service.load_catalogue()["controls"]
    assert not [c for c in controls if c.startswith("register.")] and not set(texts.values()) & set(controls.values())
    text = (REPO / "ai" / "governance" / "software-engineering" / "manifest.yaml").read_text(encoding="utf-8")
    assert yaml.safe_load(text)["model"]["version"] == "12.20"
    source = (REPO / "ai" / "webui" / "src" / "plugins" / "tasks" / "screen.js").read_text(encoding="utf-8")
    assert not [s for s in statuses if s in source]  # no keyword of one model in the screen


@needs_node
def test_h9_the_chips_show_the_texts_of_another_manifest(tmp_path):
    statuses = {"Doing": "A text for doing.", "Later — perhaps": "A text for later.", "v1.2 (hold)": "A text with a dot."}
    rows = [{"key": s, "id": "—", "uuid": None, "item": f"Item {n}", "status": s, "status_text": s or "Odd words",
             "note": "", "references": "", "actions": [], "automatic": False}
            for n, s in enumerate((*statuses, "Unknown", None))]
    rules = {"linked": "Doing", "paused": ["Later — perhaps"], "statuses": list(statuses), "initial": "Doing",
             "reason_required": []}
    gets = shell_gets(**{
        "/api/tasks/": {"rows": rows, "rules": rules, "notice": None},
        "/api/help/": {"manifest": {"stages": {}, "documents": {}, "statuses": statuses},
                       "gui": help_service.load_catalogue(), "guides": [], "paths": {}}})
    source = (REPO / "ai" / "webui" / "src" / "plugins" / "tasks" / "screen.js").read_text(encoding="utf-8")
    out = shell(tmp_path, gets, r"""
await tick(200);
out.chips = $('main').querySelectorAll('.chip').map(c => [c.textContent, c.title || null]);
""", {"tasks": source})
    assert out["chips"] == [*([s, t] for s, t in statuses.items()), ["Unknown", None], ["Odd words", None]]


def manifest_with(folder: Path, change) -> str:
    """The path of a copy of the shipped manifest after change(data); the model's other files are linked."""
    model = REPO / "ai" / "governance" / "software-engineering"
    data = yaml.safe_load((model / "manifest.yaml").read_text(encoding="utf-8"))
    change(data)
    for entry in model.iterdir():
        if entry.name != "manifest.yaml":
            (folder / entry.name).symlink_to(entry)
    path = folder / "manifest.yaml"
    path.write_text(yaml.safe_dump(data, allow_unicode=True), encoding="utf-8")
    return str(path)


def test_h9_the_shipped_manifest_without_task_register(tmp_path):
    """The texts of the keywords go with the block that declares them; every other text stays."""
    found = load_manifest(manifest_with(tmp_path, lambda data: data.pop("task_register")))
    keywords = MANIFEST.task_register.statuses
    assert found.task_register is None
    assert found.help == {**MANIFEST.help, "statuses": {k: v for k, v in MANIFEST.help["statuses"].items()
                                                        if k not in keywords}}
    assert len(found.help["statuses"]) == 8


def test_h9_an_unknown_status_stays_an_error_with_task_register(tmp_path):
    with pytest.raises(ManifestError, match=r"help\.statuses\.Nonsense: unknown key"):
        load_manifest(manifest_with(tmp_path, lambda data: data["help"]["statuses"].update(Nonsense="x")))


# --- H10 (FR-07; report-ee853b77 §6.0 observation 1): test run records behind a link ---

def run_record(n: int, word: str) -> tuple[str, str]:
    """(file name, text) of a finished test run of item B whose texts are word."""
    run = {"id": f"t-0000000{n}", "uuid": fx.B, "target": word, "level": word, "targets": [word],
           "commands": {"run": [word]}, "started": f"2026-12-22T10:00:0{n}+00:00",
           "ended": f"2026-12-22T10:00:0{n}+00:00", "status": "pass", "exit_codes": {"run": 0},
           "counts": {"passed": word, "failed": 0}, "message": word, "output": [word]}
    return f"{run['id']}.json", json.dumps(run)


@pytest.mark.parametrize("linked", ["", "record", "ai/state/tests", "ai/state", "ai"])
def test_h10_test_run_records(both, tmp_path_factory, linked):  # noqa: F811
    root, app = both
    folder = root / "ai" / "state" / "tests"
    folder.mkdir(parents=True)
    outside = tmp_path_factory.mktemp("outside")
    for n, word in ((1, "own"), (2, MARK if linked else "own")):
        name, text = run_record(n, word)
        (folder / name).write_text(text)
    if linked == "record":
        (folder / name).rename(outside / name)
        (folder / name).symlink_to(outside / name)
    elif linked:
        (root / linked).rename(outside / "moved")
        (root / linked).symlink_to(outside / "moved")
    listed = {"": [2, 1], "record": [1]}.get(linked, [])

    async def go(client):
        out = []
        for path in ("/api/tests/", f"/api/tests/?uuid={fx.B}", "/api/tests/runs/t-00000001",
                     "/api/tests/runs/t-00000002", f"/api/items/activity?uuid={fx.B}"):
            r = await client.get(path, headers=headers())
            out.append((r.status, await r.text()))
        return out

    answers = with_client(app, go)
    line = status_service.test_line(root, fx.B)
    assert not [t for _, t in answers if MARK in t] and MARK not in line
    assert [s for s, _ in answers] == [200, 200, 200 if 1 in listed else 404, 200 if 2 in listed else 404, 200]
    ids = [f"t-0000000{n}" for n in listed]
    for _, text in answers[:2]:
        assert [r["id"] for r in json.loads(text)["runs"]] == ids
    activity = json.loads(answers[4][1])
    assert [t["id"] for t in activity["tests"]] == ids and activity["test_line"] == line
    assert line == ("Tests: own passed, 0 failed (2026-12-22)" if listed else "Tests: none recorded")


@pytest.mark.parametrize("linked", ["", "ai/state/tests", "ai/state"])
def test_h10_the_active_run_stays_visible(both, tmp_path_factory, linked):  # noqa: F811
    """The run of this GUI process comes from its memory, not from the record."""
    root, app = both
    (root / "ai" / "state" / "tests").mkdir(parents=True)
    if linked:
        outside = tmp_path_factory.mktemp("outside") / "moved"
        (root / linked).rename(outside)
        (root / linked).symlink_to(outside)

    async def go(client):
        status, started = await post(client, "/api/tests/run", RUN)
        run_id = started["run"]["id"]
        shown = await (await client.get("/api/tests/", headers=headers())).json()
        one = await client.get(f"/api/tests/runs/{run_id}", headers=headers())
        found = (status, shown["active"]["id"] == run_id, one.status, (await one.json())["status"])
        ended = await post(client, "/api/tests/cancel", {})
        return found, ended[0]

    assert with_client(app, go) == ((200, True, 200, "running"), 200)
