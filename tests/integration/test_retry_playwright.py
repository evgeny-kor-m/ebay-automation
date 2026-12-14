"""Integration tests for core.retry.retry against real Playwright.

Headless chromium + page.set_content(), all network requests aborted
(browser/html_page fixtures live in tests/integration/conftest.py).
Stub-based tests with a fake sleep live in tests/unit/test_retry.py.
"""

import logging

import pytest

from core.element import Element
from core.exceptions import ElementNotFoundError
from core.retry import retry
from core.smart_locator import SmartLocator

RETRY_LOGGER = "test.retry"
SMART_LOCATOR_LOGGER = "test.smart_locator"
SMART_LOCATOR_TIMEOUT_MS = 500

# The button is added to the DOM only 600 ms after set_content().
LATE_CSS = "[data-testid='late']"
DELAYED_HTML = """
<script>
  setTimeout(() => {
    const b = document.createElement('button');
    b.setAttribute('data-testid', 'late');
    b.textContent = 'Late';
    document.body.appendChild(b);
  }, 600);
</script>
"""
# One attempt waits less than the 600 ms delay, so the first one must time out.
WAIT_TIMEOUT_MS = 300

BUTTON_HTML = "<button id='go' data-testid='go'>Go</button>"
MISSING = Element("missing", ("[data-testid='missing']", "//button[text()='Nope']"))


@pytest.fixture
def retry_logger(caplog) -> logging.Logger:
    # Capture everything retry logs (WARNING per failed attempt, ERROR at the end).
    caplog.set_level(logging.DEBUG, logger=RETRY_LOGGER)
    return logging.getLogger(RETRY_LOGGER)


@pytest.fixture
def smart_locator(caplog) -> SmartLocator:
    # Separate logger, so SmartLocator's own INFO/ERROR don't mix with retry's.
    caplog.set_level(logging.DEBUG, logger=SMART_LOCATOR_LOGGER)
    return SmartLocator(
        timeout_ms=SMART_LOCATOR_TIMEOUT_MS,
        logger=logging.getLogger(SMART_LOCATOR_LOGGER),
    )


def _retry_records(caplog, level: int) -> list[str]:
    # Only records from retry's logger, not from SmartLocator.
    return [
        r.getMessage()
        for r in caplog.records
        if r.name == RETRY_LOGGER and r.levelno == level
    ]


def test_real_playwright_timeout_is_retried(html_page, retry_logger, caplog):
    """#1 Real Playwright TimeoutError is retried until the late element appears."""
    html_page.set_content(DELAYED_HTML)
    # One entry per call of the decorated function.
    calls = []

    # Real sleep here (not faked): the pause must really pass so the element
    # has time to appear. factor=1 -> every pause is 0.2 s.
    @retry(attempts=5, base_delay=0.2, factor=1, jitter=0, logger=retry_logger)
    def read_late_button() -> str:
        calls.append(1)
        late = html_page.locator(LATE_CSS)
        # Raises a real playwright TimeoutError while the button isn't there yet.
        late.wait_for(state="visible", timeout=WAIT_TIMEOUT_MS)
        return late.text_content()

    # Eventually succeeds: the button appeared and its text is returned.
    assert read_late_button() == "Late"
    # The first attempt (300 ms < 600 ms) failed, so there was at least one retry.
    assert len(calls) > 1
    warnings = _retry_records(caplog, logging.WARNING)
    # retry logged the failed first attempt ...
    assert any("attempt 1/5 failed" in w for w in warnings), warnings
    # ... and the reason is the real Playwright timeout.
    assert any("TimeoutError" in w for w in warnings), warnings
    # It recovered in the end: no final ERROR.
    assert _retry_records(caplog, logging.ERROR) == []


def test_real_element_not_found_is_not_retried(
    html_page, smart_locator, retry_logger, caplog
):
    """#2 ElementNotFoundError from real SmartLocator -> no retry, one call."""
    html_page.set_content(BUTTON_HTML)
    # One entry per call of the decorated function.
    calls = []
    # retry calls sleep(delay) between attempts; instead of waiting we record
    # each delay in a list, so the test is instant and checks the exact backoff.
    delays = []

    @retry(attempts=3, jitter=0, sleep=delays.append, logger=retry_logger)
    def find_missing():
        calls.append(1)
        # All locators miss -> real ElementNotFoundError (not a Playwright timeout).
        return smart_locator.find_element(html_page, MISSING)

    # The error propagates as is: it's not in retry's `on`.
    with pytest.raises(ElementNotFoundError):
        find_missing()

    # Exactly one call: a missing element won't appear by repeating.
    assert len(calls) == 1
    # No pauses: retry never planned a second attempt.
    assert delays == []
    # retry stayed silent: no WARNING ...
    assert _retry_records(caplog, logging.WARNING) == []
    # ... and no ERROR (SmartLocator's own ERROR is in its own logger).
    assert _retry_records(caplog, logging.ERROR) == []
