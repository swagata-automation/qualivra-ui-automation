from __future__ import annotations

import re

from playwright.sync_api import Locator, Page

from framework.base_page import BasePage

RATINGS = ("Needs work", "Good", "Strong")


class MockInterviewPage(BasePage):
    """High-bar Mock Interview Center (rendered under the Assessment view)."""

    def __init__(self, page: Page) -> None:
        super().__init__(page)
        root = page.locator("#mock-interview")
        self.root = root
        self.heading: Locator = root.get_by_role("heading", level=1)
        self.question_bank_total: Locator = root.locator(".mock-score-card strong")
        # setup
        self.experience_cards: Locator = root.locator("button.experience-card")
        self.selected_experience: Locator = root.locator("button.experience-selected")
        self.setup_heading: Locator = root.locator(".mock-setup h2")
        self.role_select: Locator = root.get_by_label("Target role")
        self.round_select: Locator = root.get_by_label("Interview round")
        self.duration_buttons: Locator = root.locator(".duration-options button")
        self.practice_button: Locator = root.get_by_role("button", name=re.compile("^Practice mode"))
        self.simulation_button: Locator = root.get_by_role("button", name=re.compile("^Simulation mode"))
        self.no_questions_note: Locator = root.get_by_text("No questions are currently available")
        # live session
        session = root.locator(".mock-session")
        self.session: Locator = session
        self.mode_label: Locator = session.locator(".eyebrow").first
        self.session_summary: Locator = session.locator(".mock-session-top strong")
        self.question_text: Locator = session.locator(".mock-question-area h2")
        self.answer_box: Locator = session.locator("textarea.mock-answer-box")
        self.reveal_button: Locator = session.get_by_role("button", name="Reveal answer coach")
        self.clear_button: Locator = session.get_by_role("button", name="Clear", exact=True)
        self.coach_panel: Locator = session.locator(".answer-coach-panel")
        self.follow_up_button: Locator = session.get_by_role("button", name=re.compile("^Continue with follow-up"))
        self.follow_up_box: Locator = session.locator(".follow-up-box")
        self.next_button: Locator = session.locator("button.next-question-button")
        self.exit_button: Locator = session.get_by_role("button", name="Exit session")
        self.timer: Locator = session.locator(".timer")
        self.footer_stats: Locator = session.locator(".mock-session-footer span")
        # result
        result = root.locator(".mock-result")
        self.result: Locator = result
        self.result_score: Locator = result.get_by_role("heading", level=2)
        self.retake_button: Locator = result.get_by_role("button", name=re.compile("^Retake interview"))
        self.change_setup_button: Locator = result.get_by_role("button", name="Change setup")
        self.result_stats: Locator = result.locator(".result-grid > div")
        self.recommendation: Locator = result.locator(".recommendation-card")
        # history
        self.history_rows: Locator = root.locator(".history-row")
        self.history_empty: Locator = root.locator(".history-empty")

    # -- setup ----------------------------------------------------------------------
    def experience_card(self, title: str) -> Locator:
        return self.experience_cards.filter(has=self.page.locator(".experience-years", has_text=title))

    def choose_experience(self, title: str) -> None:
        self.experience_card(title).click()

    def choose_round(self, round_name: str) -> None:
        self.round_select.select_option(round_name)

    def choose_role(self, role: str) -> None:
        self.role_select.select_option(role)

    def choose_duration(self, minutes: int) -> None:
        self.duration_buttons.filter(has_text=f"{minutes} min").click()

    def start_practice(self) -> None:
        self.practice_button.click()

    def start_simulation(self) -> None:
        self.simulation_button.click()

    # -- session --------------------------------------------------------------------
    def answer_and_rate(self, answer: str, rating: str = "Good") -> None:
        """Type an answer, reveal the coach and self-rate (does NOT advance)."""
        self.answer_box.fill(answer)
        self.reveal_button.click()
        self.rate(rating)

    def rate(self, rating: str) -> None:
        self.coach_panel.locator(".self-rating").get_by_role("button", name=rating, exact=True).click()

    def rating_button(self, rating: str) -> Locator:
        return self.coach_panel.locator(".self-rating").get_by_role("button", name=rating, exact=True)

    def question_progress(self) -> tuple[int, int]:
        """Parse 'Question 3 of 12' from the session header -> (3, 12)."""
        match = re.search(r"Question (\d+) of (\d+)", self.session_summary.inner_text())
        assert match, "question counter not found in session header"
        return int(match[1]), int(match[2])

    def run_session_to_completion(self, rating: str = "Good") -> int:
        """Answer every question in the current session; returns how many were answered."""
        _, total = self.question_progress()
        for number in range(1, total + 1):
            self.answer_and_rate(f"Automated answer {number}", rating)
            self.next_button.click()
        return total

    def history_entries(self) -> list[str]:
        return [row.inner_text() for row in self.history_rows.all()]

    def shortest_round(self, max_questions: int = 10) -> tuple[str, int]:
        """Select (and leave selected) the round with the fewest questions for the current experience.

        The question bank grows over time, so tests must not hard-code round sizes. Starting
        a practice session is the only way the UI reveals a round's size, so probe and exit.
        """
        best: tuple[str, int] | None = None
        for round_name in self.round_select.locator("option").all_text_contents():
            self.choose_round(round_name)
            if self.practice_button.is_disabled():
                continue
            self.start_practice()
            _, total = self.question_progress()
            self.exit_button.click()
            if best is None or total < best[1]:
                best = (round_name, total)
            if total <= 1:
                break
        assert best and best[1] <= max_questions, f"no round with <= {max_questions} questions (best: {best})"
        self.choose_round(best[0])
        return best
