"""
Remediation of the four audits of 2026-12-22 (change-9dac8a16 FR-01, FR-03 to
FR-07, FR-09; prompt-9dac8a16 R1 to R4, R6 to R13, R15 and R16; R5, R14 and
the core part of R6 are in tests/engine/test_rc1_remediation_engine.py).

The shapes are those of the audits' probes. The keys are dummies; no network,
no model, no engine process.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

import pytest

import yaml

import engine_control
import fixture_project as fx
import providers
from chat import binding, proposals, proposals, reviews, tools
from chat.runner import RequestError
from chat_support import StubProvider, text_reply, tool_reply
from services import audits as audits_service
from services import git as git_service
from services import help as help_service
from services import tasks as tasks_service
from services import tests as tests_service
from services import trace as trace_service
from services import writer
from test_webui_audits import ENGINE_REL, T08_REL, chat_app, post, wait_idle
from test_webui_audits import root as audit_root  # noqa: F401 - fixture
from test_webui_engine_screen import FakePopen, app_and_routes, post_headers  # noqa: F401 - fixture
from test_webui_engine_screen import root as engine_root  # noqa: F401 - fixture
from test_webui_git import repos, sh  # noqa: F401 - fixture
import test_webui_hardening_screens as screens
from test_webui_hardening_services import _commit_first, _review_with_two_documents, chat_root  # noqa: F401
from test_webui_hardening_services import MANIFEST, before_open, engine_app, guides, write  # noqa: F401 - fixtures
from test_webui_settings import CONFIG, needs_node, screen
from test_webui_trace import CLOSED, ITEM, TRACE, document, render, say, seed, served, session_file  # noqa: F401
from test_webui_trace import root as trace_root  # noqa: F401 - fixture
from webui_support import HOST_HEADER, PORT, TOKEN, headers, with_client

OUTSIDE = "text of a file outside the project"


# --- R1, R2 (FR-01; audit-a0ffeb1d F-01): the text of an engine report ---

FIELDS = "- **Type:** security\n- **Location:** line 3\n- **Description:** A key.\n- **Severity:** high\n"
PROSE = "The key is in the source; severity high.\n"
UNREADABLE, NO_ENTRY = audits_service.UNREADABLE, audits_service.NO_ENTRY
NOWHERE = "(no location)"


def listed(text: str) -> list[tuple[str, str, str, str]]:
    return [(f["id"], f["severity"], f["location"], f["text"]) for f in audits_service.engine_findings(text)]


@pytest.mark.parametrize("text, location, shown", [
    (f"# Audit report\n\n### src/a.py - load\n{PROSE}", "src/a.py - load", UNREADABLE),
    (f"## src/a.py: load\n{PROSE}", "src/a.py: load", UNREADABLE),
    (f"## src/a.py::load  [iteration 1]\n{PROSE}", "src/a.py::load  [iteration 1]", UNREADABLE),
    (PROSE, NOWHERE, UNREADABLE),
    (f"## src/a.py :: load\n- No findings.\n---\n{PROSE}", NOWHERE, UNREADABLE),
    (f"## src/a.py :: load\n- No findings.\n### Remark\n{PROSE}\nMore.\n", "Remark", UNREADABLE),
    (f"## src/a.py :: load\n- No findings.\n#\n{PROSE}", NOWHERE, UNREADABLE),
    ("", NOWHERE, NO_ENTRY),
    ("\n \n", NOWHERE, NO_ENTRY),
    ("# Audit report\n", NOWHERE, NO_ENTRY),
    ("# Audit report\n\n---\n## Summary\n", NOWHERE, NO_ENTRY),
], ids=["heading", "one-colon", "no-blanks", "no-heading", "divider", "subheading", "bare-hash", "empty", "blank",
        "title", "headings"])
def test_r1_text_in_another_format_blocks_close(audit_root, text, location, shown):  # noqa: F811
    root = audit_root
    write(root, ENGINE_REL, text)
    assert listed(text) == [("F-1", "unknown", location, shown)]
    view = audits_service.report(root, ENGINE_REL)
    assert view["open"] == ["F-1"] and view["counts"]["unknown"] == 1
    with pytest.raises(audits_service.AuditError) as e:
        audits_service.close(root, ENGINE_REL)
    assert e.value.status == 409 and "F-1" in e.value.message
    audits_service.dispose(root, ENGINE_REL, "F-1", "none", "Read by the operator.")
    view = audits_service.report(root, ENGINE_REL)  # the recorded block changes nothing
    assert [(f["id"], f["text"]) for f in view["findings"]] == [("F-1", shown)] and view["open"] == []
    assert audits_service.close(root, ENGINE_REL)["path"].endswith(f"closed/{Path(ENGINE_REL).name}")


def test_r1_numbering_stays_in_file_order():
    text = (f"# Audit report\nAn introduction.\n---\n## a.py :: one\n{FIELDS}---\n## b.py: two\n{PROSE}"
            f"---\n## c.py :: three\n- No findings.\n---\n## d.py :: four\n{FIELDS}")
    assert [(i, s, loc) for i, s, loc, _ in listed(text)] == [
        ("F-1", "unknown", "Audit report"), ("F-2", "high", "a.py :: one, line 3"), ("F-3", "unknown", "b.py: two"),
        ("F-4", "high", "d.py :: four, line 3")]


def test_r1_only_plain_no_findings_blocks_give_nothing():
    assert listed("# Audit report\n---\n## a.py :: one\n- No findings.\n---\n## b.py :: two\n- no findings\n") == []
    # below another heading the line is not a known entry
    assert listed("## a.py::one\n- No findings.\n") == [("F-1", "unknown", "a.py::one", UNREADABLE)]


@pytest.mark.parametrize("more, text", [
    ("* **Severity:** high\n* **Description:** Another key.\n",
     "A key.\n* **Severity:** high\n* **Description:** Another key."),
    ("Another key is in line 9.\n\nIt is used twice.\n",
     "A key.\nAnother key is in line 9.\nIt is used twice."),
    ("- No findings.\nBut see line 9.\n", "A key.\nBut see line 9."),
    ("- No findings.\n", "A key."),
], ids=["bullets", "prose", "no-findings-and-prose", "no-findings"])
def test_r2_other_text_stays_with_its_finding(more, text):
    where = ("F-1", "high", "src/a.py :: load, line 3")
    assert listed(f"## src/a.py :: load  [iteration 1]\n{FIELDS}{more}") == [(*where, text)]
    # before the first field, and between two findings
    assert listed(f"## src/a.py :: load  [iteration 1]\n{more}{FIELDS}") == [(*where, text)]
    two = listed(f"## src/a.py :: load  [iteration 1]\n{FIELDS}{more}{FIELDS}")
    assert [t for *_, t in two] == [text, "A key."]


def test_r2_a_second_description_line_and_text_outside_a_block():
    text = FIELDS.replace("A key.", "A key.\n  It is in line 3.")
    assert [t for *_, t in listed(f"## src/a.py :: load\n{text}")] == ["A key.\nIt is in line 3."]
    assert listed(f"### src/a.py - load\n{FIELDS}{PROSE}") == [
        ("F-1", "high", f"{NOWHERE}, line 3", f"A key.\n{PROSE.strip()}")]
    assert [t for *_, t in listed("## src/a.py :: load\n- **Severity:** high\nNo field names it.\n")] == [
        "No field names it."]


# --- R3, R4 (FR-01; audit-6a18c2a1 O-02, O-03; audit-a0ffeb1d F-04): T08 findings ---

def t08(findings) -> list[tuple[str, str, str, str]]:
    record = {"audit_info": {"id": "x"}, "findings": findings}
    return [(f["id"], f["severity"], f["location"], f["text"]) for f in audits_service.t08_findings(record)]


TEMPLATE = {"location": "", "description": "", "issue_ref": ""}


@pytest.mark.parametrize("findings, expected", [
    ({"high": ["A key in src/a.py.", 7, ["one", "two"]], "low": ["Style."]},
     [("F-1", "high", "", "A key in src/a.py."), ("F-2", "high", "", "7"), ("F-3", "high", "", '["one", "two"]'),
      ("F-4", "low", "", "Style.")]),
    (["A key.", {"severity": "High", "id": "S-1", "description": "Two."}, {"location": "src/a.py"}],
     [("F-1", "unknown", "", "A key."), ("S-1", "high", "", "Two."), ("F-3", "unknown", "src/a.py", "")]),
    ({"high": "A key.", "low": {"location": "src/a.py", "description": "Style."}, "info": 2},
     [("F-1", "high", "", "A key."), ("F-2", "low", "src/a.py", "Style."), ("F-3", "info", "", "2")]),
    ({"high": [{"title": "A key", "file": "src/a.py", "lines": [3, 9], "note": ""}, {"id": "S-2"}]},
     [("F-1", "high", "", "title: A key\nfile: src/a.py\nlines: [3, 9]"), ("S-2", "high", "", "id: S-2")]),
    ("One key in src/a.py.", [("F-1", "unknown", "", "One key in src/a.py.")]),
], ids=["texts", "list", "no-list", "other-keys", "text"])
def test_r3_every_entry_is_listed(findings, expected):
    assert t08(findings) == expected


@pytest.mark.parametrize("findings", [
    None, "", {}, [], {"critical": [], "high": None}, {"high": [TEMPLATE], "low": [dict(TEMPLATE, severity=None)]},
    {"high": TEMPLATE, "low": ""}, {"critical": 0, "high": 0}, [TEMPLATE, "", None], {"high": [{"lines": [None, ""]}]}])
def test_r3_empty_entries_give_nothing(findings):
    assert t08(findings) == []
    assert audits_service.t08_findings({"audit_info": {}}) == []


def test_r3_unusual_yaml_does_not_stop_the_listing(audit_root):  # noqa: F811
    text = (audit_root / T08_REL).read_text().replace(
        "findings:\n", "findings:\n  critical:\n    - {2026-12-01: a date as key}\n    - &a [x, *a]\n")
    write(audit_root, T08_REL, text)
    view = audits_service.report(audit_root, T08_REL)
    assert [f["severity"] for f in view["findings"]] == ["critical", "critical", "high", "low"]
    assert view["findings"][0]["text"] == "2026-12-01: a date as key"


def test_r3_text_entries_block_close(audit_root):  # noqa: F811
    text = (audit_root / T08_REL).read_text()
    start, end = text.index("findings:\n"), text.index("```\n\n## Version")
    write(audit_root, T08_REL, text[:start] + "findings:\n  high:\n    - A key in src/a.py.\n" + text[end:])
    view = audits_service.report(audit_root, T08_REL)
    assert view["open"] == ["F-1"] and view["counts"]["high"] == 1
    with pytest.raises(audits_service.AuditError):
        audits_service.close(audit_root, T08_REL)


def with_ids(root: Path, *ids) -> list[str]:
    """The T08 report of the fixture with one high finding per id; the ids the view lists."""
    text = (root / T08_REL).read_text()
    start, end = text.index("findings:\n"), text.index("```\n\n## Version")
    entries = "".join(f"    - {{id: {json.dumps(i)}, description: \"Finding {n}.\"}}\n" for n, i in enumerate(ids, 1))
    write(root, T08_REL, text[:start] + "findings:\n  high:\n" + entries + text[end:])
    return [f["id"] for f in audits_service.report(root, T08_REL)["findings"]]


def test_r4_equal_ids_are_numbered(audit_root):  # noqa: F811
    root = audit_root
    assert with_ids(root, "F-1", "F-1", "F-1") == ["F-1", "F-1#2", "F-1#3"]
    view = audits_service.dispose(root, T08_REL, "F-1", "none", "Only the first.")
    assert view["open"] == ["F-1#2", "F-1#3"]
    with pytest.raises(audits_service.AuditError):
        audits_service.close(root, T08_REL)
    for fid in ("F-1#2", "F-1#3"):
        view = audits_service.dispose(root, T08_REL, fid, "none", f"Reason of {fid}.")
    assert view["open"] == []
    assert [f["disposition"]["reason"] for f in view["findings"]] == [
        "Only the first.", "Reason of F-1#2.", "Reason of F-1#3."]
    # an id that looks like a number given here, and a generated id that is taken
    assert with_ids(root, "a", "a#2", "a", "a#2") == ["a", "a#2", "a#3", "a#2#2"]
    assert with_ids(root, "F-2", "", "S 1", "S\t1") == ["F-2", "F-2#2", "S 1", "S 1#2"]


STRANGE = {"SEC 01": "SEC 01", " a:  b\n# c\t": "a: b # c", "#1": "#1", "x\u0000\u0007y": "xy", "\u0001": "F-1",
           "it's \"so\"": "it's \"so\"", "- a": "- a", "null": "null", "a | b": "a | b", "x" * 300: "x" * 300,
           "word " * 400 + "```": "word " * 400 + "```", "a\u2028b\u00a0c": "a b c", "\ud800x": "x",
           "report.md 3": "report.md 3"}


@pytest.mark.parametrize("raw", list(STRANGE), ids=lambda s: ascii(s[:12]))
def test_r4_every_listed_id_can_be_recorded(audit_root, raw):  # noqa: F811
    root, fid = audit_root, STRANGE[raw]
    assert with_ids(root, raw, "other") == [fid, "other"]
    ref = f"{T08_REL} {fid}"
    assert audits_service.check_ref(root, ref) == (T08_REL, fid)
    proposal, problems = proposals.validate_task(root, MANIFEST, {"item": "x", "audit_ref": ref})
    assert problems == [] and proposal["audit_ref"] == ref
    proposal, problems = proposals.validate_dispositions(root, {"report": T08_REL, "items": [
        {"finding": fid, "action": "none", "reason": "x"}]})
    assert problems == [] and proposal["items"][0]["finding"] == fid
    view = audits_service.dispose(root, T08_REL, fid, "none", "A reason.")
    assert view["open"] == ["other"] and view["findings"][0]["disposition"]["id"] == fid
    view = audits_service.dispose(root, T08_REL, "other", "none", "Another.")
    assert view["open"] == [] and view["warnings"] == []
    audits_service.close(root, T08_REL)


@pytest.mark.parametrize("value, status", [(None, 400), (7, 400), ("", 400), (["F-1"], 400), ("F-9", 404),
                                           ("y" * 300, 404)])
def test_r4_other_values_are_refused(audit_root, value, status):  # noqa: F811
    with pytest.raises(audits_service.AuditError) as e:
        audits_service.dispose(audit_root, T08_REL, value, "none", "x")
    assert e.value.status == status


@pytest.mark.parametrize("ref", ["", "F-1", T08_REL, f"{T08_REL} ", f"{T08_REL}H-01", None])
def test_r4_a_reference_needs_both_parts(audit_root, ref):  # noqa: F811
    with pytest.raises(audits_service.AuditError) as e:
        audits_service.check_ref(audit_root, ref)
    assert e.value.status == 400


def test_r4_task_rows_of_an_id_with_a_bar(server, audit_root):  # noqa: F811
    """The accept of a dispositions proposal: the id stands in one cell of the register row."""
    root = audit_root
    with_ids(root, "a | b", "a | b")
    items = [{"finding": "a | b", "action": "task", "item": "First"},
             {"finding": "a | b#2", "action": "none", "reason": "Second."}]
    provider = StubProvider(script=[tool_reply("propose_dispositions", {"report": T08_REL, "items": items}),
                                    text_reply("Proposed.")])
    app, svc = chat_app(server, root, provider)

    async def go(client):
        await svc.audit_ask(T08_REL)
        await wait_idle(svc)
        view = svc.view("project", fresh=True)
        pid = next(e["proposal"]["id"] for e in view["events"] if e.get("type") == "proposal")
        return await post(client, f"/api/proposals/{pid}/accept", {"session": "project"})

    status, body = with_client(app, go)
    assert status == 200, body
    row = next(r for r in tasks_service.read(root).rows if r.cells[1] == "First")
    assert row.cells[3] == f"{Path(T08_REL).name} a \\| b"
    assert audits_service.report(root, T08_REL)["open"] == []


@pytest.fixture
def root(request) -> Path:
    """The project of the imported fixtures 'served' (trace) and 'app_and_routes' (engine)."""
    return request.getfixturevalue("trace_root" if "served" in request.fixturenames else "engine_root")


# --- R6 (FR-03; audit-a0ffeb1d O-03): the Engine screen follows no link ---

LOG = "engine_20261222-1{:05d}.LOG"
LINE = "2026-12-22 10:00:00,000 INFO "


@pytest.fixture
def outside(tmp_path_factory) -> Path:
    folder = tmp_path_factory.mktemp("outside")
    (folder / "x.LOG").write_text(f"{LINE}engine task={OUTSIDE}\n")
    (folder / LOG.format(9)).write_text(f"{LINE}engine task={OUTSIDE}\n")
    return folder


def test_r6_engine_routes_show_nothing_of_a_target(engine_app, outside):  # noqa: F811
    root, app = engine_app
    state = root / "ai" / "state"
    write(root, f"ai/state/{LOG.format(1)}", f"{LINE}engine task=one\n")
    for name in (LOG.format(9), "BLOCKED.md", "context-budget.md"):
        (state / name).symlink_to(outside / "x.LOG")

    async def go(client):
        out = []
        for path in ("runs", f"runs/{LOG.format(1)[:-4]}", f"runs/{LOG.format(9)[:-4]}", ""):
            r = await client.get(f"/api/engine/{path}", headers=headers())
            out.append((r.status, await r.text()))
        return out

    answers = with_client(app, go)
    assert [s for s, _ in answers] == [200, 200, 404, 200]
    assert not any(OUTSIDE in text for _, text in answers)
    assert [r["task"] for r in json.loads(answers[0][1])["runs"]] == ["one"]
    status = json.loads(answers[3][1])
    assert status["current_run"] == LOG.format(1)[:-4] and status["budget"]["status"] == "unknown"
    assert status["engine"]["blocked_detail"] == "(not a regular file; not read)"


def follower_of(root: Path, routes: dict) -> tuple:
    published: list = []
    follower = routes["LogFollower"](lambda: root / "ai" / "state", lambda t, d: published.append(d), root)
    follower.poll_once()
    return follower, published


@pytest.mark.parametrize("how", ["log", "folder", "file"])
def test_r6_the_follower_reads_through_no_link(engine_app, app_and_routes, monkeypatch, outside, how):  # noqa: F811
    root, routes = engine_app[0], app_and_routes[1]
    state = root / "ai" / "state"
    follower, published = follower_of(root, routes)
    log = write(root, f"ai/state/{LOG.format(9)}", "first\n")
    follower.poll_once()
    assert [d["lines"] for d in published] == [["first"]]
    if how == "log":
        log.unlink()
        log.symlink_to(outside / "x.LOG")
    elif how == "folder":
        state.rename(root / "ai" / "moved")
        state.symlink_to(outside)
    else:  # replaced after it was chosen, directly before the open
        def change() -> None:
            log.unlink()
            log.symlink_to(outside / "x.LOG")
        before_open(monkeypatch, log, change)
    for _ in range(3):
        follower.poll_once()
    assert len(published) == 1
    if how == "log":  # a regular log beside the link is followed
        write(root, f"ai/state/{LOG.format(1)}", "regular\n")
        follower.poll_once()
        assert published[-1]["lines"] == ["regular"]


def test_r6_the_folder_replaced_during_the_read(engine_app, app_and_routes, monkeypatch, outside):  # noqa: F811
    root, routes = engine_app[0], app_and_routes[1]
    state = root / "ai" / "state"
    follower, published = follower_of(root, routes)
    log = write(root, f"ai/state/{LOG.format(9)}", "first\n")
    monkeypatch.setitem(routes, "current_log", lambda *a: log)
    state.rename(root / "ai" / "moved")
    state.symlink_to(outside)
    follower.poll_once()
    assert published == []


# --- R7 (FR-03; audit-a0ffeb1d F-02): the diff of an untracked link ---

def test_r7_diff_of_untracked_links(repos, outside):  # noqa: F811
    work, _ = repos
    for name, target in [("to-file", outside / "x.LOG"), ("to-folder", outside), ("to-nothing", "../none here")]:
        (work / name).symlink_to(target)
        assert git_service.diff(work, name) == f"new symbolic link {name} -> {target}"
    write(work, "new.txt", "one\ntwo\n")
    assert git_service.diff(work, "new.txt").splitlines() == ["new file new.txt", "+one", "+two"]


@pytest.mark.parametrize("how", ["link", "fifo", "folder"])
def test_r7_a_file_replaced_before_the_open(repos, outside, monkeypatch, how):  # noqa: F811
    work, _ = repos
    path = write(work, "sub/x.LOG", "own text\n")

    def change() -> None:
        path.unlink()
        if how == "folder":
            path.parent.rmdir()
            path.parent.symlink_to(outside)
        elif how == "link":
            path.symlink_to(outside / "x.LOG")
        else:
            os.mkfifo(path)

    before_open(monkeypatch, path, change)
    assert git_service.diff(work, "sub/x.LOG") == "new file sub/x.LOG: not a regular file; not shown."


# --- R8 (FR-03; audit-a0ffeb1d O-04): a guide folder replaced by a link ---

def test_r8_guide_folder_replaced_after_the_discovery(guides, server, monkeypatch, outside):  # noqa: F811
    folder = guides / "ai" / "webui" / "doc"
    (outside / "guide-a.md").write_text(OUTSIDE)
    toolset = tools.ToolSet(guides, MANIFEST)
    found = tools.guide_sources(guides, MANIFEST)
    assert asyncio.run(toolset.dispatch("read_guide", {"name": "guide-a.md"})) == "# A\n"
    folder.rename(folder.parent / "moved")
    folder.symlink_to(outside)
    assert asyncio.run(toolset.dispatch("read_guide", {"name": "guide-a.md"})).startswith("Error: unknown guide")
    monkeypatch.setattr(help_service, "guide_sources", lambda *a: dict(found))

    async def go(client):
        r = await client.get("/api/help/guide?name=guide-a.md", headers=headers())
        return r.status, await r.text()

    status, text = with_client(server.create_app(guides, TOKEN, PORT), go)
    assert status == 404 and OUTSIDE not in text


def test_r8_guide_folder_that_is_a_link_at_the_discovery(guides, outside):  # noqa: F811
    folder = guides / "ai" / "engine" / "doc"
    folder.parent.mkdir()
    (outside / "guide-b.md").write_text("# B\n")
    folder.symlink_to(outside)
    assert help_service.read_guide(guides, MANIFEST, "guide-b.md") == "# B\n"
    paths = help_service.help_texts(guides, MANIFEST)["paths"]
    assert paths["guide-b.md"] == "ai/engine/doc/guide-b.md" and paths["guide-a.md"] == "ai/webui/doc/guide-a.md"


# --- R9 (FR-03; audit-3da86f31 O-02): the trace folder as a link ---

@pytest.mark.parametrize("inside", [True, False])
@pytest.mark.parametrize("linked", [TRACE, "ai/workspace"])
def test_r9_no_rendering_through_a_link(served, outside, linked, inside):  # noqa: F811
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    place, target = root / linked, root / "ai" / "moved" if inside else outside / "moved"
    if place.exists():
        place.rename(target)
    else:
        target.mkdir()
    place.symlink_to(target)
    before = sorted(p.relative_to(target) for p in target.rglob("*"))
    got = render(svc, session=ITEM)
    assert got["rendered"] == [] and len(got["refused"]) == 1
    assert f"{TRACE} is or passes through a symbolic link; the session is kept" in str(got["refused"][0])
    assert sorted(p.relative_to(target) for p in target.rglob("*")) == before
    assert session_file(root, ITEM).is_file() and svc.store.get(ITEM) is not None


def test_r9_headers_are_not_read_through_a_link(served, outside):  # noqa: F811
    _, svc, root, _ = served
    seed(svc.store, ITEM)
    render(svc, session=ITEM)
    path = root / TRACE / f"session-{CLOSED}.md"
    assert trace_service.uuid_of(root, ITEM) == CLOSED
    path.rename(outside / path.name)
    path.symlink_to(outside / path.name)
    assert trace_service.uuid_of(root, ITEM) is None
    path.unlink()
    (root / TRACE).rmdir()
    (root / TRACE).symlink_to(outside)
    assert trace_service.uuid_of(root, ITEM) is None


# --- R10 (FR-04; audit-3da86f31 F-02, audit-a0ffeb1d O-01): one rule for the address ---

SECRET = "KEY0dummy"  # split as host names are lower case
ADDRESSES = {  # base_url -> (log line, screen)
    f"user:{SECRET}@host:8000/v1": ("host:8000/v1", None),
    f"{SECRET}@host/v1": ("host/v1", None),
    f"https:/u:{SECRET}@h/v1": ("h/v1", None),
    f"https:///u:{SECRET}@h/v1": ("h/v1", None),
    f"https://h/v1;token={SECRET}": ("https://h/v1", "https://h/v1"),
    f"https://h/v1;token={SECRET}/x": ("https://h/v1", "https://h/v1"),
    f"omlx.local/v1;token={SECRET}": ("omlx.local/v1", None),
    f"omlx.local/v1;u=a@b;token={SECRET}": ("<url>", None),
    f"https://h;token={SECRET}/v1": ("<url>", None),
    f"https://h;t=a@{SECRET}/v1": ("<url>", None),
    f"http://u:{SECRET}@127.0.0.1:9/v1?k={SECRET}#{SECRET}": ("http://127.0.0.1:9/v1", "http://127.0.0.1:9/v1"),
    "http://[::1]:8000/v1": ("http://[::1]:8000/v1", "http://[::1]:8000/v1"),
    f"http://u:{SECRET}@h:port/v1": ("<url>", None),
    f"http://u:{SECRET}@[::1/v1": ("<url>", None),
    f"http://u:{SECRET}@/v1": ("http:///v1", None),
    "http://127.0.0.1:8000/v1": ("http://127.0.0.1:8000/v1", "http://127.0.0.1:8000/v1"),
    "https://api.example.com/v1/": ("https://api.example.com/v1/", "https://api.example.com/v1/"),
}


@pytest.fixture
def no_network(monkeypatch):
    """urllib opens nothing."""
    def refuse(self, req, *a, **k):
        raise urllib.error.URLError("no network in this test")
    monkeypatch.setattr(urllib.request.OpenerDirector, "open", refuse)


@pytest.mark.parametrize("url", list(ADDRESSES))
def test_r10_no_secret_in_an_address(caplog, no_network, url):
    logged, shown = ADDRESSES[url]
    assert providers._log_url(url) == logged and binding.endpoint(url) == shown
    caplog.set_level(logging.DEBUG)
    caplog.set_level(logging.DEBUG, logger="engine")
    if SECRET not in url:
        return
    assert providers.query_omlx_context_window("m1", url) is None
    assert providers.query_models_api_context_window(url, "", "m1") is None
    texts = [r.getMessage() for r in caplog.records]
    assert sum(t.startswith(("querying oMLX admin API: ", "querying Models API: ")) for t in texts) == 2, texts
    assert not [t for t in texts if SECRET.lower() in t.lower()]


@pytest.mark.parametrize("kind", ["omlx", "openai_compatible"])
def test_r10_no_secret_on_the_screens(served, no_network, kind):  # noqa: F811
    app, svc, root, _ = served
    config = {"providers": {f"p{n:02}": {"kind": kind, "base_url": url} for n, url in enumerate(ADDRESSES)}}
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump(config))

    async def go(client):
        r = await client.get("/api/settings/", headers=headers())
        return r.status, await r.text(), [await svc.model_info(None, f"{p}/m1") for p in config["providers"]]

    status, text, infos = with_client(app, go)
    assert status == 200 and SECRET.lower() not in (text + json.dumps(infos)).lower()
    expected = [shown for _, shown in ADDRESSES.values()]
    assert [p["endpoint"] for p in json.loads(text)["providers"]] == expected
    assert [i["endpoint"] for i in infos] == expected


@pytest.mark.parametrize("base", [f"http://u:{SECRET}@127.0.0.1/v1", f"u:{SECRET}@127.0.0.1/v1", f"{SECRET}/v1"])
def test_r10_an_address_urllib_refuses(served, caplog, base):  # noqa: F811
    """urllib's own errors quote the address; nothing is opened for these."""
    app, svc, root, _ = served
    caplog.set_level(logging.DEBUG)
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump({"omlx": {"base_url": base, "default_model": "m1"}}))

    async def go(client):
        r = await client.get("/api/chat/model", params={"model": "omlx/m1"}, headers=headers())
        with pytest.raises(RequestError) as e:
            await svc.load_model("omlx/m1", "load")
        return r.status, await r.text(), e.value

    status, text, error = with_client(app, go)
    assert status == 200 and json.loads(text)["load"]["state"] == "unknown"
    assert error.status == 502 and "not reachable" in str(error.message)
    assert not [t for t in (text, error.message, caplog.text) if SECRET.lower() in t.lower()]


# --- R11 (FR-05; audit-3da86f31 F-03): no configured key in a rendered session ---

LITERAL = "dummy-literal-0001"
ENV_KEY = 'dummy"env\\key-0002'     # JSON writes it with two escapes
KEYCHAIN = "dummy-keychain-0003"
LONGER = f"{LITERAL}-longer"         # holds the literal key
UNUSED = "dummy-unused-0004"         # a literal api_key that a set api_key_env overrides
KEYS = (LITERAL, ENV_KEY, KEYCHAIN, LONGER, UNUSED)
LOCAL = "http://127.0.0.1:9/v1"
PROVIDERS = {
    "local": {"kind": "omlx", "base_url": LOCAL, "api_key": "local"},
    "literal": {"kind": "omlx", "base_url": LOCAL, "api_key": LITERAL},
    "longer": {"kind": "openai_compatible", "base_url": LOCAL, "api_key": LONGER},
    "environment": {"kind": "openai_compatible", "base_url": LOCAL, "api_key_env": "AIGO_TEST_KEY", "api_key": UNUSED},
    "keychain": {"kind": "openai_compatible", "base_url": LOCAL, "api_key_keychain": "aigo-test"},
    "unreadable": {"kind": "openai_compatible", "base_url": LOCAL, "api_key_keychain": "aigo-locked"},
    "unset": {"kind": "openai_compatible", "base_url": LOCAL, "api_key_env": "AIGO_TEST_UNSET"},
    "broken": "no mapping"}


@pytest.fixture
def keyed(served, monkeypatch):  # noqa: F811
    """(svc, root, the names of the Keychain services read): the project with every kind of key."""
    _, svc, root, _ = served
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump({"providers": PROVIDERS}))
    monkeypatch.setenv("AIGO_TEST_KEY", ENV_KEY)
    monkeypatch.delenv("AIGO_TEST_UNSET", raising=False)
    read: list[str] = []

    def secret(name, service):
        read.append(service)
        if service == "aigo-locked":
            raise providers.ConfigError(f"providers.{name}.api_key_keychain: no readable Keychain item")
        return KEYCHAIN

    monkeypatch.setattr(providers, "_keychain_secret", secret)
    return svc, root, read


def test_r11_no_configured_key_in_the_file(keyed, caplog):
    svc, root, read = keyed
    caplog.set_level(logging.DEBUG)
    every = " / ".join(KEYS)
    store = svc.store
    store.create(ITEM, title=f"Title with {LITERAL}")
    say(store, ITEM, "user", f"The keys are {every}; the provider local has the key local.\n```\n{LONGER}\n```")
    calls = [json.dumps({"path": "a.md", "content": every, ENV_KEY: [ENV_KEY]}),
             json.dumps({"content": every}, ensure_ascii=False),
             '{"content": "' + "".join(f"\\u{ord(c):04x}" for c in ENV_KEY) + '"}', f"no JSON {every}"]
    say(store, ITEM, "assistant", f"I use {ENV_KEY}.",
        tool_calls=[{"id": f"call-{n}", "name": f"write_{KEYCHAIN}", "arguments": a} for n, a in enumerate(calls)])
    store.append(ITEM, {"type": "error", "text": f"401 for {KEYCHAIN}"})
    pid = proposals.record(store, ITEM, document(fields={"title": f"Use {ENV_KEY}", "state": LITERAL},
                                                 summary=f"Set {UNUSED}"))
    proposals.decide(store, ITEM, pid, "rejected", reason=f"It names {LONGER}")
    store.append(ITEM, {"type": "review", "id": "e-0", "review": {
        "id": "r-1", "uuid": CLOSED, "stage": "prompt", "documents": [], "findings": [], "state": "open"}})
    store.append(ITEM, {"type": "assessment", "id": "e-1", "review": "r-1", "recommendation": "approve",
                        "assessment": f"Holds {ENV_KEY}"})
    reviews.record_approval(store, ITEM, "r-1", "approved", f"approved with {LITERAL}", None)
    created = store.get(ITEM)["created"]
    got = render(svc, session=ITEM)
    assert got["refused"] == [], got
    text = (root / got["rendered"][0]["path"]).read_text(encoding="utf-8")
    escaped = [json.dumps(k)[1:-1] for k in KEYS]
    parts = ["dummy", "0001", "0002", "0003", "0004", "u0064"]  # of any key, in any writing
    assert not [k for k in (*KEYS, *escaped, *parts) if k in text]
    assert "-longer" not in text  # the longer key is replaced whole
    assert "the provider local has the key local." in text
    assert text.count(providers.REDACTED) >= 5 * 4 + 9
    head = trace_service.header(root, root / got["rendered"][0]["path"])
    assert head == {"Session": ITEM, "Work item": CLOSED, "Created": trace_service._plain(created)}
    assert "| Outcome: approved" not in text and "Approval: approved" in text and "Outcome: rejected" in text
    assert sorted(read) == ["aigo-locked", "aigo-test"]  # once per request
    assert not [r for r in caplog.records if any(p in r.getMessage() for p in (*KEYS, *escaped))]


def test_r11_keys_are_read_once_for_all_sessions(keyed):
    svc, root, read = keyed
    for sid in (ITEM, "new-0000a0a1", "new-0000a0a2"):
        seed(svc.store, sid, CLOSED)
        say(svc.store, sid, "user", KEYCHAIN)
    got = render(svc, all=True)
    assert len(got["rendered"]) == 3 and sorted(read) == ["aigo-locked", "aigo-test"]
    assert not [r for r in got["rendered"] if KEYCHAIN in (root / r["path"]).read_text()]


def test_r11_an_interrupted_rendering_is_still_recognised(keyed, monkeypatch):
    svc, root, _ = keyed
    seed(svc.store, ITEM)
    svc.store.update(ITEM, {"title": LITERAL})
    body = session_file(root, ITEM).read_bytes()
    entry = svc.store.get(ITEM)
    events, _ = svc.store.visible(ITEM)
    first = trace_service.write(root, MANIFEST, entry, events, keys=[LITERAL])
    assert session_file(root, ITEM).read_bytes() == body
    assert render(svc, session=ITEM)["rendered"][0]["path"] == first


@pytest.mark.parametrize("text", ["providers: [\n", f"providers: [{LITERAL}]\n"])
def test_r11_without_a_readable_configuration_nothing_is_rendered(keyed, text):
    svc, root, _ = keyed
    seed(svc.store, ITEM)
    (root / "ai" / "config.yaml").write_text(text)
    with pytest.raises(RequestError) as e:
        render(svc, session=ITEM)
    assert e.value.status == 409 and LITERAL not in e.value.message
    assert not (root / TRACE).exists() and session_file(root, ITEM).is_file()


NOTE = "Keys of the configured providers are replaced; other secrets typed into the chat are kept."


@needs_node
def test_r11_both_confirmations_say_so(tmp_path):
    files = [{"path": f"ai/chat/sessions/{ITEM}.jsonl", "size": 1, "last_use": "2026-12-22T10:00:00+01:00",
              "session": ITEM, "title": "T", "archived": False, "item": {"uuid": CLOSED, "state": "closed"},
              "can_render": True, "reason": None}]
    got = screen(tmp_path, r"""
await click('tab-data'); await tick();
await click('render'); await click('render-all');
out.confirms = confirms;
""", files=files)
    assert len(got["confirms"]) == 2 and all(NOTE in c for c in got["confirms"])


# --- R12 (FR-06; audit-3da86f31 O-01): reads asked for by another page ---

ORIGIN = f"http://{HOST_HEADER}"
FOREIGN = [({"Origin": o}, "forbidden: foreign Origin header")
           for o in ("http://evil.example", "null", "", f"http://localhost:{PORT}", f"https://{HOST_HEADER}",
                     "http://127.0.0.1:9000")]
FOREIGN += [({"Sec-Fetch-Site": s}, "forbidden: request from another site")
            for s in ("cross-site", "same-site", "", "Same-Origin, cross-site")]
FOREIGN += [({"Origin": ORIGIN, "Sec-Fetch-Site": "same-site"}, "forbidden: request from another site")]
OWN = [{}, {"Origin": ORIGIN}, {"Sec-Fetch-Site": "same-origin"}, {"Sec-Fetch-Site": "none"},
       {"Origin": ORIGIN, "Sec-Fetch-Site": "same-origin"}]


def test_r12_reads_of_another_page_are_refused(served):  # noqa: F811
    app, _, root, _ = served
    # a GET of the register writes the automatic facts, so it is not only a read
    register = write(root, "ai/task.md", "| ID | Item | Status | References |\n| --- | --- | --- | --- |\n"
                                         f"| `{CLOSED}` | Gamma | Active | |\n")
    before = register.read_bytes()

    async def ask(client, method: str, path: str, extra: dict) -> tuple[int, dict | None]:
        r = await client.request(method, path, headers=headers(**extra))
        body = await r.json() if r.status == 403 and method == "GET" else None
        r.close()  # the event stream does not end
        return r.status, body

    async def go(client):
        for extra, message in FOREIGN:
            for path in ("/api/tasks/", "/api/events", "/api/none"):
                assert await ask(client, "GET", path, extra) == (403, {"error": message}), (extra, path)
            assert (await ask(client, "HEAD", "/api/tasks/", extra))[0] == 403, extra
            for path in ("/", "/static/app.js"):  # pages and static files as before
                assert (await ask(client, "GET", path, extra))[0] == 200, (extra, path)
        assert register.read_bytes() == before
        for extra in OWN:
            for path in ("/api/tasks/", "/api/events", "/", "/static/app.js"):
                assert (await ask(client, "GET", path, extra))[0] == 200, (extra, path)
            assert (await ask(client, "HEAD", "/api/tasks/", extra))[0] == 200, extra
            assert (await ask(client, "GET", "/api/none", extra))[0] == 404
        # without the cookie the answer stays 401; a localhost page has its own Origin
        r = await client.get("/api/tasks/", headers=headers(cookie=None, Origin="http://evil.example"))
        own = await client.get("/api/tasks/", headers=headers(host=f"localhost:{PORT}",
                                                              Origin=f"http://localhost:{PORT}"))
        assert (r.status, own.status) == (401, 200)
        assert register.read_bytes() != before

    with_client(app, go)


# --- R13 (FR-07; audit-a0ffeb1d O-02, O-05): test runs and engine runs exclude each other ---

RUN = {"uuid": None, "target": "t", "level": "targeted", "targets": []}
STARTS = [("/api/tests/run", RUN), ("/api/logs/collect", {"target": "t"})]
BUSY = "an engine run is in progress; test runs wait until it ends"


@pytest.fixture
def both(engine_app, app_and_routes, monkeypatch):  # noqa: F811
    """(root, app): the engine screen's project with a test target that sleeps; pid 424242 of the stub lives."""
    root, app = engine_app
    config = yaml.safe_load((root / "ai" / "config.yaml").read_text()) or {}
    sleep = "{python} -c 'import time; time.sleep(30)'"
    config["webui"] = {"python": sys.executable, "test_targets": [
        {"name": "t", "run": sleep, "collect": "{python} -V", "levels": ["targeted"]}]}
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump(config))
    real = engine_control.pid_alive
    alive = lambda pid: pid == FakePopen(["orchestrator.py"]).pid or real(pid)  # noqa: E731
    monkeypatch.setattr(engine_control.live_run, "__defaults__", (alive,))
    monkeypatch.setattr(engine_control.engine_state, "__defaults__", (alive,))
    return root, app


async def send(client, path: str, body: dict) -> tuple[int, dict]:
    r = await client.post(path, json=body, headers=post_headers())
    return r.status, await r.json()


def launched(root: Path) -> None:
    write(root, "ai/state/mcp-run.json", json.dumps({"pid": 424242, "mode": "loop", "task": "t"}))


@pytest.mark.parametrize("path, body", STARTS)
def test_r13_a_launched_run_counts_before_its_first_record(both, path, body):
    root, app = both
    launched(root)
    assert not (root / "ai" / "state" / "run.json").exists()

    async def go(client):
        refused = await send(client, path, body)
        shown = await (await client.get("/api/tests/", headers=headers())).json()
        # the same process, whose run has ended by its record, no longer counts
        write(root, "ai/state/run.json", json.dumps({"pid": 424242, "started": None, "ended": "x", "rc": 0}))
        return refused, shown["engine_running"], (await send(client, path, body))[0]

    assert with_client(app, go) == ((409, {"error": BUSY}), True, 200)


@pytest.mark.parametrize("path, body", STARTS)
def test_r13_refused_after_waiting_for_the_lock(both, path, body):
    root, app = both
    held, go_on = threading.Event(), threading.Event()

    def other() -> None:
        with writer.LOCK:
            held.set()
            go_on.wait(20)
            launched(root)

    thread = threading.Thread(target=other)
    thread.start()
    assert held.wait(5)

    async def go(client):
        request = asyncio.create_task(send(client, path, body))
        slowest = 0.0
        for _ in range(10):  # the event loop answers meanwhile
            before = time.monotonic()
            assert (await client.get("/api/shell", headers=headers())).status == 200
            slowest = max(slowest, time.monotonic() - before)
            await asyncio.sleep(0.02)
        assert not request.done()
        go_on.set()
        return await request, slowest

    try:
        answer, slowest = with_client(app, go)
    finally:
        go_on.set()
        thread.join()
    assert answer == (409, {"error": BUSY}) and slowest < 2
    assert not writer.LOCK.locked() and not (root / "ai" / "state" / "tests").exists()


def test_r13_never_both(both, monkeypatch):
    """An engine start sent during the check of a test run: exactly one of the two starts."""
    root, app = both
    real = tests_service.engine_running
    delays = [0.003 * n for n in range(20)]
    delays = delays[1::2] + delays[::2]

    def slow(project_root):
        out = real(project_root)
        time.sleep(0.04)  # the moment between the check and the active run
        return out

    monkeypatch.setattr(tests_service, "engine_running", slow)
    seen = set()

    async def go(client):
        for delay in delays:
            test = asyncio.create_task(send(client, "/api/tests/run", RUN))
            await asyncio.sleep(delay)
            engine = asyncio.create_task(send(client, "/api/engine/start", {"uuid": fx.B}))
            answers = (await test)[0], (await engine)[0]
            assert sorted(answers) == [200, 409], (delay, answers)
            seen.add(answers)
            assert tests_service.run_in_progress(root) is (answers[0] == 200)
            await client.post("/api/tests/cancel", json={}, headers=post_headers())
            for name in ("mcp-run.json", "run.json"):
                (root / "ai" / "state" / name).unlink(missing_ok=True)

    with_client(app, go)
    assert (200, 409) in seen


def test_r13_a_cancelled_request_leaves_the_lock_free(both):
    root, _ = both

    async def go():
        runner = tests_service.Runner(root, lambda t, d: None)
        with writer.LOCK:
            waiting = asyncio.create_task(runner.start_locked(None, "t", "targeted", []))
            await asyncio.sleep(0.3)
            waiting.cancel()
            with pytest.raises(asyncio.CancelledError):
                await waiting
            assert await runner.cancel() is None
        await asyncio.sleep(0.4)
        assert writer.LOCK.acquire(timeout=1)
        writer.LOCK.release()
        assert runner.record is None and runner.task is None
        # cancelled when the run is active already: it goes on, and cancel() ends it
        real = runner._activate

        def activate(*args):
            out = real(*args)
            loop.call_soon_threadsafe(late.cancel)
            time.sleep(0.1)
            return out

        runner._activate, loop = activate, asyncio.get_running_loop()
        late = asyncio.create_task(runner.start_locked(None, "t", "targeted", []))
        with pytest.raises(asyncio.CancelledError):
            await late
        assert runner.busy and not runner._starting.done()
        return await runner.cancel(), runner.busy

    record, busy = asyncio.run(go())
    assert record["status"] == "cancelled" and busy is False
    assert not writer.LOCK.locked()


def test_r13_start_as_before(both):
    root, _ = both

    async def go():
        runner = tests_service.Runner(root, lambda t, d: None)
        record = runner.start(None, "t", "targeted", [])
        with pytest.raises(tests_service.TestRunError, match="a test run is in progress"):
            await runner.start_locked(None, "t", "targeted", [])
        while runner._proc is None:
            await asyncio.sleep(0.01)
        await runner.cancel()
        return record

    assert asyncio.run(go())["status"] == "running"


# --- R15 (FR-09; audit-a0ffeb1d F-05, F-07): trailers, and the second path check of commit-first ---

@pytest.mark.parametrize("line, accepted", [
    ("Co-Authored-By : x", False), ("Signed-off-by\t: x", False), ("signed-off-by \t : x", False),
    ("Co-Authored-By: x", False), ("Stand-by mode: x", True)])
def test_r15_trailer_with_blanks_before_the_colon(chat_root, line, accepted):  # noqa: F811
    write(chat_root, "notes.txt", "x\n")
    proposal, problems = proposals.validate_commit(chat_root, {
        "paths": ["notes.txt"], "message": f"docs: notes\n\nBody.\n\n{line}"})
    assert (proposal is not None) is accepted, problems
    assert accepted or (len(problems) == 1 and "is a trailer; leave it out" in problems[0])


def test_r15_documents_changed_between_the_two_path_checks(server, chat_root, monkeypatch):  # noqa: F811
    """One document is committed after the first check: the check inside the lock refuses (mutation Y3)."""
    docs = _review_with_two_documents(chat_root)
    from chat.runner import ChatService
    real, heads = ChatService._approve_locked, []

    def between(self, *args, **kwargs):
        fx.git(chat_root, "add", docs[0])
        fx.git(chat_root, "commit", "-q", "-m", "docs: committed meanwhile")
        heads.append(fx.git(chat_root, "rev-parse", "HEAD"))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(ChatService, "_approve_locked", between)
    got = _commit_first(server, chat_root, docs, docs)
    status, body = got["answers"][0]
    assert (status, body["field"]) == (409, "paths") and f"in excess: {docs[0]}" in body["error"]
    assert fx.git(chat_root, "rev-parse", "HEAD") == heads[0] and len(heads) == 1
    assert got["state"] == "pending" and got["decisions"] == got["approvals"] == []
    assert docs[1] in fx.git(chat_root, "status", "--porcelain", "--untracked-files=all")


# --- R16 (FR-09; audit-a4efecdd F-01, O-01): provider status chips and run results ---

@needs_node
def test_r16_provider_chips(tmp_path):
    shown = screen(tmp_path, r"""
await click('tab-providers'); await tick();
out.chips = all().filter(n => /^chip\b/.test(n.className)).map(n => [n.textContent, n.className, n.dataset.tip]);
""", CONFIG.replace("providers:\n", f"providers:\n  down: {{kind: openai_compatible, base_url: {LOCAL!r}}}\n", 1))["chips"]
    shown.sort(key=lambda c: ["ready", "not usable", "not answering"].index(c[0]))
    assert shown == [["ready", "chip s-done", "provider.state-ready"],
                     ["not usable", "chip", "provider.state-unusable"],
                     ["not answering", "chip", "provider.state-silent"]]
    assert all(screens.title_of(tip) for _, _, tip in shown)


@needs_node
def test_r16_run_results_in_the_work_item_details(tmp_path):
    results = ["SHIPPED", "BLOCKED", "running", None]
    activity = {**screens.ACTIVITY, "audits": [], "tests": [],
                "runs": [{"id": f"r{n}", "date": None, "result": r} for n, r in enumerate(results)]}
    out = screens.page(tmp_path, "items", {**screens.ITEMS_GETS, "/api/items/activity": activity}, r"""
await tick();
out.chips = all().filter(n => /^chip\b/.test(n.className)).map(n => [n.textContent, n.className]);
""", {"uuid": screens.UUID})
    shown = [c for c in out["chips"] if c[0] in ("SHIPPED", "BLOCKED", "running", "no result")]
    assert shown == [["SHIPPED", "chip s-done"], ["BLOCKED", "chip s-blocked"], ["running", "chip s-run"],
                     ["no result", "chip"]]
