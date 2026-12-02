"""Browser / context creation, isolated from pytest so it can be reused in scripts."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from playwright.sync_api import Browser, BrowserContext, Playwright

from framework.config import Settings


class BrowserFactory:
    def __init__(self, playwright: Playwright, settings: Settings) -> None:
        self._pw = playwright
        self._settings = settings

    def launch(self) -> Browser:
        args: list[str] = []
        if os.getenv("CI") and self._settings.browser == "chromium":
            args.append("--no-sandbox")  # required in most Docker/CI containers
        return getattr(self._pw, self._settings.browser).launch(
            headless=self._settings.headless,
            slow_mo=self._settings.slow_mo_ms,
            args=args,
        )

    def new_context(
        self,
        browser: Browser,
        *,
        video_dir: Path | None = None,
        device: str | None = None,
        viewport: tuple[int, int] | None = None,
    ) -> BrowserContext:
        s = self._settings
        options: dict[str, Any] = {
            "viewport": s.viewport.model_dump(),
            "locale": s.locale,
            "timezone_id": s.timezone_id,
            "base_url": s.base_url,
            "ignore_https_errors": True,
        }
        if device:
            descriptor = dict(self._pw.devices[device])  # raises KeyError for unknown names
            descriptor.pop("default_browser_type", None)
            options.update(descriptor)
        if viewport:
            options["viewport"] = {"width": viewport[0], "height": viewport[1]}
        if video_dir:
            options["record_video_dir"] = str(video_dir)

        context = browser.new_context(**options)
        context.set_default_timeout(s.default_timeout_ms)
        context.set_default_navigation_timeout(s.navigation_timeout_ms)
        return context
