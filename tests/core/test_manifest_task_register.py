"""Manifest task_register: loader (change-af917615 FR-01, prompt-af917615 T1).

Copies of the software-engineering manifest are written to a temporary model
folder whose other entries link to the real model folder, as in
test_manifest_documents.py. No network.
"""

from __future__ import annotations

import copy
import os

import pytest
import yaml

import manifest as M

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(REPO, "ai", "governance", "software-engineering")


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
    p.write_text(yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return str(p)


def test_t1_shipped_block_valid():
    """T1: the shipped manifest's task_register equals design §10.2."""
    m = M.load_manifest(os.path.join(MODEL_DIR, "manifest.yaml"))
    tr = m.task_register
    assert tr is not None
    assert tr.statuses == ["Active", "Planned", "Open — not raised", "Deferred", "Parked"]
    assert tr.initial == "Open — not raised" and tr.linked == "Active"
    assert tr.paused == ["Deferred", "Parked"]
    assert tr.reason_required == ["defer", "park", "drop"]
    assert tr.actions == {"Open — not raised": ["plan", "defer", "park", "drop", "start"],
                          "Planned": ["defer", "park", "drop", "start"],
                          "Active": ["defer", "park"], "Deferred": ["resume"], "Parked": ["resume"]}


def test_t1_without_block_valid(tmp_path):
    """T1: a manifest without task_register stays valid; the rules are None."""
    data = _data()
    del data["task_register"]
    assert M.load_manifest(_write(tmp_path, data)).task_register is None


@pytest.mark.parametrize("change, field", [
    (lambda tr: tr["actions"]["Planned"].append("launch"), "task_register.actions.Planned"),
    (lambda tr: tr.__setitem__("reason_required", ["defer", "explode"]), "task_register.reason_required"),
    (lambda tr: tr.__setitem__("initial", "Waiting"), "task_register.initial"),
    (lambda tr: tr.__setitem__("linked", "Busy"), "task_register.linked"),
    (lambda tr: tr.__setitem__("paused", ["Deferred", "Frozen"]), "task_register.paused"),
    (lambda tr: tr["actions"].__setitem__("Frozen", ["resume"]), "task_register.actions"),
    (lambda tr: tr.__setitem__("statuses", []), "task_register.statuses"),
    (lambda tr: tr.__setitem__("statuses", ["Active", 3]), "task_register.statuses"),
    (lambda tr: tr.__setitem__("actions", ["plan"]), "task_register.actions"),
])
def test_t1_invalid_names_key(tmp_path, change, field):
    """T1: an unknown action, an initial status not among the statuses, ...: the error names the key."""
    data = copy.deepcopy(_data())
    change(data["task_register"])
    with pytest.raises(M.ManifestError) as e:
        M.load_manifest(_write(tmp_path, data))
    assert f": {field}: " in str(e.value)


def test_t1_block_not_mapping(tmp_path):
    data = _data()
    data["task_register"] = ["Active"]
    with pytest.raises(M.ManifestError, match=r": task_register: must be a mapping"):
        M.load_manifest(_write(tmp_path, data))
