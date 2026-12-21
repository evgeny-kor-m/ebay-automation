Status as of 2026-12-21:
Done: Element, exceptions, SmartLocator (find_element/find_all/exists), retry,
utils/price.py parse_price (ILS, D2/D3) + unit tests (18 cases),
1.2.4 BasePage on Element/SmartLocator (navigate/click/set_text with secret mask/get_text)
+ 9 integration tests (click/set_text/get_text/timeout).
Fixed: BasePage allure.step("{element.name}") bug; integration fixtures -> conftest.py.
2.1 Profiles: config/profiles/{chrome,firefox,edge}.yaml, utils/profile_loader.py,
--profile > env PROFILE > chrome; DriverFactory uses profile (remote -> NotImplemented).
Tests: 63 unit, 28 integration — all green; all 3 profiles launch (2026-12-21).
Now: —
Next: Phase 2 rest (fixtures, run_id, artifacts).
Open: D8 (checkboxes); Makefile (.PHONY lint); secret mask in Allure step title not
tested (log only); navigate() untested (needs network/route); no EOF newline in
core/base_page.py and core/retry.py.
