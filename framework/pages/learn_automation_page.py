from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from framework.base_page import BasePage
from framework.components.toast import Toast

PROGRESS_KEYS = {
    "python": "qualivra-python-progress-v4",
    "pytest": "qualivra-pytest-progress-v2",
    "api": "qualivra-api-progress-v2",
    "web-automation": "qualivra-web-automation-progress-v1",
    "playwright": "qualivra-playwright-progress-v3",
    "framework": "qualivra-framework-progress-v2",
    "sql": "qualivra-sql-progress-v2",
    "devtools": "qualivra-devtools-progress-v2",
    "interview": "qualivra-interview-progress-v2",
}
LEGACY_PROGRESS_KEYS = {
    "python": "testcraft-python-progress-v3",
    "pytest": "testcraft-pytest-progress-v1",
}


class LearnAutomationPage(BasePage):
    """Student workspace: track switcher + lesson list (sidebar) and lesson content."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        # sidebar
        self.sidebar: Locator = page.locator("aside.automation-sidebar")
        self.track_heading: Locator = self.sidebar.get_by_role("heading", level=2)
        self.track_switch: Locator = page.get_by_label("Choose a learning track")
        self.active_track_button: Locator = self.track_switch.locator("button.track-active")
        self.progress_percent: Locator = self.sidebar.locator(".progress-row strong")
        self.progress_count: Locator = self.sidebar.locator(".progress-row span")
        self.lesson_count_label: Locator = self.sidebar.locator(".lesson-list-heading small")
        self.lesson_items: Locator = self.sidebar.locator("button.python-nav-item")
        self.active_lesson_item: Locator = self.sidebar.locator("button.python-nav-item.active")
        # content
        self.content: Locator = page.locator("section.python-content")
        self.title: Locator = self.content.get_by_role("heading", level=1)
        self.subtitle: Locator = self.content.locator(".subtitle")
        self.position_pill: Locator = self.content.locator(".pill")
        self.answer_box: Locator = page.get_by_label("Your solution")
        self.solution: Locator = self.content.locator(".solution")
        self.toast = Toast(page).locator
        # footer actions (scoped: "Learning path" also exists in the nav and breadcrumb)
        footer = self.content.locator("footer.lesson-footer")
        self.previous_button: Locator = footer.get_by_role("button", name=re.compile("Previous"))
        self.next_button: Locator = footer.get_by_role("button", name=re.compile(r"Next topic|Finish module"))
        self.footer_path_button: Locator = footer.get_by_role("button", name="Learning path")
        self.breadcrumb_path_button: Locator = self.content.locator(".lesson-breadcrumb").get_by_role("button", name="Learning path")
        self.mobile_breadcrumb: Locator = self.sidebar.locator(".mobile-breadcrumb button")

    # -- tracks ---------------------------------------------------------------------
    def track_button(self, label: str) -> Locator:
        """``label`` is the full track label, e.g. 'pytest for Testers' (stored in the button title)."""
        return self.track_switch.get_by_title(label, exact=True)

    def select_track(self, label: str) -> None:
        self.log.info("select track %s", label)
        self.track_button(label).click()

    # -- lessons --------------------------------------------------------------------
    def lesson_item(self, title: str) -> Locator:
        return self.lesson_items.filter(has=self.page.locator("strong", has_text=title))

    def open_lesson(self, title: str) -> None:
        self.lesson_item(title).click()

    def lesson_titles(self) -> list[str]:
        return [t.strip() for t in self.lesson_items.locator("strong").all_text_contents()]

    # -- challenge block ------------------------------------------------------------
    @property
    def show_solution_button(self) -> Locator:
        return self.content.get_by_role("button", name=re.compile(r"^(Show|Hide) solution$"))

    @property
    def complete_button(self) -> Locator:
        return self.content.get_by_role("button", name=re.compile(r"Mark lesson complete|Lesson completed"))

    def write_answer(self, text: str) -> None:
        self.answer_box.fill(text)

    def mark_complete(self) -> None:
        self.complete_button.click()

    def next(self) -> None:
        self.next_button.click()

    def previous(self) -> None:
        self.previous_button.click()

    def complete_current_and_advance(self) -> None:
        self.mark_complete()
        self.next()

    # -- persistence ----------------------------------------------------------------
    def stored_progress(self, track_id: str) -> list[int]:
        import json

        raw = self.local_storage(PROGRESS_KEYS[track_id])
        return json.loads(raw) if raw else []
