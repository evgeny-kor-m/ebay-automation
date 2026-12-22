import os

import allure
import pytest
from playwright.sync_api import sync_playwright

from driver.driver_factory import DriverFactory
from utils.config_reader import ConfigReader
from utils.logger_setup import LoggerManager
from utils.profile_loader import BrowserProfile, load_profile, resolve_profile_name

run_logger = None

# Typed key for the run-wide store: the selected profile lives under it.
# A key object (not a string) can't clash with other plugins' stash entries.
#
# pytest --profile firefox
#   └ pytest_configure: name="firefox" → load_profile → stash[PROFILE_KEY]
#       └ test asks for page → page asks for browser_profile → stash[PROFILE_KEY] → firefox
PROFILE_KEY = pytest.StashKey[BrowserProfile]()


def pytest_addoption(parser):
    """--profile <name>: browser profile from config/profiles/<name>.yaml."""
    parser.addoption(
        "--profile",
        default=None,
        help="Browser profile (config/profiles/<name>.yaml); else env PROFILE, else chrome",
    )


def init_test_folders():
    # paths = ConfigReader.get_value("Paths", {})
    # base_dir = paths.get("BaseDir")

    # timestamp = datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    # run_folder_name = f"RUN_{timestamp}"
    # root_run_path = os.path.join(os.getcwd(), base_dir, run_folder_name)

    # for key, value in paths.items():
    #     if key in ["BaseDir", "LogFileName"]:
    #         continue
    #     folder_path = os.path.join(root_run_path, value)
    #     os.makedirs(folder_path, exist_ok=True)

    paths = ConfigReader.get_value("Paths", {})
    base_dir = paths.get("BaseDir")

    for key, value in paths.items():
        if key in ["BaseDir", "LogFileName"]:
            continue
        folder_path = os.path.join(base_dir, value)
        os.makedirs(folder_path, exist_ok=True)


def pytest_configure(config):
    """Hook is executed before all tests start"""
    global run_logger

    # Resolve the profile first: an unknown name stops the run before anything starts
    name = resolve_profile_name(config.getoption("--profile"), os.getenv("PROFILE"))
    try:
        # Put the profile into the run's stash: hooks run once, before fixtures,
        # so this is how the value reaches the browser_profile fixture.
        config.stash[PROFILE_KEY] = load_profile(name)
    except ValueError as e:
        raise pytest.UsageError(str(e)) from e

    init_test_folders()
    run_logger = LoggerManager.setup_main_logger()

    run_logger.info("=" * 50)
    run_logger.info("PYTEST: All tests execution started")
    run_logger.info(f"ENVIRONMENT: {ConfigReader.get_value('Environment', 'Testing')}")
    run_logger.info(f"PROFILE: {name}")
    run_logger.info("=" * 50)


def pytest_unconfigure(config):
    """Hook is executed after all tests finish"""

    # pytest_configure stopped early (e.g. unknown profile): nothing was logged
    if run_logger is None:
        return

    try:
        run_logger.info("=" * 50)
        run_logger.info("PYTEST: All test execution finished")
        run_logger.info("=" * 50)
    except ValueError:
        run_logger.warning("log file already closed by pytest")


@pytest.fixture(scope="session")
def browser_profile(request) -> BrowserProfile:
    """The profile selected in pytest_configure (--profile > PROFILE > chrome)."""
    # Same config object as in pytest_configure: read back what it stored.
    return request.config.stash[PROFILE_KEY]


@pytest.fixture(scope="session")
def playwright_driver():
    """The only sync_playwright() in the process: a second one in the same process fails."""
    pw = sync_playwright().start()
    yield pw
    pw.stop()


@pytest.fixture(scope="session")
def browser(playwright_driver, browser_profile):
    """One browser per run (per xdist worker), launched from the profile."""
    browser = DriverFactory.create_browser(playwright_driver, browser_profile)
    yield browser
    browser.close()


@pytest.fixture(scope="function")
def context(browser, browser_profile):
    """Fresh context per test: no cookies/storage leak between tests."""
    context = browser.new_context(viewport=browser_profile.viewport)
    context.set_default_timeout(ConfigReader.get_value("Timeouts.DefaultTimeout"))
    context.set_default_navigation_timeout(
        ConfigReader.get_value("Timeouts.NavigationTimeout")
    )
    yield context
    context.close()


@pytest.fixture(scope="function")
def logger(request, browser_profile):
    """Per-test file logger; propagates to run.log. Attached to Allure after the test."""
    test_name = request.node.name
    test_logger, log_path = LoggerManager.get_test_logger(test_name)

    test_logger.info(f"--- RUN TEST: {test_name} ---")
    test_logger.info(
        f"Profile: {browser_profile.name} engine={browser_profile.engine} "
        f"channel={browser_profile.channel} (Headless: {browser_profile.headless})"
    )

    yield test_logger

    test_logger.info(f"--- END TEST: {test_name} ---")

    # Close the file handler first, so the attached log is complete and the file is released
    for handler in list(test_logger.handlers):
        test_logger.removeHandler(handler)
        handler.close()

    if os.path.exists(log_path):
        with open(log_path, "rb") as f:
            allure.attach(
                f.read(),
                name=f"Logs-{test_name}",
                attachment_type=allure.attachment_type.TEXT,
            )


@pytest.fixture(scope="function")
def page(logger, context):
    """New page in the test's context.

    `logger` comes first on purpose: every test with `page` gets a log and
    RUN/END TEST lines even if it doesn't ask for `logger` itself; it is also
    torn down last, so the log includes the page/context teardown.
    """
    return context.new_page()


@pytest.hookimpl(tryfirst=True, hookwrapper=True)
def pytest_runtest_makereport(item, call):

    outcome = yield
    report = outcome.get_result()

    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page:
            screenshot_dir = os.path.join(
                ConfigReader.get_base_dir(),
                ConfigReader.get_value("Paths.Screenshots", "screenshots"),
            )
            os.makedirs(screenshot_dir, exist_ok=True)

            screenshot_path = os.path.join(screenshot_dir, f"{item.name}_failed.png")
            page.screenshot(path=screenshot_path)

            allure.attach(
                page.screenshot(),
                name="Screenshot on Failure",
                attachment_type=allure.attachment_type.PNG,
            )
            run_logger.error(
                f"Test Failure: {item.name}. Screenshot: {screenshot_path}"
            )
