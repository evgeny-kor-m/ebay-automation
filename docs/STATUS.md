Status as of 2026-12-23:
Done: Element, exceptions, SmartLocator, retry, parse_price (+ unit tests),
BasePage (+ 9 integration tests); 2.1 profiles (--profile > PROFILE > chrome).
2.2 Fixtures: playwright_driver/browser (session), context/logger/page (function).
2.3 reports/<run_id>/<profile>/{allure-results,logs,screenshots} (utils/run_paths.py);
run_id by controller -> env RUN_ID (xdist inherits); run.log / run_<gw>.log;
make unit/integration -> reports/DEV (clean); make report = last RUN_* (0.0.0.0:8080).
2.4 Tracing retain-on-failure: traces/<nodeid>[__gw].zip + Allure attach (FAILED_KEY).
--collect-only creates no folders/logs; pytest.ini --allure-no-capture.
3.1 docs/LOCATORS.md: 11 elements on saved pages, not live (live eBay gave 403 to MCP).
Tests: 75 unit, 30 integration — all green; trace on/off/-n 2 checked by temp test.
Now: —   Next: page objects from docs/LOCATORS.md (SearchResultsPage, home popup).
Open: D8 (checkboxes); ConfigReader env "1"/"0" -> bool, breaks SLOWMO (4.2); secret mask in Allure step title not
tested (log only); navigate() untested (needs network/route); no EOF newline in core/base_page.py, core/retry.py;
popup Confirm is inside an iframe (SmartLocator has no frame support); Next on the last page not verified.
