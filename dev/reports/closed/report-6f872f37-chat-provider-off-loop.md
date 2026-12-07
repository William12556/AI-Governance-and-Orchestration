# Implementation Report: Chat Providers Off the Loop (prompt-6f872f37)

Created: 2026 December 7

## Table of Contents

- [1.0 Summary](#10-summary)
- [2.0 Files Changed](#20-files-changed)
- [3.0 Test Results](#30-test-results)
- [4.0 Governance Checks](#40-governance-checks)
- [5.0 Deviations](#50-deviations)
- [6.0 Observations](#60-observations)
- [7.0 Session Branch and Commits](#70-session-branch-and-commits)
- [Version History](#version-history)

---

## 1.0 Summary

prompt-6f872f37 (change-6f872f37; audit-e534ddb0 F-01, O-02, O-03) is implemented: FR-01 to FR-04.

- FR-01: `Providers._list` and `ChatService._run` call `Providers.provider` through `asyncio.to_thread`. A search of `ai/webui/src` for `.provider(` found only these two calls (`chat/binding.py` in `_list`, `chat/runner.py` in `_run`); no other call runs on the loop. Construction is serialised by `Providers._build_lock` (`threading.Lock`); the instance cache and the failure cache are read and written under it.
- FR-02: a `ConfigError` of the factory is recorded as `(fingerprint, error text, self.clock())` per name and raised again without calling the factory for `FAILURE_TTL` (60 s) while the fingerprint is unchanged. Expiry, a changed fingerprint or `Providers.invalidate()` clears the entry. Successful instances are cached as before; other exceptions are not cached.
- FR-03: `SessionStore.create` stores a differing non-empty title on an existing entry through `_put` under the store lock and returns `(updated entry, False)`. Without a title, or with the same title, the entry is returned unchanged and `index.json` is not written.
- FR-04: `context.build` passes the history through `_paired`, which adds, after an assistant message's existing tool results, a role tool message with `MISSING_RESULT` for each tool call id without a result among the directly following tool messages. The placeholder carries a role tool event, so the reduction loop cuts it together with its call. Nothing is written to the session file.

[Return to Table of Contents](#table-of-contents)

---

## 2.0 Files Changed

| File | Change |
|---|---|
| `ai/webui/src/chat/binding.py` | `FAILURE_TTL`; `_build_lock`, `_failures`; `provider()` under the lock with the failure cache; `invalidate()` clears failures; `_list` builds through `asyncio.to_thread` (FR-01, FR-02) |
| `ai/webui/src/chat/runner.py` | `_run` builds the provider through `asyncio.to_thread` (FR-01) |
| `ai/webui/src/chat/sessions.py` | `create()` updates a differing non-empty title (FR-03) |
| `ai/webui/src/chat/context.py` | `MISSING_RESULT`, `_paired()`, used by `build()` (FR-04) |
| `tests/webui/chat_support.py` | Helpers `slow_factory_for` and `LoopLag` |
| `tests/webui/test_webui_chat_services.py` | Added T3 to T6 |
| `tests/webui/test_webui_chat_routes.py` | Added T1, T2 |
| `dev/reports/report-6f872f37-chat-provider-off-loop.md` | This report |
| `dev/prompt/prompt-6f872f37-chat-provider-off-loop.md` | Moved to `dev/prompt/closed/` |

[Return to Table of Contents](#table-of-contents)

---

## 3.0 Test Results

Command: `python3 -m pytest tests/engine tests/webui tests/core -q`.

| Run | Result |
|---|---|
| Baseline (base commit 8f68b2b) | 1125 passed, 4 skipped |
| Final (branch head) | 1131 passed, 4 skipped |

The six added tests account for the difference; no existing assertion was changed.

| Test | Name | Result |
|---|---|---|
| T1 | `test_webui_chat_routes.py::test_6f872f37_t1_models_off_loop` | Pass; largest tick gap 0.010–0.011 s over three runs |
| T2 | `test_webui_chat_routes.py::test_6f872f37_t2_reply_off_loop` | Pass; largest tick gap 0.065–0.071 s over three runs |
| T3 | `test_webui_chat_services.py::test_6f872f37_t3_failed_construction_remembered` | Pass |
| T4 | `test_webui_chat_services.py::test_6f872f37_t4_item_title_restored` | Pass |
| T5 | `test_webui_chat_services.py::test_6f872f37_t5_placeholder_for_unpaired_call` | Pass |
| T6 | `test_webui_chat_services.py::test_6f872f37_t6_placeholder_cut_with_its_call` | Pass |

T1 and T2 use a factory that sleeps 0.5 s and assert a largest gap below 0.2 s. T2 first fetches the model list, then changes the provider's configuration (adds `request_timeout_seconds`), so the instance cache misses while the model list stays cached and the build happens in `_run`.

Mutation checks (full offline suite, each in its own worktree; not committed):

| Mutation | Result |
|---|---|
| M1 `_list` calls `self.provider` directly | T1 fails (gap 0.504 s); only failure |
| M2 `_run` calls `self.providers.provider` directly | T2 fails; only failure |
| M3 no failure cache | T3 fails; only failure |
| M4 `create()` returns the existing entry unchanged | T4 fails; only failure |
| M5 no placeholder in `build()` | T5 fails; only failure (T6 still passes: without placeholders no tool message lacks its call either) |

The first M1 run passed T1: the ticker was cancelled before it could record the gap of a block just before exit (largest gap 0.0). `LoopLag` now also counts the gap from the last tick to exit (commit cd0ebc9); M1 and M2 were run again on that commit with the results above.

[Return to Table of Contents](#table-of-contents)

---

## 4.0 Governance Checks

| Check | Baseline | Final |
|---|---|---|
| `python3 ai/engine/src/linter.py dev` | 0 errors, 4 warnings | 0 errors, 4 warnings |
| `python3 ai/engine/src/protocol_checker.py dev` | 0 errors, 0 warnings | 0 errors, 0 warnings |

The four linter warnings are pre-existing (three design documents without `metadata.schema_type`, one anchor in design-eb782f83).

[Return to Table of Contents](#table-of-contents)

---

## 5.0 Deviations

- The prompt's validation names `ai/governance/software-engineering/linter.py` and `protocol_checker.py`; these files are not there. The checkers were run at the paths CLAUDE.md §2.0 names (`ai/engine/src/`).

[Return to Table of Contents](#table-of-contents)

---

## 6.0 Observations

- Operator check: `Providers.clock` is now also read on a failed construction; a test passing an iterator-backed clock with exactly as many ticks as `models()` needs would exhaust it if a factory raises `ConfigError` (none of the existing tests does).
- Operator check: the build lock serialises constructions of all providers, not one per name; a slow Keychain read for one provider delays a concurrent build of another (bounded by `_KEYCHAIN_TIMEOUT`, 10 s).
- Operator check: a placeholder event in the summary line carries the assistant message's time and the call's function name (`<name> result: Error: no result was recorded…`).
- The failure cache keeps the error text only; the re-raised `ConfigError` has no `__cause__` of the original.
- `SessionStore.create` titles are restored for any existing entry with a differing non-empty title, not only item sessions; only `open_item` passes a title today.

[Return to Table of Contents](#table-of-contents)

---

## 7.0 Session Branch and Commits

Branch: `claude/prompt-6f872f37-chat-provider-t9zzf9`, created from `origin/claude/fervent-einstein-tcl3r3`.
Base commit: `8f68b2b42a2ed22de01385aa1da2aa2c8e80df62`.

| Commit | Message |
|---|---|
| 91544db | fix(webui): build chat providers off the loop; restore item titles; pair tool calls |
| 78dd839 | test: chat providers off the loop, failure cache, item title, paired tool calls |
| cd0ebc9 | test: count the gap up to exit in LoopLag |
| (the commit adding this report) | docs(dev): implementation report for prompt-6f872f37; close the prompt |

[Return to Table of Contents](#table-of-contents)

---

## Version History

| Version | Date | Description |
|---|---|---|
| 1.0 | 2026-12-07 | Initial report |

---

Copyright (c) 2026 William Watson. MIT License.
