from __future__ import annotations

import json
import re
from datetime import datetime, timedelta

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.pages.mock_interview_page import RATINGS, MockInterviewPage
from framework.utils import data_loader

pytestmark = [pytest.mark.mock_interview, pytest.mark.regression]
DATA = data_loader.mock_interview()
BANDS = DATA["experience_bands"]
HISTORY_KEY = "qualivra-mock-interview-history"


def js_round(value: float) -> int:
    return int(value + 0.5)


@pytest.fixture
def mock(app: QualivraApp) -> MockInterviewPage:
    app.nav.go_to("assessment")
    expect(app.mock_interview.heading).to_be_visible()
    return app.mock_interview


# ------------------------------------------------------------------------- setup screen
def test_hero_and_question_bank(mock):
    expect(mock.heading).to_have_text("Practice like the interview is real.")
    expect(mock.question_bank_total).to_have_text(re.compile(r"^\d+$"))
    assert int(mock.question_bank_total.inner_text()) > 0


def test_five_experience_levels_with_the_first_selected_by_default(mock):
    expect(mock.experience_cards).to_have_count(len(BANDS))
    for band in BANDS:
        expect(mock.experience_card(band["title"])).to_contain_text(band["subtitle"])
    expect(mock.selected_experience).to_have_count(1)
    expect(mock.selected_experience).to_contain_text(BANDS[0]["title"])
    expect(mock.setup_heading).to_have_text(f"{BANDS[0]['title']} interview")


@pytest.mark.parametrize("band", BANDS, ids=[b["id"] for b in BANDS])
def test_choosing_an_experience_level_updates_the_setup(mock, band):
    mock.choose_experience(band["title"])
    expect(mock.selected_experience).to_contain_text(band["title"])
    expect(mock.setup_heading).to_have_text(f"{band['title']} interview")


def test_setup_options_match_the_product_definition(mock):
    expect(mock.role_select.locator("option")).to_have_text(DATA["roles"])
    expect(mock.round_select.locator("option")).to_have_text(DATA["rounds"])
    expect(mock.duration_buttons).to_have_text([f"{d} min" for d in DATA["durations"]])
    expect(mock.duration_buttons.filter(has_text="30 min")).to_have_class("duration-selected")


@pytest.mark.parametrize("band", BANDS, ids=[b["id"] for b in BANDS])
def test_every_round_is_startable_or_explains_why_not(mock, band):
    """Invariant: no dead ends. A level/round combo either starts, or says there are no questions."""
    mock.choose_experience(band["title"])
    for round_name in DATA["rounds"]:
        mock.choose_round(round_name)
        if mock.practice_button.is_enabled():
            expect(mock.no_questions_note).to_be_hidden()
            expect(mock.simulation_button).to_be_enabled()
        else:
            expect(mock.no_questions_note).to_be_visible()
            expect(mock.simulation_button).to_be_disabled()


def test_history_is_empty_on_first_visit(mock):
    expect(mock.history_empty).to_be_visible()
    expect(mock.history_rows).to_have_count(0)


# ------------------------------------------------------------------------- practice mode
def test_practice_session_basics(mock):
    mock.start_practice()
    expect(mock.mode_label).to_have_text("PRACTICE MODE")
    expect(mock.timer).to_have_count(0)  # the timer only runs in simulation mode
    expect(mock.question_text).not_to_be_empty()
    number, total = mock.question_progress()
    assert number == 1 and total >= 1
    # the app prints the experience *id* ("0-3 years", plain hyphen) here, not the en-dash title
    expect(mock.session_summary).to_contain_text(f"{BANDS[0]['id']} · {DATA['roles'][0]}")


def test_answer_coach_requires_an_answer_and_rating_gates_progress(mock):
    mock.start_practice()
    expect(mock.reveal_button).to_be_disabled()
    mock.answer_box.fill("Start with risk, then approach, example and trade-off.")
    expect(mock.reveal_button).to_be_enabled()
    mock.reveal_button.click()

    expect(mock.coach_panel).to_be_visible()
    for section in ("WHAT THEY TEST", "STRONG ANSWER", "COMMON TRAP", "FOLLOW-UP", "ANSWER FRAMEWORK"):
        expect(mock.coach_panel.get_by_text(section, exact=True)).to_be_visible()
    expect(mock.next_button).to_be_disabled()  # must self-rate first
    mock.rate("Good")
    expect(mock.rating_button("Good")).to_have_class("rating-selected")
    expect(mock.next_button).to_be_enabled()


def test_clear_empties_the_answer(mock):
    mock.start_practice()
    mock.answer_box.fill("temporary")
    mock.clear_button.click()
    expect(mock.answer_box).to_have_value("")


def test_follow_up_question_flow(mock):
    mock.start_practice()
    mock.answer_box.fill("answer")
    mock.reveal_button.click()
    mock.follow_up_button.click()
    expect(mock.follow_up_box).to_be_visible()
    mock.follow_up_box.get_by_placeholder("Answer the follow-up briefly...").fill("short follow-up")
    expect(mock.follow_up_box.locator("textarea")).to_have_value("short follow-up")


def test_exit_session_returns_to_setup(mock):
    mock.start_practice()
    mock.exit_button.click()
    expect(mock.session).to_have_count(0)
    expect(mock.practice_button).to_be_visible()


def test_changing_experience_level_mid_session_abandons_it(mock):
    mock.start_practice()
    mock.choose_experience(BANDS[1]["title"])
    expect(mock.session).to_have_count(0)
    expect(mock.setup_heading).to_have_text(f"{BANDS[1]['title']} interview")


def test_next_question_advances_and_resets_the_form(mock):
    mock.choose_experience(BANDS[0]["title"])
    mock.start_practice()
    _, total = mock.question_progress()
    if total < 2:
        pytest.skip("selected round has a single question")
    first = mock.question_text.inner_text()
    mock.answer_and_rate("first answer", "Strong")
    mock.next_button.click()

    expect(mock.session_summary).to_contain_text(f"Question 2 of {total}")
    expect(mock.question_text).not_to_have_text(first)
    expect(mock.answer_box).to_have_value("")
    expect(mock.coach_panel).to_have_count(0)
    expect(mock.footer_stats).to_have_text("1 rated · 1 strong · 0 good · 0 needs work")


# ------------------------------------------------------------------------- completing a session
@pytest.fixture
def short_session(mock) -> tuple[MockInterviewPage, int]:
    """A practice session on the shortest round, positioned on question 1."""
    _, total = mock.shortest_round()
    mock.start_practice()
    return mock, total


@pytest.mark.parametrize(("rating", "score"), [("Strong", 100), ("Good", 70), ("Needs work", 35)])
def test_completing_a_session_scores_by_self_rating(short_session, rating: str, score: int):
    mock, total = short_session
    assert mock.run_session_to_completion(rating) == total

    expect(mock.result).to_be_visible()
    expect(mock.result_score).to_have_text(f"Your practice score: {score}/100")
    expect(mock.result_stats.nth(0)).to_contain_text(f"{total}Questions rated")
    index = RATINGS.index(rating)  # Needs work / Good / Strong
    expect(mock.result_stats.nth(1 + (2 - index))).to_contain_text(f"{total}")


def test_last_question_button_says_finish(short_session):
    mock, total = short_session
    for _ in range(total - 1):
        mock.answer_and_rate("x")
        mock.next_button.click()
    mock.answer_and_rate("x")
    expect(mock.next_button).to_have_text("Finish interview →")


def test_result_page_offers_scorecard_review_and_recommendation(short_session):
    mock, _ = short_session
    mock.run_session_to_completion("Needs work")
    expect(mock.result.get_by_text("SKILL SCORECARD")).to_be_visible()
    expect(mock.recommendation).to_be_visible()
    expect(mock.result.locator(".review-list details").first).to_be_visible()
    expect(mock.result.get_by_text("Review your rated answers")).to_be_visible()


def test_recommendation_button_opens_the_suggested_track(app: QualivraApp, short_session):
    mock, _ = short_session
    mock.run_session_to_completion("Needs work")
    mock.recommendation.get_by_role("button", name=re.compile("^Open recommended lesson")).click()
    expect(app.nav.active_button).to_have_text("Learn Automation")
    expect(app.learn.track_heading).to_be_visible()


def test_completed_session_is_saved_to_history_and_survives_reload(app: QualivraApp, short_session):
    mock, total = short_session
    mock.run_session_to_completion("Good")
    expect(mock.history_rows).to_have_count(1)
    expect(mock.history_rows.first).to_contain_text("70/100")
    expect(mock.history_rows.first).to_contain_text(DATA["roles"][0])

    stored = json.loads(app.local_storage(HISTORY_KEY))
    assert len(stored) == 1 and stored[0]["score"] == 70 and stored[0]["answered"] == total

    app.reload()
    app.nav.go_to("assessment")
    expect(mock.history_rows).to_have_count(1)


def test_history_keeps_only_the_last_ten_sessions(app: QualivraApp, mock):
    seeded = [
        {"id": str(i), "date": "01/01/2026", "experience": "0-3 years", "role": "SDET", "round": "Coding",
         "mode": "practice", "duration": 30, "answered": 5, "score": 50}
        for i in range(10)
    ]
    app.set_local_storage(HISTORY_KEY, json.dumps(seeded))
    app.reload()
    app.nav.go_to("assessment")
    expect(mock.history_rows).to_have_count(10)

    mock.shortest_round()
    mock.start_practice()
    mock.run_session_to_completion("Strong")
    expect(mock.history_rows).to_have_count(10)
    expect(mock.history_rows.first).to_contain_text("100/100")


def test_corrupt_history_does_not_break_the_page(app: QualivraApp):
    app.set_local_storage(HISTORY_KEY, "{broken")
    app.reload()
    app.nav.go_to("assessment")
    expect(app.mock_interview.heading).to_be_visible()
    expect(app.mock_interview.history_empty).to_be_visible()


def test_retake_and_change_setup(short_session):
    mock, total = short_session
    mock.run_session_to_completion("Good")
    mock.retake_button.click()
    expect(mock.session_summary).to_contain_text(f"Question 1 of {total}")
    mock.run_session_to_completion("Good")
    mock.change_setup_button.click()
    expect(mock.practice_button).to_be_visible()
    expect(mock.result).to_have_count(0)


# ------------------------------------------------------------------------- simulation mode + fake clock
class TestSimulationTimer:
    """Time is controlled with Playwright's clock API - no real waiting, no flakiness."""

    START = datetime(2026, 1, 15, 9, 0, 0)

    @pytest.fixture
    def sim(self, page, app_closed: QualivraApp) -> MockInterviewPage:
        page.clock.install(time=self.START)
        app_closed.open()
        page.clock.pause_at(self.START + timedelta(seconds=30))
        app_closed.nav.go_to("assessment")
        return app_closed.mock_interview

    def test_timer_shows_the_selected_duration_and_counts_down(self, page, sim):
        sim.choose_duration(15)
        sim.start_simulation()
        expect(sim.mode_label).to_have_text("SIMULATION MODE")
        expect(sim.timer).to_have_text("⏱ 15:00")

        page.clock.run_for(5_000)
        expect(sim.timer).to_have_text("⏱ 14:55")
        page.clock.run_for(60_000)
        expect(sim.timer).to_have_text("⏱ 13:55")

    def test_default_duration_is_thirty_minutes(self, sim):
        sim.start_simulation()
        expect(sim.timer).to_have_text("⏱ 30:00")

    def test_timer_turns_to_warning_under_one_minute(self, page, sim):
        sim.choose_duration(15)
        sim.start_simulation()
        expect(sim.timer).not_to_have_class(re.compile("timer-warning"))
        page.clock.run_for((14 * 60 + 1) * 1000)
        expect(sim.timer).to_have_text("⏱ 00:59")
        expect(sim.timer).to_have_class(re.compile("timer-warning"))

    def test_session_ends_and_is_recorded_when_time_runs_out(self, page, sim):
        sim.choose_duration(15)
        sim.start_simulation()
        sim.answer_and_rate("one answer before time is up", "Good")

        page.clock.run_for(15 * 60 * 1000 + 2_000)
        expect(sim.result).to_be_visible()
        expect(sim.session).to_have_count(0)
        # >= 1 (not == 1): React StrictMode in `next dev` double-invokes state updaters, and the app
        # saves history inside one. Production builds record exactly one.
        assert sim.history_rows.count() >= 1
        expect(sim.history_rows.first).to_contain_text("simulation")

    def test_exiting_stops_the_clock_from_ending_a_later_setup(self, page, sim):
        sim.start_simulation()
        sim.exit_button.click()
        page.clock.run_for(31 * 60 * 1000)
        expect(sim.result).to_have_count(0)
        expect(sim.practice_button).to_be_visible()
