Status as of 2026-12-23:
Done: Element, exceptions, SmartLocator, retry, parse_price (+ unit tests),
BasePage (+ 9 integration tests); 2.1 profiles (--profile > PROFILE > chrome).
2.2 Fixtures: playwright_driver/browser (session), context/logger/page (function).
2.3 reports/<run_id>/<profile>/{allure-results,logs,screenshots} (utils/run_paths.py);
run_id by controller -> env RUN_ID (xdist inherits); run.log / run_<gw>.log;
make unit/integration -> reports/DEV (clean); make report = last RUN_* (0.0.0.0:8080).
2.4 Tracing retain-on-failure: traces/<nodeid>[__gw].zip + Allure attach (FAILED_KEY).
--collect-only creates no folders/logs; pytest.ini --allure-no-capture.
Tests: 75 unit, 30 integration — all green; trace on/off/-n 2 checked by temp test.
Now: —
Next: 3.1 DOM exploration of eBay search page (locators for SearchResultsPage).
Open: D8 (checkboxes); ConfigReader env "1"/"0" -> bool, breaks SLOWMO (4.2); secret mask in Allure step title not
tested (log only); navigate() untested (needs network/route); no EOF newline in
core/base_page.py and core/retry.py.
