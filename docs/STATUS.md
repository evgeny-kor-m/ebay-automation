Status as of 2026-12-22:
Done: Element, exceptions, SmartLocator, retry, parse_price (+ unit tests),
BasePage (+ 9 integration tests); 2.1 profiles (--profile > PROFILE > chrome).
2.2 Fixtures: playwright_driver/browser (session), context/logger/page (function);
page(logger, context); DriverFactory.create_browser(playwright, profile) + SlowMo.
RUN/END TEST via test logger -> test log + run.log; log in Allure (container afters),
screenshot on failure (result) — checked with a temp failing test (removed).
Tests: 63 unit, 30 integration (incl. context isolation) — all green.
Now: —
Next: 2.3 run_id + paths → 2.4 tracing.
Open: D8 (checkboxes); Makefile (.PHONY lint); secret mask in Allure step title not
tested (log only); navigate() untested (needs network/route); no EOF newline in
core/base_page.py and core/retry.py.
