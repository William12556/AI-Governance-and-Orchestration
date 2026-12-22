"""The control names of the web GUI guide (change-3a3db5d6 FR-08; prompt-3a3db5d6 G14)."""

from __future__ import annotations

import re

import pytest

from webui_support import REPO

from services import activity

WEBUI = REPO / "ai" / "webui"
GUIDE = WEBUI / "doc" / "guide-webui.md"
SHELL = ["static/index.html", "static/app.js", "static/chat.js", "static/chat-settings.js"]
SCREENS = {"4": "dashboard", "5": "items", "6": "docs", "7": "tasks", "8": "engine", "9": "tests", "10": "audits",
           "11": "logs", "12": "git", "13": "settings", "14": "help"}

# Bold words of the guide that head a list entry, a paragraph or a term; they name no control
TERMS = {
    "1": {"You, the operator,", "The planner", "The engine"},
    "3": {"Header", "Navigation", "Context panel", "Chat region", "Tips"},
    "4": {"Engine card", "Engine context budget card", "Git card", "Planner card"},
    "6": {"Proposals"},
    "8": {"Left-over audit index"},
    "13": {"Draft and Save", "Tabs", "Layouts that Save refuses", "Rendering to the trace", "Framework path and Release"},
    "15": {"Project session", "Work item session"},
}
# Names of controls of another screen or of the chat that the section mentions
ELSEWHERE = {
    ("3", "Show mouse-over tips"): "help", ("6", "Show in Documents"): "chat", ("15", "Planner session"): "items",
    ("15", "Write with planner"): "items", ("15", "New work item"): "items", ("15", "Review and approve"): "items",
}


def _code(section: str, name: str) -> str:
    """The source of the screen that the section describes, without comments."""
    screen = ELSEWHERE.get((section, name), SCREENS.get(section, "chat"))
    paths = SHELL if screen == "chat" else [f"src/plugins/{screen}/screen.js"]
    text = "\n".join((WEBUI / p).read_text(encoding="utf-8") for p in paths)
    return re.sub(r"(?m)(^|\s)//.*$", r"\1", re.sub(r"/\*.*?\*/|<!--.*?-->", "", text, flags=re.S))


def _bold() -> list[tuple[str, str]]:
    out, section = [], ""
    for line in GUIDE.read_text(encoding="utf-8").splitlines():
        head = re.match(r"## (\d+)\.0 ", line)
        section = head.group(1) if head else section
        out += [(section, b.rstrip(":")) for b in re.findall(r"\*\*(.+?)\*\*", line)]
    return list(dict.fromkeys(out))


def _is_label(name: str, code: str) -> bool:
    """A text of the code is the name, or starts with it and goes on with a value, a mark or, for a search field, its scope."""
    more = r"(?: [▾›▴‹]| ?\$\{|: \$\{| )?" if name != "Search" else " "
    return re.search(rf"['\"`>] ?{re.escape(name)}(?:{more})(?:['\"`<}}\w])" if name == "Search"
                     else rf"['\"`>] ?{re.escape(name)}{more}(?:['\"`<]|(?<=\$\{{))", code) is not None


@pytest.mark.parametrize("section,name", _bold(), ids=lambda v: v)
def test_g14_a_control_or_heading_has_this_name(section, name):
    if name in TERMS.get(section, ()):
        return
    assert _is_label(name, _code(section, name)), f"§{section}.0: no control is named {name!r}"


def test_g14_the_exceptions_are_used():
    found = set(_bold())
    assert not [(s, n) for s, names in TERMS.items() for n in names if (s, n) not in found]
    assert not [key for key in ELSEWHERE if key not in found]


def test_g14_the_names_of_the_new_controls_stand_in_the_guide():
    found = set(_bold())
    for want in (("4", "Summarise the project"), ("4", "Activity"), ("4", "Open proposal"), ("4", "Open audit"),
                 ("5", "Write with planner"), ("5", "Related"), ("6", "Show in Documents"), ("15", "Show in Documents")):
        assert want in found, want
    assert f"the last {activity.SHOWN} actions" in GUIDE.read_text(encoding="utf-8")


def test_g14_a_wrong_name_is_found():
    code = _code("4", "x")
    assert not _is_label("Show", code) and not _is_label("Open revie", code) and _is_label("Open review", code)
