"""bin/release.sh with stand-ins for git and gh (change-69f29917; prompt-69f29917 Q4 tar list, Q6).

The script runs from a temporary framework folder. The stand-ins write down
their arguments; nothing is tagged, pushed or published.
AIGO_TEST_BASH names another bash for the script, for example bash 3.2.
"""

import os
import shutil
import subprocess
import tarfile
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[2]
BASH = os.environ.get("AIGO_TEST_BASH") or shutil.which("bash")

pytestmark = pytest.mark.skipif(BASH is None, reason="bash not available")


class Release:
    """A framework folder, the stand-ins and the calls they received."""

    def __init__(self, tmp_path):
        self.root, self.calls_file, self.kept = tmp_path / "framework", tmp_path / "calls", tmp_path / "kept"
        for rel in ("ai/engine/run.py", "ai/engine/deprecated/kept.py", "ai/deprecated/RELOCATED.md",
                    "ai/deprecated/.gitignore", "ai/deprecated/src/old.py", "ai/chat/profiles.yaml"):
            path = self.root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x\n")
        (self.root / "bin").mkdir()
        shutil.copy(REPO / "bin/release.sh", self.root / "bin/release.sh")
        self.kept.mkdir()
        stand_ins = tmp_path / "stand-ins"
        stand_ins.mkdir()
        for name in ("git", "gh"):
            script = stand_ins / name
            script.write_text(f'#!/usr/bin/env bash\n{{ printf "{name}"; printf "\\t%s" "$@"; echo; }} >> "{self.calls_file}"\n'
                              f'for a in "$@"; do case "$a" in *.tar.gz) cp "$a" "{self.kept}/";; esac; done\nexit 0\n')
            script.chmod(0o755)
        self.env = {**os.environ, "PATH": f"{stand_ins}{os.pathsep}{os.environ['PATH']}"}

    def run(self, *args):
        return subprocess.run([BASH, str(self.root / "bin/release.sh"), *args], capture_output=True, text=True,
                              env=self.env, stdin=subprocess.DEVNULL)

    def calls(self):
        text = self.calls_file.read_text() if self.calls_file.exists() else ""
        return [line.split("\t") for line in text.splitlines()]

    def published(self):
        return [call for call in self.calls() if call[:3] == ["gh", "release", "create"]]


@pytest.fixture
def release(tmp_path):
    return Release(tmp_path)


def test_q4_the_quarantine_is_not_packed(release):
    proc = release.run("v1.0.0")
    assert proc.returncode == 0, proc.stdout + proc.stderr
    with tarfile.open(release.kept / "ai-framework-v1.0.0.tar.gz") as tar:
        files = sorted(m.name for m in tar.getmembers()
                       if m.isfile() and not os.path.basename(m.name).startswith("._"))  # macOS attributes
        names = tar.getnames()
    assert files == ["ai/engine/deprecated/kept.py", "ai/engine/run.py"]
    assert not [n for n in names if n.rstrip("/") == "ai/deprecated" or n.startswith("ai/deprecated/")]


@pytest.mark.parametrize("version, prerelease", [("v1.0.0", False), ("v1.0.0-rc.1", True), ("v10.20.30-rc.12", True)])
def test_q6_release_and_release_candidate(release, version, prerelease):
    proc = release.run(version)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    call, = release.published()
    assert call[3] == version and ("--prerelease" in call) is prerelease
    assert "" not in call and os.path.basename(call[-1]) == f"ai-framework-{version}.tar.gz"
    assert ["git", "-C", str(release.root), "tag", version] in release.calls()
    assert ["git", "-C", str(release.root), "push", "origin", version] in release.calls()


@pytest.mark.parametrize("version", ["v1.0.0-rc.0", "v1.0.0-rc", "v1.0.0-beta.1", "1.0.0-rc.1", "v1.0.0-rc.01",
                                     "v1.0.0-rc.1.2", "v1.0-rc.1", "v1.0.0-RC.1", "v1.0.0rc.1", "v1.0.0-rc.1\n", ""])
def test_q6_other_forms_are_refused_before_any_call(release, version):
    proc = release.run(version)
    assert proc.returncode == 1 and release.calls() == []
    assert "vX.Y.Z " in proc.stderr and "vX.Y.Z-rc.N" in proc.stderr
