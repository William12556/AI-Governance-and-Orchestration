"""Tests plugin of the web GUI (change-c33c9452 FR-03).

V10 (routes through server.create_app with the real plugin folder and
tests.output events), V11 (steps and prefilled targets per level) and the
Tests part of V16 (static checks of the screen) of prompt-c33c9452.
"""

from __future__ import annotations

import asyncio
import json
import re
from pathlib import Path

import pytest
import yaml

from webui_support import PORT, REPO, TOKEN, headers, with_client

import fixture_project as fx
from fixture_project import A, B
from manifest import load_manifest, locate_manifest
from services import tests as tests_service

MANIFEST = load_manifest(locate_manifest(str(REPO / "ai" / "governance")))
PLUGIN = REPO / "ai" / "webui" / "src" / "plugins" / "tests"
ORIGIN = f"http://127.0.0.1:{PORT}"
POST = {"X-AIGO-Token": TOKEN, "Origin": ORIGIN}

PROMPT = f"""Created: 2026 December 19

```yaml
prompt_info:
  id: "prompt-{B}"
deliverable:
  files:
    - path: "src/app.py"
      content: "x"
    - path: "tests/test_ok.py"
      content: "new"
    - path: "tests/test_bad.py, tests/test_more.py"
      content: "new"
```
"""


def write_config(root: Path, webui: dict) -> None:
    (root / "ai" / "config.yaml").write_text(yaml.safe_dump({"webui": webui}))


@pytest.fixture
def proj(tmp_path: Path) -> Path:
    root = fx.build(tmp_path / "proj", MANIFEST)
    fx.write(root, f"ai/workspace/prompt/prompt-{B}-beta.md", PROMPT)
    fx.write(root, "tests/test_ok.py", "def test_ok():\n    assert True\n")
    fx.write(root, "tests/test_bad.py", "def test_bad():\n    assert False\n")
    fx.write(root, "stub_run.py", "import sys\nprint('ran', *sys.argv[1:], flush=True)\nprint('1 passed in 0.1s')\n")
    write_config(root, {"test_targets": [{"name": "stub", "run": "{python} stub_run.py {targets}",
                                          "levels": ["targeted", "integration", "full suite"]}]})
    return root


# --- V10 ---

def test_v10_routes_and_events(server, proj):
    app = server.create_app(proj, TOKEN, PORT)  # the real plugin folder
    hub = app[server.HUB_KEY]

    async def go(client):
        out = {}
        sub = hub.subscribe()
        r = await client.get("/api/shell", headers=headers())
        out["screens"] = [(s["id"], s["order"]) for s in (await r.json())["screens"]]
        r = await client.get(f"/api/tests/?uuid={B}", headers=headers())
        out["overview"] = (r.status, await r.json())
        r = await client.post("/api/tests/run", headers=headers(**POST),
                              json={"uuid": B, "target": "stub", "level": "targeted", "targets": ["tests/test_ok.py"]})
        out["run"] = (r.status, await r.json())
        run_id = out["run"][1]["run"]["id"]
        for _ in range(200):
            r = await client.get(f"/api/tests/runs/{run_id}", headers=headers())
            rec = await r.json()
            if rec.get("ended"):
                break
            await asyncio.sleep(0.05)
        out["record"] = rec
        r = await client.get(f"/api/tests/?uuid={B}", headers=headers())
        out["after"] = await r.json()
        r = await client.post("/api/tests/cancel", headers=headers(**POST), json={})
        out["cancel_idle"] = (r.status, await r.json())
        r = await client.get("/api/tests/runs/t-ffffffff", headers=headers())
        out["missing"] = r.status
        r = await client.get("/api/tests/?uuid=../x", headers=headers())
        out["bad_uuid"] = r.status
        messages = []
        while not sub.queue.empty():
            messages.append(sub.queue.get_nowait())
        out["events"] = [json.loads(m.split("data: ", 1)[1]) for m in messages if m.startswith("event: tests.output")]
        return out

    got = with_client(app, go)
    assert ("tests", 60) in got["screens"]
    status, body = got["overview"]
    assert status == 200
    assert set(body) >= {"targets", "errors", "builtin", "items", "steps", "runs", "active"}
    assert body["builtin"] is False and [t["name"] for t in body["targets"]] == ["stub"]
    assert body["targets"][0]["display"]["run"][1:] == ["stub_run.py", "{targets}"]
    assert [i["uuid"] for i in body["items"]] == [A, B]  # C is closed
    assert body["active"] is None and body["runs"] == []
    assert body["prefill"]["stub"]["targeted"] == ["tests/test_ok.py", "tests/test_bad.py", "tests/test_more.py"]
    status, run = got["run"]
    assert status == 200 and run["run"]["status"] == "running" and run["run"]["uuid"] == B
    rec = got["record"]
    assert rec["status"] == "pass" and rec["counts"]["passed"] == 1
    assert "ran tests/test_ok.py" in rec["output"]
    assert [r["id"] for r in got["after"]["runs"]] == [rec["id"]] and got["after"]["active"] is None
    assert got["cancel_idle"][0] == 409
    assert got["missing"] == 404 and got["bad_uuid"] == 400
    lines = [ln for e in got["events"] for ln in e["lines"]]
    assert all(e["run"] == rec["id"] for e in got["events"])
    assert lines.index("ran tests/test_ok.py") < lines.index("1 passed in 0.1s")
    assert got["events"][-1]["ended"] is True and got["events"][-1]["status"] == "pass"


def test_v10_refusals_and_cancel(server, proj):
    fx.write(proj, "slow.py", "import time\nprint('slow', flush=True)\ntime.sleep(30)\n")
    write_config(proj, {"test_targets": [{"name": "slow", "run": "{python} slow.py", "levels": ["full suite"]}]})
    app = server.create_app(proj, TOKEN, PORT)

    async def go(client):
        out = {}
        r = await client.post("/api/tests/run", headers=headers(**POST),
                              json={"uuid": None, "target": "slow", "level": "full suite", "targets": []})
        out["first"] = (r.status, await r.json())
        r = await client.post("/api/tests/run", headers=headers(**POST),
                              json={"uuid": None, "target": "slow", "level": "full suite", "targets": []})
        out["second"] = (r.status, await r.json())
        r = await client.get("/api/tests/", headers=headers())
        out["active"] = (await r.json())["active"]
        r = await client.post("/api/tests/cancel", headers=headers(**POST), json={})
        out["cancel"] = (r.status, await r.json())
        r = await client.post("/api/tests/run", headers=headers(**POST),
                              json={"target": "nope", "level": "full suite"})
        out["unknown"] = (r.status, await r.json())
        r = await client.post("/api/tests/run", headers=headers(**POST), data="[1]")
        out["body"] = r.status
        return out

    got = with_client(app, go)
    assert got["first"][0] == 200 and got["first"][1]["run"]["uuid"] is None
    assert got["second"] == (409, {"error": "a test run is in progress"})
    assert got["active"]["id"] == got["first"][1]["run"]["id"]
    assert got["cancel"][0] == 200 and got["cancel"][1]["run"]["status"] == "cancelled"
    assert got["unknown"] == (409, {"error": "unknown test target: nope", "field": "target"})
    assert got["body"] == 400


# --- V11 ---

def _steps(proj: Path, uuid: str) -> dict[str, tuple[bool, str | None]]:
    runs = tests_service.runs(proj, uuid)
    return {s["id"]: (s["done"], s["detail"]) for s in tests_service.steps(proj, MANIFEST, uuid, runs)}


def _record(proj: Path, run_id: str, uuid: str, status: str, started: str) -> None:
    folder = proj / "ai" / "state" / "tests"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run_id}.json").write_text(json.dumps({"id": run_id, "uuid": uuid, "status": status,
                                                        "started": started, "ended": started}))


def test_v11_steps(proj):
    got = _steps(proj, B)
    assert got == {"plan": (False, None), "code": (False, "tests/test_ok.py, tests/test_bad.py, tests/test_more.py"),
                   "run": (False, None), "result": (False, None), "outcome": (False, None)}
    fx.write(proj, "tests/test_more.py", "")
    fx.write(proj, f"ai/workspace/test/test-{B}-beta.md", fx.doc("test_info", title="Beta test", status="planned"))
    _record(proj, "t-00000001", B, "fail", "2026-12-19T10:00:00+00:00")
    got = _steps(proj, B)
    assert got["plan"] == (True, f"ai/workspace/test/test-{B}-beta.md")
    assert got["code"][0] is True and got["run"] == (True, "fail")
    assert got["result"] == (False, None) and got["outcome"][0] is False
    fx.write(proj, f"ai/workspace/test/result/result-{B}-beta.md", fx.doc("result_info", title="R", status="passed"))
    assert _steps(proj, B)["outcome"][0] is False  # latest run failed
    _record(proj, "t-00000002", B, "pass", "2026-12-19T11:00:00+00:00")
    got = _steps(proj, B)
    assert got["result"][0] is True and got["outcome"] == (True, "pass")
    # a closed T04 does not count
    (proj / "ai/workspace/test/closed").mkdir()
    (proj / f"ai/workspace/test/test-{B}-beta.md").rename(proj / f"ai/workspace/test/closed/test-{B}-beta.md")
    assert _steps(proj, B)["plan"] == (False, None)
    # an item without a prompt: no targeted paths, so no test code
    assert _steps(proj, A)["code"] == (False, None)
    assert tests_service.steps(proj, MANIFEST, None, []) == []


def test_v11_prefill_per_level(proj):
    pre = lambda level, uuid=B: tests_service.prefill(proj, MANIFEST, uuid, level)  # noqa: E731
    assert pre("targeted") == ["tests/test_ok.py", "tests/test_bad.py", "tests/test_more.py"]
    assert pre("targeted", A) == [] and pre("targeted", None) == []
    assert pre("integration") == []
    (proj / "tests" / "integration").mkdir()
    assert pre("integration") == ["tests/integration"]
    assert pre("full suite") == [] and pre("system") == []
    # the prompt closed: no active prompt document
    (proj / "ai/workspace/prompt/closed").mkdir(exist_ok=True)
    (proj / f"ai/workspace/prompt/prompt-{B}-beta.md").rename(proj / f"ai/workspace/prompt/closed/prompt-{B}-beta.md")
    assert pre("targeted") == []


# --- V16 (Tests screen) ---

def _code(path: Path) -> str:
    """The source without block and line comments."""
    text = re.sub(r"/\*.*?\*/", "", path.read_text(), flags=re.S)
    return "\n".join(re.sub(r"(^|\s)//.*$", "", line) for line in text.splitlines())


def test_v16_tests_screen_static():
    code = _code(PLUGIN / "screen.js")
    assert "innerHTML" not in code and "outerHTML" not in code and "insertAdjacentHTML" not in code
    assert ".style" not in code and "setAttribute('style'" not in code
    assert "Simulated outcome" not in code and "simulated" not in code.lower()
    assert "http://" not in code and "https://" not in code
    assert "export async function render(api)" in code
    # Run disabled with the reason while the engine runs or a test run is active
    assert "runB.disabled = Boolean(reason)" in code
    assert "st.data.engine_running" in code and "st.data.active" in code
    assert "window.confirm(" in code  # cancel cannot be undone
    for text in ("Write test plan with planner", "Propose result document (T05)", "Create issue with planner",
                 "Ask planner about the failures", "Next level: ",
                 "Propose the test plan (T04) for this work item with propose_document.",
                 "Propose the test result document (T05) for this run with propose_document.",
                 "Raise an issue for these test failures.", "Explain these test failures."):
        assert text in code, text
    assert "api.on('tests.output'" in code
    yaml_text = yaml.safe_load((PLUGIN / "plugin.yaml").read_text())
    assert yaml_text == {"id": "tests", "label": "Tests", "order": 60, "screen": "screen.js", "routes": "routes.py"}
