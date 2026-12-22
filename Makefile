PROFILE ?= chrome
# Last real run: the most recent reports/RUN_* folder (DEV is not RUN_*, so it is skipped)
RUN     ?= $(shell ls -1d reports/RUN_* 2>/dev/null | tail -1)
# allure serve: 0.0.0.0 so WSL2 forwards it to Windows; fixed port -> http://localhost:8080
REPORT_SERVE = allure serve --host 0.0.0.0 --port $(REPORT_PORT)
REPORT_PORT ?= 8080

.PHONY: unit integration test test-parallel report report-all lint

# Dev runs: fixed folder reports/DEV/, results cleaned each time (no pile-up)
unit:
	RUN_ID=DEV pytest tests/unit -q --clean-alluredir

integration:       ## Real headless Chromium, no network
	RUN_ID=DEV pytest tests/integration -q --clean-alluredir

test:
	pytest tests/e2e --profile $(PROFILE)

test-parallel:
	pytest tests/e2e -n 4 --profile $(PROFILE)

report:            ## Report for a single profile from the last run
	$(if $(RUN),,$(error No reports/RUN_* folder found: run the e2e tests first))
	$(REPORT_SERVE) $(RUN)/$(PROFILE)/allure-results

report-all:        ## All profiles from the last run in a single report
	$(if $(RUN),,$(error No reports/RUN_* folder found: run the e2e tests first))
	$(REPORT_SERVE) $(RUN)/*/allure-results

lint: ## Check the code
	ruff check .
