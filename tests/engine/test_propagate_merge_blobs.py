"""propagate.sh and the file versions of merge commits (change-a4efecdd FR-08;
audit-9d647a8e O-04; prompt-a4efecdd P10).

The script runs from a small framework repository in tmp_path, with the
fixtures of test_bin_scripts.py. The resolution of a merge there creates a
file version that no other commit holds.
"""

import os
import shutil
import subprocess

import pytest

from test_bin_scripts import _propagate, _up_to_date_target, framework  # noqa: F401 (framework: a fixture)

pytestmark = pytest.mark.skipif(shutil.which("bash") is None or shutil.which("git") is None,
                                reason="bash or git not available")
GIT_ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull,
           "GIT_AUTHOR_NAME": "T", "GIT_AUTHOR_EMAIL": "t@example.invalid",
           "GIT_COMMITTER_NAME": "T", "GIT_COMMITTER_EMAIL": "t@example.invalid"}


def _git(root, *args, ok=True):
    proc = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True, env=GIT_ENV)
    assert not ok or proc.returncode == 0, proc.stderr
    return proc


def _commit(root, message, **files):
    for name, text in files.items():
        (root / "ai" / f"{name}.md").write_text(text)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)


@pytest.fixture
def merged(tmp_path, framework):  # noqa: F811
    """(framework root, environment, project): the project holds the version that a merge created."""
    root, env = framework
    project, _ = _up_to_date_target(tmp_path, root)
    _git(root, "init", "-q", "-b", "main")
    _commit(root, "base", merged="base\n", edited="first\n", retired="retired\n")
    _git(root, "checkout", "-q", "-b", "side")
    _commit(root, "side", merged="side\n")
    _git(root, "checkout", "-q", "main")
    _commit(root, "main", merged="main\n")
    assert _git(root, "merge", "side", ok=False).returncode != 0  # a conflict
    _commit(root, "merge", merged="main and side\n")
    (root / "ai" / "retired.md").unlink()
    _commit(root, "later", merged="latest\n", edited="second\n")
    for name, text in {"merged": "main and side\n", "edited": "my own text\n", "retired": "retired\n"}.items():
        (project / "ai" / f"{name}.md").write_text(text)
    return root, env, project


def _old_git(tmp_path, env):
    """env with a git that, like versions before 2.31, does not know --diff-merges."""
    real = shutil.which("git")
    folder = tmp_path / "old-git"
    folder.mkdir()
    script = folder / "git"
    script.write_text('#!/usr/bin/env bash\nfor a in "$@"; do\n  case "$a" in --diff-merges*) '
                      f'echo "fatal: unrecognized argument: $a" >&2; exit 128;; esac\ndone\nexec "{real}" "$@"\n')
    script.chmod(0o755)
    return {**env, "PATH": f"{folder}{os.pathsep}{env['PATH']}"}


@pytest.mark.parametrize("git", ["present", "without --diff-merges"])
def test_p10_version_of_a_merge_is_a_framework_version(tmp_path, merged, git):
    root, env, project = merged
    if git != "present":
        env = _old_git(tmp_path, env)
    proc = _propagate(root, env, project, "--yes")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    local = project / "ai" / "deprecated"
    kept = sorted(p.name for p in local.rglob("*.md") if p.name != "RELOCATED.md")
    assert kept == ["edited.md", "retired.md"]  # no copy of merged.md
    log = (local / "RELOCATED.md").read_text()
    lines = {name: [line for line in log.splitlines() if f"{name}.md" in line] for name in ("merged", "edited", "retired")}
    assert lines["merged"] == []
    assert any("local modification" in line for line in lines["edited"]), log
    assert any("retired framework file" in line for line in lines["retired"]), log
    assert next(local.rglob("edited.md")).read_text() == "my own text\n"
