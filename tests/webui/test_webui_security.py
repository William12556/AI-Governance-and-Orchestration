"""Security middleware of the web GUI server (change-12dc7ae4, design-7d400678 §6.0 v1.2).

T1 Host check, T2 token exchange, T3 session cookie, T4 request token and
Origin, T5 no CORS headers, OPTIONS 405, CSP and nosniff on every response.
"""

from __future__ import annotations

from webui_support import HOST_HEADER, PORT, TOKEN, headers, with_client

CSP = "default-src 'self'; frame-ancestors 'none'"
ORIGIN = f"http://{HOST_HEADER}"


def _assert_common(resp) -> None:
    """T5: CSP and nosniff present; no Access-Control-* header."""
    assert resp.headers.get("Content-Security-Policy") == CSP
    assert resp.headers.get("X-Content-Type-Options") == "nosniff"
    assert not [h for h in resp.headers if h.lower().startswith("access-control-")]


def test_t1_host_check(app):
    async def go(client):
        out = []
        for host in ("evil.example:%d" % PORT, "127.0.0.1:%d" % (PORT + 1)):
            r = await client.get("/api/shell", headers=headers(host=host))
            out.append(r.status)
            _assert_common(r)
        r = await client.get("/api/shell", headers=headers(host=None), skip_auto_headers=["Host"])
        out.append(r.status)
        _assert_common(r)
        for host in ("127.0.0.1:%d" % PORT, "localhost:%d" % PORT):
            r = await client.get("/api/shell", headers=headers(host=host))
            out.append(r.status)
            _assert_common(r)
        return out

    assert with_client(app, go) == [403, 403, 403, 200, 200]


def test_t2_token_exchange(app):
    async def go(client):
        good = await client.get(f"/?t={TOKEN}", headers=headers(cookie=None), allow_redirects=False)
        bad = await client.get("/?t=wrong", headers=headers(cookie=None), allow_redirects=False)
        for r in (good, bad):
            _assert_common(r)
        return (good.status, good.headers.get("Location"), good.headers.getall("Set-Cookie", []),
                bad.status, bad.headers.getall("Set-Cookie", []))

    status, location, cookies, bad_status, bad_cookies = with_client(app, go)
    assert status == 302 and location == "/"
    assert len(cookies) == 1
    parts = [p.strip() for p in cookies[0].split(";")]
    assert parts[0] == f"aigo_token={TOKEN}"
    assert "HttpOnly" in parts and "SameSite=Strict" in parts and "Path=/" in parts
    assert not any(p.lower().startswith(("max-age", "expires")) for p in parts)
    assert bad_status == 401 and bad_cookies == []


def test_t3_cookie_required(app):
    paths = ("/", "/static/app.js", "/api/shell")

    async def go(client):
        out = []
        for cookie in (None, "another-token", TOKEN):
            for path in paths:
                r = await client.get(path, headers=headers(cookie=cookie))
                _assert_common(r)
                out.append((cookie, path, r.status, r.headers.get("Content-Type", "")))
        return out

    results = with_client(app, go)
    for cookie, path, status, ctype in results:
        if cookie == TOKEN:
            assert status == 200, path
        else:
            assert status == 401, (cookie, path)
            if path.startswith("/api/"):
                assert ctype.startswith("application/json")


def test_t4_post_token_and_origin(app):
    cases = [
        {"Origin": ORIGIN},                                              # no X-AIGO-Token
        {"X-AIGO-Token": "wrong", "Origin": ORIGIN},                     # wrong token
        {"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"},        # foreign Origin
        {"X-AIGO-Token": TOKEN},                                         # no Origin
        {"X-AIGO-Token": TOKEN, "Origin": ORIGIN},                       # valid
    ]

    async def go(client):
        out = []
        for extra in cases:
            r = await client.post("/api/echo/echo", json={}, headers=headers(**extra))
            _assert_common(r)
            out.append(r.status)
        return out

    assert with_client(app, go) == [403, 403, 403, 403, 200]


def test_t5_options_refused_and_headers(app):
    async def go(client):
        r = await client.options("/api/shell", headers=headers(Origin=ORIGIN,
                                                               **{"Access-Control-Request-Method": "POST"}))
        _assert_common(r)
        missing = await client.get("/api/missing", headers=headers())
        _assert_common(missing)
        return r.status

    assert with_client(app, go) == 405
