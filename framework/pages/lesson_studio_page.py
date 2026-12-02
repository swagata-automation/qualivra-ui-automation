from __future__ import annotations

from playwright.sync_api import Locator, Page

from framework.base_page import BasePage


class LessonStudioPage(BasePage):
    """Authoring workspace - currently a placeholder with a 3-step roadmap."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        root = page.locator("main.studio-screen")
        self.heading: Locator = root.get_by_role("heading", level=1)
        self.roadmap_steps: Locator = root.locator(".studio-roadmap > div")
        self.placeholder: Locator = root.locator(".studio-placeholder")
