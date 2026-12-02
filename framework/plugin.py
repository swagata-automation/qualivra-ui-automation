"""pytest plugin: CLI options, fixtures and failure-evidence hooks.

Loaded from the root ``conftest.py`` via ``pytest_plugins``. Everything here is
application-agnostic; the Qualivra-specific page-object fixtures live in
``tests/conftest.py``.

Why not pytest-playwright?  Owning the lifecycle lets us drive everything from
one validated config, name artifacts per test, keep traces/videos *only* for
failures, and fail tests on uncaught JavaScript errors. Do not install
pytest-playwright alongside this plugin - the fixture names would clash.
"""
from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, Playwright, expect, sync_playwright

from framework.artifacts import artifact_dir
from framework.browser import BrowserFactory
from framework.config import ROOT_DIR, Settings, load_settings
from framework.logger import configure_logging, get_logger

log = get_logger("plugin")
SETTINGS_KEY = pytest.StashKey[Settings]()

MARKERS = {
    "smoke": "fast, critical-path checks - run on every commit",
    "regression": "full functional regression suite",
    "navigation": "top-level navigation and routing between views",
    "learning": "Learn Automation workspace (tracks, lessons, progress)",
    "assessment": "Assessment Center quiz and self-practice",
    "mock_interview": "Mock Interview Center",
    "responsive": "mobile / tablet layout checks",
    "a11y": "basic accessibility checks (semantics, keyboard)",
    "slow": "long-running scenarios (excluded from smoke)",
    "device(name)": "emulate a Playwright device, e.g. @pytest.mark.device('iPhone 13')",
    "viewport(width, height)": "override the viewport for one test",
    "skip_browser(*names)": "skip on the listed browsers, e.g. @pytest.mark.skip_browser('webkit')",
    "allow_page_errors": "do not fail the test on uncaught JavaScript exceptions",
}


# --------------------------------------------------------------------------- options
def pytest_addoption(parser: pytest.Parser) -> None:
    group = parser.getgroup("qualivra", "Qualivra UI automation")
    group.addoption("--qa-env", help="environment profile from config/environments.yaml")
    group.addoption("--qa-base-url", help="override the application base URL")
    group.addoption("--qa-browser", choices=["chromium", "firefox", "webkit"])
    group.addoption("--qa-headed", action="store_true", default=None, help="show the browser window")
    group.addoption("--qa-slowmo", type=int, help="slow every action down by N ms (debugging)")
    group.addoption("--qa-trace", choices=["off", "on", "retain-on-failure"])


def pytest_configure(config: pytest.Config) -> None:
    for marker, description in MARKERS.items():
        config.addinivalue_line("markers", f"{marker}: {description}")

    settings = load_settings(
        env=config.getoption("--qa-env"),
        overrides={
            "base_url": config.getoption("--qa-base-url"),
            "browser": config.getoption("--qa-browser"),
            "headless": False if config.getoption("--qa-headed") else None,
            "slow_mo_ms": config.getoption("--qa-slowmo"),
            "trace": config.getoption("--qa-trace"),
        },
    )
    config.stash[SETTINGS_KEY] = settings
    settings.artifacts_dir.mkdir(parents=True, exist_ok=True)
    configure_logging(settings.artifacts_dir.parent / "logs")
    expect.set_options(timeout=settings.expect_timeout_ms)


def pytest_report_header(config: pytest.Config) -> list[str]:
    s = config.stash[SETTINGS_KEY]
    return [f"qualivra: env={s.env} base_url={s.base_url} browser={s.browser} headless={s.headless}"]


def pytest_runtest_setup(item: pytest.Item) -> None:
    settings = item.config.stash[SETTINGS_KEY]
    for marker in item.iter_markers("skip_browser"):
        if settings.browser in marker.args:
            pytest.skip(f"not supported on {settings.browser}")


@pytest.hookimpl(wrapper=True, tryfirst=True)
def pytest_runtest_makereport(item: pytest.Item, call: pytest.CallInfo) -> Iterator[None]:
    report = yield
    setattr(item, f"rep_{report.when}", report)  # lets fixtures see whether the test failed
    return report


def _failed(item: pytest.Item) -> bool:
    return any(getattr(item, f"rep_{phase}", None) and getattr(item, f"rep_{phase}").failed
               for phase in ("setup", "call"))


# --------------------------------------------------------------------------- fixtures
@pytest.fixture(scope="session")
def settings(pytestconfig: pytest.Config) -> Settings:
    return pytestconfig.stash[SETTINGS_KEY]


@pytest.fixture(scope="session")
def playwright_driver() -> Iterator[Playwright]:
    with sync_playwright() as pw:
        yield pw


@pytest.fixture(scope="session")
def browser_factory(playwright_driver: Playwright, settings: Settings) -> BrowserFactory:
    return BrowserFactory(playwright_driver, settings)


@pytest.fixture(scope="session")
def browser(browser_factory: BrowserFactory) -> Iterator[Browser]:
    browser = browser_factory.launch()
    log.info("launched %s %s", browser.browser_type.name, browser.version)
    yield browser
    browser.close()


@pytest.fixture(autouse=True)
def _log_test_boundaries(request: pytest.FixtureRequest) -> Iterator[None]:
    log.info("START %s", request.node.nodeid)
    yield
    outcome = "FAILED" if _failed(request.node) else "done"
    log.info("%s  %s", outcome, request.node.nodeid)


@pytest.fixture
def context(
    request: pytest.FixtureRequest, browser: Browser, browser_factory: BrowserFactory, settings: Settings
) -> Iterator[BrowserContext]:
    item = request.node
    out_dir = artifact_dir(settings.artifacts_dir, item.nodeid)
    video_dir = out_dir / "_video" if settings.video != "off" else None

    device_marker = item.get_closest_marker("device")
    viewport_marker = item.get_closest_marker("viewport")
    ctx = browser_factory.new_context(
        browser,
        video_dir=video_dir,
        device=device_marker.args[0] if device_marker else None,
        viewport=tuple(viewport_marker.args[:2]) if viewport_marker else None,  # type: ignore[arg-type]
    )
    if settings.trace != "off":
        ctx.tracing.start(screenshots=True, snapshots=True, sources=True)

    yield ctx

    failed = _failed(item) or bool(getattr(item, "_qa_page_errors", []))
    pages = list(ctx.pages)

    if settings.trace != "off":
        keep = settings.trace == "on" or (settings.trace == "retain-on-failure" and failed)
        ctx.tracing.stop(path=str(out_dir / "trace.zip") if keep else None)

    videos = [p.video for p in pages if p.video]
    ctx.close()  # flushes the video files
    for video in videos:
        try:
            if settings.video == "on" or (settings.video == "retain-on-failure" and failed):
                video.save_as(str(out_dir / "video.webm"))
        except Exception:  # noqa: BLE001 - evidence collection must never mask the real failure
            log.warning("could not save video", exc_info=True)
    if video_dir and video_dir.exists():
        shutil.rmtree(video_dir, ignore_errors=True)
    if not failed and settings.trace != "on" and settings.video != "on" and settings.screenshot != "on":
        shutil.rmtree(out_dir, ignore_errors=True)  # keep the artifacts folder free of green-test noise


@pytest.fixture
def page(request: pytest.FixtureRequest, context: BrowserContext, settings: Settings) -> Iterator[Page]:
    item = request.node
    page = context.new_page()

    page_errors: list[str] = []
    console_log: list[str] = []
    item._qa_page_errors = page_errors  # type: ignore[attr-defined]
    item._qa_console_log = console_log  # type: ignore[attr-defined]

    page.on("pageerror", lambda err: page_errors.append(f"{err.name}: {err.message}"))
    page.on("console", lambda msg: console_log.append(f"[{msg.type}] {msg.text}"))
    page.on("requestfailed", lambda req: console_log.append(f"[requestfailed] {req.method} {req.url} {req.failure}"))

    yield page

    failed = _failed(item) or bool(page_errors)
    out_dir = artifact_dir(settings.artifacts_dir, item.nodeid)
    if settings.screenshot == "on" or (settings.screenshot == "only-on-failure" and failed):
        try:
            shot = out_dir / "screenshot.png"
            page.screenshot(path=str(shot), full_page=True)
            item.user_properties.append(("screenshot", str(shot)))
        except Exception:  # noqa: BLE001
            log.warning("could not capture screenshot", exc_info=True)
    if failed:
        (out_dir / "browser-console.log").write_text("\n".join(console_log), encoding="utf-8")
        try:
            (out_dir / "dom.html").write_text(page.content(), encoding="utf-8")
        except Exception:  # noqa: BLE001
            pass
        log.error("evidence saved to %s", out_dir)

    if page_errors and not item.get_closest_marker("allow_page_errors"):
        pytest.fail("Uncaught JavaScript errors during the test:\n  " + "\n  ".join(page_errors), pytrace=False)


@pytest.fixture
def console_errors(page: Page, settings: Settings) -> list[str]:
    """Live list of console.error messages, minus ``console_error_ignore_patterns``."""
    errors: list[str] = []

    def on_console(msg: Any) -> None:
        if msg.type == "error" and not any(p in msg.text for p in settings.console_error_ignore_patterns):
            errors.append(msg.text)

    page.on("console", on_console)
    return errors
