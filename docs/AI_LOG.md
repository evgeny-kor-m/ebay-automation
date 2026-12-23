# AI Issues

## 2026-11-01 — Architecture Description
Error: The "Files in Repo" table incorrectly listed `core/*` and `flows/*` as implemented layers (showing 0 rows/files) — this description was taken from `CLAUDE.md` rather than the actual codebase.
Discovery: Identified via `ls` + `wc -l` checks. The agent acknowledged the error once presented with the facts.
Conclusion: Always verify the agent’s claims regarding the state of the repository using actual commands.

## 2026-11-01 — cleanup (0.2)
The agent itself detected a side effect (CRLF→LF conversions bloated the diff) and rolled it back.
Removed a dead hook—beyond the scope of the prompt—with an explicit explanation.
Lesson: the repo contains mixed line endings → added `.gitattributes`.

## 2026-11-17 — Exception pickling
The agent identified an issue: exceptions with a custom `__init__` method cannot be reconstructed via `pickle` (which is correct),
and it claimed this poses a risk to `xdist` (an overstatement). Upon further investigation, I checked the `xdist`/`execnet` source code
and ran a test: `xdist` transmits reports as strings and does not use `pickle`.
Conclusion: Always verify findings with facts; the agent may exaggerate the potential consequences.

### 2026-11-18 — SmartLocator real-browser tests
Fixed a test bug where Playwright treated .//span as CSS instead of XPath (only // and .. are recognized as XPath, and // inside a Locator is already relative). Added test 6b specifically for fallback XPath. Verified and added rule to CLAUDE.md

### 2026-11-24 — find_all integration tests
The agent separated its own changes from my uncommitted ones in the report (git diff --stat showed 5 files; only 1 was its). Otherwise I would have thought
it had touched `core/` and `DECISIONS.md`.

### 2026-11-24 — find_all integration tests: `-p no:logging`
The agent ran unit tests with `-p no:logging` to get a clean output. That flag disables the plugin providing the `caplog` fixture → `fixture 'caplog' not found`, 1 error.
Caught before approval by reading the command. → Rule added to CLAUDE.md (Commands).

### 2026-12-14 — unit tests for retry
Agent found a core edge case, fixed its test (core/ untouched), and reported it. Patched core/retry.py (getattr(func, "__qualname__", repr(func))) + test; verified identity (is), silent non-retried logs, and mutation check (2 failures).

### 2026-12-21 — BasePage tests
Agent's tests (5/9 failed) caught a core bug: allure-python stringifies args before @allure.step("...{element.name}"), breaking steps before click()/get_text(). Agent didn't touch core/ or weaken asserts; I fixed it with with allure.step(f"..."). Lesson: @allure.step templates get strings, not objects — only a real run exposed it.

### 2026-12-21 — browser profiles (2.1)
Agent's change (profile check moved before run_logger setup) broke pytest_unconfigure on an unknown profile: AttributeError on None hid the "Unknown profile" message. Fixed with `if run_logger is None: return`.
Caught by: agent, running `--profile nope` from the plan I approved (my prompt required a clear error for unknown profile). Reviewed by me.
Lesson: test the failing scenario, not only the happy path; pytest_unconfigure runs even if configure fails.

### 2026-12-22 — browser fixtures (2.2)
Second review of the agent prompt (separate Claude chat) found a gap: a test using only `page` would have had no log. Fixed before coding: `page` depends on `logger`.
Lesson: review the plan, not only the code.

### 2026-12-22 — run_id and report paths (2.3)
Agent rewrote `logger_setup.py` and `Makefile` as whole files, against the rule in CLAUDE.md, and reported it itself. I checked `git diff`: only the intended lines changed.
Lesson: a rule in CLAUDE.md is not a guarantee; check the diff.

### 2026-12-23 — 2.4 trace on failure
The agent's plan set the failure flag only for failed tests but did not say how it would be read.
A plain stash lookup would raise KeyError in teardown of every passed test, so I asked for .get(KEY, False) before approving.

### 2026-12-23 — test discovery and report folders
The AI suggested sending `pytest --collect-only` runs to reports/DEV. I noticed this would overwrite run.log of unit/integration runs.
A separate reports/COLLECT folder worked, but I then simplified it: collecting tests is not a run, so it creates no folders at all.