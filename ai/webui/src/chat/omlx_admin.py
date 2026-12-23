"""
oMLX admin API client of the planner chat (change-b6ea5352, FR-05).

    admin_root(base_url)            base_url without a trailing /v1
    models(base_url, key)           GET  <admin_root>/admin/api/models
    load(base_url, key, model)      POST <admin_root>/admin/api/models/<model>/load
    unload(base_url, key, model)    POST <admin_root>/admin/api/models/<model>/unload
    load_state(listing, model)      {state, error} of one model in a models() answer

The functions block (urllib): callers on the event loop run them through
asyncio.to_thread. The model id is URL-quoted. 'Authorization: Bearer <key>'
is sent only with a non-empty key. A refused or failed request raises
OMLXAdminError(status, detail); status is None when oMLX did not answer.
The caller redacts the text (provider.redact, NFR-02) and then cuts it: a cut
before could leave the first part of a key or of an address (change-9981cccd,
FR-02). Nothing here logs it.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.parse
import urllib.request
from typing import Any

MODELS_TIMEOUT = 10.0
LOAD_TIMEOUT = 600.0
UNLOAD_TIMEOUT = 60.0


class OMLXAdminError(Exception):
    """An oMLX admin request that failed: HTTP status (None: no answer) and detail."""

    def __init__(self, status: int | None, detail: str) -> None:
        super().__init__(f"oMLX: {status} {detail}" if status is not None else f"oMLX: {detail}")
        self.status = status
        self.detail = detail


def admin_root(base_url: str) -> str:
    """
    base_url without query and fragment, then without a trailing '/' and '/v1',
    as providers.query_omlx_context_window builds it.
    """
    root = (base_url or "").split("#", 1)[0].split("?", 1)[0].rstrip("/")
    return root[:-3] if root.endswith("/v1") else root


def _request(method: str, url: str, key: str, timeout: float) -> tuple[int, Any]:
    headers = {"Accept": "application/json"}
    if key:
        headers["Authorization"] = f"Bearer {key}"
    data = b"" if method == "POST" else None
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status, raw = resp.status, resp.read()
    except urllib.error.HTTPError as e:
        try:
            raw = e.read()
        except Exception:  # noqa: BLE001 - the status alone is reported
            raw = b""
        detail = _detail(raw) or (e.reason if isinstance(e.reason, str) else "") or "error"
        raise OMLXAdminError(e.code, detail) from None
    except (urllib.error.URLError, OSError, ValueError) as e:
        reason = getattr(e, "reason", None) or e
        raise OMLXAdminError(None, f"not reachable: {type(e).__name__}: {reason}") from None
    try:
        body = json.loads(raw.decode("utf-8")) if raw else {}
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise OMLXAdminError(status, "the answer is not JSON") from None
    return status, body


def _detail(raw: bytes) -> str:
    try:
        body = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError):
        return raw.decode("utf-8", errors="replace").strip()
    if isinstance(body, dict) and body.get("detail") is not None:
        return str(body["detail"])
    return json.dumps(body)


def _model_url(base_url: str, model: str, action: str) -> str:
    return f"{admin_root(base_url)}/admin/api/models/{urllib.parse.quote(model, safe='')}/{action}"


def models(base_url: str, key: str) -> dict:
    """The answer of GET /admin/api/models: {models: [{id, loaded, is_loading, ...}]}."""
    _, body = _request("GET", f"{admin_root(base_url)}/admin/api/models", key, MODELS_TIMEOUT)
    if not isinstance(body, dict):
        raise OMLXAdminError(200, "the model list is not a JSON object")
    return body


def load(base_url: str, key: str, model: str) -> tuple[int, dict]:
    """(status, answer) of POST .../<model>/load."""
    return _request("POST", _model_url(base_url, model, "load"), key, LOAD_TIMEOUT)


def unload(base_url: str, key: str, model: str) -> tuple[int, dict]:
    """(status, answer) of POST .../<model>/unload; 202 when oMLX aborts active requests first."""
    return _request("POST", _model_url(base_url, model, "unload"), key, UNLOAD_TIMEOUT)


def load_state(listing: Any, model: str) -> dict[str, Any]:
    """
    {state: loaded | loading | unloaded | unknown, error} of model in a
    models() answer. change-9981cccd (FR-03): an answer that is no mapping, or
    whose models is no list, lists no model.
    """
    entries = listing.get("models") if isinstance(listing, dict) else None
    for entry in entries if isinstance(entries, list) else []:
        if isinstance(entry, dict) and entry.get("id") == model:
            if entry.get("is_loading"):
                return {"state": "loading", "error": None}
            return {"state": "loaded" if entry.get("loaded") else "unloaded", "error": None}
    return {"state": "unknown", "error": f"oMLX does not list the model {model}"}
