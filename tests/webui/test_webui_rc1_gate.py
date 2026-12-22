"""
Findings of audit-9dac8a16 against the RC1 gate, web GUI part (change-ee853b77
FR-01 to FR-04, FR-06; prompt-ee853b77 H2 to H6, H8, H9 and the screen part of
H1). H1, H7 and the engine-mcp part are in tests/engine/test_rc1_gate_engine.py.

No network, no model, no engine process; the keys are dummies.
"""

from __future__ import annotations

import argparse
import asyncio
from pathlib import Path

import pytest

import docs
import providers
from services import audits as audits_service
from test_webui_audits import ENGINE_REL, T08_REL, chat_app, post
from test_webui_audits import root as audit_root  # noqa: F401 - fixture
from webui_support import headers, with_client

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
