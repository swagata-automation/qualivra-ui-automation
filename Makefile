.PHONY: install browsers smoke test parallel headed lint sync-data trace clean

install:
	python -m pip install -r requirements-dev.txt
browsers:
	python -m playwright install --with-deps chromium firefox webkit

smoke:      ## fast critical-path run
	pytest -m smoke
test:       ## full suite
	pytest
parallel:   ## all CPU cores + one retry for infrastructure hiccups
	pytest -n auto --reruns 1 --reruns-delay 1 --html=reports/report.html --self-contained-html
headed:     ## watch it run
	pytest --qa-headed --qa-slowmo 300 -m smoke
lint:
	ruff check . && ruff format --check . && mypy framework
sync-data:  ## regenerate test_data/ from the app repo:  make sync-data APP=../Qualivra-Automation
	python tools/sync_app_data.py --app-path $(APP)
trace:      ## open a failure trace:  make trace T=reports/artifacts/<test>/trace.zip
	python -m playwright show-trace $(T)
clean:
	rm -rf reports .pytest_cache
