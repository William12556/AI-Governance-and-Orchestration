"""Template metadata of the governance model manifest (change-b82c3087, prompt-b82c3087 T1).

The documents: block of manifest.yaml must equal the rule of design-7d400678
v1.4 §14.0 applied to each template's YAML block (the first fenced yaml
block after the '## Template' heading).
"""

from __future__ import annotations

import os
import re

import pytest
import yaml

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MODEL_DIR = os.path.join(REPO, "ai", "governance", "software-engineering")
GENERATED = ("id", "date", "iteration", "coupled_docs")
NOT_GROUPS = ("version_history", "metadata")
KINDS = ("issue", "change", "prompt", "test", "result", "audit")


def _documents() -> dict:
    with open(os.path.join(MODEL_DIR, "manifest.yaml"), encoding="utf-8") as fh:
        return yaml.safe_load(fh)["documents"]


def _template_block(rel: str) -> dict:
    with open(os.path.join(MODEL_DIR, rel), encoding="utf-8") as fh:
        text = fh.read()
    after = text[re.search(r"^## Template[ \t]*$", text, re.M).end():]
    body = re.search(r"^```yaml[ \t]*\n(.*?)^```[ \t]*$", after, re.M | re.S).group(1)
    return yaml.safe_load(body)


def _rule(block: dict, root: str) -> dict:
    """design-7d400678 v1.4 §14.0: generated, fields and groups from a template block."""
    root_keys = list(block[root])
    generated = [k for k in GENERATED if k in root_keys]
    return {
        "generated": generated,
        "fields": [k for k in root_keys if k not in generated],
        "groups": {k: (list(v) if isinstance(v, dict) else [])
                   for k, v in block.items() if k != root and k not in NOT_GROUPS},
    }


def test_t1_kinds_in_order():
    """change-b82c3087 FR-01: one entry per kind, in the order of the prompt."""
    assert tuple(_documents()) == KINDS


@pytest.mark.parametrize("kind", KINDS)
def test_t1_metadata_follows_the_rule(kind):
    """change-b82c3087 FR-01: root, generated, fields and groups equal the rule's result."""
    spec = _documents()[kind]
    block = _template_block(spec["template"])
    assert spec["root"] in block and isinstance(block[spec["root"]], dict)
    assert list(block)[0] == spec["root"]
    expected = _rule(block, spec["root"])
    assert spec["generated"] == expected["generated"]
    assert spec["fields"] == expected["fields"]
    assert spec["groups"] == expected["groups"]
    assert list(spec["groups"]) == list(expected["groups"])  # template order


@pytest.mark.parametrize("kind", KINDS)
def test_t1_folder_prefix_and_approval(kind):
    """change-b82c3087 FR-01: folder in workspace_folders, prefix per P00.10, approval status."""
    with open(os.path.join(MODEL_DIR, "manifest.yaml"), encoding="utf-8") as fh:
        data = yaml.safe_load(fh)
    spec = data["documents"][kind]
    assert spec["folder"] in data["workspace_folders"]
    assert spec["prefix"] == kind
    assert spec["root"] == f"{kind}_info"
    expected = {"from": "proposed", "to": "approved"} if kind == "change" else {"from": None, "to": None}
    assert spec["approval_status"] == expected
