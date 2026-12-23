"""
Findings of audit-ee853b77 against the RC1 gate, engine and core part
(change-9981cccd FR-01, FR-02; prompt-9981cccd J1, J2, J6 to J8). The web GUI
part (J1 of the chat, J3 to J5) is in tests/webui/test_webui_rc1_addresses.py.

No network beyond a stub server on this machine, no model; the keys and
tokens are dummies.
"""

from __future__ import annotations

import argparse
import asyncio
import functools
import json
import threading
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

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
