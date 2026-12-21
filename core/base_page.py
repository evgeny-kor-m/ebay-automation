import logging

import allure
from playwright.sync_api import Page

from core.element import Element
from core.smart_locator import SmartLocator
from utils.config_reader import ConfigReader


class BasePage:
    """Base for all page objects: atomic actions on Elements via SmartLocator."""

    def __init__(self, page: Page, logger: logging.Logger, timeout_ms: int | None = None):
        self.page = page
        self.logger = logger
        # Per-locator wait budget; config value unless the caller overrides it
        if timeout_ms is None:
            timeout_ms = int(ConfigReader.get_value("Timeouts.PerLocatorTimeout", 4000))
        self.finder = SmartLocator(timeout_ms, logger)

    @allure.step("Navigate to: {url}")
    def navigate(self, url: str):
        """Open url and wait for the page load."""
        self.logger.info(f"Navigating to: {url}")
        self.page.goto(url)
        self.logger.debug(f"Page loaded: {self.page.url}")

    def click(self, element: Element):
        """Find element (with fallback) and click it."""
        with allure.step(f"Click: {element.name}"):
            self.logger.info(f"Clicking: {element.name}")
            self.finder.find_element(self.page, element).click()
            self.logger.debug(f"Clicked: {element.name}")

    # No @allure.step decorator here: it would put `text` (maybe a password) into the report
    def set_text(self, element: Element, text: str, secret: bool = False):
        """Fill element with text; secret=True masks the value in log and report."""
        shown = "***" if secret else repr(text)
        with allure.step(f"Fill '{element.name}' with {shown}"):
            self.logger.info(f"Fill '{element.name}' with {shown}")
            self.finder.find_element(self.page, element).fill(text)

    def get_text(self, element: Element) -> str:
        """Return the visible text of element."""
        with allure.step(f"Get text: {element.name}"):
            self.logger.debug(f"Reading text from: {element.name}")
            text = self.finder.find_element(self.page, element).inner_text()
            self.logger.debug(f"Text retrieved: '{text}'")
            return text