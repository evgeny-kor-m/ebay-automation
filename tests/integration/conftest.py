"""Fixtures for integration tests: real headless Chromium, no network.

Pages are filled with page.set_content(), so tests are offline and deterministic.
"""

import logging
from collections.abc import Callable

import pytest

from core.smart_locator import SmartLocator

SMART_LOCATOR_LOGGER = "test.smart_locator"
SMART_LOCATOR_TIMEOUT_MS = 500


# Module scope: one Chromium launch per test file (launch is the slow part);
# isolation between tests is provided by a fresh context in html_page.
# Overrides the profile-based `browser` from tests/conftest.py: always headless
# Chromium here. Uses the shared playwright_driver, because a second
# sync_playwright() in the same process fails.
@pytest.fixture(scope="module")
def browser(playwright_driver):
    browser = playwright_driver.chromium.launch(headless=True)
    yield browser
    browser.close()


@pytest.fixture
def html_page(browser):
    """Fresh isolated page per test; any network request is aborted."""
    # New context per test: no cookies/storage/DOM leak between tests.
    context = browser.new_context()
    # Abort every request: content comes only from set_content(), never the network.
    context.route("**/*", lambda route: route.abort())
    page = context.new_page()
    yield page
    context.close()


@pytest.fixture
def smart_locator(caplog) -> SmartLocator:
    """Real SmartLocator with its own logger, captured by caplog at DEBUG."""
    # Own logger name, so tests can tell its records from other components'.
    caplog.set_level(logging.DEBUG, logger=SMART_LOCATOR_LOGGER)
    return SmartLocator(
        timeout_ms=SMART_LOCATOR_TIMEOUT_MS,
        logger=logging.getLogger(SMART_LOCATOR_LOGGER),
    )


@pytest.fixture
def log_messages(caplog) -> Callable[..., list[str]]:
    """Return messages(level, logger_name=None) -> captured messages at that level.

    logger_name filters by record.name, e.g. to ignore SmartLocator's records
    when checking what retry logged.
    """

    def messages(level: int, logger_name: str | None = None) -> list[str]:
        return [
            r.getMessage()
            for r in caplog.records
            if r.levelno == level and (logger_name is None or r.name == logger_name)
        ]

    return messages
