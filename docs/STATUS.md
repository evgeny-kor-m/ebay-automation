Status as of 2026-12-14:
Done: Element, exceptions, SmartLocator (find_element/find_all/exists), retry.
Tests: 33 unit, 19 integration (incl. 2 for retry) — all green.
Done today: CurrencyMismatchError without default `expected`; D2/D3 rewritten for ILS.
Now: writing utils/price.py (parse_price, ILS) — CURRENCY constant only so far.
Next: parse_price tests (agent) → 1.2.4 BasePage on Element/SmartLocator
(mask secrets in fill) → Phase 2 (profiles, fixtures, run_id, artifacts).
Open: D8 (checkboxes); Makefile (.PHONY lint).