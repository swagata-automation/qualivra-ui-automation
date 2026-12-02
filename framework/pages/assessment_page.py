from __future__ import annotations

from playwright.sync_api import Locator, Page

from framework.base_page import BasePage


class AssessmentPage(BasePage):
    """Assessment Center: readiness quiz + the lightweight interview-prompt card."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        root = page.locator("main.assessment-screen")
        self.root = root
        self.heading: Locator = root.get_by_role("heading", level=1)
        self.questions: Locator = root.locator("article.assessment-question")
        self.answered_counter: Locator = root.locator(".assessment-count")
        self.submit_button: Locator = root.get_by_role("button", name="Submit assessment")
        self.reset_button: Locator = root.get_by_role("button", name="Reset quiz")
        self.score_percent: Locator = root.locator(".score-orb strong")
        self.score_detail: Locator = root.locator(".score-orb small")
        self.skill_headline: Locator = root.locator(".skill-card h2")
        self.feedback: Locator = root.locator(".answer-feedback")
        self.correct_feedback: Locator = root.locator(".answer-feedback.correct")
        self.wrong_feedback: Locator = root.locator(".answer-feedback.wrong")
        self.topic_pills: Locator = root.locator(".topic-pills span")
        # mock-prompt card
        card = root.locator(".interview-card")
        self.prompt: Locator = card.locator(".mock-prompt")
        self.prompt_answer: Locator = card.get_by_placeholder("Write how you would answer an interviewer...")
        self.next_prompt_button: Locator = card.get_by_role("button", name="Next question", exact=True)
        self.clear_prompt_button: Locator = card.get_by_role("button", name="Clear answer")

    def question(self, index: int) -> Locator:
        """0-based question article."""
        return self.questions.nth(index)

    def option(self, question_index: int, option_index: int) -> Locator:
        return self.question(question_index).locator(".option-grid button").nth(option_index)

    def choose(self, question_index: int, option_index: int) -> None:
        self.option(question_index, option_index).click()

    def answer_all(self, choices: list[int]) -> None:
        """``choices[i]`` is the option index to pick for question *i*."""
        for question_index, option_index in enumerate(choices):
            self.choose(question_index, option_index)

    def submit(self) -> None:
        self.submit_button.click()

    def reset(self) -> None:
        self.reset_button.click()
