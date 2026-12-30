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
        self.git(where, "commit", "-q", "--allow-empty", "-m", message)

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


# --- Q3 (FR-03): the move of ai-local/ -----------------------------------------------------------

OLD_LOG = f"{FIRST_LINE}\n\n| Date | From | To | Label | Note |\n|---|---|---|---|---|\n" \
          "| 2026-11-04 | ai/src/a.py | ai-local/src/a.py | retired framework file |  |\n"
OLD_FILES = {"RELOCATED.md": OLD_LOG, "src/a.py": "a\n", "with blank/b c.md": "b\n", "line\nfeed.md": "c\n",
             "-n": "dash\n", "--help/-rf": "dashes\n", ".hidden": "hidden\n", "..two": "dots\n", "ä|*?.md": "signs\n"}
MOVE_LINE = "move         ai-local/ -> ai/deprecated/ (quarantine folder)"
NOT_OURS = "note: ai-local/ was not created by propagation; left in place"


def _old(world, extra=None):
    """Create ai-local/ as the former script left it; returns {name: checksum} without the log."""
    _write(world.project / "ai-local", {**OLD_FILES, **(extra or {})})
    (world.project / "ai-local/link").symlink_to("src/a.py")
    (world.project / "ai-local/empty").mkdir()
    return {k: v for k, v in _tree(world.project / "ai-local").items() if k != "RELOCATED.md"}


def _moved_as_content(world, content):
    now = _tree(world.project / "ai/deprecated")
    assert not os.path.lexists(world.project / "ai-local")
    assert {k: now.get(k) for k in content} == content
    assert world.log().startswith(OLD_LOG)  # the rows from before are not changed
    assert [row[1:] for row in world.rows() if "quarantine folder" in row] == [
        ["ai-local", "ai/deprecated", "quarantine folder", "rows before this one name the former folder"]]


def _moved_as_folder(world, content):
    folders = [p for p in (world.project / "ai/deprecated").iterdir() if p.name.startswith("ai-local-")]
    assert len(folders) == 1 and not os.path.lexists(world.project / "ai-local")
    now = _tree(folders[0])
    assert now.pop("RELOCATED.md") == hashlib.sha256(OLD_LOG.encode()).hexdigest() and now == content
    rows = [row[1:4] for row in world.rows() if "quarantine folder" in row]
    assert rows == [["ai-local", f"ai/deprecated/{folders[0].name}", "quarantine folder"]]
    assert "rows before this one" not in world.log()
    return folders[0]


def test_q3_nothing_else_to_do_and_no_ai_deprecated(world):
    content = _old(world)
    outside = {k: v for k, v in _outside(world.project).items() if not k.startswith("ai-local")}
    before = _tree(world.project)
    preview = world.preview()
    assert preview.returncode == 2 and MOVE_LINE in preview.stdout and "up to date" not in preview.stdout
    assert _tree(world.project) == before
    world.run()
    _moved_as_content(world, content)
    assert set(_tree(world.project / "ai/deprecated")) == {*content, "RELOCATED.md", ".gitignore"}
    assert _outside(world.project) == outside
    assert "Target is up to date" in world.run().stdout


def test_q3_the_folder_holds_only_gitignore_and_ds_store(world):
    """Both names of ai-local/ meet one: they get a free name, and the ones in ai/deprecated/ stay."""
    content = _old(world, {".gitignore": "old rule\n", ".DS_Store": "old finder\n"})
    for name in (".gitignore", ".DS_Store"):
        content.pop(name)
    _write(world.project, {"ai/deprecated/.gitignore": "*\n# mine\n", "ai/deprecated/.DS_Store": "finder\n"})
    world.run()
    _moved_as_content(world, content)
    folder = world.project / "ai/deprecated"
    assert (folder / ".gitignore").read_text() == "*\n# mine\n" and (folder / ".DS_Store").read_text() == "finder\n"
    assert [p.read_text() for p in folder.glob(".gitignore.*")] == ["old rule\n"]
    assert [p.read_text() for p in folder.glob(".DS_Store.*")] == ["old finder\n"]


def test_q3_an_empty_folder_exists(world):
    (world.project / "ai/deprecated").mkdir()
    content = _old(world, {".gitignore": "old rule\n", ".DS_Store": "old finder\n"})
    content.pop(".gitignore")
    world.run()
    _moved_as_content(world, content)
    folder = world.project / "ai/deprecated"
    assert (folder / ".gitignore").read_text().endswith("\n*\n")
    assert [p.read_text() for p in folder.glob(".gitignore.*")] == ["old rule\n"]


@pytest.mark.parametrize("used", ["with a log", "without a log"])
def test_q3_the_folder_is_used(world, used):
    content = _old(world)
    present = {"ai/deprecated/src/a.py": "other\n"}
    if used == "with a log":
        present["ai/deprecated/RELOCATED.md"] = f"{FIRST_LINE}\n\n| 2026-12-01 | x | y | project content |  |\n"
    _write(world.project, present)
    preview = world.preview()
    assert MOVE_LINE in preview.stdout and "ai-local/ becomes ai/deprecated/ai-local-" in preview.stdout
    world.run()
    _moved_as_folder(world, content)
    assert (world.project / "ai/deprecated/src/a.py").read_text() == "other\n"
    assert world.log().startswith(present.get("ai/deprecated/RELOCATED.md", FIRST_LINE))
    assert "Target is up to date" in world.run().stdout


def test_q3_the_same_run_relocates_names_of_ai_local(world):
    """engine/old.py and .gitignore are in ai-local/ too: every file is there once afterwards."""
    content = _old(world, {"engine/old.py": "earlier\n", ".gitignore": "earlier rule\n"})
    content.pop(".gitignore")
    _write(world.project, {"ai/engine/old.py": "old\n", "ai/.gitignore": "rule\n", "ai/src/new.py": "new\n"})
    world.run()
    _moved_as_content(world, content)
    folder = world.project / "ai/deprecated"
    assert (folder / "src/new.py").read_text() == "new\n"
    assert [p.read_text() for p in folder.glob("engine/old.py.relocated-*")] == ["old\n"]
    assert sorted(p.read_text() for p in folder.glob(".gitignore.relocated-*")) == ["earlier rule\n", "rule\n"]
    froms = [row[1] for row in world.rows()]
    assert froms[:2] == ["ai/src/a.py", "ai-local"] and sorted(froms[2:]) == [
        "ai/.gitignore", "ai/engine/old.py", "ai/src/new.py"]


def test_q3_a_file_of_ai_local_in_the_way_is_refused_before_the_first_change(world):
    _old(world, {"notes": "a file\n"})
    _write(world.project, {"ai/notes/a.md": "a\n"})
    before = _tree(world.project)
    assert "a path component is a file or symlink" in world.run(code=3).stderr
    assert _tree(world.project) == before


@pytest.mark.parametrize("entry", ["ai-local/", "/ai-local", "ai-local/**"])
def test_q3_tracked_by_git_and_named_in_gitignore(world, entry):
    world.project_git()
    _old(world)
    world.commit(world.project, "with ai-local")
    count = len(world.git(world.project, "ls-files", "ai-local").splitlines())
    (world.project / ".gitignore").write_text(f"*.log\n{entry}\n")
    world.commit(world.project, "ignored")
    out = world.run().stdout
    assert f"note: git tracks {count} file(s) in ai-local/; they stay on disk, and your next commit removes them " \
           "from the repository" in out and count == len(OLD_FILES) + 1
    assert "note: the entry ai-local/ in .gitignore is no longer needed" in out
    status = world.status()
    assert len(status) == count and all(line.startswith(" D ") and "ai-local/" in line for line in status)
    assert (world.project / ".gitignore").read_text() == f"*.log\n{entry}\n"


def test_q3_no_git_notes_without_a_reason(world):
    world.project_git("*.log\n# ai-local/\nnot-ai-local/\n")
    _old(world)
    out = world.run().stdout
    assert "note: git tracks" not in out and "no longer needed" not in out
    assert world.status() == []


def test_q3_a_project_with_the_former_entry_in_gitignore(world):
    """Edge case: after one run git status shows only framework files."""
    world.project_git("ai-local/\n")
    _old(world)
    _write(world.root, {"ai/engine/new.py": "new\n"})
    _write(world.project, {"ai/engine/old.py": "old\n"})
    world.run()
    assert world.status() == ["?? ai/engine/new.py"]


def _foreign(world, kind, tmp_path):
    old = world.project / "ai-local"
    if kind == "no log":
        _write(old, {"a.md": "a\n"})
    elif kind == "foreign first line":
        _write(old, {"a.md": "a\n", "RELOCATED.md": f"# My notes\n{FIRST_LINE}\n"})
    elif kind == "longer first line":
        _write(old, {"RELOCATED.md": f"{FIRST_LINE} and more\n"})
    elif kind == "empty log":
        _write(old, {"RELOCATED.md": ""})
    elif kind == "log is a link":
        _write(old, {"a.md": OLD_LOG})
        (old / "RELOCATED.md").symlink_to("a.md")
    elif kind == "link":
        _write(tmp_path / "elsewhere", {"RELOCATED.md": OLD_LOG})
        old.symlink_to(tmp_path / "elsewhere")
    elif kind == "dangling link":
        old.symlink_to("nowhere")
    else:
        old.write_text(OLD_LOG)


@pytest.mark.parametrize("kind", ["no log", "foreign first line", "longer first line", "empty log", "log is a link",
                                  "link", "dangling link", "file"])
def test_q3_an_ai_local_of_another_origin_stays(world, kind, tmp_path):
    _foreign(world, kind, tmp_path)
    outside = _outside(world.project)
    out = world.run().stdout
    assert out.count(NOT_OURS) == 1 and "Target is up to date" in out
    _write(world.project, {"ai/notes.md": "mine\n"})
    out = world.run().stdout
    assert out.count(NOT_OURS) == 1 and "move  " not in out
    assert (world.project / "ai/deprecated/notes.md").read_text() == "mine\n"
    assert _outside(world.project) == outside


def test_q3_a_log_without_a_final_line_end(world):
    _write(world.project, {"ai-local/RELOCATED.md": FIRST_LINE})
    world.run()
    assert world.log().splitlines()[0] == FIRST_LINE and len(world.rows()) == 1


def test_q3_at_the_prompt(world):
    content = _old(world)
    before = _tree(world.project)
    code, text = _at_prompt(world, lambda: None, answer="n\n")
    assert code == 0 and "Aborted" in text and _tree(world.project) == before
    code, text = _at_prompt(world, lambda: None)
    assert code == 0, text
    _moved_as_content(world, content)


def _everything_once(world, content):
    """Every file of content exists exactly once, by its checksum, outside .git."""
    sums = [v for v in _tree(world.project).values() if v != "folder"]
    assert {v: sums.count(v) for v in content.values() if v != "folder"} == {
        v: 1 for v in content.values() if v != "folder"}


def _failing_mv(world, tmp_path, name):
    """A mv that fails for the source name; the other calls work."""
    folder = tmp_path / "failing"
    folder.mkdir()
    (folder / "mv").write_text(f'#!/usr/bin/env bash\nfor a in "$@"; do\n  case "$a" in */ai-local{name}) '
                               f'echo "mv: refused" >&2; exit 1;; esac\ndone\nexec "{shutil.which("mv")}" "$@"\n')
    (folder / "mv").chmod(0o755)
    return {**world.env, "PATH": f"{folder}{os.pathsep}{world.env['PATH']}"}


@pytest.mark.parametrize("name", ["/src", "/RELOCATED.md"])
def test_q3_failure_of_one_move_stops_before_the_copy_and_the_next_run_completes(world, tmp_path, name):
    content = _old(world)
    _write(world.root, {"ai/engine/new.py": "new\n"})
    _write(world.project, {"ai/notes.md": "mine\n"})
    env, world.env = world.env, _failing_mv(world, tmp_path, name)
    proc = world.run(code=3)
    assert "Copy not applied" in proc.stderr and "| FAILED |" in world.log()
    assert not (world.project / "ai/engine/new.py").exists() and (world.project / "ai/notes.md").exists()
    assert (world.project / "ai-local/RELOCATED.md").read_text() == OLD_LOG
    _everything_once(world, content)
    world.env = env
    world.run()
    assert not (world.project / "ai-local").exists() and (world.project / "ai/engine/new.py").exists()
    _everything_once(world, {**content, "log": hashlib.sha256(OLD_LOG.encode()).hexdigest()})


def test_q3_failure_of_the_move_as_a_folder(world, tmp_path):
    content = _old(world)
    _write(world.project, {"ai/deprecated/x.md": "x\n"})
    _write(world.root, {"ai/engine/new.py": "new\n"})
    world.env = _failing_mv(world, tmp_path, "")
    world.run(code=3)
    assert "| FAILED |" in world.log() and not (world.project / "ai/engine/new.py").exists()
    assert {k: v for k, v in _tree(world.project / "ai-local").items() if k != "RELOCATED.md"} == content


@pytest.mark.skipif(hasattr(os, "geteuid") and os.geteuid() == 0, reason="root writes everywhere")
@pytest.mark.parametrize("closed", ["ai", "ai/deprecated", "ai-local"])
def test_q3_failure_of_a_destination_that_cannot_be_written(world, closed):
    content = _old(world)
    (world.project / "ai/deprecated").mkdir()
    _write(world.root, {"ai/new.py": "new\n"})
    if closed == "ai":
        (world.project / "ai/deprecated").rmdir()
    os.chmod(world.project / closed, 0o555)
    try:
        world.run(code=3)
        assert not (world.project / "ai/new.py").exists()
        _everything_once(world, content)
    finally:
        os.chmod(world.project / closed, 0o755)


# --- Q4 (FR-04): the other scripts (the tar list of release.sh: test_release_script.py) ----------

def _old_layout(world):
    """The project in the layout before change-5bcd46ad."""
    shutil.rmtree(world.project / "ai")
    _write(world.project, {"ai/ael/config.yaml": 'loop:\n  state_dir: "ai/state/ralph"\n', "ai/ael/src/run.py": "ael\n",
                           "ai/governance.md": "old\n", "ai/src/govwatch.py": "watch\n", "ai/templates/T.md": "t\n"})
    world.project_git()


RETIRED = {"ael/src/run.py": "ael\n", "governance.md": "old\n", "src/govwatch.py": "watch\n", "templates/T.md": "t\n"}


def _retired(world):
    folder = world.project / "ai/deprecated/retired-5bcd46ad"
    return {p.relative_to(folder).as_posix(): p.read_text() for p in folder.rglob("*") if p.is_file()}


@pytest.mark.parametrize("with_old", [False, True])
def test_q4_migrate_layout_then_propagate(world, with_old):
    _old_layout(world)
    content = {}
    if with_old:  # with a destination name that this migration uses too
        content = _old(world, {"retired-5bcd46ad/governance.md": "earlier\n"})
        world.commit(world.project, "ai-local")
    before = _tree(world.project)
    plan = world.script("migrate-layout.sh")
    assert plan.returncode == 0 and "move   ai/ael -> ai/deprecated/retired-5bcd46ad/ael" in plan.stdout
    assert _tree(world.project) == before
    outside = _outside(world.project)
    proc = world.script("migrate-layout.sh", "--apply")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _outside(world.project) == outside and _retired(world) == RETIRED
    assert (world.project / "ai/config.yaml").read_text() == 'loop:\n  state_dir: "ai/state"\n'
    assert (world.project / "ai/deprecated/.gitignore").read_text().endswith("\n*\n")
    assert not [line for line in world.status() if "deprecated" in line]
    assert ["ai/ael", "ai/deprecated/retired-5bcd46ad/ael", "retired framework path (contents not verified)"] in [
        row[1:4] for row in world.rows()]

    world.run("--yes", "--allow-major")
    assert _retired(world) == RETIRED and (world.project / "ai/engine/run.py").read_text() == "second\n"
    if with_old:
        _moved_as_folder(world, content)
    assert "Target is up to date" in world.run().stdout


def test_q4_log_header_and_rule_are_those_of_propagate():
    texts = [(REPO / "bin" / name).read_text() for name in ("propagate.sh", "migrate-layout.sh")]
    headers = [re.search(r'^        echo "# Relocated from ai/"\n(?:        echo .*\n)+', t, re.M).group(0) for t in texts]
    rules = [re.search(r'"# Relocated by .*"', t).group(0) for t in texts]
    assert headers[0] == headers[1] and rules[0] == rules[1]


@pytest.mark.parametrize("obstacle, message", [
    ("link", "ai/deprecated: is a symlink or not a folder"), ("file", "ai/deprecated: is a symlink or not a folder"),
    ("log", "ai/deprecated/RELOCATED.md: exists but is not a regular file"),
    ("case", "differs from ai/deprecated only by letter case"),
    ("inner link", "ai/deprecated/retired-5bcd46ad: is a symlink or not a folder"),
    ("name", "ai/deprecated/retired-5bcd46ad/governance.md already exists")])
def test_q4_migrate_layout_refusals(world, tmp_path, obstacle, message):
    _old_layout(world)
    folder = world.project / "ai/deprecated"
    (tmp_path / "elsewhere").mkdir()
    if obstacle == "link":
        folder.symlink_to(tmp_path / "elsewhere")
    elif obstacle == "file":
        folder.write_text("a file\n")
    elif obstacle == "case":
        _write(world.project, {"ai/Deprecated/a.md": "a\n"})
    else:
        folder.mkdir()
        if obstacle == "log":
            (folder / "RELOCATED.md").mkdir()
        elif obstacle == "inner link":
            (folder / "retired-5bcd46ad").symlink_to(tmp_path / "elsewhere")
        else:
            _write(folder, {"retired-5bcd46ad/governance.md": "earlier\n"})
    world.commit(world.project)
    before = _tree(world.project)
    proc = world.script("migrate-layout.sh", "--apply")
    assert proc.returncode == 3 and message in proc.stderr, proc.stdout + proc.stderr
    assert _tree(world.project) == before and list((tmp_path / "elsewhere").iterdir()) == []


def test_q4_migrate_layout_checks_uncommitted_changes_first(world):
    _old_layout(world)
    _write(world.project, {"ai/governance.md": "edited\n"})
    proc = world.script("migrate-layout.sh", "--apply")
    assert proc.returncode == 3 and "uncommitted changes under ai/" in proc.stderr
    assert not (world.project / "ai/deprecated").exists()


def test_q4_migrate_terms_leaves_out_only_ai_deprecated(world):
    term = "the Strategic Domain\n"
    _write(world.root, {"ai/deprecated/a.md": term, "ai/engine/deprecated/b.md": term, "docs/deprecated/c.md": term,
                        "docs/ai/deprecated/d.md": term, "ai/ai-local/e.md": term})
    terms = [sys.executable, str(world.root / "bin/migrate-terms.py")]
    proc = subprocess.run([*terms, "--apply"], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    changed = {p for p in ("ai/deprecated/a.md", "ai/engine/deprecated/b.md", "docs/deprecated/c.md",
                           "docs/ai/deprecated/d.md", "ai/ai-local/e.md") if (world.root / p).read_text() != term}
    assert changed == {"ai/engine/deprecated/b.md", "docs/deprecated/c.md", "docs/ai/deprecated/d.md"}

    _write(world.project, {"ai/deprecated/a.md": term, "ai/workspace/deprecated/b.md": term, "deprecated/c.md": term,
                           "ai-local/d.md": term})
    proc = subprocess.run([*terms, "--scan", str(world.project)], capture_output=True, text=True)
    assert {line.split(":")[0] for line in proc.stdout.splitlines()[:-1]} == {
        "ai/workspace/deprecated/b.md", "deprecated/c.md"}


# --- Q5 (FR-05): governance and guides -----------------------------------------------------------

GOVERNANCE = REPO / "ai/governance" / MODEL


def _with_name(path):
    """The lines that name ai-local, without the rows of a version history."""
    return [line for line in path.read_text(encoding="utf-8").splitlines()
            if "ai-local" in line and not re.match(r"\| *\d+\.\d+ *\|", line)]


def test_q5_governance():
    text = (GOVERNANCE / "governance.md").read_text(encoding="utf-8")
    assert yaml.safe_load((GOVERNANCE / "manifest.yaml").read_text(encoding="utf-8"))["model"]["version"] == "12.20"
    versions = re.findall(r"^\| *(\d+\.\d+(?:\.\d+)?) *\|", text, re.M)
    assert versions[-1] == "12.20" and re.search(r"^\| 12\.20 \| 2026-12-26 \| .*change-69f29917.*Non-breaking", text, re.M)
    lines = _with_name(GOVERNANCE / "governance.md")
    assert len(lines) == 1 and "moves into ai/deprecated/" in lines[0]
    rules = text[text.index("  - P10.6 Project folder structure"):text.index("  - P10.7 ")]
    for part in ("writes only inside ai/", "belongs outside ai/", "for review", "declared project-owned", "deprecated/)"):
        assert part in rules, part
    assert "        │   ├── deprecated/ " in rules


def test_q5_guides_and_gitignore():
    # guide-getting-started.md 1.19 installs with bootstrap.sh and no longer describes propagation
    for name, count in (("guide-install.md", 3), ("guide-getting-started.md", 0)):
        lines = _with_name(REPO / "docs" / name)
        assert len(lines) == count and all(re.search(r"moves|moved|changes while", line) for line in lines), name
        assert "change-69f29917" in (REPO / "docs" / name).read_text(encoding="utf-8")
    entries = (REPO / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "ai/deprecated/" in entries and "ai-local/" not in entries


def test_q5_scripts():
    code = {name: [line.strip() for line in _with_name(REPO / "bin" / name)
                   if "ai-local" in re.sub(r"(^|\s)# .*", "", line)]
            for name in ("propagate.sh", "migrate-layout.sh", "release.sh", "bootstrap.sh")}
    legend = '''echo "'quarantine folder': the former ai-local/, moved here."'''
    assert code["release.sh"] == code["bootstrap.sh"] == [] and code["migrate-layout.sh"] == [legend]
    assert len(code["propagate.sh"]) == 3 and {'OLD_DIR="ai-local"', legend} < set(code["propagate.sh"])
