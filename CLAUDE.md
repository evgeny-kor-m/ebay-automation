# eBay E2E Automation

An E2E framework for eBay built with Playwright and pytest (Python 3.12). It covers searching with price filtering, adding items to the cart, and verifying the total amount. This is a test assignment; architecture is prioritized over the number of test cases.

## Status
Refactoring in progress. The Architecture section describes the TARGET structure.
Many modules in `core/`, `flows/`, `tests/` are still empty stubs.
Before referring to a file or function, verify it exists and is implemented.
Browser comes from `config/profiles/<name>.yaml`: `--profile <name>` > env `PROFILE` > `chrome`.

## Decisions
Architectural decisions are in `docs/DECISIONS.md`. Follow them; do not re-decide.
Key ones: own DriverFactory + YAML profiles (no pytest-playwright), ILS only,
price ranges are skipped, cart check uses subtotal, Guest auth by default,
reports via `make report`.

## Commands
- Unit tests: `pytest tests/unit -q` (or `make unit`)
- Integration tests (real headless Chromium, no network): `pytest tests/integration -q` (or `make integration`)
- E2E tests: `pytest tests/e2e --profile chrome` (profiles: chrome, firefox, edge)
- Parallel execution: `pytest tests/e2e -n 4 --profile chrome` (planned)
- Import validation: `pytest --collect-only -q`
- Allure report of the last run: `make report` / `make report-all`

## Architecture
Layer structure and dependency flow (circular imports are prohibited):
`tests` → `flows` → `pages` → `core`; `utils` is accessible to all layers.

- `core/` — Infrastructure layer, agnostic to eBay: `Element`, `SmartLocator`, retry logic, `BasePage`, custom exceptions.
- `pages/` — Page Object Model: only `Element` definitions and atomic actions. No business logic.
- `flows/` — The 4 functions required by the assignment: authentication, search, cart operations, assertions. Business logic lives here: pagination, price filtering, variant selection.
- `utils/` — `config_reader`, `logger_setup`, price handling (`parse_price` returning `Decimal`).
- `driver/` — Browser instantiation based on profiles in `config/profiles/*.yaml`.
- `tests/` — Use only `flows/` and `data/`. No knowledge of locators.

## Rules
- Every UI element is an `Element(name, locators)` with at least 2 locators based on *different* attributes (`data-*`, CSS, XPath by text). String selectors outside `Element` are prohibited.
- XPath locators start with `//` (inside a Locator this already searches relative to it). Never `.//` without the `xpath=` prefix: Playwright parses it as CSS, the locator is broken and fallback silently hides it.
- Fallback (iterating locators) and retry (environment instability) are separate mechanisms. `ElementNotFoundError` must not trigger a retry.
- Money is handled only as `Decimal`, never `float`.
- Waits are based on element state; `time.sleep` and `wait_for_timeout` are prohibited.
- No `except Exception: pass`.
- Configuration, URLs and timeouts come from `config/`; never hardcode them.
- Secrets only from `.env`; never in code, logs or reports.
- Use `git mv` to move files (preserves history).
- Preserve LF line endings; never rewrite whole files just to change a few lines.
- Test file names must be unique across `tests/` (no `__init__.py` in test folders):  e.g. `test_smart_locator.py` in unit, `test_smart_locator_playwright.py` in integration.
- Run tests via `make unit` / `make integration`. Never add `-p no:logging`:  it disables the caplog fixture that unit tests rely on.
- For error handling, run the failing scenario (wrong input/option), not only the happy path.

## What to avoid
- Do not weaken or remove assertions to make a test pass. If a test fails, find the cause and report it.
- Do not modify code under test without an explicit request.
- Do not modify `core/` or `utils/price.py` without an explicit request (human-written code).
- Do not add dependencies without prior approval.
- Do not touch files outside the scope of the task.
- Do not `commit` or `push` — a human does that.

## Process
- Before making changes, list the affected files and wait for confirmation.
- Each step = a small diff. After changes, run the relevant tests.
- After finishing a task, update `docs/STATUS.md` (Done / Now / Next / Open), max 15 lines.