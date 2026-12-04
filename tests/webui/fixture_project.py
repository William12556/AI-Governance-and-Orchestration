"""Fixture project for the web GUI services tests (change-1577d969).

A git repository in tmp_path with the repository's governance model linked
in and documents for three work items:

    aaaaaaa1  issue + change (status approved), no approval: stage change,
              next action You approve change
    bbbbbbb2  change + prompt with committed approvals: stage implement,
              next action Engine run the loop
    ccccccc3  prompt in closed/ with approvals of prompt and accept: complete
              and closed

git runs with a local identity (git -c user.name -c user.email) and no
network.
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

from webui_support import REPO

import stages

A, B, C = "aaaaaaa1", "bbbbbbb2", "ccccccc3"
GIT_ID = ["-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
          "-c", "commit.gpgsign=false", "-c", "init.defaultBranch=main"]


def git(root: Path, *args: str, env: dict[str, str] | None = None) -> str:
    """Run git in root with the fixture identity; return stdout."""
    full_env = {**os.environ, **(env or {})}
    proc = subprocess.run(["git", *GIT_ID, "-C", str(root), *args], capture_output=True, text=True,
                          env=full_env, check=True)
    return proc.stdout


def write(root: Path, rel: str, text: str) -> Path:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    return path


def doc(info_key: str, *, title: str | None = None, status: str | None = None,
        before_title: str = "") -> str:
    """A governance document with one yaml block."""
    lines = ["Created: 2026 December 3", "", "```yaml", f"{info_key}:", f'  id: "{info_key}"']
    if before_title:
        lines.append(before_title)
    if title is not None:
        lines.append(f'  title: "{title}"')
    if status is not None:
        lines.append(f'  status: "{status}"')
    lines += ["```", ""]
    return "\n".join(lines)


def blobs(root: Path, manifest, uuid: str, stage: str) -> dict[str, str]:
    item = stages.scan(str(root), manifest).work_items[uuid]
    return stages.stage_blobs(str(root), item, stage)


def approvals_yaml(entries: list[tuple[str, str, dict[str, str]]]) -> str:
    out = ["approvals:"]
    for uuid, stage, b in entries:
        blob_map = ", ".join(f'"{n}": "{h}"' for n, h in sorted(b.items()))
        out.append(f'  - {{ uuid: "{uuid}", stage: "{stage}", date: "2026-12-03", blobs: {{ {blob_map} }} }}')
    return "\n".join(out) + "\n"


def build(root: Path, manifest) -> Path:
    """Create the fixture project at root and commit everything."""
    (root / "ai").mkdir(parents=True)
    os.symlink(REPO / "ai" / "governance", root / "ai" / "governance")
    write(root, ".gitignore", "ai/state/\n")
    ws = "ai/workspace"
    write(root, f"{ws}/issues/issue-{A}-alpha.md", doc("issue_info", title="Alpha title", status="open"))
    write(root, f"{ws}/change/change-{A}-alpha.md", doc("change_info", title="Alpha change", status="approved"))
    write(root, f"{ws}/change/change-{B}-beta.md",
          doc("change_info", title="Beta title", status="approved", before_title='  date: "2026-12-03"'))
    write(root, f"{ws}/prompt/prompt-{B}-beta.md", doc("prompt_info"))
    write(root, f"{ws}/prompt/closed/prompt-{C}-gamma-task.md", "No metadata block.\n")
    git(root, "init", "-q")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "documents")
    entries = [(B, "change", blobs(root, manifest, B, "change")),
               (B, "prompt", blobs(root, manifest, B, "prompt")),
               (C, "prompt", blobs(root, manifest, C, "prompt")),
               (C, "accept", {})]
    write(root, "ai/approvals.yaml", approvals_yaml(entries))
    git(root, "add", "ai/approvals.yaml")
    git(root, "commit", "-q", "-m", "approvals")
    return root


# --- change-b82c3087: documents of every kind for the documents service ---

D = "ddddddd4"

CHANGE_DOC = f"""Created: 2026 December 4

# Change

```yaml
change_info:
  id: "change-{D}"
  title: "Delta change"
  date: 2026-12-04
  author: "Planner"
  status: "approved"
  priority: "low"
  iteration: 1
  coupled_docs:
    issue_ref: "issue-{D}"
source:
  type: "issue"
  reference: "issue-{D}"
version_history:
  - version: "1.0"
    date: 2026-12-04
    changes: ["Initial"]
metadata:
  copyright: "MIT"
```
"""


def add_documents(root: Path) -> dict[str, str]:
    """
    Documents of uuid D (change-b82c3087): an active issue with an extra
    top-level key, a closed change, a prompt whose yaml cannot be parsed, a
    test, a test/result, plus 'issue-XYZ-bad.md' and a non-document file.
    Returns {kind: project-relative path}.
    """
    ws = "ai/workspace"
    paths = {
        "issue": f"{ws}/issues/issue-{D}-delta.md",
        "change": f"{ws}/change/closed/change-{D}-delta.md",
        "prompt": f"{ws}/prompt/prompt-{D}-delta.md",
        "test": f"{ws}/test/test-{D}-delta.md",
        "result": f"{ws}/test/result/result-{D}-delta.md",
    }
    write(root, paths["issue"],
          doc("issue_info", title="Delta issue", status="open") + "\n```yaml\nignored: 1\n```\n")
    text = (root / paths["issue"]).read_text().replace(
        '  status: "open"\n```', '  status: "open"\nsource:\n  origin: "x"\nextra_key: [1, 2]\n```', 1)
    (root / paths["issue"]).write_text(text)
    write(root, paths["change"], CHANGE_DOC)
    write(root, paths["prompt"], "```yaml\nprompt_info:\n  id: [unclosed\n```\n")
    write(root, paths["test"], doc("test_info", title="Delta test", status="planned"))
    write(root, paths["result"], doc("result_info", title="Delta result", status="passed"))
    write(root, f"{ws}/issues/issue-XYZ-bad.md", doc("issue_info", title="Bad"))
    write(root, f"{ws}/issues/notes.md", "Not a document.\n")
    return paths
