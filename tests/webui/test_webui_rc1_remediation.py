"""
Remediation of the four audits of 2026-12-22 (change-9dac8a16 FR-01, FR-03 to
FR-07, FR-09; prompt-9dac8a16 R1 to R4, R6 to R13, R15 and R16; R5, R14 and
the core part of R6 are in tests/engine/test_rc1_remediation_engine.py).

The shapes are those of the audits' probes. The keys are dummies; no network,
no model, no engine process.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from chat import proposals
from chat_support import StubProvider, text_reply, tool_reply
from services import audits as audits_service
from services import tasks as tasks_service
from test_webui_audits import ENGINE_REL, T08_REL, chat_app, post, wait_idle
from test_webui_audits import root as audit_root  # noqa: F401 - fixture
from test_webui_hardening_services import MANIFEST, write
from webui_support import with_client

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
