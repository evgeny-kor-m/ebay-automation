import os
from datetime import datetime

import allure
import pytest
from playwright.sync_api import sync_playwright

from driver.driver_factory import DriverFactory
from utils.config_reader import ConfigReader
from utils.logger_setup import LoggerManager
from utils.profile_loader import BrowserProfile, load_profile, resolve_profile_name
from utils.run_paths import (
    RunPaths,
    build_run_paths,
    resolve_run_id,
    run_log_name,
    safe_file_name,
)

run_logger = None

# Typed key for the run-wide store: the selected profile lives under it.
# A key object (not a string) can't clash with other plugins' stash entries.
#
# pytest --profile firefox
#   └ pytest_configure: name="firefox" → load_profile → stash[PROFILE_KEY]
#       └ test asks for page → page asks for browser_profile → stash[PROFILE_KEY] → firefox
PROFILE_KEY = pytest.StashKey[BrowserProfile]()
# Same idea for this run's folders: reports/<run_id>/<profile>/...
PATHS_KEY = pytest.StashKey[RunPaths]()
# Per-test flag set by makereport when setup/call failed; read in the context teardown.
# Passed tests never get the key, so read it with .get(FAILED_KEY, False).
FAILED_KEY = pytest.StashKey[bool]()


def _worker_id(config) -> str | None:
    """xdist worker id ("gw0"...) on a worker; None on the controller / without -n."""
    # Only xdist workers have config.workerinput
    return getattr(config, "workerinput", {}).get("workerid")


def pytest_addoption(parser):
    """--profile <name>: browser profile from config/profiles/<name>.yaml."""
    parser.addoption(
        "--profile",
        default=None,
        help="Browser profile (config/profiles/<name>.yaml); else env PROFILE, else chrome",
    )


def _resolve_run_id(config) -> str:
    """Controller creates run_id (or takes RUN_ID from outside); workers inherit it."""
    worker = _worker_id(config)
    if worker:
        # Workers are spawned after the controller's pytest_configure and inherit its env
        run_id = os.environ.get("RUN_ID")
        if not run_id:
            raise pytest.UsageError(f"xdist worker {worker}: RUN_ID is not set by the controller")
        return run_id
    existing = os.environ.get("RUN_ID")
    if not existing and config.option.collectonly:
        # --collect-only (e.g. VS Code test discovery on save) must not create an empty
        # RUN_* that make report would pick as "last run". Not DEV: that is make unit/integration.
        existing = "COLLECT"
    run_id = resolve_run_id(existing, datetime.now())
    # Export for the xdist workers (and anything else started from this process)
    os.environ["RUN_ID"] = run_id
    return run_id


# tryfirst: must set allure_report_dir before allure-pytest's own pytest_configure reads it
@pytest.hookimpl(tryfirst=True)
def pytest_configure(config):
    """Hook is executed before all tests start"""
    global run_logger

    # 1. Profile first: an unknown name stops the run before any folder is created
    name = resolve_profile_name(config.getoption("--profile"), os.getenv("PROFILE"))
    try:
        # Put the profile into the run's stash: hooks run once, before fixtures,
        # so this is how the value reaches the browser_profile fixture.
        config.stash[PROFILE_KEY] = load_profile(name)
    except ValueError as e:
        raise pytest.UsageError(str(e)) from e

    # 2. Folders: reports/<run_id>/<profile>/{allure-results,logs,screenshots}
    run_id = _resolve_run_id(config)
    paths = build_run_paths(
        ConfigReader.get_value("Paths.BaseDir", "reports"),
        run_id,
        name,
        logs=ConfigReader.get_value("Paths.Logs", "logs"),
        screenshots=ConfigReader.get_value("Paths.Screenshots", "screenshots"),
        allure_results=ConfigReader.get_value("Paths.AllureResults", "allure-results"),
        traces=ConfigReader.get_value("Paths.Traces", "traces"),
    )
    for folder in paths.all_dirs():
        os.makedirs(folder, exist_ok=True)
    config.stash[PATHS_KEY] = paths

    # An explicit --alluredir wins; otherwise results go into this run's folder
    if not config.option.allure_report_dir:
        config.option.allure_report_dir = str(paths.allure_results)

    # 3. Run logger: run.log, or run_<worker>.log on an xdist worker
    run_logger = LoggerManager.setup_main_logger(paths.logs, run_log_name(_worker_id(config)))

    run_logger.info("=" * 50)
    run_logger.info("PYTEST: All tests execution started")
    run_logger.info(f"ENVIRONMENT: {ConfigReader.get_value('Environment', 'Testing')}")
    run_logger.info(f"PROFILE: {name}")
    run_logger.info(f"RUN_ID: {run_id}")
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
def context(request, browser, browser_profile):
    """Fresh context per test: no cookies/storage leak between tests.

    Tracing (BrowserSettings.Tracing) is retain-on-failure: trace.zip is kept
    only for a failed test, a passed test's trace is dropped.
    """
    context = browser.new_context(viewport=browser_profile.viewport)
    tracing = ConfigReader.get_value("BrowserSettings.Tracing", False)
    if tracing:
        context.tracing.start(screenshots=True, snapshots=True)
    context.set_default_timeout(ConfigReader.get_value("Timeouts.DefaultTimeout"))
    context.set_default_navigation_timeout(
        ConfigReader.get_value("Timeouts.NavigationTimeout")
    )
    yield context

    # close() always runs, even if tracing.stop fails (that error is not swallowed)
    try:
        if tracing:
            # Flag is set by makereport (setup/call) before this teardown runs
            if request.node.stash.get(FAILED_KEY, False):
                trace_name = safe_file_name(request.node.nodeid, _worker_id(request.config))
                trace_path = request.config.stash[PATHS_KEY].traces / f"{trace_name}.zip"
                context.tracing.stop(path=trace_path)
                allure.attach.file(
                    trace_path,
                    name="Trace on Failure",
                    attachment_type="application/zip",
                    extension="zip",
                )
            else:
                # No path: the trace is discarded, no file is written
                context.tracing.stop()
    finally:
        context.close()


@pytest.fixture(scope="function")
def logger(request, browser_profile):
    """Per-test file logger; propagates to run.log. Attached to Allure after the test."""
    test_name = request.node.name
    # File name from the full nodeid (+ worker): unique across files and workers
    log_name = safe_file_name(request.node.nodeid, _worker_id(request.config))
    test_logger, log_path = LoggerManager.get_test_logger(
        log_name, request.config.stash[PATHS_KEY].logs
    )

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

    # Flag first: even if the screenshot below fails, the context teardown keeps the trace
    if report.when in ("setup", "call") and report.failed:
        item.stash[FAILED_KEY] = True

    if report.when == "call" and report.failed:
        page = item.funcargs.get("page")
        if page:
            # Same naming as the test log: nodeid + worker
            screenshot_name = safe_file_name(item.nodeid, _worker_id(item.config))
            screenshot_path = os.path.join(
                item.config.stash[PATHS_KEY].screenshots, f"{screenshot_name}_failed.png"
            )
            page.screenshot(path=screenshot_path)

            allure.attach(
                page.screenshot(),
                name="Screenshot on Failure",
                attachment_type=allure.attachment_type.PNG,
            )
            run_logger.error(
                f"Test Failure: {item.name}. Screenshot: {screenshot_path}"
            )
