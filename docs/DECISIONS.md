# Architecture Decisions

### D1. Browser creation.
A naming conflict between `pytest-playwright` and my custom `page` fixture caused `--browser` to be ignored. I removed the plugin and implemented a `DriverFactory` with YAML-based run profiles (`config/profiles/*.yaml`), each defining the browser, channel, and remote address. Adding a browser now requires only a new profile file.
Profile selection: `--profile` > env `PROFILE` > `chrome` (CLI for local runs, env for CI matrix). The profile is the single source of browser settings: DefaultBrowser/Headless/Viewport removed from appsettings.json. Unknown profile → `pytest.UsageError` before any browser starts. A missing Chrome/Edge build fails loudly, never falls back to bundled Chromium (the chrome profile must mean real Chrome). `remote` set → `NotImplementedError` until Grid/Moon is implemented.

### D2. Currency ILS: 
(eBay's default from Israeli IPs; all data/ budgets are in ILS). Non-ILS prices raise CurrencyMismatchError. Ship to = USA does not change it (checked manually)

### D3. We’re excluding the "ILS 20.00 to ILS 40.00" price range.
The range does not have a definitive price, skip the card and write this in the log.

### D4. Subtotal => Total
"Total = subtotal excluding shipping" means that in the code, we should look at the "Subtotal" line, not the "Total" line.
Shipping is not controlled by our code, and no address is defined for the guest; the task allows the use of the subtotal.

### D5. Auth. 
Real eBay logins cannot be automated (due to CAPTCHA, 2FA, and bot detection). The default mode is "Guest," where scenarios (such as searching or using the shopping cart) run without logging in. Alternatively, there is a "StorageState" option: a session—manually saved once—is injected into the browser. The mode is selected in the configuration, with implementation handled via the Strategy pattern.

### D6. Browser versions. 
Playwright is tied to its own browser builds; you cannot select a specific version. Versions are accessed via channels: `chrome` (stable) and `chrome-beta` (two versions of Chrome), plus `msedge` and `firefox`. If you need precise version numbers, you must use Selenium Grid or Moon — this can be considered either a bonus or a limitation.

### D7. Reporting. 
Test execution only generates allure-results, reports are viewed separately via make report (Allure CLI in WSL, accessible through Windows browser at localhost). Removed AllureManager with hardcoded Windows paths and PowerShell dependencies. The same command now works locally and in CI.

### D8 Code. Broken Selector
(e.g., an XPath expression with an unclosed bracket) —  proceed to the next locator, but log the issue as an ERROR.

### D9. Screenshot upon failure. 
SmartLocator does not take a screenshot; instead, it raises an `ElementNotFoundError` (containing the name and all attempted locators). Screenshots and traces are collected by a test-failure hook in `conftest.py` — one screenshot per failure, with no duplicates. If the flow itself catches the error and continues (for example, by skipping an item), the flow takes the screenshot.

### D10. Code element.py
Extract UI elements into immutable `@dataclasses` with validation in `__post_init__`. This ensures thread safety during parallel execution and adheres to the "fail-fast" principle: if an element is created without a fallback locator or contains a duplicate, the framework will fail immediately upon initialization—before wasting time launching the browser.

### D11. Test strategy
Unit tests only for code with logic where a bug is costly to find via e2e:
Element, exceptions, SmartLocator, retry, parse_price.
Pages and flows are covered by e2e. Coverage is a tool, not a target.

### D12. exists() is instant
Instant is_visible check with no wait — saves time when an element is legitimately absent (e.g., Next on the last page). Call only after awaiting main content (find_all on cards). Log absence as DEBUG, not ERROR.

### D13. Retry: what and how
- Retries only environment errors listed explicitly in `on` (default: Playwright TimeoutError).
  Never ElementNotFoundError (all locators already tried — fallback's job, D8),
  AssertionError, BotChallengeDetected (retrying makes the block worse) or code bugs.
- Exponential backoff `base × factor^(n−1)`, capped by `max_delay`, plus random jitter,
  so parallel workers (`-n 4`) don't retry in the same instant (thundering herd).
- Each failed attempt → WARNING; last one → ERROR and the original exception is re-raised.
- Settings in appsettings.json (`Retry`); `sleep` is injectable so unit tests run instantly
  and check exact delays.

### D14. Retry rules for actions
- Only idempotent actions are retried (`goto`, open item page). "Add to cart" is not retried
  by a bare click: a repeat may add the item twice — re-open the item page or check
  the cart first (Phase 3).
- A retried action first waits for the page to load, then locates elements, so a slow
  page surfaces as a (retryable) timeout, not as ElementNotFoundError.

### D15. Browser per process, context per test
One Playwright and one browser per pytest process (session scope): launching is slow, and sync Playwright allows only one instance per process. Isolation comes from a new BrowserContext per test (cookies, storage, cart). With `-n 4` each xdist worker has its own browser. `page` depends on `logger`, so every browser test has a log even if it does not ask for one.

### D16. One folder per run
Every run writes to `reports/<run_id>/<profile>/`, so runs and browsers never overwrite or mix results. Only the xdist controller creates `RUN_ID` and puts it into the environment; workers inherit it. CI can set `RUN_ID` itself to collect all profiles in one folder. `make unit` / `make integration` use the fixed `RUN_ID=DEV`, so `make report` opens the last real run.
`pytest --collect-only` (VS Code test discovery) writes to `reports/COLLECT`, so it neither creates empty `RUN_*` folders nor overwrites the `DEV` logs.