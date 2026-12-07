"""Helpers for the document proposal tests (change-22173e83; prompt-22173e83 T1 to T12).

project(): the services fixture project (fixture_project.build) with
ai/config.yaml and the repository's ai/engine/ linked in, so the writer runs
the real linter as a subprocess. VALID: a valid op create proposal per
document kind (fields and groups the planner supplies).
"""

from __future__ import annotations

import copy
import os
from pathlib import Path

from chat_support import CONFIG
from webui_support import REPO

import fixture_project as fx
from chat import proposals
from manifest import load_manifest, locate_manifest
from services import writer

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))

VALID: dict[str, dict] = {
    "issue": {
        "fields": {"title": "Export fails", "reporter": "operator", "status": "open", "severity": "medium",
                   "type": "bug"},
        "groups": {"source": {"origin": "user_report", "description": "Export stops at row 10."},
                   "affected_scope": {"components": [{"name": "export", "file_path": "src/export.py"}]},
                   "behavior": {"expected": "All rows", "actual": "Ten rows"}}},
    "change": {
        "fields": {"title": "Fix export paging", "author": "planner", "status": "proposed", "priority": "high"},
        "groups": {"source": {"type": "issue", "description": "Paging stops early."},
                   "scope": {"summary": "Page through all rows.",
                             "affected_components": [{"name": "export", "file_path": "src/export.py",
                                                      "change_type": "modify"}]},
                   "rational": {"problem_statement": "Rows lost.", "proposed_solution": "Loop pages."},
                   "technical_details": {"current_behavior": "One page.", "proposed_behavior": "All pages.",
                                         "implementation_approach": "A loop."}}},
    "prompt": {
        "fields": {"task_type": "code_generation", "source_ref": "change-00000000", "target_profile": "claude_code"},
        "groups": {"specification": {"description": "Loop over pages."},
                   "design": {"components": [{"name": "export", "type": "function", "purpose": "Page loop"}]},
                   "deliverable": {"files": [{"path": "src/export.py", "content": "modified"}]}}},
    "test": {
        "fields": {"title": "Export test", "author": "planner", "status": "planned", "type": "unit",
                   "priority": "medium"},
        "groups": {"source": {"test_target": "export"}, "scope": {"description": "Every row exported."},
                   "test_cases": [{"case_id": "TC-001", "description": "Twenty rows", "category": "positive"}]}},
    "result": {
        "fields": {"title": "Export result", "executor": "engine", "status": "passed"},
        "groups": {"execution": {"timestamp": "2026-12-07T10:00:00"},
                   "summary": {"total_cases": 1, "passed": 1, "failed": 0, "pass_rate": "100%"}}},
    "audit": {
        "fields": {"title": "Export audit", "mode": "strategic", "class": "verification", "status": "open",
                   "auditor": "planner"},
        "groups": {"scope": {"target": "src/", "criteria": ["error_handling"]},
                   "findings": {"low": [{"location": "src/export.py:1", "description": "Nit."}]}}},
}


def project(tmp_path: Path) -> Path:
    root = fx.build(tmp_path / "proj", MANIFEST)
    (root / "ai" / "config.yaml").write_text(CONFIG)
    os.symlink(REPO / "ai" / "engine", root / "ai" / "engine")
    return root


def args(kind: str, uuid: str | None, **changes) -> dict:
    out = {"op": "create", "doc": kind, "uuid": uuid, "summary": f"New {kind}.",
           **copy.deepcopy(VALID[kind])}
    if kind == "prompt" and uuid:
        out["fields"]["source_ref"] = f"change-{uuid}"
    out.update(changes)
    return out


def create(root: Path, kind: str, uuid: str | None, pid: str = "p-00000001", **changes) -> dict:
    """Validate and write an op create proposal; returns writer.apply's result."""
    proposal, problems = proposals.validate(root, MANIFEST, args(kind, uuid, **changes))
    assert problems == [], problems
    return writer.apply(root, MANIFEST, proposal, pid)


def snapshot(root: Path) -> dict[str, bytes]:
    """Every file under ai/workspace/ and ai/approvals.yaml with its bytes."""
    out = {}
    for base in (root / "ai" / "workspace",):
        for dirpath, _dirs, files in os.walk(base):
            for name in files:
                path = Path(dirpath) / name
                out[str(path.relative_to(root))] = path.read_bytes()
    approvals = root / "ai" / "approvals.yaml"
    out["ai/approvals.yaml"] = approvals.read_bytes() if approvals.exists() else b""
    return out
