"""Integration tests for core.base_page.BasePage against real Playwright.

Headless chromium + page.set_content(), all network requests aborted
(browser/html_page fixtures live in tests/integration/conftest.py).
"""

import logging

import pytest

from core.base_page import BasePage
from core.element import Element
from core.exceptions import ElementNotFoundError
from utils.config_reader import ConfigReader

LOGGER_NAME = "test.base_page"
# Short per-locator budget: "not found" tests fail fast (config has 4000 ms,
# which would cost 8 s per test with 2 locators). Config is tested separately.
FAST_TIMEOUT_MS = 300
MISSING_CSS = "[data-testid='missing']"

# Clicking the button changes the page title: a visible side effect to assert on.
BUTTON_HTML = (
    "<button id='go' data-testid='go' onclick=\"document.title='clicked'\">Go</button>"
)
GO_BUTTON = Element("go button", ("[data-testid='go']", "//button[text()='Go']"))
GO_BUTTON_VIA_FALLBACK = Element("go button", (MISSING_CSS, "//button[text()='Go']"))
MISSING = Element("missing", (MISSING_CSS, "//button[text()='Nope']"))

INPUT_CSS = "[data-testid='login']"
INPUT_HTML = "<input id='login' data-testid='login' placeholder='Login'>"
LOGIN_INPUT = Element("login input", (INPUT_CSS, "//input[@placeholder='Login']"))

TITLE_HTML = "<h1 data-testid='title' class='title'>Shopping cart</h1>"
TITLE = Element("cart title", ("[data-testid='title']", "//h1[text()='Shopping cart']"))


@pytest.fixture
def logger(caplog) -> logging.Logger:
    # BasePage passes the same logger to SmartLocator: one place to inspect.
    caplog.set_level(logging.DEBUG, logger=LOGGER_NAME)
    return logging.getLogger(LOGGER_NAME)


@pytest.fixture
def base_page(html_page, logger) -> BasePage:
    return BasePage(html_page, logger, timeout_ms=FAST_TIMEOUT_MS)


def _records(caplog, level: int) -> list[str]:
    return [r.getMessage() for r in caplog.records if r.levelno == level]


# --- click --------------------------------------------------------------------


def test_click_first_locator(base_page, html_page, caplog):
    """#1 click via the primary locator -> the real onclick handler runs."""
    html_page.set_content(BUTTON_HTML)

    base_page.click(GO_BUTTON)

    # The click really happened: onclick changed the title.
    assert html_page.title() == "clicked"
    # Found via #1 -> DEBUG only, no fallback warning.
    assert any("OK via #1/2" in m for m in _records(caplog, logging.DEBUG))
    assert _records(caplog, logging.WARNING) == []


def test_click_fallback_to_second_locator(base_page, html_page, caplog):
    """#2 #1 misses, #2 matches -> click goes through, one WARNING 'fallback #2/2'."""
    html_page.set_content(BUTTON_HTML)

    base_page.click(GO_BUTTON_VIA_FALLBACK)

    # Clicked via the fallback XPath.
    assert html_page.title() == "clicked"
    warnings = _records(caplog, logging.WARNING)
    # Exactly one WARNING, so the broken primary gets noticed and fixed.
    assert len(warnings) == 1
    assert "fallback #2/2" in warnings[0]


def test_click_missing_raises_element_not_found(base_page, html_page):
    """#3 No locator matches -> ElementNotFoundError, nothing is clicked."""
    html_page.set_content(BUTTON_HTML)

    with pytest.raises(ElementNotFoundError) as exc_info:
        base_page.click(MISSING)

    # The error names the element and every locator that was tried.
    assert exc_info.value.name == "missing"
    assert exc_info.value.tried == MISSING.locators
    # Control: the existing button was not clicked by mistake.
    assert html_page.title() != "clicked"


# --- set_text -----------------------------------------------------------------


def test_set_text_fills_field(base_page, html_page, caplog):
    """#4 set_text puts the value into the field and logs it (not secret)."""
    html_page.set_content(INPUT_HTML)

    base_page.set_text(LOGIN_INPUT, "john.doe")

    # Control read straight from the DOM: the value is really in the input.
    assert html_page.locator(INPUT_CSS).input_value() == "john.doe"
    # A normal value is shown in the log (as repr).
    assert any("'john.doe'" in m for m in _records(caplog, logging.INFO))


def test_set_text_secret_is_masked_in_log(base_page, html_page, caplog):
    """#5 secret=True -> field filled, log shows '***', the value never appears."""
    html_page.set_content(INPUT_HTML)
    secret = "S3cr3t-pa55"

    base_page.set_text(LOGIN_INPUT, secret, secret=True)

    # Masking affects only the log, not the action: the real value is typed in.
    assert html_page.locator(INPUT_CSS).input_value() == secret
    # The log line shows the mask instead of the value.
    assert any("***" in m for m in _records(caplog, logging.INFO))
    # The secret is in NO record of ANY logger/level (incl. SmartLocator's).
    assert all(secret not in r.getMessage() for r in caplog.records)


# --- get_text -----------------------------------------------------------------


def test_get_text_returns_visible_text(base_page, html_page):
    """#6 get_text returns the element's visible text."""
    html_page.set_content(TITLE_HTML)

    assert base_page.get_text(TITLE) == "Shopping cart"


def test_get_text_missing_raises_element_not_found(base_page, html_page):
    """#7 No locator matches -> ElementNotFoundError (not an empty string)."""
    html_page.set_content(TITLE_HTML)

    with pytest.raises(ElementNotFoundError) as exc_info:
        base_page.get_text(MISSING)

    # The error names the missing element.
    assert exc_info.value.name == "missing"


# --- per-locator timeout ------------------------------------------------------


def test_timeout_from_config_by_default(html_page, logger):
    """#8 No timeout_ms -> the per-locator timeout comes from config."""
    page = BasePage(html_page, logger)

    # Compared with what ConfigReader returns, not a hardcoded 4000:
    # the test stays valid when the config (or its env override) changes.
    expected = int(ConfigReader.get_value("Timeouts.PerLocatorTimeout"))
    assert page.finder.timeout_ms == expected


def test_timeout_param_overrides_config(html_page, logger):
    """#9 timeout_ms passed explicitly -> it is used instead of the config value."""
    page = BasePage(html_page, logger, timeout_ms=1234)

    # The explicit value wins.
    assert page.finder.timeout_ms == 1234
    # Control: it really differs from config, so the check above means something.
    assert int(ConfigReader.get_value("Timeouts.PerLocatorTimeout")) != 1234
