"""Help: manifest help texts, catalogue, routes, guides and static checks
(change-9d647a8e FR-01 to FR-04, FR-08; prompt-9d647a8e H3 to H8, H11, H13, H14).
"""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest
import yaml

from webui_support import PORT, REPO, TOKEN, headers, with_client
import fixture_project as fx
from manifest import ManifestError, load_manifest, locate_manifest
from services import help as help_service
from chat import tools

MANIFEST_PATH = locate_manifest(str(REPO / "ai" / "governance"))
MANIFEST = load_manifest(MANIFEST_PATH)
WEBUI = REPO / "ai" / "webui"
PLUGINS = WEBUI / "src" / "plugins"
ORIGIN = f"http://127.0.0.1:{PORT}"


# --- H3: manifest help ---

def _manifest_copy(tmp_path: Path, help_block) -> str:
    model = Path(MANIFEST_PATH).parent
    dest = tmp_path / "governance" / model.name
    shutil.copytree(model, dest)
    data = yaml.safe_load((dest / "manifest.yaml").read_text())
    if help_block is None:
        data.pop("help", None)
    else:
        data["help"] = help_block
    (dest / "manifest.yaml").write_text(yaml.safe_dump(data, sort_keys=False))
    return str(dest / "manifest.yaml")


def test_h3_repository_manifest_help_is_valid_and_complete():
    m = MANIFEST
    assert set(m.help) == {"stages", "statuses", "documents"}
    assert set(m.help["stages"]) == {s.id for s in m.stages}
    assert set(m.help["documents"]) == set(m.documents)
    assert m.help["statuses"] and all(t.strip() for t in m.help["statuses"].values())


def test_h3_valid_help(tmp_path):
    path = _manifest_copy(tmp_path, {"stages": {"issue": "Recorded problem."},
                                     "statuses": {"approved": "Approved."},
                                     "documents": {"change": "T07."}})
    m = load_manifest(path)
    assert m.help == {"stages": {"issue": "Recorded problem."}, "statuses": {"approved": "Approved."},
                      "documents": {"change": "T07."}}


@pytest.mark.parametrize("block, field", [
    ({"stages": {"nosuchstage": "x"}}, "help.stages.nosuchstage"),
    ({"statuses": {"Nonsense": "x"}}, "help.statuses.Nonsense"),
    ({"documents": {"memo": "x"}}, "help.documents.memo"),
    ({"keywords": {"a": "b"}}, "help.keywords"),
])
def test_h3_unknown_key_is_an_error_naming_it(tmp_path, block, field):
    with pytest.raises(ManifestError) as e:
        load_manifest(_manifest_copy(tmp_path, block))
    assert field in str(e.value)


@pytest.mark.parametrize("text", ["", "   ", None, 3])
def test_h3_empty_text_is_an_error(tmp_path, text):
    with pytest.raises(ManifestError) as e:
        load_manifest(_manifest_copy(tmp_path, {"stages": {"issue": text}}))
    assert "help.stages.issue" in str(e.value)


def test_h3_without_help(tmp_path):
    m = load_manifest(_manifest_copy(tmp_path, None))
    assert m.help == {"stages": {}, "statuses": {}, "documents": {}}


def test_h3_task_register_statuses_are_known(tmp_path):
    """design §10.2: once task_register exists, its statuses are valid help keys."""
    model = Path(MANIFEST_PATH).parent
    data = yaml.safe_load((model / "manifest.yaml").read_text())
    data["task_register"] = {"statuses": ["Active", "Planned"]}
    assert "Active" in __import__("manifest").known_statuses(data)


# --- H4: routes ---

@pytest.fixture
def proj(tmp_path: Path) -> Path:
    root = fx.build(tmp_path / "proj", MANIFEST)
    fx.write(root, "ai/webui/doc/guide-a.md", "# Guide A\n\n## 1.0 One\n\nText [b](guide-b.md#10-two).\n")
    fx.write(root, "ai/engine/doc/guide-b.md", "# Guide B\n\n## 1.0 Two\n")
    fx.write(root, "ai/webui/secret.md", "not a guide\n")
    return root


def test_h4_help_texts_and_guides(server, proj):
    app = server.create_app(proj, TOKEN, PORT)

    async def go(client):
        r = await client.get("/api/help/", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200
    assert body["manifest"] == MANIFEST.help
    assert body["gui"] == help_service.load_catalogue()
    assert body["guides"][-2:] == ["guide-b.md", "guide-a.md"]
    assert "guide-audit-loop.md" in body["guides"]
    assert body["paths"]["guide-a.md"] == "ai/webui/doc/guide-a.md"


def test_h4_guide_route(server, proj):
    app = server.create_app(proj, TOKEN, PORT)

    async def go(client):
        out = []
        for name in ("guide-a.md", "nosuch.md", "../x", "../secret.md", "../../ai/webui/secret.md",
                     "/etc/passwd", ""):
            r = await client.get("/api/help/guide", params={"name": name}, headers=headers())
            out.append((r.status, await r.json()))
        r = await client.get("/api/help/guide", headers=headers())
        out.append((r.status, await r.json()))
        return out

    results = with_client(app, go)
    assert results[0] == (200, {"name": "guide-a.md", "text": (proj / "ai/webui/doc/guide-a.md").read_text()})
    for status, body in results[1:]:
        assert status == 404 and "error" in body and "text" not in body


def test_h4_read_guide_service_refuses_paths(proj):
    for bad in ("../secret.md", str(proj / "ai/webui/secret.md"), None, ["guide-a.md"]):
        with pytest.raises(help_service.HelpError) as e:
            help_service.read_guide(proj, MANIFEST, bad)
        assert e.value.status == 404


def test_h4_catalogue_invalid(tmp_path):
    bad = tmp_path / "c.yaml"
    bad.write_text("screens: {x: {title: X, purpose: P}}\ncontrols: {}\n")
    with pytest.raises(help_service.HelpError) as e:
        help_service.load_catalogue(bad)
    assert "screens.x" in str(e.value) and e.value.status == 500


# --- H13: middleware ---

def test_h13_help_routes_refused_without_cookie_token_or_with_foreign_origin(server, proj):
    app = server.create_app(proj, TOKEN, PORT)

    async def go(client):
        out = []
        for path in ("/api/help/", "/api/help/guide?name=guide-a.md"):
            r = await client.get(path, headers=headers(cookie=None))
            out.append(r.status)
            r = await client.get(path, headers=headers(cookie="another-token"))
            out.append(r.status)
            r = await client.get(path, headers=headers(host="evil.example:8731"))
            out.append(r.status)
            for extra in ({"Origin": ORIGIN}, {"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"}):
                r = await client.post(path, json={}, headers=headers(**extra))
                out.append(r.status)
        return out

    assert with_client(app, go) == [401, 401, 403, 403, 403] * 2


def test_h13_help_plugin_listed(server, proj):
    app = server.create_app(proj, TOKEN, PORT)

    async def go(client):
        r = await client.get("/api/shell", headers=headers())
        return [(s["id"], s["label"], s["order"]) for s in (await r.json())["screens"]]

    assert ("help", "Help", 110) in with_client(app, go)


# --- H5: tip ids and anchors ---

_TIP_LITERAL = re.compile(r"""dataset\.tip\s*=\s*(['"])([^'"]+)\1""")
_TIP_TEMPLATE = re.compile(r"dataset\.tip\s*=\s*`([a-z]+)\.\$\{")
_SCREEN_JS = sorted(PLUGINS.glob("*/screen.js")) + [WEBUI / "static" / "app.js"]


def _tip_ids() -> dict[str, set[str]]:
    literal: set[str] = set()
    prefixes: set[str] = set()
    for path in _SCREEN_JS:
        text = path.read_text()
        literal |= {m.group(2) for m in _TIP_LITERAL.finditer(text)}
        prefixes |= {m.group(1) for m in _TIP_TEMPLATE.finditer(text)}
    return {"literal": literal, "prefixes": prefixes}


def test_h5_every_data_tip_id_is_in_the_catalogue():
    catalogue = help_service.load_catalogue()
    ids = _tip_ids()
    assert ids["literal"], "no data-tip ids found"
    missing = sorted(i for i in ids["literal"] if i not in catalogue["controls"])
    assert not missing, missing
    # dynamic ids: only the manifest prefixes and screen.<plugin id>
    assert ids["prefixes"] <= {"stage", "status", "doc", "screen"}, ids["prefixes"]


def test_h5_every_screen_has_a_catalogue_entry():
    catalogue = help_service.load_catalogue()
    installed = {p.parent.name for p in PLUGINS.glob("*/plugin.yaml")}
    assert installed <= set(catalogue["screens"]), installed - set(catalogue["screens"])


# --- H14: static checks of the help screen and the changed screens ---

CHANGED_JS = [PLUGINS / "help" / "screen.js", PLUGINS / "dashboard" / "screen.js", PLUGINS / "items" / "screen.js",
              PLUGINS / "docs" / "screen.js", PLUGINS / "engine" / "screen.js", PLUGINS / "tests" / "screen.js",
              PLUGINS / "logs" / "screen.js", WEBUI / "static" / "app.js", WEBUI / "static" / "chat.js"]


def _code(path: Path) -> str:
    """The script without /* */ and // comments (a // inside a string or regex may cut a line short)."""
    text = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    return re.sub(r"(?m)(^|[^:'\"`\\])//.*$", r"\1", text)


@pytest.mark.parametrize("path", CHANGED_JS, ids=lambda p: f"{p.parent.name}/{p.name}")
def test_h14_no_inner_html_inline_style_or_script(path):
    text = _code(path)
    for banned in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(",
                   "new Function", ".style.cssText", "setAttribute('style'", 'setAttribute("style"',
                   "<script", "import('http", 'from "http', "from 'http"):
        assert banned not in text, (path.name, banned)
    assert not re.search(r"\.style\.(?!setProperty\('--)[a-zA-Z]+\s*=", text), path.name


def test_h14_markdown_renderer_uses_create_element_and_text_content_only():
    text = _code(PLUGINS / "help" / "screen.js")
    start = text.index("export function renderMarkdown")
    end = text.index("\n}\n", start)
    body = text[start:end]
    assert "createElement" in text and "textContent" in text
    for banned in ("innerHTML", "innerText", "DOMParser", "createContextualFragment", "srcdoc"):
        assert banned not in body
    assert "noopener" in text and "_blank" in text
