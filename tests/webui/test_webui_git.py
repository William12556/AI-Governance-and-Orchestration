"""Git service, Git routes and the POST route security of the engine and git
plugins (change-4ada53af FR-04; prompt-4ada53af V16 to V19, V24 for the
Git screen).

The service tests use a temporary repository cloned from a bare remote, with
a second clone that moves the remote. git runs with a local identity set in
each repository's config, so no global configuration is needed.
"""

from __future__ import annotations

import asyncio
import os
import re
import subprocess
from pathlib import Path

import pytest

from proposal_support import project as proposal_project
from webui_support import HOST_HEADER, PORT, REPO, TOKEN, headers, load_server, with_client

from services import git as git_service

ORIGIN = f"http://{HOST_HEADER}"
GIT_JS = REPO / "ai" / "webui" / "src" / "plugins" / "git" / "screen.js"
U = "aaaaaaa1"
CHANGE = f"ai/workspace/change/change-{U}-alpha.md"
PROMPT = f"ai/workspace/prompt/prompt-{U}-alpha.md"


def sh(cwd: Path, *args: str) -> str:
    proc = subprocess.run(["git", *args], cwd=str(cwd), capture_output=True, text=True,
                          env={**os.environ, "GIT_TERMINAL_PROMPT": "0", "GIT_EDITOR": "true"})
    assert proc.returncode == 0, proc.stderr
    return proc.stdout


def identity(repo: Path) -> None:
    sh(repo, "config", "user.name", "Test")
    sh(repo, "config", "user.email", "test@example.invalid")
    sh(repo, "config", "commit.gpgsign", "false")


def write(repo: Path, rel: str, text: str) -> None:
    p = repo / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


@pytest.fixture
def repos(tmp_path):
    """(work, other): two clones of a bare remote with one commit on main."""
    bare = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(bare)], check=True)
    seed = tmp_path / "seed"
    subprocess.run(["git", "init", "-q", "-b", "main", str(seed)], check=True)
    identity(seed)
    write(seed, CHANGE, "# change\nold line\n")
    write(seed, "README.md", "readme\n")
    sh(seed, "add", "-A")
    sh(seed, "commit", "-q", "-m", "initial")
    sh(seed, "remote", "add", "origin", str(bare))
    sh(seed, "push", "-q", "-u", "origin", "main")
    clones = []
    for name in ("work", "other"):
        subprocess.run(["git", "clone", "-q", str(bare), str(tmp_path / name)], check=True,
                       capture_output=True)
        identity(tmp_path / name)
        clones.append(tmp_path / name)
    return tuple(clones)


def head(repo: Path) -> str:
    return sh(repo, "rev-parse", "HEAD").strip()


# --- V16 -------------------------------------------------------------------------------------

def test_v16_status_diff_commit(repos):
    work, _ = repos
    write(work, CHANGE, "# change\nnew line\n")
    write(work, PROMPT, "# prompt\nfirst\n")
    write(work, "README.md", "readme changed\n")
    write(work, "notes.txt", "notes\n")

    groups = git_service.status(work, {U: "Alpha"}.get)
    assert [(g["uuid"], g["title"]) for g in groups] == [(U, "Alpha"), (None, "Other")]
    assert sorted((f["path"], f["status"]) for f in groups[0]["files"]) == [(CHANGE, "M"), (PROMPT, "??")]
    assert sorted((f["path"], f["status"]) for f in groups[1]["files"]) == [("README.md", "M"), ("notes.txt", "??")]

    tracked = git_service.diff(work, CHANGE)
    assert "-old line" in tracked and "+new line" in tracked
    untracked = git_service.diff(work, PROMPT)
    assert untracked.splitlines() == [f"new file {PROMPT}", "+# prompt", "+first"]
    write(work, "big.txt", "x" * (git_service.MAX_DIFF + 10))
    assert "larger than 200 KB" in git_service.diff(work, "big.txt")
    stat = git_service.diff_stat(work, [CHANGE, PROMPT])
    assert CHANGE in stat and f"{PROMPT} (new, untracked)" in stat

    before = head(work)
    h = git_service.commit(work, [CHANGE, PROMPT], "docs(aaaaaaa1): alpha documents")
    assert h == head(work) and h != before
    assert sorted(sh(work, "show", "--name-only", "--format=", h).split()) == sorted([CHANGE, PROMPT])
    assert sh(work, "log", "-1", "--format=%B", h).strip() == "docs(aaaaaaa1): alpha documents"
    left = {f["path"] for f in git_service.changes(work)}
    assert left == {"README.md", "notes.txt", "big.txt"}

    h2 = git_service.commit(work, ["notes.txt"], "chore: notes", trailer="Co-Authored-By: planner (p:m)")
    assert sh(work, "log", "-1", "--format=%B", h2).strip().splitlines()[-1] == "Co-Authored-By: planner (p:m)"

    rows = git_service.log(work)
    assert [r["hash"] for r in rows[:3]] == [h2, h, before]
    assert rows[0]["not_pushed"] and rows[1]["not_pushed"] and not rows[2]["not_pushed"]
    assert git_service.ahead_behind(work) == {"upstream": "origin/main", "ahead": 2, "behind": 0}
    assert git_service.branch(work) == "main"


def test_v16_rename_and_delete(repos):
    work, _ = repos
    sh(work, "mv", "README.md", "README2.md")
    os.remove(work / CHANGE)
    files = {f["path"]: f for f in git_service.changes(work)}
    assert files["README2.md"]["status"] == "R" and files["README2.md"]["orig"] == "README.md"
    assert files[CHANGE]["status"] == "D"
    git_service.commit(work, ["README2.md", CHANGE], "chore: rename and delete")
    assert git_service.changes(work) == []


def test_v16_markers_approval_and_remote(repos):
    work, other = repos
    write(other, "x.txt", "x\n")
    sh(other, "add", "x.txt")
    sh(other, "commit", "-q", "-m", "approve: aaaaaaa1 change")
    sh(other, "push", "-q")
    git_service.fetch(work)
    assert git_service.ahead_behind(work)["behind"] == 1
    rows = git_service.log(work)
    assert rows[0]["subject"] == "approve: aaaaaaa1 change"
    assert rows[0]["approval"] and rows[0]["remote"] and not rows[0]["not_pushed"]
    assert not rows[1]["remote"] and not rows[1]["approval"]


def test_v16_environment_and_timeouts(repos, monkeypatch):
    """GIT_TERMINAL_PROMPT=0, GIT_EDITOR=true, stdin closed and a timeout on every git command (M11)."""
    work, _ = repos
    real = subprocess.run
    seen = []

    def spy(cmd, *a, **kw):
        if cmd and cmd[0] == "git":
            seen.append((cmd, kw))
        return real(cmd, *a, **kw)

    monkeypatch.setattr(subprocess, "run", spy)
    # The cloud container sets GIT_TERMINAL_PROMPT=0 itself; clear both so the
    # values must come from git_service.GIT_ENV (change-4ada53af FR-04, M11).
    monkeypatch.setenv("GIT_TERMINAL_PROMPT", "1")
    monkeypatch.setenv("GIT_EDITOR", "vi")
    write(work, "notes.txt", "notes\n")
    git_service.status(work)
    git_service.commit(work, ["notes.txt"], "chore: notes")
    git_service.fetch(work)
    git_service.push(work)
    assert seen
    for cmd, kw in seen:
        env = kw["env"]
        assert env["GIT_TERMINAL_PROMPT"] == "0" and env["GIT_EDITOR"] == "true", cmd
        assert kw["timeout"] in (git_service.TIMEOUT, git_service.NETWORK_TIMEOUT), cmd
        assert kw["stdin"] is subprocess.DEVNULL, cmd
        assert isinstance(cmd, list), cmd
    network = [kw["timeout"] for cmd, kw in seen if any(c in ("fetch", "push") for c in cmd)]
    assert network and all(t == 120.0 for t in network)
    assert git_service.TIMEOUT == 60.0


def test_v16_timeout_fails(repos, monkeypatch):
    work, _ = repos

    def slow(cmd, *a, **kw):
        raise subprocess.TimeoutExpired(cmd, kw.get("timeout"))

    monkeypatch.setattr(subprocess, "run", slow)
    with pytest.raises(git_service.GitError, match="did not finish within 120 s"):
        git_service.fetch(work)


# --- V17 -------------------------------------------------------------------------------------

def _move_remote(other: Path, rel: str, text: str) -> None:
    write(other, rel, text)
    sh(other, "add", rel)
    sh(other, "commit", "-q", "-m", f"chore: {rel} from other")
    sh(other, "push", "-q")


def test_v17_rejected_push_conflict_abort_then_rebase_and_push(repos):
    work, other = repos
    _move_remote(other, "README.md", "readme from other\n")
    write(work, "README.md", "readme from work\n")
    git_service.commit(work, ["README.md"], "docs: readme")

    out = git_service.push(work)
    assert out["rejected"] is True and out["message"].startswith("Push rejected")

    out = git_service.pull_rebase(work)
    assert out["ok"] is False and out["rebase"] == {"active": True, "conflicts": ["README.md"]}
    assert git_service.rebase_state(work) == {"active": True, "conflicts": ["README.md"]}

    git_service.rebase_abort(work)
    assert git_service.rebase_state(work) == {"active": False, "conflicts": []}
    assert (work / "README.md").read_text() == "readme from work\n"

    # the conflicting commit is dropped by the test (not by the GUI); a non-conflicting one follows
    sh(work, "reset", "-q", "--hard", "HEAD~1")
    write(work, "other.txt", "other\n")
    git_service.commit(work, ["other.txt"], "chore: other")
    assert git_service.push(work)["rejected"] is True
    assert git_service.pull_rebase(work) == {"ok": True}
    assert git_service.push(work) == {"ok": True}
    assert git_service.ahead_behind(work) == {"upstream": "origin/main", "ahead": 0, "behind": 0}


def test_v17_rebase_continue(repos):
    work, other = repos
    _move_remote(other, "README.md", "readme from other\n")
    write(work, "README.md", "readme from work\n")
    git_service.commit(work, ["README.md"], "docs: readme")
    assert git_service.pull_rebase(work)["ok"] is False
    write(work, "README.md", "resolved\n")
    sh(work, "add", "README.md")
    assert git_service.rebase_continue(work) == {"ok": True}
    assert git_service.rebase_state(work)["active"] is False
    assert git_service.push(work) == {"ok": True}


def test_v17_no_upstream(tmp_path):
    repo = tmp_path / "solo"
    subprocess.run(["git", "init", "-q", "-b", "main", str(repo)], check=True)
    identity(repo)
    write(repo, "a.txt", "a\n")
    assert git_service.log(repo) == []
    git_service.commit(repo, ["a.txt"], "chore: a")
    assert git_service.ahead_behind(repo) == {"upstream": None, "ahead": 0, "behind": 0}
    with pytest.raises(git_service.GitError, match="no upstream"):
        git_service.push(repo)
    assert git_service.log(repo)[0]["not_pushed"] is True


# --- V18 -------------------------------------------------------------------------------------

@pytest.mark.parametrize("paths", [["notes2.txt"], ["../x"], ["/etc/passwd"], ["a/../notes.txt"],
                                   ["./notes.txt"], [], "notes.txt", [5], ["notes.txt", "missing.txt"]])
def test_v18_refused_paths(repos, paths):
    work, _ = repos
    write(work, "notes.txt", "notes\n")
    before = head(work)
    with pytest.raises(git_service.GitError):
        git_service.commit(work, paths, "chore: refused")
    assert head(work) == before
    assert {f["path"]: f["status"] for f in git_service.changes(work)} == {"notes.txt": "??"}
    assert sh(work, "diff", "--cached", "--name-only") == ""


def test_v18_directory_path_refused(repos):
    """A directory is not a status entry: git would commit every change under it."""
    work, _ = repos
    write(work, CHANGE, "# change\nchanged\n")
    before = head(work)
    for paths in (["ai"], ["ai/workspace"], ["ai/"]):
        with pytest.raises(git_service.GitError):
            git_service.commit(work, paths, "chore: refused")
    assert head(work) == before
    assert {f["path"] for f in git_service.changes(work)} == {CHANGE}


# --- change-f7120c1b FR-01: literal pathspecs (prompt-f7120c1b S1, S2) ----------------------

def _seed_md(work: Path, *names: str) -> None:
    """Commit the named files, then modify each, so all are tracked and modified."""
    for name in names:
        write(work, name, f"{name} v1\n")
    sh(work, "add", "--", *names)
    sh(work, "commit", "-q", "-m", "seed")
    for name in names:
        write(work, name, f"{name} v2\n")


def _committed(work: Path, h: str) -> list[str]:
    return sh(work, "-c", "core.quotePath=false", "show", "-z", "--name-only", "--format=", h) \
        .strip("\0\n").split("\0")


def _unstaged_modified(work: Path) -> set[str]:
    return {f["path"] for f in git_service.changes(work) if f["status"] == "M"} \
        - set(sh(work, "diff", "--cached", "--name-only").split())


def test_s1_exclude_magic_path_commits_only_that_file(repos):
    """S1 (change-f7120c1b FR-01): ':!zz' is a file name, not 'everything except zz'."""
    work, _ = repos
    _seed_md(work, "a.md", "b.md")
    write(work, ":!zz", "zz\n")
    h = git_service.commit(work, [":!zz"], "chore: zz")
    assert _committed(work, h) == [":!zz"]
    assert _unstaged_modified(work) >= {"a.md", "b.md"}
    assert {f["path"]: f["status"] for f in git_service.changes(work)} == {"a.md": "M", "b.md": "M"}


def test_s2_glob_paths_are_literal_in_commit_and_diff(repos):
    """S2 (change-f7120c1b FR-01): '*.md' and ':(glob)x' name only themselves."""
    work, _ = repos
    _seed_md(work, "a.md")
    write(work, "*.md", "star v1\n")
    write(work, ":(glob)x", "glob v1\n")

    h = git_service.commit(work, ["*.md"], "chore: star")
    assert _committed(work, h) == ["*.md"]
    assert {f["path"]: f["status"] for f in git_service.changes(work)} == {"a.md": "M", ":(glob)x": "??"}
    assert "a.md" in _unstaged_modified(work)

    untracked = git_service.diff(work, ":(glob)x")
    assert untracked.splitlines() == ["new file :(glob)x", "+glob v1"]
    h = git_service.commit(work, [":(glob)x"], "chore: glob")
    assert _committed(work, h) == [":(glob)x"]

    write(work, "*.md", "star v2\n")
    write(work, ":(glob)x", "glob v2\n")
    star = git_service.diff(work, "*.md")
    assert "+star v2" in star and "a.md" not in star and "glob" not in star
    glob = git_service.diff(work, ":(glob)x")
    assert "+glob v2" in glob and "a.md" not in glob and "star" not in glob
    stat = git_service.diff_stat(work, ["*.md"])
    assert "*.md" in stat and "a.md" not in stat and "1 file changed" in stat


def test_v18_failed_commit_unstages_added_paths(repos):
    work, _ = repos
    write(work, "notes.txt", "notes\n")
    hook = work / ".git" / "hooks" / "pre-commit"
    hook.write_text("#!/bin/sh\necho 'hook refused' >&2\nexit 1\n")
    hook.chmod(0o755)
    before = head(work)
    with pytest.raises(git_service.GitError, match="hook refused"):
        git_service.commit(work, ["notes.txt"], "chore: notes")
    assert head(work) == before
    assert {f["path"]: f["status"] for f in git_service.changes(work)} == {"notes.txt": "??"}


def test_v18_diff_refuses_paths(repos):
    work, _ = repos
    for p in ("../x", "README.md", ""):
        with pytest.raises(git_service.GitError):
            git_service.diff(work, p)


# --- routes --------------------------------------------------------------------------------

def post_headers() -> dict[str, str]:
    return headers(**{"X-AIGO-Token": TOKEN, "Origin": ORIGIN})


@pytest.fixture
def root(tmp_path):
    root = proposal_project(tmp_path)
    os.symlink(REPO / "ai" / "core", root / "ai" / "core")
    identity(root)
    return root


def test_v16_routes(root):
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)
    write(root, f"ai/workspace/change/change-{U}-new.md", "x\n")
    hub = app[server.HUB_KEY]

    async def go(client):
        queue = hub.subscribe().queue
        r = await client.get("/api/git/", headers=headers())
        assert r.status == 200
        body = await r.json()
        assert body["repository"] is True
        assert body["remote"] == {"upstream": None, "ahead": 0, "behind": 0}
        assert body["rebase"] == {"active": False, "conflicts": []}
        group = next(g for g in body["groups"] if g["uuid"] == U)
        assert group["title"]  # the fixture item's title
        path = f"ai/workspace/change/change-{U}-new.md"
        assert [f["path"] for f in group["files"]] == [path]

        r = await client.get(f"/api/git/diff?path={path}", headers=headers())
        assert (await r.json())["diff"].startswith(f"new file {path}")
        r = await client.get("/api/git/diff?path=../x", headers=headers())
        assert r.status == 400
        r = await client.get(f"/api/git/diff-stat?path={path}", headers=headers())
        assert path in (await r.json())["stat"]

        before = head(root)
        r = await client.post("/api/git/commit", json={"paths": ["../x"], "message": "chore: x"},
                              headers=post_headers())
        assert r.status == 400 and head(root) == before
        r = await client.post("/api/git/commit", json={"paths": [path], "message": "  "},
                              headers=post_headers())
        assert r.status == 400 and head(root) == before
        r = await client.post("/api/git/commit", json={"paths": [path], "message": "docs: new change"},
                              headers=post_headers())
        assert r.status == 200
        h = (await r.json())["hash"]
        assert h == head(root)
        assert "Co-Authored-By" not in sh(root, "log", "-1", "--format=%B")
        events = []
        while not queue.empty():
            events.append(queue.get_nowait())
        assert any(e and "state" in e and '"git"' in e for e in events), events

        r = await client.get("/api/git/log", headers=headers())
        commits = (await r.json())["commits"]
        assert commits[0]["hash"] == h and commits[0]["subject"] == "docs: new change"

        r = await client.post("/api/git/push", json={}, headers=post_headers())
        assert r.status == 409 and "no upstream" in (await r.json())["error"]
        r = await client.post("/api/git/fetch", data="[]", headers=post_headers())
        assert r.status == 400
        return True

    assert with_client(app, go)


def test_v16_route_outside_repository(tmp_path):
    root = proposal_project(tmp_path)
    os.symlink(REPO / "ai" / "core", root / "ai" / "core")
    import shutil
    shutil.rmtree(root / ".git")
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)

    async def go(client):
        r = await client.get("/api/git/", headers=headers())
        return r.status, await r.json()

    status, body = with_client(app, go)
    assert status == 200 and body["repository"] is False and body["error"]


# --- V19 -------------------------------------------------------------------------------------

POSTS = ["/api/git/commit", "/api/git/fetch", "/api/git/push", "/api/git/pull-rebase",
         "/api/git/rebase-continue", "/api/git/rebase-abort",
         "/api/engine/start", "/api/engine/stop", "/api/engine/reset"]


def test_v19_post_routes_refused(root):
    server = load_server()
    app = server.create_app(root, TOKEN, PORT)
    before = head(root)
    cases = [
        (headers(**{"Origin": ORIGIN}), 403),                                     # no token
        (headers(cookie=None, **{"X-AIGO-Token": TOKEN, "Origin": ORIGIN}), 401),  # no cookie
        (headers(**{"X-AIGO-Token": TOKEN, "Origin": "http://evil.example"}), 403),  # foreign Origin
    ]

    async def go(client):
        out = []
        for path in POSTS:
            for h, expected in cases:
                r = await client.post(path, json={"uuid": "bbbbbbb2", "paths": ["README.md"], "message": "x"},
                                      headers=h)
                out.append((path, r.status, expected))
        return out

    for path, status, expected in with_client(app, go):
        assert status == expected, path
    assert head(root) == before
    assert not (root / "ai" / "state" / "STOP").exists()


# --- V24 (Git screen) --------------------------------------------------------------------------

def test_v24_git_screen_static():
    text = GIT_JS.read_text()
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    assert "innerHTML" not in code and "outerHTML" not in code and "insertAdjacentHTML" not in code
    assert ".style" not in code and "style=" not in code and "setAttribute('style'" not in code
    assert "Prototype control" not in text and "simulate" not in text.lower()
    assert "window.confirm('Abort the rebase?" in code
    assert code.count("runBusy(") >= 7
    for route in ("/api/git/commit", "/api/git/fetch", "/api/git/push", "/api/git/pull-rebase",
                  "/api/git/rebase-continue", "/api/git/rebase-abort", "/api/git/diff?path=", "/api/git/log"):
        assert route in code, route
    assert "Draft message with planner" in code and "Commit ${n} file(s)" in code
    assert "Pull (rebase), then push" in code


# --- FR-08: Waiting for you entries and the Dashboard cards ------------------------------------

import json  # noqa: E402

from services import status as status_service  # noqa: E402

DASH_JS = REPO / "ai" / "webui" / "src" / "plugins" / "dashboard" / "screen.js"


def test_fr08_push_rejected_and_rebase_entries(repos):
    work, other = repos
    assert [e for e in status_service.rc1_entries(work) if e["kind"] == "git"] == []
    _move_remote(other, "README.md", "readme from other\n")
    write(work, "README.md", "readme from work\n")
    git_service.commit(work, ["README.md"], "docs: readme")
    git_service.fetch(work)
    entries = [e for e in status_service.rc1_entries(work) if e["kind"] == "git"]
    assert len(entries) == 1 and entries[0]["text"].startswith("Branch diverged: origin/main has 1 commits")
    git_service.pull_rebase(work)
    entries = [e for e in status_service.rc1_entries(work) if e["kind"] == "git"]
    assert entries == [{"kind": "git", "text": "Rebase stopped: conflict in README.md"}]
    git_service.rebase_abort(work)


def test_fr08_stopped_entry_and_placement(root):
    state = root / "ai" / "state"
    state.mkdir(parents=True, exist_ok=True)
    (state / "run.json").write_text(json.dumps({
        "mode": "loop", "task_file": f"ai/workspace/prompt/prompt-bbbbbbb2-beta.md", "pid": 999999,
        "started": "2026-12-19T10:00:00", "ended": "2026-12-19T10:05:00", "rc": 4, "stopped": "requested"}))
    (state / "STOPPED.md").write_text("# STOPPED\n\nPhase: work\n")
    from proposal_support import MANIFEST
    d = status_service.dashboard(root, MANIFEST)
    kinds = [w["kind"] for w in d["waiting"]]
    assert {"kind": "stopped", "text": "Engine run stopped: prompt-bbbbbbb2-beta.md"} in d["waiting"]
    if "uncommitted" in kinds:
        assert kinds.index("stopped") < kinds.index("uncommitted")
    assert d["engine"]["status"] == "stopped"


def test_v24_dashboard_cards_static():
    text = DASH_JS.read_text()
    code = re.sub(r"/\*.*?\*/", "", text, flags=re.S)
    assert "opens(api, engineCard(data.engine), 'engine')" in code
    assert "opens(api, gitCard(data.git), 'git')" in code
    assert "card.addEventListener('click', () => api.open(screen));" in code
    assert "if (entry.kind === 'stopped') return () => api.open('engine');" in code
    assert "if (entry.kind === 'git') return () => api.open('git');" in code
    assert "innerHTML" not in code and ".style" not in code
