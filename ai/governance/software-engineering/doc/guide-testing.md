Created: 2026 December 21

# Testing — Operator Guide

---

## Table of Contents

- [1.0 Purpose](#10-purpose)
- [2.0 Test Types](#20-test-types)
- [3.0 On-Target and Hardware-in-the-Loop Testing](#30-on-target-and-hardware-in-the-loop-testing)
- [4.0 Progressive Validation](#40-progressive-validation)
- [5.0 Test Targets](#50-test-targets)
- [6.0 The Tests Screen](#60-the-tests-screen)
- [7.0 Recording Results](#70-recording-results)
- [Version History](#version-history)

---

## 1.0 Purpose

This guide explains, for the operator of a downstream project, how testing works under the software-engineering governance model and how the web GUI's Tests screen runs tests. The rules themselves are in `ai/governance/software-engineering/governance.md` §P15 Test; section numbers below refer to it.

The planner writes test documents and test code; the engine's worker writes test code during implementation (`tests/` is a writable path of the manifest); you run tests and decide what follows from a result.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Test Types

The governance model names the following test types (P15.4, P15.16, P15.17). A T04 test document states its type in `test_info.type`.

| Type | What it checks | Where it runs (P15.17) |
|---|---|---|
| Unit | One component, with its dependencies replaced by mocks (P15.9). Mandatory for every component. | Development platform |
| Integration | The boundaries between components, with the real subsystems where needed. | Target deployment platform |
| System | The whole application as deployed. | Target deployment platform only |
| Acceptance | That requirements are met, at milestones. | Target deployment platform |
| Regression | The whole of `tests/`, kept permanently (P15.7, P15.11). | Development platform, then target platform |
| Performance | Non-functional requirements, measured periodically. | Target deployment platform only |

Two further terms are used in this guide and in the Tests screen. They are not separate test types of the governance model:

- **Smoke test:** a short check that a deployed or started system works at all (it starts, answers, shows its main screen), run before the longer tests. A smoke test is usually a small system test.
- **On-target and hardware-in-the-loop tests:** integration or system tests run on the device the software is built for, see §3.0.

Test files live under `tests/` at the project root, are named `test_*.py` after the behaviour under test and are permanent (P15.3, P15.7). One-off diagnostic scripts run outside the repository and are not committed (P15.15).

[Return to Table of Contents](#table-of-contents)

---

## 3.0 On-Target and Hardware-in-the-Loop Testing

**On-target testing** runs tests on the target deployment platform instead of the development machine: for example on a Raspberry Pi the software is deployed to. P15.17 requires the target platform for system, acceptance and performance tests and for integration tests that need the actual subsystems.

**Hardware-in-the-loop (HIL) testing** is on-target testing in which the software drives and reads real attached hardware (sensors, displays, buses, inverters) rather than mocks. It finds faults that mocks hide, such as timing, wiring and protocol details. It needs the hardware to be available and in a known state, so it is planned in the T04 document with its preconditions (P15.5) and platform requirements (P15.17).

Typical sequence for a device target:

1. **Prepare:** deploy the build or the changed files to the device.
2. **Run:** start the tests on the device, usually over SSH.
3. **Collect:** copy logs and result files back to the project, for example below `logs/`.

The web GUI runs these three steps as one test target (§5.0). It runs only the project's own commands from `ai/config.yaml`; it does not connect to the device itself.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Progressive Validation

Validation is graduated and its stages run in order, without skipping (P15.10, P15.15, P15.18):

1. **Targeted:** the permanent test written for the fix, run alone by node id or `-k`.
2. **Integration:** the tests of the components that depend on the change.
3. **Regression (full suite):** the whole of `tests/`; required before a document is closed.

On the development platform the stages use the local target. Before a release, the full suite also runs on the target platform (P15.17 validation workflow).

In the Tests screen the stages are the target's **levels**. The built-in local target has the levels `targeted`, `integration` and `full suite`; after a passing run the screen offers the next level.

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Test Targets

A test target is a named sequence of commands of the project. Targets are defined in `ai/config.yaml` under `webui.test_targets`:

```yaml
webui:
  test_targets:
    - name: local
      run: "{python} -m pytest -q {targets}"
      levels: [targeted, integration, full suite]
    - name: pi
      location: "raspberrypi.local"
      prepare: "bin/deploy.sh"
      run: "ssh pi@raspberrypi.local 'cd app && python3 -m pytest -q {targets}'"
      collect: "bin/fetch-logs.sh"
      levels: [system]
      timeout_seconds: 900
```

| Key | Meaning |
|---|---|
| `name` | Unique, non-empty name shown in the Tests screen. |
| `location` | Optional text shown with the target. |
| `prepare`, `run`, `collect` | Commands run in this order in the project root; `run` is required. `{python}` is the GUI's Python interpreter (`webui.python`), `{targets}` the test paths given for the run. |
| `levels` | The validation levels offered for the target (§4.0). |
| `timeout_seconds` | Optional limit per command. |

Without `webui.test_targets` the built-in target `local` applies. Commands run without a shell, so pipes and redirections belong in a script that the command calls.

[Return to Table of Contents](#table-of-contents)

---

## 6.0 The Tests Screen

The Tests screen of the web GUI (see `ai/webui/doc/guide-webui.md`) shows one work item at a time in five steps:

1. **Test plan:** the T04 document. "Write test plan with planner" asks the planner to propose it.
2. **Test code:** written by the engine's worker during implementation, or by the planner's proposal.
3. **Run:** choose the target, the level and, for a targeted run, the test paths, then "Run tests". The output streams below. A run is refused while an engine run is in progress, and one test run runs at a time.
4. **Result:** "Propose result document (T05)" asks the planner to propose the T05 document from the run output.
5. **Outcome:** a failure becomes an issue ("Create issue with planner"); a pass is shown on the work item's acceptance review card.

Each finished run is recorded in `ai/state/tests/<run-id>.json` and listed under Test runs. The Work items details list the runs of the item, and the acceptance review card states the latest one.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Recording Results

- **T04 test document** (`ai/workspace/test/`): scope, test cases, environment and platform (P15.2, P15.4, P15.5). It is coupled to the prompt it tests (P15.12) and closed only after the full suite passes (P15.11).
- **T05 result document** (`ai/workspace/test/result/`): counts, failures and coverage of an execution (P15.6, P15.13). A failed result leads to a new T06 issue (P03.1, P15.13); a passed result allows the documents to be closed.
- **Run records** of the Tests screen are working data in the state folder, not governance documents; a T05 document records the result that counts.

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-21 | Initial document (change-9d647a8e FR-04; requirements-7d400678 DEP-09) |

---

Copyright (c) 2026 William Watson. MIT License.
