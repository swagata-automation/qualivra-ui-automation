from __future__ import annotations

from playwright.sync_api import Locator, Page


class Toast:
    """Transient confirmation message (``role="status"``, auto-dismisses after ~3.6s)."""

    def __init__(self, page: Page) -> None:
        self.locator: Locator = page.get_by_role("status")
