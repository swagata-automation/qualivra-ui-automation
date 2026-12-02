from __future__ import annotations

from playwright.sync_api import Locator, Page

from framework.base_page import BasePage

VIEW_LABELS = {
    "path": "Learning path",
    "automation": "Learn Automation",
    "assessment": "Assessment",
    "studio": "Lesson Studio",
}


class TopNav(BasePage):
    """The sticky header: brand button + 4 view switches."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.brand: Locator = page.get_by_role("button", name="Go to Qualivra-Automation learning path")
        self.nav: Locator = page.get_by_role("navigation", name="Main navigation")
        self.tagline: Locator = page.get_by_text("QA Automation Academy", exact=True).first
        self.footnote: Locator = page.locator("p.footnote")

    def button(self, view: str) -> Locator:
        """``view`` is a key of VIEW_LABELS or the visible label itself."""
        label = VIEW_LABELS.get(view, view)
        return self.nav.get_by_role("button", name=label, exact=True)

    @property
    def active_button(self) -> Locator:
        return self.nav.locator("button.switch-active")  # no aria-current in the app yet

    def go_to(self, view: str) -> None:
        self.log.info("navigate -> %s", view)
        self.button(view).click()

    def go_home(self) -> None:
        self.brand.click()
