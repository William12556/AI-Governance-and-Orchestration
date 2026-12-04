"""Documents service and routes (change-b82c3087, prompt-b82c3087 T6, T7, T8).

The fixture project of fixture_project.py with the documents of
add_documents (uuid D). No network.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from webui_support import PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from fixture_project import D
from manifest import load_manifest, locate_manifest
from services import documents as documents_service

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))


@pytest.fixture
def project(tmp_path: Path) -> tuple[Path, dict[str, str]]:
    root = fx.build(tmp_path / "proj", MANIFEST)
    return root, fx.add_documents(root)


# --- T6 ---

def test_b82_t6_list_documents(project):
    """change-b82c3087 FR-04: five documents of D in kind order; bad names absent."""
    root, paths = project
    listed = documents_service.list_documents(root, MANIFEST)
    mine = [d for d in listed if d["uuid"] == D]
    assert [d["kind"] for d in mine] == ["issue", "change", "prompt", "test", "result"]
    assert {d["kind"]: d["path"] for d in mine} == paths
    by_kind = {d["kind"]: d for d in mine}
    assert by_kind["change"]["closed"] is True
    assert not any(by_kind[k]["closed"] for k in ("issue", "prompt", "test", "result"))
    assert by_kind["issue"]["status"] == "open" and by_kind["issue"]["title"] == "Delta issue"
    assert by_kind["change"]["status"] == "approved" and by_kind["change"]["title"] == "Delta change"
    assert by_kind["prompt"]["status"] is None and by_kind["prompt"]["title"] is None
    assert by_kind["result"]["status"] == "passed"
    all_paths = [d["path"] for d in listed]
    assert not any("XYZ" in p or p.endswith("notes.md") for p in all_paths)
    tests = [d for d in listed if d["kind"] == "test"]
    assert all("/result/" not in d["path"] for d in tests)
    # sorted by uuid, then kind order, then path
    order = list(MANIFEST.documents)
    keys = [(d["uuid"], order.index(d["kind"]), d["path"]) for d in listed]
    assert keys == sorted(keys)
    # the fixture's other documents: the closed prompt of C is listed as closed
    assert any(d["uuid"] == fx.C and d["kind"] == "prompt" and d["closed"] for d in listed)


# --- T7 ---

def test_b82_t7_view_change(project):
    """change-b82c3087 FR-04: generated fields and groups are marked."""
    root, paths = project
    v = documents_service.view(root, MANIFEST, paths["change"])
    assert v["kind"] == "change" and v["uuid"] == D and v["closed"] is True and v["error"] is None
    assert v["root"] == "change_info"
    assert [f["name"] for f in v["fields"]] == ["id", "title", "date", "author", "status", "priority",
                                                "iteration", "coupled_docs"]
    generated = {f["name"] for f in v["fields"] if f["generated"]}
    assert generated == {"id", "date", "iteration", "coupled_docs"}
    date = next(f for f in v["fields"] if f["name"] == "date")
    assert date["value"] == "2026-12-04"
    groups = {g["name"]: g for g in v["groups"]}
    assert [g["name"] for g in v["groups"]] == ["source", "version_history", "metadata"]
    assert groups["source"] == {"name": "source", "value": {"type": "issue", "reference": f"issue-{D}"},
                                "known": True, "generated": False}
    assert groups["version_history"]["generated"] and groups["metadata"]["generated"]
    assert groups["version_history"]["value"][0]["date"] == "2026-12-04"


def test_b82_t7_view_extra_key(project):
    """change-b82c3087 FR-04: a top-level key not in the kind's metadata is known false."""
    root, paths = project
    v = documents_service.view(root, MANIFEST, paths["issue"])
    groups = {g["name"]: g for g in v["groups"]}
    assert groups["extra_key"] == {"name": "extra_key", "value": [1, 2], "known": False, "generated": False}
    assert groups["source"]["known"] is True and v["error"] is None


def test_b82_t7_view_unparsable(project):
    """change-b82c3087 FR-04: a parse error gives its first line; no fields or groups."""
    root, paths = project
    v = documents_service.view(root, MANIFEST, paths["prompt"])
    assert v["fields"] == [] and v["groups"] == []
    assert isinstance(v["error"], str) and v["error"] and "\n" not in v["error"]


@pytest.mark.parametrize("path", ["ai/config.yaml", "../config.yaml", "/etc/passwd",
                                  "ai/workspace/issues/notes.md",
                                  "ai/workspace/issues/issue-XYZ-bad.md",
                                  "ai/workspace/issues/../issues/issue-ddddddd4-delta.md"])
def test_b82_t7_view_outside_the_list(project, path):
    """change-b82c3087 FR-04: any path not in the list gives None."""
    root, _ = project
    assert documents_service.view(root, MANIFEST, path) is None


def test_b82_t7_cached_by_generation(project):
    """change-b82c3087 FR-04: the list is cached until the hub's next state event."""
    import events

    root, paths = project
    hub = events.EventHub({})
    first = documents_service.cached_documents(root, hub, lambda: MANIFEST)
    (root / paths["test"]).unlink()
    assert documents_service.cached_documents(root, hub, lambda: MANIFEST) is first
    assert documents_service.cached_view(root, hub, lambda: MANIFEST, paths["change"])["kind"] == "change"
    hub.publish("state", {"areas": ["workspace"]})
    second = documents_service.cached_documents(root, hub, lambda: MANIFEST)
    assert second is not first
    assert paths["test"] not in [d["path"] for d in second]
    assert documents_service.cached_view(root, hub, lambda: MANIFEST, paths["test"]) is None


# --- T8 ---

def test_b82_t8_routes(server, project):
    """change-b82c3087 FR-05: GET /api/docs/ and /api/docs/view; any unlisted path gives 404."""
    root, paths = project
    app = server.create_app(root, TOKEN, PORT)  # the real plugin folder
    queries = {"listed": paths["change"], "dotdot": "../config.yaml",
               "absolute": str((root / paths["issue"]).absolute()),
               "unlisted": "ai/workspace/issues/notes.md"}

    async def go(client):
        out = {}
        r = await client.get("/api/docs/", headers=headers())
        out["list"] = (r.status, r.headers.get("Content-Type", ""), await r.json())
        for name, path in queries.items():
            r = await client.get("/api/docs/view", params={"path": path}, headers=headers())
            out[name] = (r.status, r.headers.get("Content-Type", ""), await r.json())
        r = await client.get("/api/docs/", headers=headers(cookie=None))
        out["no-cookie"] = r.status
        return out

    got = with_client(app, go)
    status, ctype, body = got["list"]
    assert status == 200 and ctype.startswith("application/json")
    assert body == {"documents": documents_service.list_documents(root, MANIFEST),
                    "kinds": documents_service.kinds(MANIFEST)}
    assert [k["kind"] for k in body["kinds"]] == list(MANIFEST.documents)

    status, _, body = got["listed"]
    assert status == 200 and body == documents_service.view(root, MANIFEST, paths["change"])

    for name in ("dotdot", "absolute", "unlisted"):
        status, ctype, body = got[name]
        assert status == 404 and ctype.startswith("application/json") and "error" in body, name
    assert got["no-cookie"] == 401
