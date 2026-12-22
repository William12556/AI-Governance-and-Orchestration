"""Configuration writer of the Settings screen (change-3da86f31 FR-01; prompt-3da86f31 T1 to T6).

Every ai/config.yaml is a fixture text in a temporary folder; no network and
no model.
"""

from __future__ import annotations

import copy
import hashlib
from pathlib import Path

import pytest
import yaml

import atomic
from webui_support import REPO

from services import config_writer as cw

TEMPLATE = (REPO / "ai" / "engine" / "config.template.yaml").read_text(encoding="utf-8")
TARGETS = [
    {"name": "local", "run": "{python} -m pytest -q {targets}", "levels": ["targeted", "full suite"]},
    {"name": "device", "location": "ssh: root@host.local", "prepare": "bin/deploy.sh --stage",
     "run": "ssh root@host.local 'bash /tmp/verify.sh'", "collect": "bin/pull_logs.sh",
     "levels": ["system"], "timeout_seconds": 60},
]


def root_of(tmp_path: Path, text: str | bytes) -> Path:
    (tmp_path / "ai").mkdir(exist_ok=True)
    (tmp_path / "ai" / "config.yaml").write_bytes(text.encode("utf-8") if isinstance(text, str) else text)
    return tmp_path


def read(root: Path) -> str:
    return (root / "ai" / "config.yaml").read_bytes().decode("utf-8")


def value(path: str, v) -> dict:
    return {"kind": "value", "path": path.split("."), "value": v}


def listed(name: str, v) -> dict:
    return {"kind": "list", "path": ["webui", name], "value": v}


def refused(root: Path, *changes: dict, **kwargs) -> cw.ConfigWriteError:
    """The error of a refused write; the file is unchanged."""
    before = read(root)
    with pytest.raises(cw.ConfigWriteError) as e:
        cw.apply_many(root, list(changes), **kwargs)
    assert read(root) == before
    return e.value


# --- T1: the shipped template ---

ALL = ([value(f"loop.{key}", 7 + i) for i, key in enumerate(cw.LOOP_KEYS)]
       + [value("gates.pytest.command", "venv/bin/python -m pytest -x {targets}"), value("webui.port", 8800),
          value("webui.framework_path", "~/GitHub/framework"),
          listed("readable_paths", ["src/", "logs"]), listed("log_patterns", ["logs/*.log"]),
          listed("test_targets", TARGETS),
          {"kind": "role", "role": "worker", "provider": "omlx", "model": "w-1"},
          {"kind": "planner", "provider": "omlx", "model": "p-1"}])


@pytest.mark.parametrize("form", ["lf", "crlf", "no final newline"])
def test_t1_every_new_key_on_the_template(tmp_path, monkeypatch, form):
    text = TEMPLATE if form != "crlf" else TEMPLATE.replace("\n", "\r\n")
    text = text.rstrip("\n") if form == "no final newline" else text
    root = root_of(tmp_path, text)
    writes = []
    original = cw.write_atomic
    monkeypatch.setattr(cw, "write_atomic", lambda *a, **k: (writes.append(1), original(*a, **k)))
    expected = yaml.safe_load(TEMPLATE)
    omlx = expected["omlx"]
    expected["loop"].update({key: 7 + i for i, key in enumerate(cw.LOOP_KEYS)})
    expected["gates"] = {"pytest": {"command": "venv/bin/python -m pytest -x {targets}"}}
    expected["webui"] = {"port": 8800, "framework_path": "~/GitHub/framework", "readable_paths": ["src/", "logs"],
                         "log_patterns": ["logs/*.log"], "test_targets": TARGETS,
                         "planner": {"provider": "omlx", "model": "p-1"}}
    expected["roles"] = {"worker": {"provider": "omlx", "model": "w-1"},
                         "reviewer": {"provider": "omlx", "model": omlx["reviewer_model"]}}
    returned = cw.apply_many(root, ALL)
    after = read(root)
    assert yaml.safe_load(after) == expected == returned
    assert writes == [1]
    if form == "crlf":
        assert after.count("\n") == after.count("\r\n")
    assert after.endswith("\n") == (form != "no final newline")
    # every old line is still there in order; only the six loop lines differ, their comments kept
    new_lines, at, changed = after.splitlines(), 0, []
    for line in text.splitlines():
        if line in new_lines[at:]:
            at = new_lines.index(line, at) + 1
        else:
            changed.append(line)
    assert [c.split(":")[0].strip() for c in changed] == list(cw.LOOP_KEYS)
    for line in changed:
        name, comment = line.split(":")[0], line[line.index("#"):]
        assert any(n.startswith(name + ":") and n.endswith(comment) for n in new_lines)


def test_t1_equal_text_is_not_written(tmp_path, monkeypatch):
    root = root_of(tmp_path, TEMPLATE)
    monkeypatch.setattr(cw, "write_atomic", lambda *a, **k: pytest.fail("written"))
    assert cw.apply_many(root, [value("loop.max_iterations", 5)]) == yaml.safe_load(TEMPLATE)
    assert cw.apply_many(root, []) == yaml.safe_load(TEMPLATE)
    assert cw.apply_many(root, [value("webui.framework_path", None)]) == yaml.safe_load(TEMPLATE)


# --- T2: replace and remove ---

SCALARS = [
    ("loop:\n  a: 1\n  max_iterations:  5   # note\n# end\n", "loop.max_iterations", 6,
     "loop:\n  a: 1\n  max_iterations:  6   # note\n# end\n"),
    ("loop:\n  max_iterations:   # none yet\n  a: 1\n", "loop.max_iterations", 6,
     "loop:\n  max_iterations: 6   # none yet\n  a: 1\n"),
    ("webui:\n    port: '8731' # q\n", "webui.port", 9000, "webui:\n    port: 9000 # q\n"),
    ("webui:\n  framework_path: ~/old  # clone\n  port: 1\n", "webui.framework_path", "/n # x",
     'webui:\n  framework_path: "/n # x"  # clone\n  port: 1\n'),
    ("webui:\n  framework_path: ~/old  # clone\n  # next\n  port: 1\n", "webui.framework_path", None,
     "webui:\n  # next\n  port: 1\n"),
    ("gates:\n  pytest:\n    command: a 'b # c' {targets}\n    timeout_seconds: 5\n", "gates.pytest.command", None,
     "gates:\n  pytest:\n    timeout_seconds: 5\n"),
    ("gates:\n  python: x\n", "gates.pytest.command", "p {targets}",
     'gates:\n  pytest:\n    command: "p {targets}"\n  python: x\n'),
    ("gates:\n  pytest:\n    timeout_seconds: 5\n", "gates.pytest.command", "p {targets}",
     'gates:\n  pytest:\n    command: "p {targets}"\n    timeout_seconds: 5\n'),
    ("webui:   # empty\n  # a comment\n\nx: 1\n", "webui.port", 9000,
     "webui:   # empty\n  port: 9000\n  # a comment\n\nx: 1\n"),
    ("a: 1", "webui.port", 9000, "a: 1\n\nwebui:\n  port: 9000"),
    ("webui:", "webui.port", 9000, "webui:\n  port: 9000"),
    ("webui:\n  python: x\n  framework_path: y", "webui.framework_path", None, "webui:\n  python: x"),
]


@pytest.mark.parametrize("text, path, new, expected", SCALARS)
def test_t2_scalar(tmp_path, text, path, new, expected):
    root = root_of(tmp_path, text)
    cw.apply(root, value(path, new))
    assert read(root) == expected


LISTS = [
    ("webui:\n  readable_paths: [src/, 'a # b']   # note\n  # next\n  port: 1\n",
     'webui:\n  readable_paths: ["x"]   # note\n  # next\n  port: 1\n'),
    ("webui:\n  readable_paths:   # note\n    - src/\n\n    - tests/\n\n  # next\n  port: 1\n",
     'webui:\n  readable_paths: ["x"]   # note\n\n  # next\n  port: 1\n'),
    ("webui:\n  readable_paths:\n  - src/\n  - tests/\n  # next\n  port: 1\n",
     'webui:\n  readable_paths: ["x"]\n  # next\n  port: 1\n'),
    ("webui:\n  readable_paths: [src/,\n    tests/\n  ]\n# end\nx: 1\n",
     'webui:\n  readable_paths: ["x"]\n# end\nx: 1\n'),
    ("webui:\n  port: 1\n  readable_paths:\n  - src/\n  - tests/",
     'webui:\n  port: 1\n  readable_paths: ["x"]'),
    ("webui:\n  port: 1\n  readable_paths:\n# end\n", 'webui:\n  port: 1\n  readable_paths: ["x"]\n# end\n'),
    ("webui:\n  port: 1\n", 'webui:\n  readable_paths: ["x"]\n  port: 1\n'),
]


@pytest.mark.parametrize("text, expected", LISTS)
def test_t2_list(tmp_path, text, expected):
    root = root_of(tmp_path, text)
    cw.apply(root, listed("readable_paths", ["x"]))
    assert read(root) == expected


def test_t2_test_targets(tmp_path):
    root = root_of(tmp_path, "webui:\n  test_targets:   # ours\n  - {name: a, run: r, levels: [l]}\n  port: 1\n")
    cw.apply(root, listed("test_targets", TARGETS))
    assert read(root) == (
        'webui:\n  test_targets:   # ours\n'
        '    - name: "local"\n      run: "{python} -m pytest -q {targets}"\n'
        '      levels: ["targeted", "full suite"]\n'
        '    - name: "device"\n      location: "ssh: root@host.local"\n      prepare: "bin/deploy.sh --stage"\n'
        '      run: "ssh root@host.local \'bash /tmp/verify.sh\'"\n      collect: "bin/pull_logs.sh"\n'
        '      levels: ["system"]\n      timeout_seconds: 60\n  port: 1\n')
    cw.apply(root, listed("test_targets", []))
    assert read(root) == "webui:\n  test_targets: []   # ours\n  port: 1\n"


def test_t2_last_child_removed_and_set_again(tmp_path):
    text = "gates:\n  pytest:   # ours\n    command: x {targets}\n# end\n"
    root = root_of(tmp_path, text)
    assert cw.apply(root, value("gates.pytest.command", None)) == {"gates": {"pytest": None}}
    assert read(root) == "gates:\n  pytest:   # ours\n# end\n"
    assert cw.apply(root, value("gates.pytest.command", "y {targets}"))["gates"] == {
        "pytest": {"command": "y {targets}"}}
    assert read(root) == 'gates:\n  pytest:   # ours\n    command: "y {targets}"\n# end\n'


# --- T3: refusals ---

LIST = listed("readable_paths", ["x"])
PORT = value("webui.port", 9000)
GATE = value("gates.pytest.command", "x {targets}")
LOOP = value("loop.max_iterations", 6)
REFUSED = {
    "comment line in a list": ("webui:\n  readable_paths:\n    - a\n    # c\n    - b\n", LIST,
                               "webui.readable_paths"),
    "comment after an item": ("webui:\n  readable_paths:\n    - a # c\n", LIST, "webui.readable_paths"),
    "comment after a plain text with quotes": (
        "webui:\n  test_targets:\n  - run: ssh h 'x # y'\n    name: a\n    levels: [l]\n",
        listed("test_targets", TARGETS), "webui.test_targets"),
    "comment in a flow list": ("webui:\n  readable_paths: [a,\n    b] # c\n", LIST, "webui.readable_paths"),
    "flow parent": ("webui: { port: 8731 }\n", PORT, "webui"),
    "null parent": ("webui: null\n", PORT, "webui"),
    "flow gate": ("gates:\n  pytest: { command: y }\n", GATE, "gates.pytest"),
    "gate that is no mapping": ("gates:\n  pytest: y\n", GATE, "gates.pytest"),
    "block scalar": ("gates:\n  pytest:\n    command: |\n      y\n", GATE, "gates.pytest.command"),
    "folded scalar in a list": ("webui:\n  readable_paths:\n  - >\n    a\n", LIST, "webui.readable_paths"),
    "continued plain scalar": ("gates:\n  pytest:\n    command: y\n      z\n", GATE, "gates.pytest.command"),
    "continued quoted scalar": ('gates:\n  pytest:\n    command: "y\n  z"\n', GATE, "gates.pytest.command"),
    "value on the next line": ("webui:\n  port:\n    8731\n", PORT, "webui.port"),
    "anchor on the value": ("webui:\n  port: &p 8731\nx: *p\n", PORT, "webui.port"),
    "alias as the value": ("x: &p 8731\nwebui:\n  port: *p\n", PORT, "webui.port"),
    "alias in a list": ("x: &p a\nwebui:\n  readable_paths:\n  - *p\n", LIST, "webui.readable_paths"),
    "anchor on the parent": ("webui: &w\n  port: 1\n", PORT, "webui"),
    "anchor on the gate": ("gates:\n  pytest: &g\n    command: y\n", GATE, "gates.pytest"),
    "merge key": ("x: &m {port: 1}\nwebui:\n  <<: *m\n  python: y\n", PORT, "webui.port"),
    "tab": ("webui:\n\tport: 1\n", PORT, "webui"),
    "duplicate key": ("loop:\n  max_iterations: 1\n  max_iterations: 2\n", LOOP, "loop.max_iterations"),
    "duplicate parent": ("loop:\n  max_iterations: 1\nloop:\n  max_iterations: 2\n", LOOP, "loop"),
    "duplicate key in an entry": ("webui:\n  test_targets:\n  - name: a\n    name: b\n",
                                  listed("test_targets", TARGETS), "webui.test_targets"),
    "quoted parent": ('"loop":\n  max_iterations: 1\n', LOOP, "loop"),
    "quoted gate": ('gates:\n  "pytest":\n    command: y\n', GATE, "gates.pytest"),
    "quoted key": ('loop:\n  "max_iterations": 1\n', LOOP, "loop.max_iterations"),
    "byte order mark": ("\ufeffloop:\n  max_iterations: 1\n", LOOP, "loop"),
    "parent only inside a text": ('x: "a\nloop:\n b"\n', LOOP, "loop"),
    "a mapping as value": ("webui:\n  port:\n    a: 1\n", PORT, "webui.port"),
    "a text as list": ("webui:\n  readable_paths: a\n", LIST, "webui.readable_paths"),
}


@pytest.mark.parametrize("name", REFUSED)
def test_t3_layout_refused(tmp_path, name):
    text, change, key = REFUSED[name]
    e = refused(root_of(tmp_path, text), change)
    assert (e.status, e.key) == (409, key)
    assert e.message.startswith(key)
    assert e.errors == [{"key": key, "message": e.message, "status": 409}]


def test_t3_comment_message(tmp_path):
    e = refused(root_of(tmp_path, REFUSED["comment line in a list"][0]), LIST)
    assert "comments inside this list would be lost; edit ai/config.yaml by hand" in e.message


def test_t3_layout_elsewhere_in_the_parent_is_no_reason(tmp_path):
    """An anchor, a comment or an '&&' next to the changed key stays as it is."""
    text = ("x: &m {provider: a}\nwebui:\n  planner: *m\n  test_targets:\n  # c\n  - name: a\n"
            "    run: a && *b\n    levels: [l]\n  port: 1\n")
    root = root_of(tmp_path, text)
    cw.apply(root, PORT)
    assert read(root) == text.replace("port: 1", "port: 9000")


@pytest.mark.parametrize("change", [
    value("loop.preflight_check", 1), value("webui.python", "x"), value("gates.python", "x"),
    value("gates.pytest.timeout_seconds", 5), value("providers.omlx.api_key", "x"), value("webui.port", None),
    value("webui.port", "8731"), value("webui.port", True), value("loop.max_iterations", 1.5),
    value("webui.readable_paths", "x"), {"kind": "list", "path": ["webui", "port"], "value": [1]},
    listed("readable_paths", None), listed("readable_paths", [1]), listed("test_targets", ["x"]),
    listed("test_targets", [{"name": "a", "shell": "x"}]), {"kind": "value", "path": "webui", "value": 1},
    {"kind": "value", "value": 1}, {"kind": "other"}, {}])
def test_t3_path_or_type_refused(tmp_path, change):
    assert refused(root_of(tmp_path, TEMPLATE), change).status == 400


# --- T4: all or nothing (V-05) ---

def test_t4_every_refusal_is_reported(tmp_path):
    text = "loop:\n  max_iterations: 1\nwebui:\n  port: &p 1\n  readable_paths:\n  - a # c\n"
    e = refused(root_of(tmp_path, text), PORT, LOOP, LIST)
    assert [(x["key"], x["status"]) for x in e.errors] == [("webui.port", 409), ("webui.readable_paths", 409)]
    assert e.status == 409


def test_t4_one_change_that_alters_another_value_names_the_key(tmp_path, monkeypatch):
    root = root_of(tmp_path, "loop:\n  max_iterations: 1\n")
    monkeypatch.setattr(cw, "edit_path", lambda text, path, v: text.replace("1", "2"))
    e = refused(root, LOOP)
    assert (e.message, e.key) == (cw.OTHER_VALUES, "loop.max_iterations")


# --- T5: a file that changed ---

def test_t5_revision(tmp_path):
    root = root_of(tmp_path, TEMPLATE)
    revision = hashlib.sha256(TEMPLATE.encode()).hexdigest()
    e = refused(root, LOOP, revision="0" * 64)
    assert (e.status, e.message, e.changed) == (
        409, "ai/config.yaml changed since the draft was opened; not written", True)
    assert cw.apply_many(root, [LOOP], revision=revision)["loop"]["max_iterations"] == 6
    assert refused(root, LOOP, revision=revision).changed


@pytest.mark.parametrize("when", ["check", "rename"])
def test_t5_write_by_another_process(tmp_path, monkeypatch, when):
    root = root_of(tmp_path, TEMPLATE)
    other = TEMPLATE + "# other\n"

    def meanwhile(*_):
        (root / "ai" / "config.yaml").write_text(other, encoding="utf-8")
    if when == "rename":
        original = atomic.os.chmod
        monkeypatch.setattr(atomic.os, "chmod", lambda *a: (original(*a), meanwhile()))
    with pytest.raises(cw.ConfigWriteError) as e:
        cw.apply_many(root, [LOOP], meanwhile if when == "check" else None)
    assert (e.value.status, e.value.message, e.value.changed) == (409, cw.CONCURRENT, True)
    assert read(root) == other


def test_t5_check_refuses(tmp_path):
    root = root_of(tmp_path, TEMPLATE)

    def check():
        raise RuntimeError("busy")
    with pytest.raises(RuntimeError, match="busy"):
        cw.apply_many(root, [LOOP], check)
    assert read(root) == TEMPLATE


# --- T6: strings ---

def test_t6_strings_are_read_back_equal(tmp_path):
    odd = 'a "b" \'c\' \\ d\\n # e: f, [g] {h} & *i ü 日本 🛠 - ? | > % @ ` ~ null'
    targets = [{"name": odd, "location": odd, "run": odd, "levels": [odd, "no", "1", "- x"]}]
    changes = [listed("test_targets", targets), listed("log_patterns", [odd, ": x", "yes"]),
               value("webui.framework_path", odd), value("gates.pytest.command", odd)]
    root = root_of(tmp_path, TEMPLATE)
    before = copy.deepcopy(yaml.safe_load(TEMPLATE))
    cw.apply_many(root, changes)
    got = yaml.safe_load(read(root))
    assert got.pop("webui") == {"framework_path": odd, "log_patterns": [odd, ": x", "yes"], "test_targets": targets}
    assert got.pop("gates") == {"pytest": {"command": odd}}
    assert got == before
    assert "ü 日本 🛠" in read(root)
