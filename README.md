# Qualivra UI Automation Framework
[![UI tests](https://github.com/swagata-automation/qualivra-ui-automation/actions/workflows/ui-tests.yml/badge.svg)](https://github.com/swagata-automation/qualivra-ui-automation/actions/workflows/ui-tests.yml)

Python · Playwright · pytest — a maintainable UI test framework for the **Qualivra-Automation / QA Automation Academy** web app.

**Currently: 164 tests** across smoke, navigation, learning workflow, progress persistence, assessment scoring, mock interview (incl. a fake-clock timer), responsive and accessibility basics.

## 1. Quick start

```bash
python -m venv .venv && source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python -m playwright install --with-deps chromium         # add firefox webkit for cross-browser

# against the deployed site (edit the URL in config/environments.yaml first if needed)
QA_ENV=production pytest -m smoke

# against your local app  (in the app repo: npm install && npm run dev  ->  http://localhost:3000)
pytest -m smoke                                           # QA_ENV defaults to "local"
```

## 2. Everyday commands

| Goal | Command |
|---|---|
| Critical path only | `pytest -m smoke` |
| Everything | `pytest` |
| One area | `pytest -m assessment` · `pytest tests/learning` · `pytest -k "pytest and track"` |
| Watch it run | `pytest --qa-headed --qa-slowmo 300 tests/smoke` |
| Other browser | `pytest --qa-browser firefox` |
| Other URL | `pytest --qa-base-url https://my-preview.vercel.app` |
| Parallel + retry once | `pytest -n auto --reruns 1` |
| HTML report | `pytest --html=reports/report.html --self-contained-html` |
| Debug a failure | `python -m playwright show-trace reports/artifacts/<test>/trace.zip` |
| Step through a test | `PWDEBUG=1 pytest tests/smoke -k loads` |

## 3. Architecture

```
conftest.py                  registers the framework plugin
config/environments.yaml     profiles: local / staging / production (+ defaults)
framework/
  plugin.py                  CLI options, browser/context/page fixtures, failure-evidence hooks
  config.py                  typed settings: YAML < .env < env vars < CLI flags (validated by pydantic)
  browser.py                 BrowserFactory (launch + context options, device emulation)
  base_page.py               hydration wait, localStorage helpers, shared base
  app.py                     QualivraApp facade -> every page object in one place
  components/                TopNav, Toast            (reusable fragments)
  pages/                     one page object per view (learning path, learn automation, assessment, mock interview, studio)
  utils/data_loader.py       typed access to test_data/*.json
test_data/                   contract data GENERATED from the app source (never hand-edited)
tools/sync_app_data.py       regenerates test_data/ from the app repo
tests/
  conftest.py                `app` fixture (opened, clean-storage app)
  smoke/ navigation/ learning/ assessment/ mock_interview/ responsive/ accessibility/
```

**Layering rule:** tests say *what* (`app.assessment.submit()`), page objects know *how* (locators, waits), the plugin owns *infrastructure* (browser, tracing, evidence). A locator should exist in exactly one place.

### Design decisions worth knowing

- **Own fixtures instead of `pytest-playwright`.** One validated config drives everything; artifacts are named per test; trace/video are kept *only for failures*; uncaught JS exceptions fail the test. Don't install `pytest-playwright` alongside it (fixture names clash). CLI flags are `--qa-*` so they never collide.
- **Test isolation.** Every test gets a fresh browser context, so `localStorage` (where this app keeps progress) starts empty. No test depends on another; all are safe under `pytest-xdist`.
- **Locators:** role / label / title / text first (`get_by_role`, `get_by_label`, `get_by_title`); CSS classes only where the app gives nothing better (each is commented in the page object). Everything is *web-first assertions* (`expect(...)`) — no `sleep`.
- **Hydration wait.** The app is a client-rendered Next.js page; clicking before React hydrates silently does nothing. `BasePage.wait_for_hydration()` waits for React's `__reactProps$` marker on the nav buttons, which removes the classic "first click is flaky" problem.
- **Time-based features use Playwright's clock** (`page.clock`) — the 15-minute simulation timer is tested in milliseconds.
- **Contract data is generated, not typed.** `tools/sync_app_data.py` reads track names, lesson counts, the assessment answer key and mock-interview options straight from the app source, so tests can't drift when you add lessons:
  ```bash
  python tools/sync_app_data.py --app-path ../Qualivra-Automation
  ```
  Re-run it whenever the curriculum changes.
- **Don't hard-code content that grows.** E.g. the mock-interview question bank: `MockInterviewPage.shortest_round()` discovers a small round at run time instead of assuming sizes.

## 4. Failure evidence

On failure, `reports/artifacts/<test-id>/` contains `screenshot.png`, `trace.zip` (DOM snapshots, network, console, every action), `video.webm`, `browser-console.log`, `dom.html`. Passing tests leave nothing behind. Logs go to `reports/logs/`, JUnit XML to `reports/junit.xml` (screenshot paths attached as properties).

## 5. Writing a new test

1. Need a new control? Add a locator/method to the matching class in `framework/pages/` (or a new page + register it in `framework/app.py`).
2. Write the test with the `app` fixture, assert with `expect`, tag with markers:

```python
import pytest
from playwright.sync_api import expect

@pytest.mark.regression
@pytest.mark.learning
def test_solution_toggle(app):
    learn = app.open_track("Python for Testers")
    learn.show_solution_button.click()
    expect(learn.solution).to_be_visible()
```

Useful markers: `smoke`, `regression`, `slow`, `device("iPhone 13")`, `viewport(w, h)`, `skip_browser("webkit")`, `allow_page_errors`. Use `app_closed` instead of `app` when the page must be prepared first (fake clock, route mocks).

## 6. CI

`.github/workflows/ui-tests.yml`: smoke on every push/PR → full regression matrix (chromium, firefox, webkit) → nightly schedule → reports and failure traces uploaded as artifacts. `Dockerfile` gives an identical environment locally (`docker build -t qualivra-ui . && docker run --rm qualivra-ui -m smoke`); keep `PW_VERSION` equal to your Playwright version.

## 7. Make the app easier to test (recommended, small effort)

The app has no `data-testid`s and little ARIA state, so some locators rely on CSS classes. Highest-value changes:

| Change in the app | Why |
|---|---|
| `aria-current="page"` on the active nav button | replaces the `switch-active` class check (also a real a11y win) |
| `aria-pressed` on assessment options, track buttons, duration/rating buttons | replaces `option-selected` / `track-active` class checks |
| `data-testid` on the toast, score orb, timer, lesson list | resilience against restyling |
| One `<h1>` per view (Assessment view currently renders two) | a11y + simpler locators |

`BasePage.by_test_id()` is already there for when you add them.

## 8. Known limits / next steps

- Only Chromium was exercised during development of this framework; the Firefox/WebKit CI jobs are configured but unproven until you run them.
- Not included yet: visual regression (`expect(page).to_have_screenshot()` — add once the design settles), axe-core accessibility scans, API tests (see the Playwright `request` fixture pattern in your own Playwright lessons — a natural next layer).
- Mock-interview history assertion is `>= 1` after a timeout finish because React StrictMode (dev server only) double-runs state updaters.
