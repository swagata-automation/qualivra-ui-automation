"""Facade over the whole application: one object, every page."""
from __future__ import annotations

from playwright.sync_api import Page

from framework.base_page import BasePage
from framework.components.toast import Toast
from framework.components.top_nav import TopNav
from framework.pages.assessment_page import AssessmentPage
from framework.pages.learn_automation_page import LearnAutomationPage
from framework.pages.learning_path_page import LearningPathPage
from framework.pages.lesson_studio_page import LessonStudioPage
from framework.pages.mock_interview_page import MockInterviewPage


class QualivraApp(BasePage):
    """Single-page app: one URL, five "views" switched from the top nav."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        self.nav = TopNav(page)
        self.toast = Toast(page).locator
        self.learning_path = LearningPathPage(page)
        self.learn = LearnAutomationPage(page)
        self.assessment = AssessmentPage(page)
        self.mock_interview = MockInterviewPage(page)
        self.studio = LessonStudioPage(page)

    def open(self) -> "QualivraApp":
        self.log.info("open %s", self.page.url or "/")
        self.page.goto("/")
        self.wait_for_hydration()
        return self

    def open_track(self, label: str) -> LearnAutomationPage:
        """Learning path -> Learn Automation -> the given track."""
        self.nav.go_to("automation")
        self.learn.select_track(label)
        return self.learn
