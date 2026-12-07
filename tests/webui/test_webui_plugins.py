"""Plugin loader of the web GUI server (change-12dc7ae4, design-7d400678 §11.0).

T9 validation and route mounting; T10 plugin static files.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from webui_support import ECHO_ROUTES, PORT, TOKEN, headers, with_client, write_plugin

import plugins as plugin_loader


def test_t9_valid_plugin_routes_only_under_its_prefix(server, project, tmp_path):
    d = tmp_path / "plugins"
    write_plugin(d, "echo", routes="routes.py", routes_body=ECHO_ROUTES)
    loaded = plugin_loader.load_plugins(d)
    assert [p.id for p in loaded] == ["echo"] and callable(loaded[0].register)
    app = server.create_app(project, TOKEN, PORT, plugins_dir=d)

    async def go(client):
        out = []
        for path in ("/api/echo/echo", "/echo", "/api/echo", "/api/other/echo"):
            r = await client.get(path, headers=headers())
            out.append(r.status)
        return out

    assert with_client(app, go) == [200, 404, 404, 404]


def test_t9_plugin_context(server, project, tmp_path):
    d = tmp_path / "plugins"
    body = ECHO_ROUTES + '''
SEEN = {}


def register(app, ctx):
    SEEN["ctx"] = ctx
    app.router.add_get("/echo", echo)
'''
    write_plugin(d, "ctxcheck", routes="routes.py", routes_body=body)
    (project / "ai" / "config.yaml").write_text('loop:\n  state_dir: "ai/runtime"\n')
    app = server.create_app(project, TOKEN, PORT, plugins_dir=d)
    plugin = app[server.PLUGINS_KEY][0]
    ctx = plugin.register.__globals__["SEEN"]["ctx"]
    assert ctx.project_root == project and ctx.ai_dir == project / "ai"
    assert ctx.state_dir() == project.absolute() / "ai" / "runtime"
    assert ctx.manifest().name == "software-engineering"
    assert hasattr(ctx.write_lock, "acquire") and callable(ctx.publish)
    assert plugin.id == "ctxcheck"


@pytest.mark.parametrize("case, field", [
    ("id-differs", "id"),
    ("bad-id", "id"),
    ("no-screen", "screen"),
    ("no-register", "routes"),
    ("duplicate", "id"),
    ("invalid-yaml", "plugin.yaml"),  # change-1577d969 (audit-12dc7ae4 F-01)
])
def test_t9_invalid_plugins(tmp_path, case, field):
    d = tmp_path / "plugins"
    if case == "id-differs":
        bad = write_plugin(d, "folder", plugin_id="other")
    elif case == "bad-id":
        bad = write_plugin(d, "Bad_Id")
    elif case == "no-screen":
        bad = write_plugin(d, "noscreen")
        (bad / "screen.js").unlink()
    elif case == "no-register":
        bad = write_plugin(d, "noreg", routes="routes.py", routes_body="X = 1\n")
    elif case == "invalid-yaml":
        bad = write_plugin(d, "badyaml")
        (bad / "plugin.yaml").write_text("id: badyaml\nlabel: [unclosed\norder: 10\n")
    else:
        write_plugin(d, "aaa")
        bad = write_plugin(d, "bbb", plugin_id="aaa")
    with pytest.raises(plugin_loader.PluginError) as exc:
        plugin_loader.load_plugins(d)
    message = str(exc.value)
    assert str(bad) in message and f": {field}: " in message, message
    assert "\n" not in message, message  # change-1577d969: one line


@pytest.mark.parametrize("reserved", ["shell", "events", "chat"])  # chat: change-b6ea5352 (prompt-b6ea5352 T10)
def test_t11_reserved_ids_refused(tmp_path, reserved):
    """change-1577d969 (FR-09): the server's own route names cannot be plugin ids."""
    d = tmp_path / "plugins"
    bad = write_plugin(d, reserved)
    with pytest.raises(plugin_loader.PluginError) as exc:
        plugin_loader.load_plugins(d)
    message = str(exc.value)
    assert str(bad) in message and ": id: " in message and f"'{reserved}'" in message, message


def test_t9_invalid_plugin_stops_start(server, project, tmp_path, monkeypatch, capsys):
    d = tmp_path / "plugins"
    write_plugin(d, "Bad_Id")
    monkeypatch.setattr(server, "PROJECT_ROOT", project)
    monkeypatch.setattr(server, "PLUGINS_DIR", d)
    monkeypatch.setattr(server, "_serve", lambda app, port: pytest.fail("server started"))
    assert server.main(["--no-browser"], port_probe=lambda p: True) == 1
    err = capsys.readouterr().err.strip()
    assert len(err.splitlines()) == 1 and str(d / "Bad_Id") in err and ": id: " in err


def test_t10_plugin_static_files(app, plugins_dir):
    from yarl import URL

    raw_paths = ("/plugins/echo/screen.js", "/plugins/echo/style.css", "/plugins/echo/plugin.yaml",
                 "/plugins/echo/routes.py", "/plugins/echo/../alpha/screen.js",
                 "/plugins/echo/%2E%2E/alpha/screen.js", "/plugins/echo/..%2Falpha%2Fscreen.js",
                 "/plugins/echo/sub/x.js", "/plugins/missing/screen.js")

    async def go(client):
        base = str(client.make_url("/")).rstrip("/")
        out = []
        for raw in raw_paths:
            # encoded=True: the path is sent as written, without dot-segment removal
            r = await client.session.get(URL(base + raw, encoded=True), headers=headers())
            out.append((r.status, r.headers.get("Content-Type", "")))
        return out

    results = with_client(app, go)
    assert results[0][0] == 200 and results[0][1].startswith("text/javascript")
    assert results[1][0] == 200 and results[1][1].startswith("text/css")
    assert [r[0] for r in results[2:]] == [404] * 7, results
