"""
Line-preserving writes of model settings to ai/config.yaml (design-7d400678
§7.11, §16.0 DP-02; change-b5ecda1f, FR-01 and FR-02).

Three kinds of value are written: roles.<worker|reviewer> {provider, model},
webui.planner {provider, model} and context.model_context_windows entries.
Only the lines of the changed value are edited or inserted; every other line,
comment and blank line stays byte for byte, and the file's line endings and
final newline state are kept.

FR-01 (text functions, pure):
    edit_role(text, role, provider, model)
    edit_planner(text, provider, model)
    edit_window(text, model, window)      window None removes the entry
    edit_text(text, change)               dispatch on change['kind']

A top-level key is a line '^<key>:' with nothing after the colon but spaces
and an optional comment; its block is the following lines that are blank,
comment-only or indented, up to the next top-level line. Children are found
by the indentation of the block's first non-blank, non-comment line.
Supported value forms: a one-line flow mapping '{ provider: p, model: m }'
and a block mapping with 'provider:' and 'model:' child lines. An absent
roles:, webui: or context: is appended at the end of the file; an absent
planner: or model_context_windows: is inserted as the first child of its
existing parent. Anything else (multi-line flow mappings, anchors or
aliases, a parent written as null or {}, tabs in indentation, a duplicate
key) is refused with ConfigWriteError naming the key. Model ids and provider
names are written as JSON strings, which YAML reads as double-quoted strings.

FR-02 apply(project_root, change): under services.writer.LOCK, read
ai/config.yaml, compute the new text, parse it and compare it with the old
configuration plus exactly the intended change; write with atomic.write_atomic
only when they are equal. Returns the new parsed configuration.

change-fede76db (FR-03; audit-b5ecda1f F-01): apply refuses with 409, before
any text is computed, when the parsed configuration holds the parent key of
the change (roles, webui or context) but the line model finds no top-level
line for it (a quoted key, a byte order mark), so a second parent is never
appended. (FR-04; audit-b5ecda1f F-02): the re-read before the write stays,
and write_atomic is given a check that refuses with CONCURRENT when the file
no longer holds the bytes read at the start, immediately before the rename.
An editor save in the instant of that rename can still be lost.

change-3da86f31 (FR-01): apply_many places several changes on the text in
turn and writes once, or writes nothing and reports every refusal in the
error's attribute errors; with revision (the SHA-256 of the bytes a draft
was read from) a file that changed since is refused. apply is apply_many
with one change. Two more kinds, for the paths of PATHS only:

    {kind: 'value', path, value}   a whole number or text; None removes the key
    {kind: 'list', path, value}    webui.readable_paths, log_patterns, test_targets

They are placed by the marks of the YAML scanner on the line model above: a
present value is replaced on its line; a list from its key line to its last
content line; an absent key becomes the first child of its parent, an absent
top-level parent is appended. For these kinds a parent without a value counts
as an empty mapping. Refused, naming the key: a comment inside a rewritten
list, a flow mapping as parent, a block scalar, a scalar over several lines,
an anchor, alias or merge key, a duplicate or quoted key.

Copyright (c) 2026 William Watson. MIT License.
"""

from __future__ import annotations

import copy
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable, Sequence

import yaml

from atomic import write_atomic
from providers import ROLES

from chat import binding
from services import writer

CONFIG_REL = Path("ai") / "config.yaml"
NOT_FOUND = "ai/config.yaml not found"
OTHER_VALUES = "the edit would change other values; not written"
LEGACY_UNRESOLVED = "roles cannot be resolved from the legacy omlx: block"
CONCURRENT = "ai/config.yaml changed while it was edited; not written"
# change-3da86f31 (FR-01)
REVISED = "ai/config.yaml changed since the draft was opened; not written"
INNER_COMMENT = "comments inside this list would be lost; edit ai/config.yaml by hand"
LOOP_KEYS = ("max_iterations", "phase_max_iterations", "mcp_error_threshold", "mcp_timeout_seconds",
             "max_tool_calls_per_iteration", "phase_duration_minutes")
TARGET_KEYS = ("name", "location", "prepare", "run", "collect", "levels", "timeout_seconds")
ANY_GATE = "<name>"
# path -> (change kind, type of the value or of a list item, whether None removes the key)
PATHS: dict[tuple[str, ...], tuple[str, type, bool]] = {
    **{("loop", key): ("value", int, False) for key in LOOP_KEYS},
    ("webui", "port"): ("value", int, False),
    ("webui", "framework_path"): ("value", str, True),
    ("gates", ANY_GATE, "command"): ("value", str, True),
    ("webui", "readable_paths"): ("list", str, False),
    ("webui", "log_patterns"): ("list", str, False),
    ("webui", "test_targets"): ("list", dict, False),
}


class ConfigWriteError(Exception):
    """
    A refused write (change-b5ecda1f, FR-01, FR-02): message, the key of
    ai/config.yaml it concerns, the HTTP status (400 bad value, 409 layout
    or state) and the request field it maps to, when one does.
    change-3da86f31 (FR-01): errors lists every refusal of the write as
    {key, message, status} (one for a single refusal); changed is True when
    the file is not the one the change was based on.
    """

    def __init__(self, message: str, key: str, status: int = 409, field: str | None = None,
                 changed: bool = False) -> None:
        super().__init__(message)
        self.message = message
        self.key = key
        self.status = status
        self.field = field
        self.changed = changed
        self.errors: list[dict[str, Any]] = [{"key": key, "message": message, "status": status}]


def _combined(refusals: list[ConfigWriteError]) -> ConfigWriteError:
    """One error for all refusals; a single refusal is returned as it is (change-3da86f31 FR-01)."""
    if len(refusals) == 1:
        return refusals[0]
    status = 400 if all(e.status == 400 for e in refusals) else 409
    out = ConfigWriteError("; ".join(e.message for e in refusals), refusals[0].key, status,
                           changed=any(e.changed for e in refusals))
    out.errors = [entry for e in refusals for entry in e.errors]
    return out


# --- line model (FR-01) ---

def _body(line: str) -> str:
    """The line without its line ending."""
    return line.rstrip("\r\n")


def _ending(line: str) -> str:
    return line[len(_body(line)):]


def _blank_or_comment(line: str) -> bool:
    stripped = _body(line).strip()
    return not stripped or stripped.startswith("#")


def _indent(line: str) -> int:
    body = _body(line)
    return len(body) - len(body.lstrip(" \t"))


def _eol(text: str) -> str:
    """The file's line ending: CRLF when the text holds one, else LF."""
    return "\r\n" if "\r\n" in text else "\n"


def _scan_quoted(s: str, i: int) -> int:
    """Index after the quoted string that starts at s[i] (' or "); len(s) when unclosed."""
    quote = s[i]
    i += 1
    while i < len(s):
        c = s[i]
        if quote == '"' and c == "\\":
            i += 2
            continue
        if c == quote:
            if quote == "'" and i + 1 < len(s) and s[i + 1] == "'":
                i += 2
                continue
            return i + 1
        i += 1
    return len(s)


def _split_comment(s: str) -> tuple[str, str]:
    """(value, tail): tail is the whitespace and '# comment' after the value, or trailing spaces."""
    i = 0
    while i < len(s):
        c = s[i]
        if c in "\"'" and (i == 0 or s[i - 1] in " \t[{,:"):
            i = _scan_quoted(s, i)
            continue
        if c == "#" and (i == 0 or s[i - 1] in " \t"):
            value = s[:i].rstrip(" \t")
            return value, s[len(value):]
        i += 1
    value = s.rstrip(" \t")
    return value, s[len(value):]


def _unquoted(s: str) -> str:
    """s with its quoted strings and its comment removed (for anchor and brace checks)."""
    out = []
    i = 0
    while i < len(s):
        c = s[i]
        if c in "\"'":
            i = _scan_quoted(s, i)
            out.append('""')
            continue
        if c == "#" and (i == 0 or s[i - 1] in " \t"):
            break
        out.append(c)
        i += 1
    return "".join(out)


ANCHOR = re.compile(r"(?:^|[\s\[{,:-])[&*][^\s,\[\]{}]|<<\s*:")


def _check_lines(lines: list[str], key: str) -> None:
    """Refuse tabs in indentation and anchors, aliases or merge keys in lines (FR-01)."""
    _check_tabs(lines, key)
    for line in lines:
        body = _body(line)
        if ANCHOR.search(_unquoted(body)):
            raise ConfigWriteError(f"{key}: anchors, aliases or merge keys cannot be edited; "
                                   f"edit ai/config.yaml by hand", key)


def _key_line(body: str, name: str) -> re.Match | None:
    """Match '<indent><name>:' followed by a space, the end or a comment."""
    return re.match(r"^([ \t]*)" + re.escape(name) + r"[ \t]*:(?=[ \t]|$)", body)


def _header_ok(body: str, match: re.Match) -> bool:
    """Nothing after the colon but spaces and an optional comment."""
    return re.fullmatch(r"[ \t]*(#.*)?", body[match.end():]) is not None


def _top_level(lines: list[str], name: str) -> int | None:
    """Index of the top-level line of name; None when absent. Refuses duplicates and inline values."""
    found = [i for i, line in enumerate(lines)
             if _indent(line) == 0 and _key_line(_body(line), name)]
    if len(found) > 1:
        raise ConfigWriteError(f"{name}: duplicate key in ai/config.yaml", name)
    if not found:
        return None
    i = found[0]
    _check_lines([lines[i]], name)
    if not _header_ok(_body(lines[i]), _key_line(_body(lines[i]), name)):
        raise ConfigWriteError(f"{name}: written on one line (null, {{}} or a flow mapping); "
                               f"edit ai/config.yaml by hand", name)
    return i


def _block_end(lines: list[str], start: int, indent: int) -> int:
    """Index after the block of the key line at start: blank, comment or deeper lines."""
    j = start + 1
    while j < len(lines):
        if not _blank_or_comment(lines[j]) and _indent(lines[j]) <= indent:
            break
        j += 1
    return j


def _children(lines: list[str], start: int, end: int, key: str) -> tuple[int | None, list[int]]:
    """(child indentation, indexes of child lines) of the block lines[start+1:end]."""
    _check_lines(lines[start + 1:end], key)
    indent = None
    out = []
    for j in range(start + 1, end):
        if _blank_or_comment(lines[j]):
            continue
        if indent is None:
            indent = _indent(lines[j])
        if _indent(lines[j]) == indent:
            out.append(j)
    return indent, out


def _child(lines: list[str], kids: list[int], name: str, key: str) -> int | None:
    found = [j for j in kids if _key_line(_body(lines[j]), name)]
    if len(found) > 1:
        raise ConfigWriteError(f"{key}: duplicate key in ai/config.yaml", key)
    return found[0] if found else None


def _parent_block(lines: list[str], start: int, key: str) -> tuple[int, int, list[int]]:
    """(end, child indentation, children) of a top-level key that must hold a mapping."""
    end = _block_end(lines, start, 0)
    indent, kids = _children(lines, start, end, key)
    if indent is None:
        raise ConfigWriteError(f"{key}: has no value (null); edit ai/config.yaml by hand", key)
    return end, indent, kids


def _q(value: str) -> str:
    """A model id or provider name as a JSON string, read by YAML as a double-quoted string."""
    return json.dumps(value)


def _flow(provider: str, model: str) -> str:
    return f"provider: {_q(provider)}, model: {_q(model)}"


def _set_scalar(line: str, name: str, value: str) -> str:
    """'<indent><name>: <old>[ # c]' with value in place of <old>; the spacing and comment kept."""
    body, end = _body(line), _ending(line)
    m = _key_line(body, name)
    rest = body[m.end():]
    lead = rest[:len(rest) - len(rest.lstrip(" \t"))] or " "
    _, tail = _split_comment(rest.lstrip(" \t"))
    return body[:m.end()] + lead + value + tail + end


def _set_pair(lines: list[str], at: int, name: str, provider: str, model: str, key: str) -> None:
    """Replace the {provider, model} value of the key line lines[at] in place (forms (a) and (b))."""
    body = _body(lines[at])
    m = _key_line(body, name)
    rest = body[m.end():]
    value, _ = _split_comment(rest.strip(" \t"))
    if value.startswith("{"):  # (a) one-line flow mapping
        open_at = body.index("{", m.end())
        close = _flow_close(body, open_at)
        if close is None:
            raise ConfigWriteError(f"{key}: a flow mapping over several lines cannot be edited; "
                                   f"edit ai/config.yaml by hand", key)
        after = body[close + 1:]
        if re.fullmatch(r"[ \t]*(#.*)?", after) is None:
            raise ConfigWriteError(f"{key}: unsupported text after the flow mapping", key)
        inner = body[open_at + 1:close]
        left = inner[:len(inner) - len(inner.lstrip(" "))]
        right = inner[len(inner.rstrip(" ")):]
        lines[at] = body[:open_at + 1] + left + _flow(provider, model) + right + body[close:] + _ending(lines[at])
        return
    if value:
        raise ConfigWriteError(f"{key}: neither a flow mapping nor a block mapping; "
                               f"edit ai/config.yaml by hand", key)
    # (b) block mapping with provider: and model: child lines
    end = _block_end(lines, at, _indent(lines[at]))
    indent, kids = _children(lines, at, end, key)
    if indent is None:
        raise ConfigWriteError(f"{key}: has no value (null); edit ai/config.yaml by hand", key)
    for field, text in (("provider", provider), ("model", model)):
        j = _child(lines, kids, field, f"{key}.{field}")
        if j is None:
            raise ConfigWriteError(f"{key}.{field}: not found; edit ai/config.yaml by hand", key)
        lines[j] = _set_scalar(lines[j], field, _q(text))


def _flow_close(body: str, open_at: int) -> int | None:
    """Index of the '}' closing the '{' at open_at on the same line; None when it is not there."""
    depth = 0
    i = open_at
    while i < len(body):
        c = body[i]
        if c in "\"'":
            i = _scan_quoted(body, i)
            continue
        if c == "#" and body[i - 1] in " \t":
            return None
        if c in "{[":
            depth += 1
        elif c in "}]":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return None


def _split(text: str) -> list[str]:
    return text.splitlines(keepends=True)


def _append_block(lines: list[str], text: str, block: list[str]) -> list[str]:
    """block appended at the end, after one blank line; the final newline state kept (FR-01)."""
    eol = _eol(text)
    final = not lines or lines[-1].endswith(("\n", "\r"))
    out = list(lines)
    if out and not final:
        out[-1] = out[-1] + eol
    if out and _body(out[-1]).strip():
        out.append(eol)
    out += [b + eol for b in block]
    if not final and out:
        out[-1] = _body(out[-1])
    return out


def _insert(lines: list[str], at: int, new: list[str], eol: str) -> None:
    """new lines inserted before index at; after a last line without a newline, that line gets one."""
    if at == len(lines) and lines and not lines[-1].endswith(("\n", "\r")):
        lines[-1] = lines[-1] + eol
        lines[at:at] = [n + eol for n in new]
        lines[-1] = _body(lines[-1])
        return
    lines[at:at] = [n + eol for n in new]


def edit_role(text: str, role: str, provider: str, model: str,
              others: dict[str, tuple[str, str]] | None = None) -> str:
    """
    roles.<role> set to {provider, model} (change-b5ecda1f, FR-01). Without a
    roles: key, others (role -> (provider, model)) gives the roles to write in
    the appended block, the changed role replaced.
    """
    if role not in ROLES:
        raise ConfigWriteError(f"role '{role}': must be one of {', '.join(ROLES)}", "roles", 400, "role")
    key = f"roles.{role}"
    lines = _split(text)
    top = _top_level(lines, "roles")
    if top is None:
        bound = dict(others or {})
        bound[role] = (provider, model)
        if any(r not in bound for r in ROLES):
            raise ConfigWriteError(LEGACY_UNRESOLVED, "roles")
        width = max(len(r) for r in ROLES) + 1
        block = ["roles:"] + [f"  {(r + ':').ljust(width)} {{ provider: {_q(bound[r][0])}, "
                              f"model: {_q(bound[r][1])} }}" for r in ROLES]
        return "".join(_append_block(lines, text, block))
    _, _, kids = _parent_block(lines, top, "roles")
    at = _child(lines, kids, role, key)
    if at is None:
        raise ConfigWriteError(f"{key}: not found under roles:; edit ai/config.yaml by hand", key)
    _set_pair(lines, at, role, provider, model, key)
    return "".join(lines)


def edit_planner(text: str, provider: str, model: str) -> str:
    """webui.planner set to {provider, model} (change-b5ecda1f, FR-01, FR-04)."""
    key = "webui.planner"
    lines = _split(text)
    top = _top_level(lines, "webui")
    if top is None:
        block = ["webui:", f"  planner: {{ {_flow(provider, model)} }}"]
        return "".join(_append_block(lines, text, block))
    _, indent, kids = _parent_block(lines, top, "webui")
    at = _child(lines, kids, "planner", key)
    if at is None:
        _insert(lines, top + 1, [" " * indent + f"planner: {{ {_flow(provider, model)} }}"], _eol(text))
        return "".join(lines)
    _set_pair(lines, at, "planner", provider, model, key)
    return "".join(lines)


def _entry_key(body: str, key: str) -> Any:
    """The mapping key of an entry line '<key>: <value>', parsed as YAML."""
    try:
        data = yaml.safe_load(body.strip())
    except yaml.YAMLError:
        data = None
    if not isinstance(data, dict) or len(data) != 1:
        raise ConfigWriteError(f"{key}: an entry line cannot be read: {body.strip()}", key)
    return next(iter(data))


def edit_window(text: str, model: str, window: int | None) -> str:
    """
    context.model_context_windows[model] set to window, or the entry removed
    when window is None (change-b5ecda1f, FR-01, FR-05). Returns text
    unchanged when there is nothing to remove.
    """
    key = "context.model_context_windows"
    lines = _split(text)
    eol = _eol(text)
    entry = f"{_q(model)}: {window}"
    top = _top_level(lines, "context")
    if top is None:
        if window is None:
            return text
        return "".join(_append_block(lines, text, ["context:", "  model_context_windows:", f"    {entry}"]))
    _, indent, kids = _parent_block(lines, top, "context")
    at = _child(lines, kids, "model_context_windows", key)
    if at is None:
        if window is None:
            return text
        _insert(lines, top + 1, [" " * indent + "model_context_windows:", " " * (indent + 2) + entry], eol)
        return "".join(lines)
    _check_lines([lines[at]], key)
    if not _header_ok(_body(lines[at]), _key_line(_body(lines[at]), "model_context_windows")):
        raise ConfigWriteError(f"{key}: written on one line (null, {{}} or a flow mapping); "
                               f"edit ai/config.yaml by hand", key)
    end = _block_end(lines, at, _indent(lines[at]))
    sub, entries = _children(lines, at, end, key)
    found = []
    for j in entries:
        if _entry_key(_body(lines[j]), key) == model:
            found.append(j)
    if len(found) > 1:
        raise ConfigWriteError(f"{key}.{model}: duplicate key in ai/config.yaml", key)
    if found:
        j = found[0]
        if window is None:
            del lines[j]
            if j == len(lines) and lines and not text.endswith(("\n", "\r")):
                lines[-1] = _body(lines[-1])
            return "".join(lines)
        body = _body(lines[j])
        colon = _entry_colon(body)
        rest = body[colon + 1:]
        lead = rest[:len(rest) - len(rest.lstrip(" \t"))] or " "
        _, tail = _split_comment(rest.lstrip(" \t"))
        lines[j] = body[:colon + 1] + lead + str(window) + tail + _ending(lines[j])
        return "".join(lines)
    if window is None:
        return text
    last = entries[-1] if entries else at
    pad = sub if sub is not None else _indent(lines[at]) + 2
    _insert(lines, last + 1, [" " * pad + entry], eol)
    return "".join(lines)


def _entry_colon(body: str) -> int:
    """Index of the colon that ends the key of an entry line (the key may be quoted)."""
    i = len(body) - len(body.lstrip(" "))
    if i < len(body) and body[i] in "\"'":
        i = _scan_quoted(body, i)
    while i < len(body):
        if body[i] == ":" and (i + 1 == len(body) or body[i + 1] in " \t"):
            return i
        i += 1
    raise ConfigWriteError(f"context.model_context_windows: an entry line cannot be read: {body.strip()}",
                           "context.model_context_windows")


# --- values and lists of the Settings screen (change-3da86f31, FR-01) ---

class _Marks:
    """
    Where the YAML scanner finds the parts of text: tokens (those with a
    width, in order) and root, the composed document (None when empty).
    """

    def __init__(self, text: str) -> None:
        self.tokens = [t for t in yaml.scan(text, Loader=yaml.SafeLoader)
                       if t.start_mark.index != t.end_mark.index]
        self.root = yaml.compose(text, Loader=yaml.SafeLoader)

    def between(self, first: int, limit: int | None) -> list[Any]:
        """The tokens that start on a line from first to before limit."""
        return [t for t in self.tokens if t.start_mark.line >= first
                and (limit is None or t.start_mark.line < limit)
                and not isinstance(t, yaml.tokens.DocumentEndToken)]


def _pair(node: Any, name: str, key: str) -> tuple[Any, Any, int | None] | None:
    """
    (key node, value node, line of the next key or None) of name in a
    mapping node; None when absent. Refuses a duplicate or quoted key, and a
    merge key in the mapping.
    """
    pairs = node.value
    if any(k.tag == "tag:yaml.org,2002:merge" for k, _ in pairs):
        raise ConfigWriteError(f"{key}: anchors, aliases or merge keys cannot be edited; "
                               f"edit ai/config.yaml by hand", key)
    found = [i for i, (k, _) in enumerate(pairs) if isinstance(k, yaml.ScalarNode) and k.value == name]
    if len(found) > 1:
        raise ConfigWriteError(f"{key}: duplicate key in ai/config.yaml", key)
    if not found:
        return None
    k, v = pairs[found[0]]
    if k.style is not None:
        raise ConfigWriteError(f"{key}: a quoted key cannot be edited; edit ai/config.yaml by hand", key)
    following = pairs[found[0] + 1][0].start_mark.line if found[0] + 1 < len(pairs) else None
    return k, v, following


def _is_empty(node: Any) -> bool:
    """True for a key written without a value."""
    return isinstance(node, yaml.ScalarNode) and node.start_mark.index == node.end_mark.index


def _check_place(tokens: list[Any], key: str) -> None:
    """Refuse anchors, aliases, block scalars and scalars over several lines among tokens."""
    for t in tokens:
        if isinstance(t, (yaml.tokens.AnchorToken, yaml.tokens.AliasToken)):
            raise ConfigWriteError(f"{key}: anchors, aliases or merge keys cannot be edited; "
                                   f"edit ai/config.yaml by hand", key)
        if isinstance(t, yaml.tokens.ScalarToken) and (t.style in ("|", ">")
                                                       or t.start_mark.line != t.end_mark.line):
            raise ConfigWriteError(f"{key}: a block scalar or a text over several lines cannot be edited; "
                                   f"edit ai/config.yaml by hand", key)


def _tail(line: str, tokens: list[Any]) -> str:
    """What follows the last token on line: spaces and a comment."""
    return _body(line)[max(t.end_mark.column for t in tokens):]


def _duplicate(node: Any) -> bool:
    """True when a mapping at or below node repeats a key or has a merge key."""
    if isinstance(node, yaml.SequenceNode):
        return any(_duplicate(v) for v in node.value)
    if not isinstance(node, yaml.MappingNode):
        return False
    names = [getattr(k, "value", None) for k, _ in node.value if isinstance(k, yaml.ScalarNode)]
    return len(set(names)) != len(names) or "<<" in names or any(_duplicate(v) for _, v in node.value)


def _list_lines(name: str, value: list, pad: str) -> list[str]:
    """
    The lines of '<name>: <list>' at indentation pad: a one-line flow list of
    strings, or a block list of test targets with one key per line in the
    order of TARGET_KEYS.
    """
    if not value or not isinstance(value[0], dict):
        return [f"{pad}{name}: {_flow_list(value)}"]
    out = [f"{pad}{name}:"]
    for entry in value:
        lead = f"{pad}  - "
        for key in TARGET_KEYS:
            if key in entry:
                v = entry[key]
                text = _flow_list(v) if isinstance(v, list) else _scalar(v)
                out.append(f"{lead}{key}: {text}")
                lead = f"{pad}    "
    return out


def _scalar(value: Any) -> str:
    """A string as a JSON string, None as null, a whole number as it is."""
    return "null" if value is None else str(value) if isinstance(value, int) else \
        json.dumps(value, ensure_ascii=False)


def _flow_list(value: list) -> str:
    return "[" + ", ".join(_scalar(v) for v in value) + "]"


def edit_path(text: str, path: Sequence[str], value: Any) -> str:
    """
    The value, text or list at path set to value; None removes its line
    (change-3da86f31, FR-01; module docstring). path is one of PATHS.
    """
    key = ".".join(path)
    name = path[-1]
    lines = _split(text)
    eol = _eol(text)

    def block(names: Sequence[str], pad: str) -> list[str]:
        """The lines of the absent parents names, then of the value."""
        out = []
        for parent in names:
            out.append(f"{pad}{parent}:")
            pad += "  "
        if isinstance(value, list):
            return out + _list_lines(name, value, pad)
        return out + [f"{pad}{name}: {_scalar(value)}"]

    if _top_level(lines, path[0]) is None:
        return text if value is None else "".join(_append_block(lines, text, block(path[:-1], "")))
    marks = _Marks(text)
    node, limit = marks.root, None
    for depth, parent in enumerate(path[:-1]):
        where = ".".join(path[:depth + 1])
        found = _pair(node, parent, where)
        if found is None:  # the line belongs to something else, a quoted text for one
            raise ConfigWriteError(f"{where}: written in a form the GUI cannot edit; "
                                   f"edit ai/config.yaml by hand", where)
        at, below, following = found
        limit = limit if following is None else following
        line = at.start_mark.line
        _check_place(marks.between(line, line + 1), where)
        if _is_empty(below):  # an empty mapping
            if value is None:
                return text
            _insert(lines, line + 1, block(path[depth + 1:-1], " " * (at.start_mark.column + 2)), eol)
            return "".join(lines)
        if not isinstance(below, yaml.MappingNode) or below.flow_style:
            raise ConfigWriteError(f"{where}: written on one line (null, {{}} or a flow mapping); "
                                   f"edit ai/config.yaml by hand", where)
        node = below
        child = path[depth + 1]
        found = _pair(node, child, ".".join(path[:depth + 2]))
        if found is None:
            if value is None:
                return text
            _insert(lines, line + 1, block(path[depth + 1:-1], " " * node.start_mark.column), eol)
            return "".join(lines)
    at, old, following = found
    first = at.start_mark.line
    tokens = marks.between(first, limit if following is None else following)
    _check_place(tokens, key)
    last = max(t.end_mark.line for t in tokens)
    on_line = [t for t in tokens if t.start_mark.line == first]
    if isinstance(value, list):
        if not _is_empty(old) and not isinstance(old, yaml.SequenceNode):
            raise ConfigWriteError(f"{key}: not written as a list; edit ai/config.yaml by hand", key)
        if _duplicate(old):
            raise ConfigWriteError(f"{key}: duplicate key in ai/config.yaml", key)
        for n in range(first + 1, last + 1):
            here = [t for t in tokens if t.end_mark.line == n]
            if (_tail(lines[n], here) if here else _body(lines[n])).strip():
                raise ConfigWriteError(f"{key}: {INNER_COMMENT}", key)
        new = _list_lines(name, value, " " * at.start_mark.column)
        new[0] += _tail(lines[first], on_line)
        end = _ending(lines[last])
        lines[first:last + 1] = [n + eol for n in new[:-1]] + [new[-1] + end]
        return "".join(lines)
    if not isinstance(old, yaml.ScalarNode) or last != first:
        raise ConfigWriteError(f"{key}: not written as one value; edit ai/config.yaml by hand", key)
    if value is None:
        del lines[first]
        if first == len(lines) and lines and not text.endswith(("\n", "\r")):
            lines[-1] = _body(lines[-1])
        return "".join(lines)
    body = lines[first]
    lead = " " if _is_empty(old) else ""
    lines[first] = body[:old.start_mark.column] + lead + _scalar(value) + body[old.end_mark.column:]
    return "".join(lines)


def _check_path(change: dict) -> None:
    """Refuse (400) a path outside PATHS and a value of another type (change-3da86f31 FR-01)."""
    path, value = change.get("path"), change.get("value")
    strings = isinstance(path, (list, tuple)) and all(isinstance(p, str) and p for p in path)
    key = ".".join(path) if strings else "ai/config.yaml"
    known = None
    if strings:
        generic = ("gates", ANY_GATE, *path[2:]) if len(path) == 3 and path[0] == "gates" else tuple(path)
        known = PATHS.get(generic)
    if known is None or known[0] != change["kind"]:
        raise ConfigWriteError(f"{key}: cannot be written by the GUI", key, 400)
    _, kind, removable = known
    items = value if change["kind"] == "list" else [value]
    if change["kind"] == "list" and not isinstance(value, list):
        raise ConfigWriteError(f"{key}: must be a list", key, 400)
    if value is None and removable:
        return
    if not all(isinstance(v, kind) and not isinstance(v, bool) for v in items):
        raise ConfigWriteError(f"{key}: wrong type of value", key, 400)
    if kind is dict and any(not v or set(v) - set(TARGET_KEYS) for v in items):
        raise ConfigWriteError(f"{key}: an entry may have only {', '.join(TARGET_KEYS)}", key, 400)


def _intended_path(config: dict, path: Sequence[str], value: Any) -> None:
    """config with exactly value at path, or without it (change-3da86f31 FR-01); in place."""
    node = config
    for depth, parent in enumerate(path[:-1]):
        below = node.get(parent)
        if below is None:  # absent, or a parent without a value
            if value is None:
                return
            below = node[parent] = {}
        if not isinstance(below, dict):
            where = ".".join(path[:depth + 1])
            raise ConfigWriteError(f"{where}: must be a mapping; edit ai/config.yaml by hand", where)
        above, node = node, below
    if value is not None:
        node[path[-1]] = copy.deepcopy(value)
    elif path[-1] in node:
        del node[path[-1]]
        if not node:
            above[path[-2]] = None  # the parent is left without a value


def edit_text(text: str, change: dict) -> str:
    """
    The new text for change {kind: role|planner|window, ...} (FR-01), or
    {kind: value|list, path, value} (change-3da86f31 FR-01).
    """
    kind = change.get("kind")
    if kind == "role":
        return edit_role(text, change["role"], change["provider"], change["model"], change.get("others"))
    if kind == "planner":
        return edit_planner(text, change["provider"], change["model"])
    if kind == "window":
        return edit_window(text, change["model"], change["window"])
    if kind in ("value", "list"):
        return edit_path(text, change["path"], change["value"])
    raise ValueError(f"unknown change kind {kind!r}")


# --- apply (FR-02) ---

def _parse(text: str) -> dict:
    """The configuration of text with binding.read_config's rules."""
    try:
        return binding.parse_config(text)
    except Exception as e:  # ConfigError: the file cannot be used as it is
        raise ConfigWriteError(str(e), "ai/config.yaml") from None


PARENTS = {"role": "roles", "planner": "webui", "window": "context"}


def _parent_of(change: dict) -> str | None:
    """The top-level key a change concerns; None for an unknown kind."""
    if change.get("kind") in ("value", "list"):  # change-3da86f31 FR-01
        path = change.get("path")
        return path[0] if isinstance(path, (list, tuple)) and path and isinstance(path[0], str) else None
    return PARENTS.get(change.get("kind"))


def _refuse_unfound_parent(text: str, old: dict, change: dict) -> None:
    """
    Refuse a parent key that the parsed configuration holds but the line
    model cannot find (change-fede76db FR-03): a quoted key or a byte order
    mark; appending a block would give the file a second parent key.
    """
    name = _parent_of(change)
    if name in old and _top_level(_split(text), name) is None:
        raise ConfigWriteError(f"{name}: written in a form the GUI cannot edit (a quoted key or a byte "
                               f"order mark); edit ai/config.yaml by hand", name)


def _precheck_tabs(text: str, change: dict) -> None:
    """
    Tabs in the indentation of the edited block, refused naming the key
    before the text is parsed: YAML refuses such a file as a whole
    (change-b5ecda1f, FR-01).
    """
    name = _parent_of(change)
    if name is None:
        return
    lines = _split(text)
    for i, line in enumerate(lines):
        if _indent(line) == 0 and _key_line(_body(line), name):
            _check_tabs(lines[i:_block_end(lines, i, 0)], name)


def _check_tabs(lines: list[str], key: str) -> None:
    for line in lines:
        body = _body(line)
        if "\t" in body[:len(body) - len(body.lstrip(" \t"))]:
            raise ConfigWriteError(f"{key}: tab characters in the indentation; edit ai/config.yaml by hand",
                                   key)


def _positive(window: Any) -> bool:
    return isinstance(window, int) and not isinstance(window, bool) and window > 0


def _intended(old: dict, change: dict) -> tuple[dict, dict]:
    """(the change completed for edit_text, the old configuration with exactly that change)."""
    new = copy.deepcopy(old)
    kind = change["kind"]
    if kind in ("value", "list"):  # change-3da86f31 FR-01
        _intended_path(new, change["path"], change["value"])
        return change, new
    if kind == "role":
        role, pair = change["role"], {"provider": change["provider"], "model": change["model"]}
        if old.get("roles") is None and "roles" not in old:
            # FR-02: a roles: block with both roles as resolved now and the changed role
            resolved = binding.engine_roles(old)
            resolved[role] = (change["provider"], change["model"])
            if any(r not in resolved for r in ROLES):
                raise ConfigWriteError(LEGACY_UNRESOLVED, "roles")
            new["roles"] = {r: {"provider": resolved[r][0], "model": resolved[r][1]} for r in ROLES}
            return {**change, "others": {r: resolved[r] for r in ROLES}}, new
        roles = new.get("roles")
        if not isinstance(roles, dict):
            raise ConfigWriteError("roles: must be a mapping; edit ai/config.yaml by hand", "roles")
        current = roles.get(role)
        roles[role] = {**current, **pair} if isinstance(current, dict) else pair
        return change, new
    if kind == "planner":
        webui = new.get("webui")
        if webui is None and "webui" not in new:
            webui = new["webui"] = {}
        if not isinstance(webui, dict):
            raise ConfigWriteError("webui: must be a mapping; edit ai/config.yaml by hand", "webui")
        current = webui.get("planner")
        pair = {"provider": change["provider"], "model": change["model"]}
        webui["planner"] = {**current, **pair} if isinstance(current, dict) else pair
        return change, new
    if change["window"] is None:
        ctx = new.get("context")
        windows = ctx.get("model_context_windows") if isinstance(ctx, dict) else None
        if isinstance(windows, dict) and change["model"] in windows:
            rest = {k: v for k, v in windows.items() if k != change["model"]}
            # a block emptied by the removal reads as null, which every reader treats as empty
            ctx["model_context_windows"] = rest or None
        return change, new
    ctx = new.get("context")
    if ctx is None and "context" not in new:
        ctx = new["context"] = {}
    if not isinstance(ctx, dict):
        raise ConfigWriteError("context: must be a mapping; edit ai/config.yaml by hand", "context")
    windows = ctx.get("model_context_windows")
    if windows is not None and not isinstance(windows, dict):
        raise ConfigWriteError("context.model_context_windows: must be a mapping; edit ai/config.yaml by hand",
                               "context.model_context_windows")
    ctx["model_context_windows"] = {**(windows or {}), change["model"]: change["window"]}
    return change, new


def revision_of(raw: bytes) -> str:
    """The revision of a file content: its SHA-256 as hex digits (change-3da86f31 FR-01)."""
    return hashlib.sha256(raw).hexdigest()


def apply(project_root: str | Path, change: dict,
          check: Callable[[], None] | None = None) -> dict:
    """
    Write change to ai/config.yaml of project_root (change-b5ecda1f, FR-02).

    change: {kind: 'role', role, provider, model} | {kind: 'planner',
    provider, model} | {kind: 'window', model, window (positive int or
    None)} | {kind: 'value' | 'list', path, value} (change-3da86f31).
    check, when given, runs under the lock before the write (the
    engine state for roles) and may raise. Raises ConfigWriteError; the file
    is written only when the new text parses to the old configuration with
    exactly the change applied. Returns the new parsed configuration.

    change-fede76db: a parent key the line model cannot find is refused
    (FR-03); the file is compared with the bytes read once more inside
    write_atomic, immediately before the rename (FR-04).
    change-3da86f31 (FR-01): apply_many with one change.
    """
    return apply_many(project_root, [change], check)


def _place(text: str, config: dict, change: dict) -> tuple[str, dict]:
    """
    (text, configuration) with change applied to both; raises ConfigWriteError
    for a value or a layout that is refused (change-b5ecda1f FR-02).
    """
    kind = change.get("kind")
    if kind in ("role", "planner"):
        if kind == "role" and change.get("role") not in ROLES:
            raise ConfigWriteError(f"role '{change.get('role')}': must be one of {', '.join(ROLES)}",
                                   "roles", 400, "role")
        for name in ("provider", "model"):
            if not isinstance(change.get(name), str) or not change[name]:
                raise ConfigWriteError(f"{name}: required", kind, 400, "model")
    elif kind == "window":
        if not isinstance(change.get("model"), str) or not change["model"]:
            raise ConfigWriteError("model: required", "context.model_context_windows", 400, "model")
        if change.get("window") is not None and not _positive(change.get("window")):
            raise ConfigWriteError("window: must be a positive integer or null",
                                   "context.model_context_windows", 400, "window")
    elif kind in ("value", "list"):  # change-3da86f31 FR-01
        _check_path(change)
    else:
        raise ConfigWriteError(f"unknown change kind {kind!r}", "ai/config.yaml", 400)
    _refuse_unfound_parent(text, config, change)  # change-fede76db FR-03: before _intended
    change, intended = _intended(config, change)
    if kind == "role":
        try:
            available = binding.providers_config(intended)
        except Exception as e:  # ConfigError
            raise ConfigWriteError(str(e), "providers") from None
        if change["provider"] not in available:
            raise ConfigWriteError(f"provider '{change['provider']}' is not defined under providers:",
                                   f"roles.{change['role']}", 400, "model")
    return edit_text(text, change), intended


def _value_of(config: dict, change: dict) -> Any:
    """The part of config that change concerns (change-3da86f31 FR-01: to name the key at fault)."""
    kind = change["kind"]
    path = {"role": ("roles", change.get("role")), "planner": ("webui", "planner"),
            "window": ("context", "model_context_windows")}.get(kind) or change["path"]
    node: Any = config
    for name in path:
        node = node.get(name) if isinstance(node, dict) else None
    return node


def apply_many(project_root: str | Path, changes: Sequence[dict],
               check: Callable[[], None] | None = None, revision: str | None = None) -> dict:
    """
    Write changes (apply) to ai/config.yaml in one write, or nothing
    (change-3da86f31, FR-01). Under services.writer.LOCK the file is read
    once; with revision, a file whose revision_of differs is refused. Every
    change is placed on the text and applied to a copy of the configuration
    in turn; every refusal is collected and raised as one ConfigWriteError
    (its attribute errors). The new text is then parsed and compared with
    the intended configuration, check runs, the file is compared with the
    bytes read, and it is written once. Returns the new configuration.
    """
    path = Path(project_root) / CONFIG_REL
    with writer.LOCK:
        if not path.is_file():
            raise ConfigWriteError(NOT_FOUND, "ai/config.yaml")
        raw = path.read_bytes()
        if revision is not None and revision != revision_of(raw):
            raise ConfigWriteError(REVISED, "ai/config.yaml", changed=True)
        try:
            text = raw.decode("utf-8")
        except UnicodeDecodeError:
            raise ConfigWriteError("ai/config.yaml: not UTF-8 text", "ai/config.yaml") from None
        refusals: dict[str, ConfigWriteError] = {}
        for change in changes:
            try:
                _precheck_tabs(text, change)
            except ConfigWriteError as e:
                refusals.setdefault(e.key, e)
        if refusals:
            raise _combined(list(refusals.values()))
        old = _parse(text)
        new_text, intended = text, old
        refused: list[ConfigWriteError] = []
        for change in changes:
            try:
                new_text, intended = _place(new_text, intended, change)
            except ConfigWriteError as e:
                refused.append(e)
        if refused:
            raise _combined(refused)
        if new_text == text:
            return old
        new = _parse(new_text)
        if new != intended:
            wrong = [c for c in changes if _value_of(new, c) != _value_of(intended, c)]
            raise _combined([ConfigWriteError(OTHER_VALUES, _key_of(c)) for c in wrong or changes[:1]])
        if check is not None:
            check()
        key = _key_of(changes[0])

        def unchanged() -> None:
            """
            The file still holds the bytes read: before the write (a hand
            edit meanwhile) and, change-fede76db FR-04, immediately before
            the rename.
            """
            if path.read_bytes() != raw:
                raise ConfigWriteError(CONCURRENT, key, changed=True)

        unchanged()
        write_atomic(path, new_text.encode("utf-8"), check=unchanged)
        return new


def _key_of(change: dict) -> str:
    kind = change.get("kind")
    if kind == "role":
        return f"roles.{change.get('role')}"
    if kind == "planner":
        return "webui.planner"
    if kind in ("value", "list"):  # change-3da86f31 FR-01
        return ".".join(change["path"])
    return "context.model_context_windows"
