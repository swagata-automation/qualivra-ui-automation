from __future__ import annotations

import re

from playwright.sync_api import Dialog, Locator, Page

from framework.base_page import BasePage



class LearningPathPage(BasePage):
    """Landing view: hero, quick-start, roadmap cards."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.heading: Locator = page.get_by_role("heading", level=1)
        self.start_python: Locator = page.get_by_role("button", name=re.compile(r"^(Start Python for Testers|Continue Python)"))
        self.preview_pytest: Locator = page.get_by_role("button", name=re.compile(r"^Preview pytest"))
        self.open_interview_lab: Locator = page.get_by_role("button", name=re.compile(r"^Open Interview Lab"))
        self.roadmap_cards: Locator = page.locator("button.roadmap-card")
        self.progress_circle: Locator = page.locator(".journey-circle")
        self.roadmap_progress_text: Locator = page.get_by_text(re.compile(r"\d+/\d+ Python lessons complete"))
        self.java_card: Locator = page.locator("button.language-card").filter(has_text="Java")
        self.python_card: Locator = page.locator("button.language-card").filter(has_text="Python")

    def roadmap_card(self, title: str) -> Locator:
        return self.roadmap_cards.filter(has=self.page.get_by_role("heading", name=title, level=3))

    def quick_action(self, text: str) -> Locator:
        return self.page.locator(".quick-actions button").filter(has_text=text)

    def open_roadmap_card(self, title: str) -> None:
        self.roadmap_card(title).click()

    def click_java_and_capture_alert(self) -> str:
        """The Java card raises a native ``alert()``; accept it and return its message."""
        messages: list[str] = []

        def on_dialog(dialog: Dialog) -> None:
            messages.append(dialog.message)
            dialog.accept()

        self.page.once("dialog", on_dialog)
        self.java_card.click()
        return messages[0] if messages else ""
