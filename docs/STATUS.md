Status as of 2026-12-14:
Completed: Element, exceptions, SmartLocator (find_element/find_all/exists), retry.
33 unit tests, 17 integration tests (+2 integration tests for retry — the agent followed the plan; needs verification).
CurrencyMismatchError: removed the default 'expected' value (option B) — needs to be committed.
Current task: writing `utils/price.py` (`parse_price`, ILS) based on the skeleton — will submit for review.
Next steps: `parse_price` tests (via agent) → 1.2.4 `BasePage` implementation using `Element`/`SmartLocator`
(masking secrets in `fill` methods) → Phase 2 (profiles, fixtures, `run_id`, artifacts).
Pending: Rewrite DECISIONS D2 for ILS; D8 (checkboxes); Makefile (`.PHONY lint`).