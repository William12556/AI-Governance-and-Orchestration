"""ai/deprecated/ as quarantine of propagation (change-69f29917; prompt-69f29917 Q1 to Q5).

bin/propagate.sh, bin/migrate-layout.sh and bin/migrate-terms.py run on small
framework repositories and projects in tmp_path, with real git. Where rsync is
not installed, a stand-in that knows the --exclude forms of the script copies.
AIGO_TEST_BASH names another bash for the scripts, for example bash 3.2.
"""

import hashlib
import os
import pty
import re
import select
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[2]
MODEL = "software-engineering"
BASH = os.environ.get("AIGO_TEST_BASH") or shutil.which("bash")
FIRST_LINE = "# Relocated from ai/"

pytestmark = pytest.mark.skipif(BASH is None or shutil.which("git") is None, reason="bash or git not available")

RSYNC = """#!{python}
import fnmatch, os, shutil, sys
ex = [a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--exclude=")]
src, dst = [a for a in sys.argv[1:] if not a.startswith("-")]
def out(rel):
    return any(rel == e[1:] if e.startswith("/") else fnmatch.fnmatch(os.path.basename(rel), e) for e in ex)
def copy(rel):
    for name in sorted(os.listdir(os.path.join(src, rel))):
        r = os.path.join(rel, name)
        s, d = os.path.join(src, r), os.path.join(dst, r)
        if out(r):
            continue
        if os.path.isdir(s) and not os.path.islink(s):
            os.makedirs(d, exist_ok=True)
            copy(r)
        else:
            if os.path.lexists(d):
                os.unlink(d)
            shutil.copy2(s, d, follow_symlinks=False)
copy("")
"""


# --- Support ------------------------------------------------------------------------------------

def _env(tmp_path):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
           "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.invalid"}
    if shutil.which("rsync") is None:
        folder = tmp_path / "stand-in"
        folder.mkdir(exist_ok=True)
        (folder / "rsync").write_text(RSYNC.replace("{python}", sys.executable))
        (folder / "rsync").chmod(0o755)
        env["PATH"] = f"{folder}{os.pathsep}{env['PATH']}"
    return env


def _write(root, files):
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)


class World:
    """A small framework repository with history, and a project that is up to date with it."""

    def __init__(self, tmp_path):
        self.env = _env(tmp_path)
        self.root = tmp_path / "framework"
        self.project = tmp_path / "project"
        shutil.copytree(REPO / "bin", self.root / "bin", ignore=shutil.ignore_patterns("__pycache__"))
        gov = f"ai/governance/{MODEL}"
        _write(self.root, {
            "ai/engine/config.template.yaml": "loop: {}\n", "ai/engine/run.py": "first\n",
            "ai/engine/old.py": "old\n", f"{gov}/governance.md": "| 1.0 | 2026-01-01 | x |\n",
            f"{gov}/manifest.yaml": "workspace_folders:\n  - design\n",
            f"{gov}/seed/context.md": "context\n", f"{gov}/seed/task.md": "task\n"})
        self.git(self.root, "init", "-q")
        self.commit(self.root, "base")
        (self.root / "ai/engine/old.py").unlink()
        _write(self.root, {"ai/engine/run.py": "second\n"})
        self.commit(self.root, "later")
        shutil.copytree(self.root / "ai", self.project / "ai")
        _write(self.project, {"ai/config.yaml": "loop: {}\n", "ai/context.md": "context\n",
                              "ai/task.md": "task\n", "README.md": "project\n"})
        (self.project / "ai/workspace/design").mkdir(parents=True)

    def git(self, where, *args):
        proc = subprocess.run(["git", "-C", str(where), *args], capture_output=True, text=True, env=self.env)
        assert proc.returncode == 0, proc.stderr
        return proc.stdout

    def commit(self, where, message="state"):
        self.git(where, "add", "-A")
        self.git(where, "commit", "-q", "-m", message)

    def project_git(self, ignore=None):
        if ignore is not None:
            (self.project / ".gitignore").write_text(ignore)
        self.git(self.project, "init", "-q")
        self.commit(self.project)

    def status(self):
        return self.git(self.project, "status", "--porcelain", "--untracked-files=all").splitlines()

    def script(self, name, *args):
        return subprocess.run([BASH, str(self.root / "bin" / name), *args, str(self.project)],
                              capture_output=True, text=True, env=self.env, stdin=subprocess.DEVNULL)

    def run(self, *flags, code=0):
        proc = self.script("propagate.sh", *(flags or ("--yes",)))
        assert proc.returncode == code, proc.stdout + proc.stderr
        return proc

    def preview(self):
        """The preview only: stdin is no terminal and --yes is missing."""
        return self.script("propagate.sh")

    def log(self):
        return (self.project / "ai/deprecated/RELOCATED.md").read_text()

    def rows(self):
        return [[c.strip() for c in line.strip("|").split(" | ")] for line in self.log().splitlines()
                if re.match(r"\| \d{4}-", line)]


@pytest.fixture
def world(tmp_path):
    return World(tmp_path)


def _tree(root, skip=(".git",)):
    """Every entry below root: a checksum, the target of a link, or 'folder'."""
    found = {}
    for path in root.rglob("*"):
        rel = path.relative_to(root).as_posix()
        if rel.split("/")[0] in skip:
            continue
        if path.is_symlink():
            found[rel] = f"-> {os.readlink(path)}"
        else:
            found[rel] = "folder" if path.is_dir() else hashlib.sha256(path.read_bytes()).hexdigest()
    return found


def _outside(project):
    return {rel: v for rel, v in _tree(project).items() if rel != "ai" and not rel.startswith("ai/")}


def _at_prompt(world, action, answer="y\n"):
    """Run with a pseudo-terminal; action() runs while the confirmation prompt is open."""
    master, slave = pty.openpty()
    proc = subprocess.Popen([BASH, str(world.root / "bin/propagate.sh"), str(world.project)], stdin=slave,
                            stdout=slave, stderr=slave, env=world.env, start_new_session=True)
    os.close(slave)
    text, answered, end = b"", False, time.monotonic() + 60
    while time.monotonic() < end:
        if select.select([master], [], [], 0.2)[0]:
            try:
                chunk = os.read(master, 65536)
            except OSError:  # Linux: the other end is closed
                break
            if not chunk:
                break
            text += chunk
            if not answered and b"Apply changes?" in text:
                action()
                os.write(master, answer.encode())
                answered = True
        elif proc.poll() is not None:
            break
    code = proc.wait(timeout=30)
    os.close(master)
    assert answered, text.decode()
    return code, text.decode()


# --- Q1 (FR-01): the folder ----------------------------------------------------------------------

def test_q1_relocation_and_backup_go_to_ai_deprecated(world):
    """A retired file, project content and an edited framework file; nothing beside ai/ changes; then up to date."""
    _write(world.project, {"ai/engine/old.py": "old\n", "ai/notes/mine.md": "mine\n", "ai/engine/run.py": "edited here\n"})
    outside = _outside(world.project)
    preview = world.preview()
    assert preview.returncode == 2
    for line in ("relocate     engine/old.py -> ai/deprecated/engine/old.py (retired framework file)",
                 "relocate     notes/mine.md -> ai/deprecated/notes/mine.md (project content)",
                 "backup       engine/run.py -> ai/deprecated/engine/run.py (local modification; then overwritten)"):
        assert line in preview.stdout
    assert not (world.project / "ai/deprecated").exists()

    proc = world.run()
    quarantine = world.project / "ai/deprecated"
    assert {p: (quarantine / p).read_text() for p in ("engine/old.py", "notes/mine.md", "engine/run.py")} == {
        "engine/old.py": "old\n", "notes/mine.md": "mine\n", "engine/run.py": "edited here\n"}
    assert not (world.project / "ai/engine/old.py").exists() and not (world.project / "ai/notes/mine.md").exists()
    assert (world.project / "ai/engine/run.py").read_text() == "second\n"
    assert world.log().splitlines()[0] == FIRST_LINE
    assert sorted(row[1:4] for row in world.rows()) == [
        ["ai/engine/old.py", "ai/deprecated/engine/old.py", "retired framework file"],
        ["ai/engine/run.py", "ai/deprecated/engine/run.py", "local modification"],
        ["ai/notes/mine.md", "ai/deprecated/notes/mine.md", "project content"]]
    assert "ai/deprecated/: 2 relocated, 1 backed up; see ai/deprecated/RELOCATED.md." in proc.stdout
    assert _outside(world.project) == outside

    before = _tree(world.project)
    assert "Target is up to date" in world.run().stdout
    assert _tree(world.project) == before


def test_q1_content_of_the_folder_is_never_touched(world):
    """Files with framework names, among them an edited and a retired one, stay; the framework's folder is not copied."""
    _write(world.project, {"ai/deprecated/engine/run.py": "kept\n", "ai/deprecated/engine/old.py": "old\n",
                           "ai/deprecated/x.md": "project\n", "ai/deprecated/.gitignore": "*\n"})
    (world.project / "ai/deprecated/empty/engine/run.py").mkdir(parents=True)
    _write(world.root, {"ai/deprecated/x.md": "framework\n", "ai/deprecated/y.md": "framework\n"})
    kept = _tree(world.project / "ai/deprecated")
    assert "Target is up to date" in world.preview().stdout

    _write(world.root, {"ai/engine/new.py": "new\n"})  # so that the copy runs
    proc = world.run()
    assert (world.project / "ai/engine/new.py").read_text() == "new\n"
    assert _tree(world.project / "ai/deprecated") == kept
    assert "deprecated" not in proc.stdout


def test_q1_names_in_the_folder_are_not_overwritten(world):
    _write(world.project, {"ai/engine/old.py": "old\n", "ai/deprecated/engine/old.py": "earlier\n",
                           "ai/RELOCATED.md": "mine\n"})
    world.run()
    folder = world.project / "ai/deprecated"
    assert (folder / "engine/old.py").read_text() == "earlier\n"
    assert [p.read_text() for p in folder.glob("engine/old.py.relocated-*")] == ["old\n"]
    assert [p.read_text() for p in folder.glob("RELOCATED.md.relocated-*")] == ["mine\n"]
    assert world.log().splitlines()[0] == FIRST_LINE


def test_q1_a_folder_deprecated_deeper_is_not_concerned(world):
    _write(world.project, {"ai/engine/deprecated/a.py": "a\n"})
    _write(world.root, {"ai/engine/doc/deprecated/b.md": "b\n"})
    world.run()
    assert (world.project / "ai/deprecated/engine/deprecated/a.py").read_text() == "a\n"
    assert not (world.project / "ai/engine/deprecated/a.py").exists()
    assert (world.project / "ai/engine/doc/deprecated/b.md").read_text() == "b\n"


def test_q1_empty_folders_in_the_quarantine_stay(world):
    """The removal of empty folders after a relocation does not enter ai/deprecated/."""
    _write(world.root, {"ai/deprecated": "a file of the framework\n"})  # makes every folder below it a conflict
    (world.project / "ai/deprecated/empty").mkdir(parents=True)
    _write(world.project, {"ai/notes.md": "mine\n"})
    world.run()
    assert (world.project / "ai/deprecated/empty").is_dir()
    assert (world.project / "ai/deprecated/notes.md").read_text() == "mine\n"


def _refused(world, message):
    _write(world.project, {"ai/notes.md": "mine\n"})
    before = _tree(world.project)
    proc = world.run(code=3)
    assert message in proc.stderr and "Nothing applied" in proc.stderr
    assert _tree(world.project) == before


def test_q1_other_letter_case_is_refused(world):
    _write(world.project, {"ai/Deprecated/a.md": "a\n"})
    _refused(world, "differs from a declared path only by letter case")


def test_q1_a_link_is_refused(world, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (world.project / "ai/deprecated").symlink_to(elsewhere)
    _refused(world, "ai/deprecated: is a symlink or not a folder")
    (world.project / "ai/notes.md").unlink()
    (world.project / "ai/engine/run.py").write_text("first\n")  # an update alone is refused too
    world.run(code=3)
    assert list(elsewhere.iterdir()) == []
    (world.project / "ai/deprecated").unlink()
    (world.project / "ai/deprecated").symlink_to("nowhere")
    _refused(world, "ai/deprecated: is a symlink or not a folder")


def test_q1_a_file_is_refused(world):
    _write(world.project, {"ai/deprecated": "a file\n"})
    _refused(world, "ai/deprecated: is a symlink or not a folder")


@pytest.mark.parametrize("kind", ["folder", "link"])
def test_q1_a_log_that_is_no_regular_file_is_refused(world, kind):
    log = world.project / "ai/deprecated/RELOCATED.md"
    log.parent.mkdir()
    if kind == "folder":
        log.mkdir()
    else:
        log.symlink_to("../task.md")
    _refused(world, "ai/deprecated/RELOCATED.md: exists but is not a regular file")


@pytest.mark.parametrize("rel", ["ai/deprecated/late.md", "ai-local/late.md"])
def test_q1_a_change_during_the_prompt_is_refused(world, rel):
    _write(world.project, {"ai/notes.md": "mine\n", str(Path(rel).with_name("early.md")): "early\n"})
    code, text = _at_prompt(world, lambda: _write(world.project, {rel: "late\n"}))
    assert code == 3 and "changed while the prompt was open" in text, text
    assert (world.project / "ai/notes.md").read_text() == "mine\n"


def test_q1_without_a_change_during_the_prompt_the_run_applies(world):
    _write(world.project, {"ai/notes.md": "mine\n", "ai/deprecated/early.md": "early\n"})
    code, text = _at_prompt(world, lambda: None)
    assert code == 0, text
    assert (world.project / "ai/deprecated/notes.md").read_text() == "mine\n"


# --- Q2 (FR-02): the rule for git ----------------------------------------------------------------

def test_q2_git_shows_nothing_of_the_folder(world):
    world.project_git()
    _write(world.project, {"ai/notes.md": "mine\n", "ai/a/.gitignore": "!*\n"})
    proc = world.run()
    rule = (world.project / "ai/deprecated/.gitignore").read_text().splitlines()
    assert len(rule) == 2 and rule[0].startswith("#") and rule[1] == "*"
    assert (world.project / "ai/deprecated/notes.md").is_file()
    assert world.status() == [] and "WARNING: ai/deprecated" not in proc.stdout
    assert not (world.project / ".gitignore").exists()


def test_q2_own_gitignore_stays_and_gives_the_warning(world):
    world.project_git()
    _write(world.project, {"ai/notes.md": "mine\n", "ai/deprecated/.gitignore": "# nothing\n"})
    proc = world.run()
    assert (world.project / "ai/deprecated/.gitignore").read_text() == "# nothing\n"
    assert "WARNING: ai/deprecated/ is not ignored now. Check before committing." in proc.stdout


def test_q2_own_gitignore_that_ignores_the_content_gives_no_warning(world):
    world.project_git()
    _write(world.project, {"ai/notes.md": "mine\n", "ai/deprecated/.gitignore": "*\n!.gitignore\n"})
    assert "WARNING" not in world.run().stdout
    assert (world.project / "ai/deprecated/.gitignore").read_text() == "*\n!.gitignore\n"


def test_q2_a_link_named_gitignore_stays(world):
    (world.project / "ai/deprecated").mkdir()
    (world.project / "ai/deprecated/.gitignore").symlink_to("nowhere")
    _write(world.project, {"ai/notes.md": "mine\n"})
    world.run()
    assert os.readlink(world.project / "ai/deprecated/.gitignore") == "nowhere"
    assert not (world.project / "ai/deprecated/nowhere").exists()


def test_q2_a_missing_rule_is_added_by_a_run_that_only_updates(world):
    world.project_git()
    _write(world.project, {"ai/deprecated/x.md": "x\n"})
    world.run()  # up to date: nothing is applied, so nothing is written
    assert not (world.project / "ai/deprecated/.gitignore").exists()
    _write(world.root, {"ai/engine/new.py": "new\n"})
    world.run()
    assert (world.project / "ai/deprecated/.gitignore").read_text().endswith("\n*\n")
    assert world.status() == ["?? ai/engine/new.py"]


def test_q2_a_run_that_relocates_nothing_creates_no_folder(world):
    _write(world.root, {"ai/engine/new.py": "new\n"})
    world.run()
    assert (world.project / "ai/engine/new.py").is_file()
    assert not (world.project / "ai/deprecated").exists()


def test_q2_without_git(world):
    _write(world.project, {"ai/notes.md": "mine\n"})
    proc = world.run()
    assert (world.project / "ai/deprecated/.gitignore").is_file()
    assert "WARNING: ai/deprecated" not in proc.stdout and proc.stderr == ""


def test_q2_a_relocated_gitignore_does_not_take_the_place_of_the_rule(world):
    world.project_git()
    _write(world.project, {"ai/.gitignore": "!*\n", "ai/notes.md": "mine\n"})
    world.run()
    folder = world.project / "ai/deprecated"
    assert (folder / ".gitignore").read_text().endswith("\n*\n")
    assert [p.read_text() for p in folder.glob(".gitignore.relocated-*")] == ["!*\n"]
    assert world.status() == []


def test_q2_a_folder_with_a_reserved_name_is_refused(world):
    _write(world.project, {"ai/.gitignore/a.md": "a\n"})
    _refused(world, "a path component is a file or symlink")
