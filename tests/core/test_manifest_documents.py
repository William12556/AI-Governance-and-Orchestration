"""Manifest documents: loader (change-b82c3087, prompt-b82c3087 T2, T3).

Copies of the software-engineering manifest are written to a temporary model
folder whose other entries (templates/, recipes/, ...) link to the real model
folder. No network.
"""

from __future__ import annotations

import copy
import os

import pytest
import yaml

import manifest as M

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(REPO, "ai", "governance", "software-engineering")
KINDS = ("issue", "change", "prompt", "test", "result", "audit")


def _data() -> dict:
    with open(os.path.join(MODEL_DIR, "manifest.yaml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def _write(tmp_path, data) -> str:
    d = tmp_path / "governance" / "model"
    d.mkdir(parents=True)
    for name in os.listdir(MODEL_DIR):
        if name != "manifest.yaml":
            os.symlink(os.path.join(MODEL_DIR, name), d / name)
    p = d / "manifest.yaml"
    p.write_text(yaml.safe_dump(data, sort_keys=False))
    return str(p)


# --- T2 ---

def test_b82_t2_se_manifest_documents():
    """change-b82c3087 FR-02: the shipped manifest gives six kinds with absolute template paths."""
    m = M.load_manifest(os.path.join(MODEL_DIR, "manifest.yaml"))
    assert tuple(m.documents) == KINDS
    for kind, spec in m.documents.items():
        assert isinstance(spec, M.DocumentSpec) and spec.kind == kind
        assert os.path.isabs(spec.template) and os.path.isfile(spec.template)
        assert spec.root == f"{kind}_info" and spec.prefix == kind
        assert isinstance(spec.groups, dict)
    change = m.documents["change"]
    assert (change.approval_from, change.approval_to) == ("proposed", "approved")
    assert (m.documents["issue"].approval_from, m.documents["issue"].approval_to) == (None, None)
    assert m.documents["issue"].generated == ["id", "date", "iteration", "coupled_docs"]
    assert m.documents["audit"].generated == ["id", "date"]
    assert m.documents["result"].folder == "test/result"


# --- T3 ---

def _set(key, value):
    def apply(d):
        d["documents"]["issue"][key] = value
    return apply


def _del(key):
    def apply(d):
        del d["documents"]["issue"][key]
    return apply


def _append(key, value):
    def apply(d):
        d["documents"]["issue"][key].append(value)
    return apply


def _group(name, value):
    def apply(d):
        d["documents"]["issue"]["groups"][name] = value
    return apply


def _subkey(group, value):
    def apply(d):
        d["documents"]["issue"]["groups"][group].append(value)
    return apply


def _top(value):
    def apply(d):
        d["documents"] = value
    return apply


INVALID = [
    ("not-a-mapping", _top([1]), "documents"),
    ("missing-template", _del("template"), "documents.issue.template"),
    ("template-not-found", _set("template", "templates/T99-nope.md"), "documents.issue.template"),
    ("root-nope", _set("root", "nope"), "documents.issue.root"),
    ("field-nope", _append("fields", "nope"), "documents.issue.fields"),
    ("generated-nope", _append("generated", "nope"), "documents.issue.generated"),
    ("group-nope", _group("nope", []), "documents.issue.groups"),
    ("group-subkey-nope", _subkey("source", "nope"), "documents.issue.groups"),
    ("folder-nowhere", _set("folder", "nowhere"), "documents.issue.folder"),
    ("prefix-Bad1", _set("prefix", "Bad1"), "documents.issue.prefix"),
    ("approval-from-list", _set("approval_status", {"from": [1], "to": None}),
     "documents.issue.approval_status"),
]


@pytest.mark.parametrize("mutate,field", [(m, f) for _, m, f in INVALID], ids=[i for i, _, _ in INVALID])
def test_b82_t3_invalid_documents(tmp_path, mutate, field):
    """change-b82c3087 FR-02: ManifestError names the file and documents.<kind>.<key>."""
    data = copy.deepcopy(_data())
    mutate(data)
    path = _write(tmp_path, data)
    with pytest.raises(M.ManifestError) as exc:
        M.load_manifest(path)
    msg = str(exc.value)
    assert msg.startswith(f"{path}: {field}")


def test_b82_t3_without_documents_loads(tmp_path):
    """change-b82c3087 FR-02: a manifest without documents: loads with documents == {}."""
    data = copy.deepcopy(_data())
    del data["documents"]
    m = M.load_manifest(_write(tmp_path, data))
    assert m.documents == {}
    assert m.loop_stage().id == "implement"


def test_b82_t3_manifest_imports_no_core_module():
    """change-b82c3087 (amendment 1): manifest.py imports no other module of ai/core/src/."""
    src = os.path.join(REPO, "ai", "core", "src")
    own = {f[:-3] for f in os.listdir(src) if f.endswith(".py")}
    with open(os.path.join(src, "manifest.py"), encoding="utf-8") as fh:
        lines = [line.split() for line in fh if line.startswith(("import ", "from "))]
    imported = {words[1].split(".")[0] for words in lines}
    assert not imported & own
