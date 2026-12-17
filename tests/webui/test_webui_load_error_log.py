"""
Tests of change-e7d4d183 (oMLX WARNING without exception text; Load error
kept across redraws), P1 to P3.

P1, P2  the oMLX admin query's WARNING line: exception type name and HTTP
        status only, no base_url credential (FR-01; audit-fede76db O-02)
P3      static check of the Model tab's Load and Unload in chat-settings.js
        (FR-02; audit-fede76db F-01, O-01)

P1 deviation (operator decision 2026-12-17): for the scheme-less base_url
'user:s3cret@127.0.0.1/v1' the existing DEBUG line (_log_url, change-fede76db
FR-05) holds the userinfo, because urlsplit reads 'user' as the scheme; that
line is outside this change, so for that input only the WARNING records are
checked.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import logging
import re
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest

import providers

from webui_support import REPO

STATIC = REPO / "ai" / "webui" / "static"
PREFIX = "oMLX admin query failed for 'm1': "
SECRETS = ("s3cret", "token", "user:")
SCHEMELESS_USERINFO = "user:s3cret@127.0.0.1/v1"


# --- P1, P2 (FR-01): the WARNING line ---

@pytest.mark.parametrize("base", [
    "http://user:s3cret@omlx.local/v1",
    "omlx.local/v1?token=s3cret",
    SCHEMELESS_USERINFO,
    "http://user:s3cret@127.0.0.1:9/v1",
])
def test_p1_warning_without_credentials(caplog, base):
    with caplog.at_level(logging.DEBUG, logger="engine"):
        assert providers.query_omlx_context_window("m1", base) is None
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warnings) == 1
    assert re.fullmatch(re.escape(PREFIX) + r"[A-Za-z_][A-Za-z0-9_]*( \(HTTP \d+\))?", warnings[0]), warnings[0]
    checked = warnings if base == SCHEMELESS_USERINFO else [r.getMessage() for r in caplog.records]
    for text in checked:
        for secret in SECRETS:
            assert secret not in text, (secret, text)


class _Fail(BaseHTTPRequestHandler):
    def do_GET(self):  # noqa: N802
        self.send_response(500)
        self.send_header("Content-Length", "0")
        self.end_headers()

    def log_message(self, *args):
        pass


def test_p2_warning_http_status(caplog):
    stub = HTTPServer(("127.0.0.1", 0), _Fail)
    threading.Thread(target=stub.serve_forever, daemon=True).start()
    try:
        with caplog.at_level(logging.WARNING, logger="engine"):
            assert providers.query_omlx_context_window("m1", f"http://127.0.0.1:{stub.server_address[1]}/v1") is None
    finally:
        stub.shutdown()
        stub.server_close()
    warnings = [r.getMessage() for r in caplog.records if r.levelno == logging.WARNING]
    assert warnings == [PREFIX + "HTTPError (HTTP 500)"]


# --- P3 (FR-02): Load and Unload in chat-settings.js ---

def _inner(text: str, name: str) -> str:
    """The body of a function nested in details() (four-space indent), up to the next one."""
    start = text.index(f"function {name}(")
    following = re.search(r"\n    (?:/\*|function |async function )|\n  \}", text[start + 1:])
    return text[start:start + 1 + following.start()]


def test_p3_load_unload_under_runbusy_with_kept_error():
    text = (STATIC / "chat-settings.js").read_text()
    assert "change-e7d4d183" in text.split("*/")[0]
    assert "loadErrors: {}" in re.search(r"const view = \{[^}]*\}", text).group(0)
    draw = _inner(text, "drawLoad")
    assert "button('Load', 'b sm', () => runBusy(load, () => run('load')))" in draw
    assert "button('Unload', 'b sm', () => runBusy(unload, () => run('unload')))" in draw
    run = _inner(text, "run")
    assert run.index("delete view.loadErrors[key];") < run.index("await post(")
    failure = run[run.index("} catch (e) {"):]
    assert "view.loadErrors[key] = e.message;" in failure
    assert "render();" in failure
    assert failure.index("view.loadErrors[key] = e.message;") < failure.index("render();")
    assert "disabled = false" not in failure
    show = _inner(text, "show")
    assert show.index("view.loadErrors[key]") < show.index("m.load.error")
    assert "innerHTML" not in text
