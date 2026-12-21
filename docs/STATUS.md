Status as of 2026-12-21:
Done: Element, exceptions, SmartLocator (find_element/find_all/exists), retry,
utils/price.py parse_price (ILS, D2/D3) + unit tests (18 cases),
1.2.4 BasePage on Element/SmartLocator (navigate/click/set_text with secret mask/get_text)
+ 9 integration tests (click/set_text/get_text/timeout).
Fixed: BasePage click/get_text used @allure.step("{element.name}") — allure passes
args as repr strings -> AttributeError; now `with allure.step(f"...")`.
Refactor: integration smart_locator + log_messages fixtures moved to conftest.py.
Tests: 51 unit, 28 integration — all green (2026-12-21).
Now: —
Next: Phase 2 (profiles, fixtures, run_id, artifacts).
Open: D8 (checkboxes); Makefile (.PHONY lint); secret mask in Allure step title not
tested (log only); navigate() untested (needs network/route); no EOF newline in
core/base_page.py and core/retry.py.
