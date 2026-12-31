"""
Model providers for the engine (design-14e05e35 §4.0; change-53c6f252).

One interface, two implementations:

    OpenAICompatProvider  kinds 'omlx' and 'openai_compatible' (oMLX, Mistral API)
    AnthropicProvider     kind 'anthropic' (native Messages API)

The engine keeps its message history in the OpenAI chat format. Each provider
converts at its boundary and returns a normalised Completion, so the loop does
not branch on provider (NFR-03).

build_role_bindings() resolves the worker and reviewer roles from the
'roles:' and 'providers:' blocks of ai/config.yaml, or from the legacy
'omlx:' block when 'roles:' is absent (FR-04-08).

change-e534ddb0 (design-7d400678 §8.1): OpenAICompatProvider.stream() yields
StreamEvent objects for the web GUI's planner chat; complete() is unchanged
and remains the engine's only call. AnthropicProvider.stream() raises.

change-0ba10345 (FR-01, FR-02): DEFAULT_CONTEXT_WINDOW is the last tier of the
context-window chain of the engine and the web GUI; kind openai_compatible
gains a live context window from GET <base_url>/models/<model>.

change-8e6618ed (FR-01, FR-02): the Models API query skips a key with a
control character, logs failures by exception type and HTTP status only, and
refuses redirects.

change-fede76db (FR-05; audit-8e6618ed O-01): the DEBUG lines of the live
context-window queries log the URL through _log_url, without userinfo, query
string and fragment; the request URL is unchanged.

change-e7d4d183 (FR-01; audit-fede76db O-02): the oMLX admin query logs a
failure at WARNING by exception type name and, for an HTTPError, its status,
never the exception text, so no base_url credential reaches the log.

change-dc05ba17 (FR-01; audit-e7d4d183 O-01): _log_url also removes userinfo,
query and fragment from a base_url without '//', for which urlsplit gives no
netloc.

change-ed2e387d (FR-02; audit-dc05ba17 O-01): in that no-netloc case _log_url
keeps only the text after the last '@' of the whole URL before it cuts query
and fragment, so a '/', '?' or '#' in the userinfo leaves no credential.

change-ad2cccfe (FR-01; audit-ed2e387d F-01): in that no-netloc case _log_url
returns '<url>' when the first '?' or '#' comes before the last '@', so an
'@' in the query or fragment leaves no credential.

change-9dac8a16 (FR-04; audit-3da86f31 F-02, audit-a0ffeb1d O-01): _log_url
also removes ';' parameters, and the GUI shows an address with the same rule
(chat/binding.endpoint).

change-ee853b77 (FR-02; audit-9dac8a16 F-02): the messages of await_ready show
the address through _log_url, also where the text of an exception quotes it
(_without_address); an address the SDK refuses is not quoted either.

change-9981cccd (FR-02; audit-ee853b77 F-03, O-01): redact() of both provider
classes also replaces the query, the fragment and the ';' parameters of
base_url, wherever an error text holds them (_address_parts, _redacted).

change-0c72a526 (FR-01; audit-9981cccd F-01): _redacted finds overlapping
occurrences too, so no piece of a key or of an address part remains.

change-c174aa0a (FR-02, FR-03): message content is a string or a list of
chunks. content_parts() converts both into text and reasoning for stream()
and normalise(), so their callers receive strings only; a chunk of another
type is logged by its type and not shown. When content came as a list,
Completion.native and the native of the done event hold the original content
as a list of JSON-serialisable dicts, for later requests to the same model.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import os
import re
import secrets
import string
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Any, AsyncIterator, Callable

from parser import parse_tool_calls

log = logging.getLogger("engine")

KINDS = ("omlx", "openai_compatible", "anthropic")
ROLES = ("worker", "reviewer")

# change-5e8aea4f (audit-711a57d5 F-05; NFR-05): replaces a provider's secret
# key in error text before it is echoed, logged or raised.
REDACTED = "API-KEY-REDACTED"
_ID_ALPHABET = string.ascii_letters + string.digits
_ID_LENGTH = 9  # FR-04-09: the format Mistral issues; a compatibility convention
_ANTHROPIC_DEFAULT_MAX_TOKENS = 8192
_SECURITY = "/usr/bin/security"  # macOS Keychain CLI (change-7d953510)
# change-711a57d5 (audit-caab2052 M-06): per-call model request bound, seconds;
# providers.<name>.request_timeout_seconds overrides it.
DEFAULT_REQUEST_TIMEOUT_SECONDS = 300.0
# change-b8c75bac (audit-5e8aea4f F-02; operator decision 2026-11-06): upper
# bound for request_timeout_seconds and loop.mcp_timeout_seconds.
MAX_TIMEOUT_SECONDS = 86400
_KEYCHAIN_TIMEOUT = 10  # seconds; a locked Keychain or unanswered dialog blocks
# change-0ba10345 (FR-01, FR-03; operator decision 2026-12-16): conservative
# context window, in tokens, when no tier of the chain gives one.
DEFAULT_CONTEXT_WINDOW = 32768
_LIVE_QUERY_TIMEOUT = 10  # seconds; live context-window queries (change-0ba10345 FR-02)

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
_COHERE_THINK_RE = re.compile(r"<\|START_THINKING\|>.*?<\|END_THINKING\|>", re.DOTALL)


class ConfigError(Exception):
    """Invalid provider or role configuration. The message names the key or variable."""


class ProviderError(Exception):
    """A provider returned a response the engine cannot use."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class Completion:
    text: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    finish_reason: str = "stop"            # stop, tool_calls, length
    usage: dict | None = None
    reasoning_content: str | None = None   # read by orchestrator.extract_reasoning
    native: list[dict] | None = None       # change-c174aa0a (FR-03): original content of a list reply


# change-e534ddb0: the sampling keys stream() passes to the request; others are ignored.
SAMPLING_KEYS = ("temperature", "top_p", "presence_penalty", "frequency_penalty", "max_tokens")
STREAM_KINDS = ("text", "reasoning", "tool_call", "done")


@dataclass
class StreamEvent:
    """
    One event of a streamed completion (change-e534ddb0).

    kind 'text' and 'reasoning' carry a delta in text; 'tool_call' carries one
    completed ToolCall; 'done' ends the stream with finish_reason, usage
    ({input_tokens, output_tokens}, as Completion.usage) and stats
    ({prompt_tokens, completion_tokens, duration_s, tokens_per_s}).
    change-c174aa0a (FR-02, FR-03): text is always a string; 'done' carries
    native, the original content when any of it came as a list, else None.
    """
    kind: str
    text: str = ""
    tool_call: ToolCall | None = None
    finish_reason: str | None = None
    usage: dict | None = None
    stats: dict | None = None
    native: list[dict] | None = None


def stream_stats(usage: dict | None, duration_s: float, generation_s: float | None) -> dict:
    """
    Statistics of one streamed reply (change-e534ddb0).

    tokens_per_s divides the completion tokens by the time from the first
    delta to the end of the stream (generation speed), or by the whole
    duration when no delta arrived; None without a completion token count.
    """
    prompt_tokens = (usage or {}).get("input_tokens")
    completion_tokens = (usage or {}).get("output_tokens")
    span = generation_s if generation_s and generation_s > 0 else duration_s
    tps = None
    if isinstance(completion_tokens, int) and span > 0:
        tps = round(completion_tokens / span, 2)
    return {"prompt_tokens": prompt_tokens, "completion_tokens": completion_tokens,
            "duration_s": round(duration_s, 3), "tokens_per_s": tps}


def new_tool_call_id() -> str:
    """Return a tool call ID of 9 alphanumeric characters (FR-04-09)."""
    return "".join(secrets.choice(_ID_ALPHABET) for _ in range(_ID_LENGTH))


def _strip_reasoning_blocks(content: str) -> str:
    """Remove <think> and Cohere thinking blocks, as orchestrator.extract_reasoning does."""
    return _COHERE_THINK_RE.sub("", _THINK_RE.sub("", content)).strip()


# change-c174aa0a (FR-02): the kinds of content_parts()
PART_TEXT, PART_REASONING, PART_OTHER = "text", "reasoning", "other"
_TYPE_CHARS = 40  # of a chunk's type in a log line


def _chunk_field(chunk: Any, name: str) -> Any:
    """Field name of a content chunk, a mapping or an object; None when absent (change-c174aa0a, FR-02)."""
    return chunk.get(name) if isinstance(chunk, Mapping) else getattr(chunk, name, None)


def _thinking_text(thinking: Any) -> str:
    """The joined text of a thinking chunk's field thinking; other items are skipped (change-c174aa0a, FR-02)."""
    if isinstance(thinking, str):
        return thinking
    if not isinstance(thinking, list):
        return ""
    texts = (item if isinstance(item, str) else _chunk_field(item, "text") for item in thinking)
    return "".join(text for text in texts if isinstance(text, str))


def content_parts(content: Any) -> list[tuple[str, str, Any]]:
    """
    The content of a message or a delta as (kind, text, chunk) in order
    (change-c174aa0a, FR-02). None and '' give nothing; a string is one text
    part. Each item of a list is one part: a string or a chunk of type text is
    text, a chunk of type thinking is reasoning, everything else is other with
    the text ''. Content of another Python type is one part of kind other. A
    text or thinking chunk without a usable value has the text ''. Never raises.
    """
    if content is None or content == "":
        return []
    if isinstance(content, str):
        return [(PART_TEXT, content, content)]
    if not isinstance(content, list):
        return [(PART_OTHER, "", content)]
    parts: list[tuple[str, str, Any]] = []
    for chunk in content:
        if isinstance(chunk, str):
            parts.append((PART_TEXT, chunk, chunk))
            continue
        kind = _chunk_field(chunk, "type")
        if kind == "text":
            text = _chunk_field(chunk, "text")
            parts.append((PART_TEXT, text if isinstance(text, str) else "", chunk))
        elif kind == "thinking":
            parts.append((PART_REASONING, _thinking_text(_chunk_field(chunk, "thinking")), chunk))
        else:
            parts.append((PART_OTHER, "", chunk))
    return parts


def _warn_not_shown(chunk: Any, seen: set[str]) -> None:
    """
    One WARNING per type for a part of kind other; seen holds the types of
    this reply. The type only, never the content (change-c174aa0a, FR-02).
    """
    kind = _chunk_field(chunk, "type")
    name = kind[:_TYPE_CHARS] if isinstance(kind, str) else type(chunk).__name__
    if name not in seen:
        seen.add(name)
        log.warning("content chunk of type %r is not shown", name)


def _chunk_dict(chunk: Any) -> dict:
    """A new dict with the fields of a content chunk (change-c174aa0a, FR-03); TypeError when it has none."""
    if isinstance(chunk, Mapping):
        return dict(chunk)
    if hasattr(chunk, "model_dump"):
        return chunk.model_dump(mode="json")
    return dict(vars(chunk))


def _native_chunk(kind: str, chunk: Any) -> dict:
    """
    The dict of one part for native (change-c174aa0a, FR-03). The items of a
    thinking list are chunks too, so objects among them are converted.
    """
    if isinstance(chunk, str):
        return {"type": "text", "text": chunk}
    entry = _chunk_dict(chunk)
    if kind == PART_REASONING and isinstance(entry.get("thinking"), list):
        entry["thinking"] = [item if isinstance(item, str) else _chunk_dict(item) for item in entry["thinking"]]
    return entry


def native_content(contents: list[Any]) -> list[dict] | None:
    """
    The original content of one reply, given its content values in order, as
    a list of JSON-serialisable dicts (change-c174aa0a, FR-03); None when no
    value is a list, or when nothing remains of the lists ([] or empty text
    chunks only), so the next request carries the text. Adjacent text forms one text chunk and adjacent thinking
    one thinking chunk with one item; of their other keys the last value
    applies. An empty text chunk without other keys is left out. Chunks of
    another type stay unchanged at their place. The given values are not
    modified. Never raises: None and one WARNING with the exception type when
    the content cannot be converted or written as JSON.
    """
    if not any(isinstance(content, list) for content in contents):
        return None
    joined: list[tuple[str, dict, list[str]]] = []  # kind, chunk, texts of the parts joined in it
    try:
        for content in contents:
            for kind, text, chunk in content_parts(content):
                entry = _native_chunk(kind, chunk)
                if kind == PART_TEXT and not text and not entry.keys() - {"type", "text"}:
                    continue
                if kind != PART_OTHER and joined and joined[-1][0] == kind:
                    joined[-1][1].update(entry)
                    joined[-1][2].append(text)
                else:
                    joined.append((kind, entry, [text]))
        for kind, entry, texts in joined:
            if kind == PART_TEXT:
                entry["text"] = "".join(texts)
            elif kind == PART_REASONING and len(texts) > 1:
                entry["thinking"] = [{"type": "text", "text": "".join(texts)}]
        native = [entry for _, entry, _ in joined]
        json.dumps(native)
    except Exception as e:  # noqa: BLE001 - the next request then carries the text
        log.warning("the original content of a reply is not kept: %s", type(e).__name__)
        return None
    return native or None


def _log_url(url: str) -> str:
    """
    url for a log line: scheme://host[:port]/path, without userinfo, query and
    fragment (change-fede76db FR-05). An IPv6 host is written in brackets;
    '<url>' when url cannot be parsed.

    change-dc05ba17 FR-01: when urlsplit gives no netloc (a base_url without
    '//', e.g. 'user:s3cret@host/v1'), the query and fragment are removed and,
    before the first '/', only the text after the last '@' is kept.

    change-ed2e387d FR-02: in that case the text after the last '@' of the
    whole URL is kept first, then the query and fragment are cut, so userinfo
    holding '/', '?' or '#' is removed too.

    change-ad2cccfe FR-01: in that case '<url>' is returned when the first '?'
    or '#' comes before the last '@' ('@' in the query or fragment).

    change-9dac8a16 FR-04: the path ends before its first ';'; a ';' between
    '//' and the path gives '<url>'; without a netloc ';' counts as '?' and
    '#' do.
    """
    try:
        parts = urllib.parse.urlsplit(url)
        if ";" in parts.netloc:
            return "<url>"
        if not parts.netloc:
            # change-ad2cccfe FR-01: '?' or '#' before the last '@' gives '<url>'.
            at = url.rfind("@")
            cuts = [i for i in map(url.find, "?#;") if i != -1]
            if at != -1 and cuts and min(cuts) < at:
                return "<url>"
            # change-ed2e387d FR-02: no netloc; the last '@' first, then '#' and '?'.
            s = url.rsplit("@", 1)[-1]
            return re.split("[?#;]", s, maxsplit=1)[0]
        host = parts.hostname or ""
        if ":" in host:
            host = f"[{host}]"
        port = parts.port
        netloc = f"{host}:{port}" if port is not None else host
        return urllib.parse.urlunsplit((parts.scheme, netloc, parts.path.split(";", 1)[0], "", ""))
    except Exception:  # ValueError for an invalid port or bracket
        return "<url>"


_MIN_PART = 4  # a shorter part of an address is no credential and would garble a text


def _address_parts(*urls: str) -> list[str]:
    """
    change-9981cccd (FR-02): the credential parts of these addresses, longest
    first: the query, the fragment and the text of each ';' parameter (up to
    the next '/', '?' or '#'), the items of each, split at '&' and ';', and the
    value after the first '=' of an item. Each as written, without a trailing
    '/', percent-decoded and percent-encoded; forms of fewer than _MIN_PART
    characters are left out. Never raises.
    """
    found: set[str] = set()
    for url in urls:
        before, _, fragment = url.partition("#")
        raw = [before.partition("?")[2], fragment, *(re.split("[/?#]", tail, maxsplit=1)[0] for tail in
                                                     (url[i + 1:] for i, c in enumerate(url) if c == ";"))]
        for part in raw:
            items = re.split("[&;]", part)
            for text in (part, *items, *(item.partition("=")[2] for item in items)):
                for form in (text, text.rstrip("/")):
                    plain = urllib.parse.unquote(form)
                    found.update((form, plain, *(urllib.parse.quote(t, safe="", errors="replace")
                                                 for t in (form, plain))))
    return sorted((f for f in found if len(f) >= _MIN_PART), key=lambda f: (-len(f), f))


def _redacted(text: str, provider: Any) -> str:
    """
    change-9981cccd (FR-02): text with REDACTED in place of the provider's
    secret key and of the credential parts of its base_url, as configured and
    as its SDK client holds it. No replacement is searched again, and a
    REDACTED that text already holds stays as it is.

    change-0c72a526 (FR-01): every occurrence counts, also one that overlaps
    another; occurrences that share a character give one REDACTED together,
    those that only touch give one each.
    """
    parts = _address_parts(str(provider.base_url or ""), str(getattr(provider.client, "base_url", "") or ""))
    if provider._secret:
        parts.append(provider._secret)
    if not parts:
        return text
    found: list[tuple[int, int]] = []
    for form in {REDACTED, *parts}:
        at = text.find(form)
        while at != -1:
            found.append((at, at + len(form)))
            at = text.find(form, at + 1)
    out: list[str] = []
    end = 0  # of the last joined range
    for start, stop in sorted(found):
        if start >= end:
            out += (text[end:start], REDACTED)
        end = max(end, stop)
    return "".join(out) + text[end:]


def _without_address(text: str, provider: Any) -> str:
    """
    change-ee853b77 (FR-02): text without the credentials of the provider's
    base_url: redact() first, then _log_url's form in place of each occurrence
    of base_url, with or without a trailing '/'. The form in which the SDK
    client holds it (percent-encoded, for example) counts as base_url too, and
    so do the redacted forms of both (change-9981cccd, FR-02).
    """
    text = provider.redact(text)
    base = provider.base_url or ""
    shown = _log_url(base).rstrip("/")
    held = str(getattr(provider.client, "base_url", "") or "")
    forms = {base, held, provider.redact(base), provider.redact(held)}
    for form in sorted((f.rstrip("/") for f in forms), key=len, reverse=True):
        if form:
            text = text.replace(form, shown)
    return text


def query_omlx_context_window(model_name: str, base_url: str) -> int | None:
    """
    Query the oMLX admin API for settings.max_context_window of one model.

    Builds the admin URL by stripping a trailing '/v1' from base_url and
    appending '/admin/api/models?model_id=<model_name>'. Never raises.

    change-e7d4d183 FR-01: a failure is logged at WARNING with the exception
    type name and, for an HTTPError, its status, never the exception text.
    """
    try:
        admin_root = base_url.rstrip("/")
        if admin_root.endswith("/v1"):
            admin_root = admin_root[:-3]
        url = f"{admin_root}/admin/api/models?model_id={urllib.parse.quote(model_name, safe='')}"
        log.debug("querying oMLX admin API: %s", _log_url(url))  # change-fede76db FR-05
        with urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        for entry in data.get("models", []):
            if entry.get("id") == model_name:
                ctx = entry.get("settings", {}).get("max_context_window")
                return int(ctx) if ctx is not None else None
        log.debug("oMLX admin query: no matching model entry for '%s'", model_name)
        return None
    except Exception as exc:
        # change-e7d4d183 FR-01: type name and HTTP status only, never str(exc).
        status = f" (HTTP {exc.code})" if isinstance(exc, urllib.error.HTTPError) else ""
        log.warning("oMLX admin query failed for '%s': %s%s", model_name, type(exc).__name__, status)
        return None


def _positive_int(value: Any) -> int | None:
    """value when it is a positive int (bool excluded), else None (change-0ba10345 FR-02)."""
    if isinstance(value, int) and not isinstance(value, bool) and value > 0:
        return value
    return None


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """
    Redirect handler that refuses every redirect (change-8e6618ed FR-02).

    redirect_request returns None, so a 3xx answer raises HTTPError and the
    bearer key is sent only to the configured base_url.
    """

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        """No redirected request (change-8e6618ed FR-02)."""
        return None


def _has_control_character(key: str) -> bool:
    """True when key holds a character below U+0020 or U+007F (change-8e6618ed FR-01)."""
    return any(ord(c) < 0x20 or ord(c) == 0x7f for c in key)


def query_models_api_context_window(base_url: str, key: str, model: str,
                                    redact: Callable[[str], str] | None = None) -> int | None:
    """
    Live context window of an OpenAI-compatible endpoint (change-0ba10345 FR-02).

    GET '<base_url>/models/<model>' (model quoted with safe='') with
    'Accept: application/json' and, when key is a non-empty string,
    'Authorization: Bearer <key>'; bounded at 10 s. Returns
    max_context_length when it is a positive int (bool excluded), else None.
    Never raises.

    change-8e6618ed FR-01: a key with a control character (below U+0020 or
    U+007F) skips the query with a fixed WARNING; a failure is logged at
    WARNING with the exception type name and, for an HTTPError, its status,
    never the exception text or a header. redact is retained for the
    interface and is not used in the log path.
    change-8e6618ed FR-02: the request uses an opener that refuses
    redirects; a 3xx answer is a failure.
    """
    if isinstance(key, str) and key and _has_control_character(key):
        log.warning("live context window query skipped for %s: "
                    "the key contains a control character", model)
        return None
    try:
        url = f"{base_url.rstrip('/')}/models/{urllib.parse.quote(model, safe='')}"
        headers = {"Accept": "application/json"}
        if isinstance(key, str) and key:
            headers["Authorization"] = f"Bearer {key}"
        log.debug("querying Models API: %s", _log_url(url))  # change-fede76db FR-05
        req = urllib.request.Request(url, headers=headers, method="GET")
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(req, timeout=_LIVE_QUERY_TIMEOUT) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        value = data.get("max_context_length") if isinstance(data, dict) else None
        return _positive_int(value)
    except Exception as exc:
        status = f" (HTTP {exc.code})" if isinstance(exc, urllib.error.HTTPError) else ""
        log.warning("live context window query failed for %s: %s%s",
                    model, type(exc).__name__, status)
        return None


# ---------------------------------------------------------------------------
# OpenAI-compatible provider (oMLX, Mistral API)
# ---------------------------------------------------------------------------

class OpenAICompatProvider:
    """Provider for OpenAI-compatible chat completion endpoints."""

    def __init__(self, kind: str = "omlx", base_url: str = "", api_key: str = "",
                 client: Any = None,
                 timeout: float = DEFAULT_REQUEST_TIMEOUT_SECONDS,
                 secret: str = "") -> None:
        """
        timeout: per-request bound in seconds for a client built here; the SDK's
        own retries are off, so the engine's bounded retry is the only retry
        loop (change-711a57d5, audit-caab2052 M-06). An injected client is used
        unchanged.
        secret: the key from api_key_env or api_key_keychain, replaced in error
        text by redact(); empty for a literal or default key (change-5e8aea4f,
        audit-711a57d5 F-05). Never logged, printed or included in repr.
        """
        self.kind = kind
        self.base_url = base_url
        self._secret = secret
        if client is None:
            from openai import AsyncOpenAI
            client = AsyncOpenAI(base_url=base_url, api_key=api_key,
                                 timeout=timeout, max_retries=0)
        self.client = client

    def redact(self, text: str) -> str:
        """
        Replace this provider's secret key in text (change-5e8aea4f,
        audit-711a57d5 F-05) and the query, the fragment and the ';'
        parameters of its address (change-9981cccd, FR-02).
        """
        return _redacted(text, self)

    async def complete(self, model: str, messages: list[dict], tools: list[dict] | None,
                       max_tokens: int | None = None) -> Completion:
        kwargs: dict[str, Any] = {"model": model, "messages": messages,
                                  "tools": tools or None, "stream": False}
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        response = await self.client.chat.completions.create(**kwargs)
        return self.normalise(response)

    async def stream(self, model: str, messages: list[dict], tools: list[dict] | None,
                     sampling: dict | None = None,
                     max_tokens: int | None = None) -> AsyncIterator[StreamEvent]:
        """
        Streamed completion for the web GUI's planner chat (change-e534ddb0).

        Requests stream=True with stream_options include_usage. Yields 'text'
        and 'reasoning' (delta.reasoning_content) deltas as they arrive, then
        one 'tool_call' event per tool call, its arguments assembled across
        deltas by index and its id kept or generated as complete() does, then
        one 'done' event. Only the SAMPLING_KEYS of sampling are sent; an
        explicit max_tokens overrides sampling's. Any error raises
        ProviderError with the text passed through redact(), unchained.

        change-c174aa0a (FR-02, FR-03): delta.content may be a list of chunks;
        its text and thinking become 'text' and 'reasoning' events in order,
        and the done event carries native (native_content).
        """
        kwargs: dict[str, Any] = {"model": model, "messages": messages, "stream": True,
                                  "stream_options": {"include_usage": True}}
        if tools:
            kwargs["tools"] = tools
        for key in SAMPLING_KEYS:
            value = (sampling or {}).get(key)
            if value is not None:
                kwargs[key] = value
        if max_tokens is not None:
            kwargs["max_tokens"] = max_tokens
        started = time.monotonic()
        first_delta: float | None = None
        calls: dict[int, dict[str, str]] = {}   # index -> {id, name, arguments}
        finish: str | None = None
        usage_dict: dict | None = None
        error: str | None = None
        contents: list[Any] = []   # change-c174aa0a (FR-03): the content of each delta
        not_shown: set[str] = set()
        try:
            response = await self.client.chat.completions.create(**kwargs)
            async for chunk in response:
                usage = getattr(chunk, "usage", None)
                if usage is not None:
                    usage_dict = {"input_tokens": getattr(usage, "prompt_tokens", None),
                                  "output_tokens": getattr(usage, "completion_tokens", None)}
                for choice in getattr(chunk, "choices", None) or []:
                    if getattr(choice, "finish_reason", None):
                        finish = choice.finish_reason
                    delta = getattr(choice, "delta", None)
                    if delta is None:
                        continue
                    reasoning = getattr(delta, "reasoning_content", None)
                    if reasoning:
                        first_delta = first_delta or time.monotonic()
                        yield StreamEvent(kind="reasoning", text=reasoning)
                    content = getattr(delta, "content", None)
                    contents.append(content)
                    for part, text, item in content_parts(content):  # change-c174aa0a (FR-02)
                        if part == PART_OTHER:
                            _warn_not_shown(item, not_shown)
                        elif text:
                            first_delta = first_delta or time.monotonic()
                            yield StreamEvent(kind=part, text=text)
                    for tc in getattr(delta, "tool_calls", None) or []:
                        first_delta = first_delta or time.monotonic()
                        index = getattr(tc, "index", None)
                        if index is None:
                            index = len(calls)
                        entry = calls.setdefault(index, {"id": "", "name": "", "arguments": ""})
                        if getattr(tc, "id", None):
                            entry["id"] = tc.id
                        fn = getattr(tc, "function", None)
                        if fn is not None:
                            if getattr(fn, "name", None):
                                entry["name"] += fn.name
                            if getattr(fn, "arguments", None):
                                entry["arguments"] += fn.arguments
        except Exception as e:  # noqa: BLE001 - every provider failure becomes ProviderError
            # change-e534ddb0 (NFR-02): redacted and not chained, so the key cannot leak
            error = self.redact(f"{type(e).__name__}: {e}")
        if error is not None:
            raise ProviderError(error)
        for index in sorted(calls):
            entry = calls[index]
            try:
                arguments = json.loads(entry["arguments"] or "{}")
            except (json.JSONDecodeError, TypeError):
                arguments = {}
            if not isinstance(arguments, dict):
                arguments = {}
            yield StreamEvent(kind="tool_call", tool_call=ToolCall(
                id=entry["id"] or new_tool_call_id(), name=entry["name"], arguments=arguments))
        ended = time.monotonic()
        finish = finish or ("tool_calls" if calls else "stop")
        yield StreamEvent(kind="done", finish_reason=finish, usage=usage_dict,
                          stats=stream_stats(usage_dict, ended - started,
                                             ended - first_delta if first_delta else None),
                          native=native_content(contents))

    @staticmethod
    def normalise(response: Any) -> Completion:
        """
        Convert a chat completion response into a Completion.

        change-c174aa0a (FR-02, FR-03): message.content may be a list of
        chunks. text is its joined text and the only source of plain-text tool
        calls; reasoning_content its joined thinking, else the message's own.
        """
        choices = getattr(response, "choices", None)
        if not choices:
            # backlog §3.0-5: raised inside the bounded retry instead of crashing run_phase
            raise ProviderError("completion response contains no choices")
        choice = choices[0]
        message = choice.message
        parts = content_parts(message.content)
        not_shown: set[str] = set()
        for part, _, item in parts:
            if part == PART_OTHER:
                _warn_not_shown(item, not_shown)
        content = "".join(text for part, text, _ in parts if part == PART_TEXT)
        reasoning = "".join(text for part, text, _ in parts if part == PART_REASONING)
        tool_calls: list[ToolCall] = []
        if getattr(message, "tool_calls", None):
            for tc in message.tool_calls:
                try:
                    arguments = json.loads(tc.function.arguments)
                except (json.JSONDecodeError, TypeError):
                    arguments = {}
                tool_calls.append(ToolCall(id=tc.id or new_tool_call_id(),
                                           name=tc.function.name, arguments=arguments))
        else:
            # Mistral / Cohere plain-text tool calls, parsed outside reasoning blocks
            for tc in parse_tool_calls(_strip_reasoning_blocks(content)):
                tool_calls.append(ToolCall(id=new_tool_call_id(), name=tc["name"],
                                           arguments=tc.get("arguments") or {}))
        usage = getattr(response, "usage", None)
        usage_dict = None
        if usage is not None:
            usage_dict = {"input_tokens": getattr(usage, "prompt_tokens", None),
                          "output_tokens": getattr(usage, "completion_tokens", None)}
        finish = getattr(choice, "finish_reason", None) or ("tool_calls" if tool_calls else "stop")
        return Completion(text=content, tool_calls=tool_calls, finish_reason=finish,
                          usage=usage_dict,
                          reasoning_content=reasoning or getattr(message, "reasoning_content", None),
                          native=native_content([message.content]))

    async def await_ready(self, model: str, timeout: float = 60.0, interval: float = 2.0,
                          echo: Callable[[str], None] = lambda s: None) -> None:
        """
        Poll the models endpoint until reachable.

        kind 'omlx': an unlisted model is accepted (oMLX loads on first request).
        kind 'openai_compatible': the model must be listed, else ProviderError.
        """
        deadline = time.monotonic() + timeout
        attempt = 0
        while True:
            attempt += 1
            try:
                models = await self.client.models.list()
                ids = [m.id for m in models.data]
            except Exception as e:
                err = _without_address(str(e), self)  # change-5e8aea4f (F-05), change-ee853b77 (FR-02)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(  # not chained: the cause quotes the address (change-9981cccd, FR-02)
                        f"inference endpoint not reachable after {timeout}s: {err}") from None
                echo(f"waiting for endpoint (attempt {attempt}, {remaining:.0f}s remaining): {err}")
                await asyncio.sleep(interval)
                continue
            if model in ids:
                echo(f"model ready: {model}")
                return
            if self.kind == "omlx":
                echo(f"endpoint ready; '{model}' not listed — proceeding")
                return
            raise ProviderError(  # change-ee853b77 (FR-02)
                f"model '{model}' is not available at {_log_url(self.base_url)}")

    def live_context_window(self, model: str) -> int | None:
        """
        Tier 1 of the context-window chain (change-0ba10345 FR-01, FR-02).

        Kind 'omlx': settings.max_context_window of the oMLX admin API. Kind
        'openai_compatible': max_context_length of the Models API, with the
        client's key as bearer when it is a non-empty string. Never raises.
        """
        if not self.base_url:
            return None
        if self.kind == "omlx":
            return query_omlx_context_window(model, self.base_url)
        if self.kind == "openai_compatible":
            key = getattr(self.client, "api_key", "")
            return query_models_api_context_window(
                self.base_url, key if isinstance(key, str) else "", model, redact=self.redact)
        return None


# ---------------------------------------------------------------------------
# Anthropic provider (native Messages API)
# ---------------------------------------------------------------------------

def to_anthropic_tools(tools: list[dict] | None, strict: bool) -> list[dict]:
    """Convert OpenAI tool definitions; cache_control on the last tool (FR-04-04)."""
    out = []
    for t in tools or []:
        fn = t.get("function", t)
        entry = {
            "name": fn["name"],
            "description": fn.get("description", ""),
            "input_schema": fn.get("parameters") or {"type": "object", "properties": {}},
        }
        if strict:
            entry["strict"] = True
        out.append(entry)
    if out:
        out[-1]["cache_control"] = {"type": "ephemeral"}
    return out


def to_anthropic_messages(messages: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Convert OpenAI chat messages to (system_blocks, messages) for the Messages API.

    system messages become text blocks (cache_control on the last one);
    assistant tool_calls become tool_use blocks; tool messages become
    tool_result blocks in a user message; consecutive same-role messages merge.
    """
    system: list[dict] = []
    out: list[dict] = []

    def append(role: str, blocks: list[dict]) -> None:
        if out and out[-1]["role"] == role:
            out[-1]["content"].extend(blocks)
        else:
            out.append({"role": role, "content": list(blocks)})

    for m in messages:
        role = m.get("role")
        content = m.get("content") or ""
        if role == "system":
            if content:
                system.append({"type": "text", "text": content})
        elif role == "user":
            append("user", [{"type": "text", "text": content or "(empty)"}])
        elif role == "assistant":
            blocks: list[dict] = [{"type": "text", "text": content}] if content else []
            for tc in m.get("tool_calls") or []:
                fn = tc["function"]
                try:
                    arguments = json.loads(fn.get("arguments") or "{}")
                except json.JSONDecodeError:
                    arguments = {}
                blocks.append({"type": "tool_use", "id": tc["id"], "name": fn["name"],
                               "input": arguments})
            append("assistant", blocks or [{"type": "text", "text": "(no content)"}])
        elif role == "tool":
            append("user", [{"type": "tool_result", "tool_use_id": m["tool_call_id"],
                             "content": content or "(empty)"}])
    if system:
        system[-1]["cache_control"] = {"type": "ephemeral"}
    return system, out


_STOP_REASONS = {"end_turn": "stop", "stop_sequence": "stop", "tool_use": "tool_calls",
                 "max_tokens": "length"}


def from_anthropic_response(response: Any) -> Completion:
    """Convert a Messages API response into a Completion."""
    texts: list[str] = []
    thinking: list[str] = []
    tool_calls: list[ToolCall] = []
    for block in getattr(response, "content", None) or []:
        btype = getattr(block, "type", "")
        if btype == "text":
            texts.append(block.text)
        elif btype == "thinking":
            thinking.append(getattr(block, "thinking", "") or "")
        elif btype == "tool_use":
            tool_calls.append(ToolCall(id=block.id, name=block.name,
                                       arguments=dict(block.input or {})))
    usage = getattr(response, "usage", None)
    usage_dict = None
    if usage is not None:
        usage_dict = {"input_tokens": getattr(usage, "input_tokens", None),
                      "output_tokens": getattr(usage, "output_tokens", None)}
    stop = getattr(response, "stop_reason", None) or "end_turn"
    return Completion(text="\n".join(texts), tool_calls=tool_calls,
                      finish_reason=_STOP_REASONS.get(stop, stop), usage=usage_dict,
                      reasoning_content="\n".join(thinking) or None)


class AnthropicProvider:
    """Provider for the Anthropic Messages API."""

    kind = "anthropic"

    def __init__(self, api_key: str = "", max_tokens: int = _ANTHROPIC_DEFAULT_MAX_TOKENS,
                 strict_tools: bool = True, base_url: str | None = None, client: Any = None,
                 timeout: float = DEFAULT_REQUEST_TIMEOUT_SECONDS,
                 secret: str = "") -> None:
        """
        base_url: optional Anthropic-compatible endpoint other than the Anthropic
        API, for example a local oMLX server (change-43091424). Omitted, the SDK
        default (the Anthropic API) applies.
        timeout: per-request bound in seconds for a client built here, with SDK
        retries off (change-711a57d5, audit-caab2052 M-06).
        secret: the key from api_key_env or api_key_keychain, replaced in error
        text by redact(); empty for a literal or default key (change-5e8aea4f,
        audit-711a57d5 F-05). Never logged, printed or included in repr.
        """
        self.base_url = base_url or None
        self._secret = secret
        if client is None:
            from anthropic import AsyncAnthropic  # optional dependency, needed only here
            kwargs: dict[str, Any] = {"api_key": api_key, "timeout": timeout,
                                      "max_retries": 0}
            if self.base_url:
                kwargs["base_url"] = self.base_url
            client = AsyncAnthropic(**kwargs)
        self.client = client
        self.max_tokens = max_tokens
        self.strict_tools = strict_tools

    def redact(self, text: str) -> str:
        """
        Replace this provider's secret key in text (change-5e8aea4f,
        audit-711a57d5 F-05) and the query, the fragment and the ';'
        parameters of its address (change-9981cccd, FR-02).
        """
        return _redacted(text, self)

    async def complete(self, model: str, messages: list[dict], tools: list[dict] | None,
                       max_tokens: int | None = None) -> Completion:
        system, converted = to_anthropic_messages(messages)
        kwargs: dict[str, Any] = {"model": model, "messages": converted,
                                  "max_tokens": max_tokens or self.max_tokens}
        if system:
            kwargs["system"] = system
        if tools:
            kwargs["tools"] = to_anthropic_tools(tools, self.strict_tools)
        response = await self.client.messages.create(**kwargs)
        return from_anthropic_response(response)

    def stream(self, model: str, messages: list[dict], tools: list[dict] | None,
               sampling: dict | None = None,
               max_tokens: int | None = None) -> AsyncIterator[StreamEvent]:
        """Not supported in work item 2b1 (change-e534ddb0; FR-03-02): raises ProviderError."""
        raise ProviderError("streaming is not supported for kind anthropic")

    async def await_ready(self, model: str, timeout: float = 60.0, interval: float = 2.0,
                          echo: Callable[[str], None] = lambda s: None) -> None:
        """
        Anthropic API: the model must be retrievable from the Models API.
        Custom base_url (local server): the endpoint must answer the model list;
        an unlisted model is accepted, as for kind omlx.
        """
        deadline = time.monotonic() + timeout
        attempt = 0
        while True:
            attempt += 1
            if self.base_url:
                try:
                    page = await self.client.models.list()
                    ids = [getattr(m, "id", None) for m in getattr(page, "data", None) or []]
                except Exception as e:
                    err = _without_address(str(e), self)  # change-5e8aea4f (F-05), change-ee853b77 (FR-02)
                    remaining = deadline - time.monotonic()
                    if remaining <= 0:
                        raise TimeoutError(f"endpoint {_log_url(self.base_url)} not reachable "
                                           f"after {timeout}s: {err}") from None  # change-9981cccd (FR-02)
                    echo(f"waiting for {_log_url(self.base_url)} (attempt {attempt}, {remaining:.0f}s remaining): {err}")
                    await asyncio.sleep(interval)
                    continue
                echo(f"model ready: {model}" if model in ids
                     else f"endpoint ready; '{model}' not listed — proceeding")
                return
            try:
                await self.client.models.retrieve(model)
                echo(f"model ready: {model}")
                return
            except Exception as e:
                if getattr(e, "status_code", None) == 404:
                    raise ProviderError(f"model '{model}' is not available on the Anthropic API") from None
                err = _without_address(str(e), self)  # change-5e8aea4f (F-05), change-ee853b77 (FR-02)
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"Anthropic API not reachable after {timeout}s: {err}") from None
                echo(f"waiting for Anthropic API (attempt {attempt}, {remaining:.0f}s remaining): {err}")
                await asyncio.sleep(interval)

    def live_context_window(self, model: str) -> int | None:
        return None


# ---------------------------------------------------------------------------
# Role bindings
# ---------------------------------------------------------------------------

@dataclass
class Binding:
    role: str
    provider_name: str
    provider: Any
    model: str


_LOCAL_HOSTS = ("localhost", "127.0.0.1", "::1", "[::1]")


def _is_local(base_url: str | None) -> bool:
    """True for an endpoint on this machine, where a literal key is no secret."""
    if not base_url:
        return False
    try:
        host = urllib.parse.urlparse(base_url).hostname or ""
    except ValueError:  # change-ee853b77 (FR-02): its text can quote the address
        return False
    return host in _LOCAL_HOSTS


def _keychain_secret(name: str, service: str) -> str:
    """
    Read one generic-password secret from the user's Keychain search list
    (normally the login Keychain) (change-7d953510).

    Runs '/usr/bin/security find-generic-password -s <service> -w'. Every failure
    raises ConfigError naming the provider, the service and, for a non-zero exit,
    the exit code. Neither the secret nor the command's output enters a message,
    and wrapped exceptions are not chained, so the key cannot leak (NFR-05).
    """
    key = f"providers.{name}.api_key_keychain"
    if sys.platform != "darwin":
        raise ConfigError(f"{key}: supported on macOS only; use api_key_env")
    error = None
    try:
        result = subprocess.run([_SECURITY, "find-generic-password", "-s", service, "-w"],
                                capture_output=True, text=True, timeout=_KEYCHAIN_TIMEOUT,
                                check=False)
    except subprocess.TimeoutExpired:
        # TimeoutExpired carries captured output; do not chain it
        error = (f"{key}: lookup for service {service} timed out after "
                 f"{_KEYCHAIN_TIMEOUT} s (Keychain locked or access dialog unanswered)")
    except OSError:
        error = f"{key}: {_SECURITY} is not available"
    except UnicodeDecodeError:
        # The error's object attribute holds the raw output; do not chain it
        error = f"{key}: Keychain item for service {service} is not valid text"
    if error:
        raise ConfigError(error) from None
    if result.returncode != 0:
        raise ConfigError(f"{key}: no readable Keychain item for service {service} "
                          f"(security exit {result.returncode})")
    value = (result.stdout or "").rstrip("\n")
    if not value:
        raise ConfigError(f"{key}: Keychain item for service {service} is empty")
    return value


def _resolve_api_key(name: str, pcfg: dict, kind: str) -> tuple[str, bool]:
    """
    Resolve a provider's API key and whether it is a secret (change-5e8aea4f,
    audit-711a57d5 F-05).

    Returns (key, True) for a key from api_key_env or api_key_keychain and
    (key, False) for a literal api_key or the kind omlx default 'local'. Order,
    errors and the 'key source' log lines are those of _api_key.
    """
    service = pcfg.get("api_key_keychain")
    if "api_key_keychain" in pcfg and not (isinstance(service, str) and service):
        raise ConfigError(f"providers.{name}.api_key_keychain: must be a non-empty string")
    env = pcfg.get("api_key_env")
    if env:
        value = os.environ.get(env)
        if value:
            log.info("providers.%s: key source %s", name, f"env:{env}")
            return value, True
    if service:
        value = _keychain_secret(name, service)
        log.info("providers.%s: key source %s", name, f"keychain:{service}")
        return value, True
    if env:
        raise ConfigError(f"providers.{name}: environment variable {env} is not set")
    if "api_key" in pcfg:
        if kind != "omlx" and not _is_local(pcfg.get("base_url")):
            raise ConfigError(f"providers.{name}: api_key is accepted only for kind omlx or a "
                              f"local base_url; use api_key_env")
        return str(pcfg["api_key"]), False
    if kind == "omlx":
        return "local", False
    raise ConfigError(f"providers.{name}: api_key_env or api_key_keychain is required "
                      f"for kind {kind}")


def _api_key(name: str, pcfg: dict, kind: str) -> str:
    """
    Resolve a provider's API key (FR-04-07; change-7d953510).

    Order: api_key_env when configured and set; then api_key_keychain when
    configured; then the unset api_key_env error; then the literal api_key and
    kind omlx rules. The source of a key from the environment or the Keychain
    is logged; the key never is.
    """
    return _resolve_api_key(name, pcfg, kind)[0]


def validate_timeout(value: Any, field: str) -> float:
    """
    Validate a timeout setting in seconds (change-b8c75bac, audit-5e8aea4f F-02).

    Returns float(value). Raises ConfigError naming field for a bool, a value
    that is not an int or float, a value float() cannot convert (an int beyond
    the float range), NaN, infinity, a value <= 0, or a value above
    MAX_TIMEOUT_SECONDS.
    """
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{field}: must be a positive number")
    try:
        seconds = float(value)
    except OverflowError:
        raise ConfigError(f"{field}: must be a positive number") from None
    if not math.isfinite(seconds) or seconds <= 0:
        raise ConfigError(f"{field}: must be a positive number")
    if seconds > MAX_TIMEOUT_SECONDS:
        raise ConfigError(f"{field}: must not exceed {MAX_TIMEOUT_SECONDS} seconds")
    return seconds


def make_provider(name: str, pcfg: dict) -> Any:
    """
    Build one provider from its configuration block.

    change-ee853b77 (FR-02): an address the SDK's HTTP client refuses gives a
    ConfigError without the client's text, which can quote a part of it.
    """
    try:
        return _make_provider(name, pcfg)
    except Exception as e:
        if type(e).__name__ != "InvalidURL":  # httpx, an SDK dependency that is not imported here
            raise
    raise ConfigError(f"providers.{name}.base_url: not a valid address")


def _make_provider(name: str, pcfg: dict) -> Any:
    """make_provider without the check of a refused address."""
    if not isinstance(pcfg, dict):
        raise ConfigError(f"providers.{name}: must be a mapping")
    kind = pcfg.get("kind")
    if kind not in KINDS:
        raise ConfigError(f"providers.{name}.kind: '{kind}' is not one of {', '.join(KINDS)}")
    # change-711a57d5 (audit-caab2052 M-06): validated before the key lookup so
    # the message appears whatever the key source. change-b8c75bac
    # (audit-5e8aea4f F-02): one validation with a maximum; the legacy omlx:
    # value passes through here as providers.omlx.
    timeout = pcfg.get("request_timeout_seconds")
    if timeout is None:
        timeout = DEFAULT_REQUEST_TIMEOUT_SECONDS
    else:
        timeout = validate_timeout(timeout, f"providers.{name}.request_timeout_seconds")
    # change-5e8aea4f (audit-711a57d5 F-05): a key from env or Keychain is passed
    # as the provider's secret so its error text can be redacted.
    key, is_secret = _resolve_api_key(name, pcfg, kind)
    secret = key if is_secret else ""
    if kind == "anthropic":
        # change-b8c75bac (audit-14e05e35 L-08; NFR-04): absent or None gives the
        # default; otherwise a positive integer.
        max_tokens = pcfg.get("max_tokens")
        if max_tokens is None:
            max_tokens = _ANTHROPIC_DEFAULT_MAX_TOKENS
        else:
            try:
                max_tokens = 0 if isinstance(max_tokens, bool) else int(max_tokens)
            except (TypeError, ValueError, OverflowError):
                max_tokens = 0  # refused below
            if max_tokens <= 0:
                raise ConfigError(f"providers.{name}.max_tokens: must be a positive integer")
        return AnthropicProvider(api_key=key, secret=secret,
                                 max_tokens=max_tokens,
                                 strict_tools=bool(pcfg.get("strict_tools", True)),
                                 base_url=pcfg.get("base_url"),
                                 timeout=timeout)
    base_url = pcfg.get("base_url")
    if not base_url:
        raise ConfigError(f"providers.{name}.base_url: required for kind {kind}")
    return OpenAICompatProvider(kind=kind, base_url=base_url, api_key=key, timeout=timeout,
                                secret=secret)


def build_role_bindings(config: dict, args: Any = None,
                        factory: Callable[[str, dict], Any] = make_provider) -> dict[str, Binding]:
    """
    Resolve the worker and reviewer bindings.

    With 'roles:': each role names a provider in 'providers:' (or the legacy
    'omlx' block) and a model. CLI precedence: --worker-model / --reviewer-model,
    then --model, then the role's model.

    Without 'roles:' (legacy, FR-04-08): both roles use the 'omlx:' block;
    worker = --worker-model or omlx.worker_model or --model or omlx.default_model,
    reviewer likewise.
    """
    cli_model = getattr(args, "model", None)
    cli_role = {"worker": getattr(args, "worker_model", None),
                "reviewer": getattr(args, "reviewer_model", None)}
    providers_cfg = dict(config.get("providers") or {})
    omlx_cfg = config.get("omlx")
    if "omlx" not in providers_cfg and isinstance(omlx_cfg, dict):
        providers_cfg["omlx"] = {"kind": "omlx", "base_url": omlx_cfg.get("base_url"),
                                 "api_key": omlx_cfg.get("api_key", "local")}
        # change-711a57d5 (audit-caab2052 M-06): legacy block carries the timeout.
        if "request_timeout_seconds" in omlx_cfg:
            providers_cfg["omlx"]["request_timeout_seconds"] = omlx_cfg["request_timeout_seconds"]

    roles_cfg = config.get("roles")
    instances: dict[str, Any] = {}

    def provider_for(name: str) -> Any:
        if name not in providers_cfg:
            raise ConfigError(f"provider '{name}' is not defined under providers:")
        if name not in instances:
            instances[name] = factory(name, providers_cfg[name])
        return instances[name]

    bindings: dict[str, Binding] = {}
    if roles_cfg is None:
        if not isinstance(omlx_cfg, dict):
            raise ConfigError("configuration needs a roles: block or the legacy omlx: block")
        default = cli_model or omlx_cfg.get("default_model")
        for role in ROLES:
            model = cli_role[role] or omlx_cfg.get(f"{role}_model") or default
            if not model:
                raise ConfigError("omlx.default_model: required when roles: is absent")
            bindings[role] = Binding(role, "omlx", provider_for("omlx"), model)
        return bindings

    if not isinstance(roles_cfg, dict):
        raise ConfigError("roles: must be a mapping")
    for role in ROLES:
        rcfg = roles_cfg.get(role)
        if not isinstance(rcfg, dict) or not rcfg.get("provider"):
            raise ConfigError(f"roles.{role}.provider: required")
        model = cli_role[role] or cli_model or rcfg.get("model")
        if not model:
            raise ConfigError(f"roles.{role}.model: required")
        bindings[role] = Binding(role, rcfg["provider"], provider_for(rcfg["provider"]), model)
    return bindings


def as_provider(client_or_provider: Any) -> Any:
    """Wrap a raw OpenAI-style client so existing callers of run_phase keep working."""
    if client_or_provider is None or hasattr(client_or_provider, "complete"):
        return client_or_provider
    return OpenAICompatProvider(kind="omlx", client=client_or_provider)
