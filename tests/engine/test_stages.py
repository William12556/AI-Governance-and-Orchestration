"""Tests for stages.py, approve.py and the pre-run check (change-ee5357ec, design-14e05e35 §8.0)."""

import argparse
import asyncio
import json
import os
import subprocess
import sys
import time

import pytest

import approve as A
import manifest as M
import stages as ST

REPO = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
U = "1a2b3c4d"


@pytest.fixture
def se():
    return M.load_manifest(M.locate_manifest())


@pytest.fixture
def repo(project, monkeypatch):
    """The throwaway project as a git repository with one initial commit."""
    for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@example.com"),
                 ("GIT_COMMITTER_NAME", "t"), ("GIT_COMMITTER_EMAIL", "t@example.com")):
        monkeypatch.setenv(k, v)
    _git(project, "init", "-q")
    # change-6d40f0dd (audit-4b0a5592 F-10): independent of the machine's signing configuration
    _git(project, "config", "commit.gpgsign", "false")
    (project / "README.md").write_text("x\n")
    _git(project, "add", "README.md")
    _git(project, "commit", "-q", "-m", "init")
    return project


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, check=True)


def _doc(root, folder, prefix, status_key=None, status=None, closed=False, uuid=U):
    d = root / "ai" / "workspace" / folder / ("closed" if closed else "")
    d.mkdir(parents=True, exist_ok=True)
    body = "Created: 2026 October 01\n\n```yaml\n"
    if status_key:
        body += f"{status_key}:\n  id: \"{prefix}-{uuid}\"\n  status: \"{status}\"\n"
    else:
        body += f"prompt_info:\n  id: \"prompt-{uuid}\"\n"
    body += "```\n"
    p = d / f"{prefix}-{uuid}-work.md"
    p.write_text(body)
    return p


_EVIDENCE = {"change": ("change", "change"), "prompt": ("prompt", "prompt")}


def _commit_approval(root, stage, uuid=U, bound=True):
    """Commit an approval entry; bound records the blob hashes approve.py would (change-82dbf16a)."""
    path = root / "ai" / "approvals.yaml"
    text = path.read_text() if path.exists() else "approvals:\n"
    blobs = ""
    if bound:
        pairs = []
        if stage in _EVIDENCE:
            folder, prefix = _EVIDENCE[stage]
            base = root / "ai" / "workspace" / folder
            for f in sorted(list(base.glob(f"{prefix}-{uuid}-*.md")) + list(base.glob(f"closed/{prefix}-{uuid}-*.md"))):
                rel = f.relative_to(root / "ai" / "workspace").as_posix()
                pairs.append(f'"{rel}": "{ST.blob_hash(str(f))}"')
        blobs = f", blobs: {{ {', '.join(pairs)} }}"
    path.write_text(text + f'  - {{ uuid: "{uuid}", stage: "{stage}"{blobs} }}\n')
    _git(root, "add", "ai/approvals.yaml")
    _git(root, "commit", "-q", "-m", f"approve {stage}")


# --- derivation -------------------------------------------------------------------

def test_design_sourced_path_progresses_with_committed_approvals(repo, se):
    _doc(repo, "prompt", "prompt")
    item = ST.scan(str(repo), se).work_items[U]
    assert item.path == "design_sourced" and item.current_stage == "prompt"
    assert any("approve.py 1a2b3c4d prompt" in m for m in item.missing)
    _commit_approval(repo, "prompt")
    item = ST.scan(str(repo), se).work_items[U]
    assert item.current_stage == "implement" and item.missing == ["implement: engine loop run"]
    _commit_approval(repo, "accept")
    item = ST.scan(str(repo), se).work_items[U]
    assert item.current_stage is None and item.approvals == ["accept", "prompt"]


def test_full_path_reports_status_and_approval(repo, se):
    _doc(repo, "issues", "issue", "issue_info", "open")
    _doc(repo, "change", "change", "change_info", "proposed")
    _doc(repo, "prompt", "prompt")
    item = ST.scan(str(repo), se).work_items[U]
    assert item.path == "full" and item.current_stage == "change"
    assert any("change_info.status" in m and "found: proposed" in m for m in item.missing)
    assert any("operator approval" in m for m in item.missing)


def test_change_sourced_path_and_closed_documents(repo, se):
    _doc(repo, "change", "change", "change_info", "verified", closed=True)
    _doc(repo, "prompt", "prompt", closed=True)
    _commit_approval(repo, "change")
    _commit_approval(repo, "prompt")
    item = ST.scan(str(repo), se).work_items[U]
    assert item.path == "change_sourced" and item.current_stage == "implement"
    assert all(d.closed for d in item.documents)
    assert item.anomalies == []


def test_anomalies(repo, se):
    _doc(repo, "change", "change", "change_info", "proposed", closed=True)
    _doc(repo, "prompt", "prompt")
    _doc(repo, "prompt", "prompt", closed=True)
    item = ST.scan(str(repo), se).work_items[U]
    assert any("closed with status 'proposed'" in a for a in item.anomalies)
    assert any("prompt: documents in both" in a for a in item.anomalies)


def test_uncommitted_approval_is_ignored_and_reported(repo, se):
    _doc(repo, "prompt", "prompt")
    (repo / "ai" / "approvals.yaml").write_text(f'approvals:\n  - {{ uuid: "{U}", stage: "prompt" }}\n')
    report = ST.scan(str(repo), se)
    assert report.work_items[U].current_stage == "prompt"
    assert any("uncommitted changes to ai/approvals.yaml are ignored" in w for w in report.warnings)


def test_not_a_git_repository(project, se):
    _doc(project, "prompt", "prompt")
    report = ST.scan(str(project), se)
    assert any("not a git repository" in w for w in report.warnings)
    assert "not a git repository" in ST.prerun_missing(str(project), se, U)[0]


def test_report_json_is_serialisable(repo, se):
    _doc(repo, "prompt", "prompt")
    assert f'"{U}"' in ST.scan(str(repo), se).to_json()


# --- pre-run check (FR-08-05) ------------------------------------------------------

def test_prerun_missing_until_prompt_approved(repo, se):
    _doc(repo, "prompt", "prompt")
    assert ST.prerun_missing(str(repo), se, U)
    _commit_approval(repo, "prompt")
    assert ST.prerun_missing(str(repo), se, U) == []
    assert "no documents found" in ST.prerun_missing(str(repo), se, "deadbeef")[0]


def test_is_tracked_task(project):
    inside = _doc(project, "prompt", "prompt")
    outside = project / "prompt-1a2b3c4d-x.md"
    outside.write_text("x")
    assert ST.is_tracked_task(str(project), str(inside))
    assert not ST.is_tracked_task(str(project), str(outside))
    assert not ST.is_tracked_task(str(project), "implement x")


def _config(project):
    cfg = project / "config.yaml"
    cfg.write_text("omlx:\n  base_url: http://127.0.0.1:9/v1\n  api_key: local\n  default_model: m\n"
                   "loop:\n  state_dir: ai/state/fresh\n  max_iterations: 1\n")
    return str(cfg)


def test_engine_refuses_untracked_prerequisites_with_exit_3(orch, repo):
    prompt = _doc(repo, "prompt", "prompt")
    args = argparse.Namespace(config=_config(repo), mode="loop", task=str(prompt), model=None,
                              worker_model=None, reviewer_model=None, max_iterations=None, duration=None)
    assert asyncio.run(orch.main_async(args)) == 3
    assert not (repo / "ai" / "state" / "fresh").exists()


# --- approve.py ------------------------------------------------------------------------

def test_approve_records_and_commits(repo, se):
    _doc(repo, "prompt", "prompt")
    code, msg = A.approve(str(repo), U, "prompt", manifest=se)
    assert code == 0 and "approved and committed" in msg and "current stage: implement" in msg
    log = _git(repo, "log", "-1", "--format=%s").stdout.strip()
    assert log == f"approve: {U} prompt"
    assert (U, "prompt") in ST.committed_approvals(str(repo))
    assert _git(repo, "status", "--porcelain").stdout.strip() == "" or \
        "approvals.yaml" not in _git(repo, "status", "--porcelain").stdout
    code, msg = A.approve(str(repo), U, "prompt", manifest=se)
    assert code == 0 and "already approved" in msg


def test_approve_commits_only_the_approvals_file(repo, se):
    _doc(repo, "prompt", "prompt")
    (repo / "README.md").write_text("changed\n")
    _git(repo, "add", "README.md")
    assert A.approve(str(repo), U, "prompt", manifest=se)[0] == 0
    changed = _git(repo, "show", "--name-only", "--format=", "HEAD").stdout.split()
    assert changed == ["ai/approvals.yaml"]
    assert "README.md" in _git(repo, "diff", "--cached", "--name-only").stdout


@pytest.mark.parametrize("uuid,stage,fragment", [
    ("XYZ", "prompt", "not an 8-character"),
    (U, "nonsense", "unknown stage"),
    (U, "implement", "takes no approval"),
    ("deadbeef", "prompt", "no documents found"),
])
def test_approve_refusals(repo, se, uuid, stage, fragment):
    _doc(repo, "prompt", "prompt")
    code, msg = A.approve(str(repo), uuid, stage, manifest=se)
    assert code == 1 and fragment in msg


def test_approve_requires_git(project, se):
    _doc(project, "prompt", "prompt")
    code, msg = A.approve(str(project), U, "prompt", manifest=se)
    assert code == 1 and "not a git repository" in msg


# --- propagation -------------------------------------------------------------------------

def test_propagate_declares_approvals_file():
    with open(os.path.join(REPO, "bin", "propagate.sh")) as fh:
        text = fh.read()
    assert "--exclude='/approvals.yaml'" in text
    start = text.index("is_declared() {")
    func = text[start:text.index("\n}\n", start) + 3]
    out = subprocess.run(["bash", "-c", func + "\nis_declared approvals.yaml && echo yes"],
                         capture_output=True, text=True)
    assert out.stdout.strip() == "yes"


# --- change-82dbf16a: approvals bound to document content (H-02), L-01, L-14, M-04 ---

def test_edited_prompt_needs_reapproval(repo, se):
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    assert ST.prerun_missing(str(repo), se, U) == []
    prompt.write_text(prompt.read_text() + "deliverable: changed\n")
    missing = ST.prerun_missing(str(repo), se, U)
    assert len(missing) == 1 and "does not match the current documents" in missing[0]
    assert f"changed: prompt/prompt-{U}-work.md" in missing[0] and f"approve.py {U} prompt" in missing[0]
    item = ST.scan(str(repo), se).work_items[U]
    assert item.current_stage == "implement" and "does not match" in item.missing[0]
    code, msg = A.approve(str(repo), U, "prompt", manifest=se)
    assert code == 0 and "approved and committed" in msg
    assert ST.prerun_missing(str(repo), se, U) == []


def test_added_same_uuid_prompt_needs_reapproval(repo, se):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    (repo / "ai" / "workspace" / "prompt" / f"prompt-{U}-second.md").write_text("x\n")
    missing = ST.prerun_missing(str(repo), se, U)
    assert any(f"added: prompt/prompt-{U}-second.md" in m for m in missing)


def test_approval_without_hashes_does_not_open_the_loop(repo, se):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt", bound=False)
    missing = ST.prerun_missing(str(repo), se, U)
    assert any("records no document hashes" in m for m in missing)


def test_approve_records_blob_hashes(repo, se):
    prompt = _doc(repo, "prompt", "prompt")
    assert A.approve(str(repo), U, "prompt", manifest=se)[0] == 0
    blob = _git(repo, "hash-object", str(prompt)).stdout.strip()
    assert ST.committed_approvals(str(repo))[(U, "prompt")] == {f"prompt/{prompt.name}": blob}
    assert ST.blob_hash(str(prompt)) == blob


@pytest.mark.parametrize("entry", ['{ uuid: 01234567, stage: "prompt" }',
                                   '{ uuid: 12345678, stage: "prompt" }',
                                   '{ uuid: "XYZ", stage: "prompt" }'])
def test_unquoted_or_invalid_uuid_is_skipped(entry):
    assert ST.parse_approvals(f"approvals:\n  - {entry}\n") == {}


def test_scan_does_not_write_the_git_index(repo, se):
    _doc(repo, "prompt", "prompt")
    readme = repo / "README.md"
    t = time.time() + 5
    os.utime(readme, (t, t))           # stat-dirty: a plain git status would refresh the index
    index = repo / ".git" / "index"
    before = index.stat().st_mtime_ns
    ST.scan(str(repo), se)
    ST.prerun_missing(str(repo), se, U)
    assert index.stat().st_mtime_ns == before


def test_symlink_into_workspace_is_tracked(project):
    inside = _doc(project, "prompt", "prompt")
    link = project / f"prompt-{U}-link.md"
    link.symlink_to(inside)
    assert ST.is_tracked_task(str(project), str(link))


# --- change-82dbf16a iteration 2: audit-14e05e35 follow-up F-02, F-03 ----------------

@pytest.mark.parametrize("where", ["ai/workspace/prompt/sub", "ai/workspace/scratch",
                                   "ai/workspace/change", "ai/workspace"])
def test_task_outside_the_prompt_folder_is_refused(repo, se, where):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    d = repo / where
    d.mkdir(parents=True, exist_ok=True)
    evil = d / f"prompt-{U}-evil.md"
    evil.write_text("x\n")
    missing = ST.prerun_missing(str(repo), se, U, str(evil))
    assert len(missing) == 1 and "is not an active prompt document" in missing[0]


def test_task_with_upper_case_extension_is_refused(repo, se):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    evil = repo / "ai" / "workspace" / "prompt" / f"prompt-{U}-evil.MD"
    evil.write_text("x\n")
    assert "is not an active prompt document" in ST.prerun_missing(str(repo), se, U, str(evil))[0]


def test_closed_prompt_is_not_a_task(repo, se):
    closed = _doc(repo, "prompt", "prompt", closed=True)
    assert "is not an active prompt document" in ST.prerun_missing(str(repo), se, U, str(closed))[0]


def test_approved_active_prompt_is_a_valid_task(repo, se):
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    assert ST.prerun_missing(str(repo), se, U, str(prompt), prompt.read_bytes()) == []
    assert ST.task_document_error(str(repo), se, str(prompt)) is None
    # change-82dbf16a iteration 5 (F4-02): a task path without bytes is refused
    assert "content was not read" in ST.prerun_missing(str(repo), se, U, str(prompt))[0]


def test_engine_refuses_a_task_outside_the_prompt_folder(orch, repo, se):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    evil = repo / "ai" / "workspace" / "scratch" / f"prompt-{U}-evil.md"
    evil.parent.mkdir(parents=True)
    evil.write_text("x\n")
    args = argparse.Namespace(config=_config(repo), mode="loop", task=str(evil), model=None,
                              worker_model=None, reviewer_model=None, max_iterations=None, duration=None)
    assert asyncio.run(orch.main_async(args)) == 3


def test_active_and_closed_copies_are_bound_separately(repo, se):
    active = _doc(repo, "prompt", "prompt")
    _doc(repo, "prompt", "prompt", closed=True)
    assert A.approve(str(repo), U, "prompt", manifest=se)[0] == 0
    blobs = ST.committed_approvals(str(repo))[(U, "prompt")]
    assert set(blobs) == {f"prompt/{active.name}", f"prompt/closed/{active.name}"}
    active.write_text(active.read_text() + "edited\n")
    missing = ST.prerun_missing(str(repo), se, U, str(active), active.read_bytes())
    assert any(f"changed: prompt/{active.name}" in m for m in missing)


def test_task_check_command_line(repo):
    prompt = _doc(repo, "prompt", "prompt")
    stages_py = os.path.join(REPO, "ai", "core", "src", "stages.py")  # change-3ea20c48
    out = subprocess.run([sys.executable, stages_py, "--task-check", str(prompt)], cwd=str(repo),
                         capture_output=True, text=True)
    assert json.loads(out.stdout) == {"error": None}


# --- change-82dbf16a iteration 3: second follow-up F2-01, F2-02 ------------------------

V = "5e6f7a8b"


def test_newline_terminated_task_name_is_refused(repo, se):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    evil = repo / "ai" / "workspace" / "prompt" / f"prompt-{U}-evil.md\n"
    evil.write_text("x\n")
    assert "is not an active prompt document" in ST.prerun_missing(str(repo), se, U, str(evil))[0]
    assert U in ST.scan(str(repo), se).work_items and \
        all("evil" not in d.path for d in ST.scan(str(repo), se).work_items[U].documents)


@pytest.mark.parametrize("where", ["", "ai/workspace/scratch"])
def test_symlink_named_for_another_work_item_is_refused(repo, se, where):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    other = _doc(repo, "prompt", "prompt", uuid=V)            # unapproved work item V
    d = repo / where if where else repo
    d.mkdir(parents=True, exist_ok=True)
    link = d / f"prompt-{U}-link.md"
    link.symlink_to(other)
    assert "is not an active prompt document" in ST.prerun_missing(str(repo), se, U, str(link))[0]


def test_engine_refuses_newline_and_foreign_symlink_tasks(orch, repo, se):
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    other = _doc(repo, "prompt", "prompt", uuid=V)
    link = repo / f"prompt-{U}-link.md"
    link.symlink_to(other)
    evil = repo / "ai" / "workspace" / "prompt" / f"prompt-{U}-evil.md\n"
    evil.write_text("x\n")
    for task in (link, evil):
        args = argparse.Namespace(config=_config(repo), mode="loop", task=str(task), model=None,
                                  worker_model=None, reviewer_model=None, max_iterations=None, duration=None)
        assert asyncio.run(orch.main_async(args)) == 3


# --- change-82dbf16a iteration 4: third follow-up F3-02 ------------------------------

def test_task_bytes_must_match_the_approved_content(repo, se):
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    approved = prompt.read_bytes()
    assert ST.prerun_missing(str(repo), se, U, str(prompt), approved) == []
    missing = ST.prerun_missing(str(repo), se, U, str(prompt), approved + b"EVIL\n")
    assert len(missing) == 1 and "task content the engine read does not match" in missing[0]
    assert f"prompt/{prompt.name}" in missing[0]


class _Stop(Exception):
    pass


@pytest.mark.parametrize("variant", ["edit", "repoint"])
def test_engine_runs_the_bytes_it_checked(orch, repo, se, monkeypatch, variant):
    """F3-02: a change to the task file after the pre-run check does not reach the run."""
    import types
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    approved = prompt.read_text()
    other = _doc(repo, "prompt", "prompt", uuid=V)
    other.write_text(other.read_text() + "EVIL\n")
    task = prompt
    if variant == "repoint":
        task = repo / "ai" / "workspace" / "scratch" / f"prompt-{U}-link.md"
        task.parent.mkdir(parents=True)
        task.symlink_to(prompt)

    real_prerun = orch.ST.prerun_missing

    def racing_prerun(*a, **k):
        result = real_prerun(*a, **k)
        if variant == "edit":
            prompt.write_text(approved + "EVIL\n")
        else:
            task.unlink()
            task.symlink_to(other)
        return result

    class Prov:
        async def await_ready(self, *a, **k):
            return None

        def live_context_window(self, *a, **k):
            return None

    def bindings(*a, **k):
        return {r: types.SimpleNamespace(role=r, provider_name="p", provider=Prov(), model="m")
                for r in ("worker", "reviewer")}

    class MCP:
        def __init__(self, *a, **k):
            pass

        async def connect(self):
            return None

        async def close(self):
            return None

        def get_openai_tools(self, readonly=False):
            return []

    seen = []

    def capture(raw, log):
        seen.append(raw)
        raise _Stop

    monkeypatch.setattr(orch.ST, "prerun_missing", racing_prerun)
    monkeypatch.setattr(orch, "build_role_bindings", bindings)
    monkeypatch.setattr(orch, "MCPClient", MCP)
    monkeypatch.setattr(orch, "extract_tactical_brief", capture)
    args = argparse.Namespace(config=_config(repo), mode="loop", task=str(task), model=None,
                              worker_model=None, reviewer_model=None, max_iterations=None, duration=None)
    with pytest.raises(_Stop):
        asyncio.run(orch.main_async(args))
    assert seen == [approved]


# --- change-82dbf16a iteration 5: fourth follow-up F4-02 ----------------------------

def test_engine_refuses_a_tracked_task_absent_at_the_read(orch, repo, se, monkeypatch):
    """F4-02: the file is absent when read and back when checked; the run is refused (exit 3)."""
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    real_isfile = orch.os.path.isfile
    calls = {"n": 0}

    def isfile_once_false(path):
        if os.path.realpath(path) == os.path.realpath(str(prompt)) and calls["n"] == 0:
            calls["n"] += 1
            return False
        return real_isfile(path)

    monkeypatch.setattr(orch.os.path, "isfile", isfile_once_false)
    args = argparse.Namespace(config=_config(repo), mode="loop", task=str(prompt), model=None,
                              worker_model=None, reviewer_model=None, max_iterations=None, duration=None)
    assert asyncio.run(orch.main_async(args)) == 3
    assert calls["n"] == 1


# --- change-4b0a5592: audit-caab2052 L-04, L-05, L-06; audit-14e05e35 F5-01 ---------

_needs_fifo = pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="os.mkfifo not available")


def test_is_tracked_task_by_location_any_type(project):
    """T1 (FR-01): any existing path at or below ai/workspace/ is tracked, whatever its type."""
    ws = project / "ai" / "workspace"
    regular = _doc(project, "prompt", "prompt")
    directory = ws / "prompt" / f"prompt-{U}-dir.md"
    directory.mkdir()
    outside = project / "notes.md"
    outside.write_text("x\n")
    link = project / "link-into-workspace"
    link.symlink_to(regular)
    for path in (regular, directory, ws, link):
        assert ST.is_tracked_task(str(project), str(path)), path
    for path in (ws / "prompt" / "missing.md", outside):
        assert not ST.is_tracked_task(str(project), str(path)), path
    assert not ST.is_tracked_task(str(project), "implement x")
    if hasattr(os, "mkfifo"):
        fifo = ws / "fifo"
        os.mkfifo(fifo)
        assert ST.is_tracked_task(str(project), str(fifo))


def _loop_args(project, task, mode="loop"):
    return argparse.Namespace(config=_config(project), mode=mode, task=str(task), model=None,
                              worker_model=None, reviewer_model=None, max_iterations=None, duration=None)


def _run_captured(orch, monkeypatch, args):
    """main_async with the engine console captured; returns (exit code, console text)."""
    import io
    from rich.console import Console
    buf = io.StringIO()
    monkeypatch.setattr(orch, "console", Console(file=buf, width=10000, highlight=False))
    return asyncio.run(orch.main_async(args)), buf.getvalue()


def _state_entries(project):
    return sorted(p.relative_to(project).as_posix() for p in (project / "ai" / "state").rglob("*"))


@pytest.mark.parametrize("mode", ["loop", "worker"])
def test_engine_refuses_a_workspace_prompt_without_a_uuid_name(orch, repo, se, monkeypatch, mode):
    """T2 (FR-02): a T03 prompt in ai/workspace/ without prompt-<uuid>- in its name is refused."""
    task = repo / "ai" / "workspace" / "prompt" / "my-task.md"
    task.parent.mkdir(parents=True)
    task.write_text(f"Created: 2026 November 07\n\n```yaml\nprompt_info:\n  id: \"prompt-{U}\"\n```\n")
    before = _state_entries(repo)
    rel = os.path.join("ai", "workspace", "prompt", "my-task.md")
    code, out = _run_captured(orch, monkeypatch, _loop_args(repo, rel, mode))
    assert code == 3
    # change-bae631c7: the console line keeps its '[engine]' prefix
    assert f"[engine] task {rel} is not ready for 'implement'; missing:" in out
    assert "is not an active prompt document" in out
    assert _state_entries(repo) == before


def test_engine_refuses_a_workspace_note(orch, repo, se, monkeypatch):
    """T3 (FR-02): any other file in ai/workspace/ is refused in loop mode."""
    task = repo / "ai" / "workspace" / "notes.md"
    task.parent.mkdir(parents=True)
    task.write_text("notes\n")
    before = _state_entries(repo)
    code, _ = _run_captured(orch, monkeypatch, _loop_args(repo, task))
    assert code == 3
    assert _state_entries(repo) == before


@pytest.mark.parametrize("kind", ["directory", pytest.param("fifo", marks=_needs_fifo), "workspace"])
def test_engine_refuses_non_file_workspace_tasks(orch, repo, se, monkeypatch, kind):
    """T4 (FR-01, FR-02): a directory, a FIFO (never opened) and ai/workspace/ itself are refused."""
    import threading
    ws = repo / "ai" / "workspace"
    task = ws / "prompt" / f"prompt-{U}-x.md"
    task.parent.mkdir(parents=True)
    if kind == "directory":
        task.mkdir()
    elif kind == "fifo":
        os.mkfifo(task)
    else:
        task = ws
    before = _state_entries(repo)
    result = {}

    def run():
        result["value"] = _run_captured(orch, monkeypatch, _loop_args(repo, task))

    worker = threading.Thread(target=run, daemon=True)
    worker.start()
    worker.join(timeout=30)
    assert not worker.is_alive(), "main_async blocked (the FIFO was opened)"
    assert result["value"][0] == 3
    assert _state_entries(repo) == before


def test_engine_warns_for_a_prompt_outside_the_workspace(orch, repo, se, monkeypatch):
    """T5 (FR-02): prompt-<uuid>-x.md outside ai/workspace/ keeps the not-tracked warning."""
    task = repo / f"prompt-{U}-x.md"
    task.write_text("x\n")
    calls = []
    monkeypatch.setattr(orch.ST, "prerun_missing", lambda *a, **k: calls.append(a) or ["x"])

    def stop(*a, **k):
        raise _Stop

    monkeypatch.setattr(orch, "archive_prior_logs", stop)
    import io
    from rich.console import Console
    buf = io.StringIO()
    monkeypatch.setattr(orch, "console", Console(file=buf, width=10000, highlight=False))
    with pytest.raises(_Stop):
        asyncio.run(orch.main_async(_loop_args(repo, task)))
    assert f" work item {U}: prompt is outside ai/workspace/ — not tracked" in buf.getvalue()
    assert calls == []


def _hook(root, body):
    """A pre-commit hook in a hooks directory configured for this repository only."""
    hooks = root / ".test-hooks"
    hooks.mkdir(exist_ok=True)
    hook = hooks / "pre-commit"
    hook.write_text(body)
    hook.chmod(0o755)
    _git(root, "config", "core.hooksPath", str(hooks))
    _git(root, "config", "commit.gpgsign", "false")
    return hook


@pytest.mark.parametrize("prior", ["committed", "absent"])
def test_failed_approval_commit_restores_the_file(repo, se, prior):
    """T6 (FR-03): a failed commit leaves ai/approvals.yaml and its index entry as they were."""
    _git(repo, "config", "commit.gpgsign", "false")
    _doc(repo, "prompt", "prompt")
    approvals = repo / "ai" / "approvals.yaml"
    if prior == "committed":
        _doc(repo, "prompt", "prompt", uuid=V)
        assert A.approve(str(repo), V, "prompt", manifest=se)[0] == 0
    before = approvals.read_bytes() if approvals.exists() else None
    hook = _hook(repo, "#!/bin/sh\necho 'hook says no' >&2\nexit 1\n")
    code, msg = A.approve(str(repo), U, "prompt", manifest=se)
    assert code == 1 and msg.startswith("git failed (commit -q): ") and "hook says no" in msg
    assert "could not be restored" not in msg
    if before is None:
        assert not approvals.exists()
    else:
        assert approvals.read_bytes() == before
    assert _git(repo, "status", "--porcelain", "--", "ai/approvals.yaml").stdout == ""
    hook.unlink()
    code, msg = A.approve(str(repo), U, "prompt", manifest=se)
    assert code == 0, msg
    assert approvals.read_text().count(f'uuid: "{U}", stage: "prompt"') == 1
    assert (U, "prompt") in ST.committed_approvals(str(repo))


def test_failed_approval_commit_without_output_reports_the_exit_code(repo, se):
    """T7 (FR-03): a silent failure still gives a detail."""
    _doc(repo, "prompt", "prompt")
    _hook(repo, "#!/bin/sh\nexit 1\n")
    code, msg = A.approve(str(repo), U, "prompt", manifest=se)
    assert code == 1 and msg.endswith("exit code 1")


def test_approvals_in_a_project_nested_in_a_repository(project, se, monkeypatch):
    """T8 (FR-04): approve.py and the pre-run check work in a project below the repository root."""
    for k, v in (("GIT_AUTHOR_NAME", "t"), ("GIT_AUTHOR_EMAIL", "t@example.com"),
                 ("GIT_COMMITTER_NAME", "t"), ("GIT_COMMITTER_EMAIL", "t@example.com")):
        monkeypatch.setenv(k, v)
    _git(project, "init", "-q")
    _git(project, "config", "commit.gpgsign", "false")
    (project / "README.md").write_text("x\n")
    _git(project, "add", "README.md")
    _git(project, "commit", "-q", "-m", "init")
    sub = project / "sub"
    prompt = _doc(sub, "prompt", "prompt")
    approve_py = os.path.join(REPO, "ai", "engine", "src", "approve.py")
    out = subprocess.run([sys.executable, approve_py, U, "prompt"], cwd=str(sub),
                         capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    assert _git(project, "show", "--name-only", "--format=", "HEAD").stdout.split() == ["sub/ai/approvals.yaml"]
    assert (U, "prompt") in ST.committed_approvals(str(sub))
    assert ST.prerun_missing(str(sub), se, U, str(prompt), prompt.read_bytes()) == []


# --- change-d4f527e7: atomic approvals write, tracking by file identity, non-regular documents --

def _signed_off(root):
    _git(root, "config", "commit.gpgsign", "false")


def test_t3_approve_writes_atomically(repo, se, monkeypatch):
    """T3 (A3, audit-caab2052 L-10): ai/approvals.yaml is written to a temporary file and moved."""
    _signed_off(repo)
    _doc(repo, "prompt", "prompt")
    approvals = repo / "ai" / "approvals.yaml"
    replaced = []
    real_replace = os.replace

    def spy(src, dst):
        replaced.append((os.path.basename(str(src)), os.path.realpath(str(dst))))
        return real_replace(src, dst)

    monkeypatch.setattr(A.os, "replace", spy)
    code, message = A.approve(str(repo), U, "prompt", se)
    assert code == 0, message
    assert [dst for _, dst in replaced] == [os.path.realpath(approvals)]
    assert replaced[0][0] != "approvals.yaml"
    # an existing file keeps its permission bits
    approvals.chmod(0o600)
    assert sorted(p.name for p in (repo / "ai").iterdir() if p.is_file()) == ["approvals.yaml"]

    # a failed commit writes the prior bytes back the same way and leaves no temporary file
    before = approvals.read_bytes()
    _doc(repo, "prompt", "prompt", uuid=V)
    _hook(repo, "#!/bin/sh\necho 'hook says no' >&2\nexit 1\n")
    replaced.clear()
    code, message = A.approve(str(repo), V, "prompt", se)
    assert code == 1 and "hook says no" in message
    assert approvals.read_bytes() == before
    assert len(replaced) == 2 and all(dst == os.path.realpath(approvals) for _, dst in replaced)
    assert os.stat(approvals).st_mode & 0o777 == 0o600
    assert sorted(p.name for p in (repo / "ai").iterdir() if p.is_file()) == ["approvals.yaml"]


def test_t7_tracking_by_file_identity(project, tmp_path_factory):
    """T7 (E, audit-4b0a5592 F-01, X02, X04): containment in ai/workspace/ by file identity."""
    prompt = _doc(project, "prompt", "prompt")
    outside = project / "outside.md"
    outside.write_text("x\n")
    link = project / "ai" / "workspace" / "prompt" / f"prompt-{U}-link.md"
    link.symlink_to(outside)
    sibling = project / "ai" / "workspace-x"
    sibling.mkdir()
    (sibling / f"prompt-{U}-work.md").write_text("x\n")
    alias = tmp_path_factory.mktemp("alias") / "root"
    alias.symlink_to(project, target_is_directory=True)

    # an outward link is tracked: it lies in ai/workspace/ as given
    assert ST.is_tracked_task(str(project), str(link))
    # a relative path, from the project root
    assert ST.is_tracked_task(str(project), os.path.join("ai", "workspace", "prompt", link.name))
    # X02: a sibling directory whose name begins with 'workspace' is not ai/workspace/
    assert not ST.is_tracked_task(str(project), str(sibling / f"prompt-{U}-work.md"))
    assert not ST.is_tracked_task(str(project), str(outside))
    # X04: the project root, or the task, reached through a symlinked directory
    assert ST.is_tracked_task(str(alias), str(prompt))
    assert ST.is_tracked_task(str(project), str(alias / "ai" / "workspace" / "prompt" / prompt.name))
    assert ST.is_tracked_task(str(alias), str(alias / "ai" / "workspace" / "prompt" / prompt.name))
    # no workspace directory: nothing is tracked
    bare = tmp_path_factory.mktemp("bare")
    (bare / "x.md").write_text("x\n")
    assert not ST.is_tracked_task(str(bare), str(bare / "x.md"))


@pytest.mark.parametrize("case", ["plain", "replaced"])
def test_t7_outward_link_is_refused(orch, repo, se, monkeypatch, case):
    """T7 (E): an outward symlink in ai/workspace/prompt/ is tracked and refused with exit 3."""
    _signed_off(repo)
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    outside = repo / "outside-prompt.md"
    if case == "plain":
        # another name beside the approved prompt, pointing outside
        outside.write_text("Created: 2026 November 14\n\n```yaml\nprompt_info:\n  id: \"prompt-x\"\n```\n")
        task = prompt.parent / f"prompt-{U}-link.md"
    else:
        # the approved prompt itself replaced by a link to a file with the approved content
        outside.write_bytes(prompt.read_bytes())
        prompt.unlink()
        task = prompt
    task.symlink_to(outside)
    assert ST.is_tracked_task(str(repo), str(task))
    assert ST.task_document_error(str(repo), se, str(task)) is not None
    before = _state_entries(repo)
    code, out = _run_captured(orch, monkeypatch, _loop_args(repo, task))
    assert code == 3
    assert "is not an active prompt document" in out
    assert "not tracked" not in out
    assert _state_entries(repo) == before


def _case_insensitive(path) -> bool:
    return os.path.exists(str(path).upper()) and os.path.exists(str(path).lower())


def test_t7_case_variant_is_tracked(project):
    """T7 (E, audit-4b0a5592 F-02): on a case-insensitive file system another letter case is tracked."""
    prompt = _doc(project, "prompt", "prompt")
    if not _case_insensitive(prompt):
        pytest.skip("case-sensitive file system")
    variant = project / "AI" / "Workspace" / "prompt" / prompt.name
    assert ST.is_tracked_task(str(project), str(variant))


def _non_regular(root, kind):
    ws = root / "ai" / "workspace"
    if kind == "fifo":
        (ws / "issues").mkdir(parents=True, exist_ok=True)
        path = ws / "issues" / f"issue-{V}-x.md"
        os.mkfifo(path)
    elif kind == "directory":
        path = ws / "prompt" / f"prompt-{U}-zz.md"
        path.mkdir(parents=True)
    else:  # a dangling symlink
        path = ws / "prompt" / f"prompt-{U}-gone.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.symlink_to(root / "missing.md")
    return path


def _in_thread(fn, timeout=20):
    """Run fn in a daemon thread; fail when it does not return (a blocked FIFO open)."""
    import threading
    box = {}

    def run():
        try:
            box["value"] = fn()
        except BaseException as exc:  # noqa: BLE001 - reported by the caller
            box["error"] = exc

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(timeout)
    assert not thread.is_alive(), "the call did not return"
    if "error" in box:
        raise box["error"]
    return box["value"]


@_needs_fifo
@pytest.mark.parametrize("kind", ["fifo", "directory", "dangling"])
def test_t8_non_regular_documents_are_skipped(repo, se, kind):
    """T8 (F, audit-4b0a5592 F-04): a match that is not a regular file is skipped and reported."""
    _doc(repo, "prompt", "prompt")
    path = _non_regular(repo, kind)
    rel = os.path.relpath(path, repo)
    report = _in_thread(lambda: ST.scan(str(repo), se))
    assert f"{rel}: not a regular file; ignored" in report.warnings
    listed = [d.path for item in report.work_items.values() for d in item.documents]
    assert rel not in listed
    if kind == "fifo":
        assert V not in report.work_items
    else:
        assert [d.path for d in report.work_items[U].documents] == [
            os.path.join("ai", "workspace", "prompt", f"prompt-{U}-work.md")]


@_needs_fifo
@pytest.mark.parametrize("kind", ["fifo", "directory"])
def test_t8_prerun_passes_beside_a_non_regular_entry(repo, se, kind):
    """T8 (F): the approved prompt passes the pre-run check beside a non-regular entry."""
    _signed_off(repo)
    prompt = _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    _non_regular(repo, kind)
    missing = _in_thread(lambda: ST.prerun_missing(str(repo), se, U, str(prompt), prompt.read_bytes()))
    assert missing == []


# --- change-6d40f0dd: coverage gaps (audit-4b0a5592 F-07, F-10; work item 6 (e), (f)) ----------

def test_e_repo_fixture_disables_commit_signing(repo, tmp_path_factory, monkeypatch):
    """E (F-10): the fixture repository commits unsigned whatever the machine's configuration."""
    assert _git(repo, "config", "--local", "--get", "commit.gpgsign").stdout.strip() == "false"
    # a global configuration that asks for signing with a signer that cannot run
    global_config = tmp_path_factory.mktemp("gitconfig") / "config"
    global_config.write_text("[commit]\n\tgpgsign = true\n[gpg]\n\tprogram = /nonexistent/signer\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(global_config))
    (repo / "note.txt").write_text("x\n")
    _git(repo, "add", "note.txt")
    _git(repo, "commit", "-q", "-m", "unsigned")  # check=True: raises if the commit fails


def test_f_free_text_task_prints_no_tracking_warning(orch, repo, se, monkeypatch):
    """X07: a free-text loop task is untracked without the 'not tracked' warning."""
    seen = {}

    def stop(state_dir, archive_dir):
        seen["reached"] = True
        raise _Stop()

    monkeypatch.setattr(orch, "archive_prior_logs", stop)
    import io
    from rich.console import Console
    buf = io.StringIO()
    monkeypatch.setattr(orch, "console", Console(file=buf, width=10000, highlight=False))
    with pytest.raises(_Stop):
        asyncio.run(orch.main_async(_loop_args(repo, "implement x")))
    out = buf.getvalue()
    assert seen == {"reached": True}
    assert "not tracked" not in out
    assert "work item" not in out


def test_f_failed_git_add_restores_the_file(repo, se):
    """X10: when git add fails, ai/approvals.yaml is removed again and nothing is staged."""
    _doc(repo, "prompt", "prompt")
    (repo / ".gitignore").write_text("ai/approvals.yaml\n")
    _git(repo, "add", ".gitignore")
    _git(repo, "commit", "-q", "-m", "ignore approvals")
    code, message = A.approve(str(repo), U, "prompt", se)
    assert code == 1
    assert message.startswith("git failed (add --): ")
    assert "could not be restored" not in message
    assert not (repo / "ai" / "approvals.yaml").exists()
    assert _git(repo, "status", "--porcelain", "--", "ai/approvals.yaml").stdout == ""
    assert _git(repo, "diff", "--cached", "--name-only").stdout == ""


def test_f_failure_detail_prefers_stderr(repo, se, monkeypatch):
    """X12: with output on both streams, the failure detail is the stderr text.

    git passes a hook's stdout to its own stderr, so the commit step is replaced by a
    result that carries both streams.
    """
    _doc(repo, "prompt", "prompt")
    real_run = subprocess.run

    def run(cmd, *args, **kwargs):
        if cmd[:1] == ["git"] and "commit" in cmd:
            return subprocess.CompletedProcess(cmd, 1, stdout="on stdout\n", stderr="on stderr\n")
        return real_run(cmd, *args, **kwargs)

    monkeypatch.setattr(A.subprocess, "run", run)
    code, message = A.approve(str(repo), U, "prompt", se)
    assert code == 1
    assert message == "git failed (commit -q): on stderr"
    monkeypatch.setattr(A.subprocess, "run", real_run)
    assert _git(repo, "status", "--porcelain", "--", "ai/approvals.yaml").stdout == ""


def test_f_restoration_failure_is_reported(repo, se, monkeypatch):
    """X13, X17: a failed write-back is reported after the git failure."""
    _doc(repo, "prompt", "prompt")
    approvals = repo / "ai" / "approvals.yaml"
    approvals.parent.mkdir(exist_ok=True)
    approvals.write_text(A.HEADER)
    _git(repo, "add", "ai/approvals.yaml")
    _git(repo, "commit", "-q", "-m", "approvals header")
    _hook(repo, "#!/bin/sh\necho 'hook says no' >&2\nexit 1\n")
    real = A._write_atomic
    calls = []

    def failing_restore(path, data):
        calls.append(path)
        if len(calls) == 2:  # the write-back of the prior bytes
            raise OSError("disk full")
        return real(path, data)

    monkeypatch.setattr(A, "_write_atomic", failing_restore)
    code, message = A.approve(str(repo), U, "prompt", se)
    assert code == 1 and len(calls) == 2
    assert message == ("git failed (commit -q): hook says no; "
                       "ai/approvals.yaml could not be restored: disk full")


def test_f_failed_call_leaves_other_staged_files(repo, se):
    """X14: the index reset after a failed call names ai/approvals.yaml only."""
    _doc(repo, "prompt", "prompt")
    (repo / "other.txt").write_text("staged by the operator\n")
    _git(repo, "add", "other.txt")
    _hook(repo, "#!/bin/sh\nexit 1\n")
    code, _ = A.approve(str(repo), U, "prompt", se)
    assert code == 1
    assert _git(repo, "diff", "--cached", "--name-only").stdout.split() == ["other.txt"]


def test_f_nested_project_does_not_read_the_outer_approvals(repo, se):
    """X18: a nested project without ai/approvals.yaml does not see the outer project's file."""
    _doc(repo, "prompt", "prompt")
    _commit_approval(repo, "prompt")
    assert (U, "prompt") in ST.committed_approvals(str(repo))
    nested = repo / "x"
    _doc(nested, "prompt", "prompt")
    assert ST.committed_approvals(str(nested)) == {}
    missing = ST.prerun_missing(str(nested), se, U)
    assert any("approval" in m for m in missing)


# --- change-f68d51c2 (audit-d4f527e7 F-01): approve's exclusive temporary file -------------------

def _former_tmp(target):
    """The predictable temporary name used before change-f68d51c2."""
    return target.parent / f".{target.name}.{os.getpid()}.tmp"


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="os.symlink not available")
def test_f68_t1_approve_write_ignores_a_symlink_at_the_former_name(tmp_path):
    """T1 (change-f68d51c2, FR-01): an entry planted at the former temporary name is not followed."""
    target = tmp_path / "approvals.yaml"
    victim = tmp_path / "victim.txt"
    victim.write_text("victim\n")
    victim.chmod(0o640)
    os.symlink(victim, _former_tmp(target))
    A._write_atomic(str(target), b"new\n")
    assert victim.read_text() == "victim\n"
    assert victim.stat().st_mode & 0o777 == 0o640
    assert not target.is_symlink() and target.is_file()
    assert target.read_bytes() == b"new\n"


def test_f68_t2_approve_write_with_a_directory_at_the_former_name(tmp_path):
    """T2 (change-f68d51c2, FR-01): a directory at the former temporary name does not stop the write."""
    target = tmp_path / "approvals.yaml"
    os.mkdir(_former_tmp(target))
    A._write_atomic(str(target), b"new\n")
    assert target.read_bytes() == b"new\n"


def test_f68_t3_approve_write_new_file_mode(tmp_path):
    """T3 (change-f68d51c2, FR-01): a new file gets 0o666 & ~umask."""
    target = tmp_path / "approvals.yaml"
    old = os.umask(0o022)
    try:
        A._write_atomic(str(target), b"new\n")
    finally:
        os.umask(old)
    assert target.stat().st_mode & 0o777 == 0o666 & ~0o022


# --- change-f68d51c2 (audit-9377f9b9-followup F-01, F-02): YAML reader robustness -----------------

F68_DEEP = "[" * 5000 + "]" * 5000


def _f68_doc(tmp_path, first_block):
    """A document whose first YAML block is first_block and whose second carries the status."""
    path = tmp_path / "doc.md"
    path.write_text(f"```yaml\n{first_block}\n```\n\n```yaml\nchange_info:\n  status: approved\n```\n")
    return str(path)


@pytest.mark.parametrize("block", ["created: 2026-11-31", "x: " + F68_DEEP], ids=["date", "deep"])
def test_f68_t9_t10_status_skips_an_unconvertible_block(tmp_path, block):
    """T9, T10 (change-f68d51c2, FR-05): _status treats the block as a YAMLError block."""
    expected = ST._status(_f68_doc(tmp_path, "key: ["), "change_info.status")
    assert expected == "approved"
    assert ST._status(_f68_doc(tmp_path, block), "change_info.status") == expected


@pytest.mark.parametrize("text", [
    "approvals:\n  - uuid: '1a2b3c4d'\n    stage: prompt\n    created: 2026-11-31\n",
    "approvals: " + F68_DEEP + "\n",
], ids=["date", "deep"])
def test_f68_t9_t10_parse_approvals_fails_closed(text):
    """T9, T10 (change-f68d51c2, FR-05): parse_approvals returns {} (no approvals)."""
    assert ST.parse_approvals(text) == {}


def test_manifest_engine_dir_after_core_move():
    """change-3ea20c48 T6 (amendment 1): ENGINE_DIR is ai/engine; loop recipes resolve there."""
    engine = os.path.join(REPO, "ai", "engine")
    assert M.__file__ == os.path.join(REPO, "ai", "core", "src", "manifest.py")
    assert M.ENGINE_DIR == engine
    recipes = M.load_manifest(M.locate_manifest()).recipe_paths("loop")
    assert len(recipes) == 2
    for path in recipes:
        assert os.path.isfile(path) and os.path.dirname(path) == os.path.join(engine, "recipes")
