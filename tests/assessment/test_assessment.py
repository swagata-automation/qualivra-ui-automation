from __future__ import annotations

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.utils import data_loader

pytestmark = [pytest.mark.assessment, pytest.mark.regression]
KEY = data_loader.assessment_questions()
TOTAL = len(KEY)


def wrong_choice(question: data_loader.AssessmentQuestion) -> int:
    return next(i for i in range(len(question.options)) if i != question.correct)


def answers_with(correct_count: int) -> list[int]:
    """Pick the right option for the first *correct_count* questions and a wrong one for the rest."""
    return [q.correct if i < correct_count else wrong_choice(q) for i, q in enumerate(KEY)]


@pytest.fixture
def assessment(app: QualivraApp):
    app.nav.go_to("assessment")
    expect(app.assessment.heading).to_be_visible()
    return app.assessment


def test_initial_state(assessment):
    expect(assessment.questions).to_have_count(TOTAL)
    expect(assessment.answered_counter).to_have_text(f"0/{TOTAL} answered")
    expect(assessment.submit_button).to_be_disabled()
    expect(assessment.score_percent).to_have_text("—")
    expect(assessment.score_detail).to_have_text("Not submitted")
    expect(assessment.skill_headline).to_have_text("Build your signal")
    expect(assessment.feedback).to_have_count(0)


def test_topic_pills_match_the_question_bank(assessment):
    expect(assessment.topic_pills).to_have_text(list(dict.fromkeys(q.topic for q in KEY)))


def test_every_question_renders_its_options_lettered(assessment):
    for index, question in enumerate(KEY):
        expect(assessment.question(index).get_by_role("heading", level=3)).to_have_text(question.question)
        options = assessment.question(index).locator(".option-grid button")
        expect(options).to_have_text([f"{chr(65 + i)}. {text}" for i, text in enumerate(question.options)])


def test_selecting_and_changing_an_answer(assessment):
    assessment.choose(0, 1)
    expect(assessment.option(0, 1)).to_have_class("option-selected")
    expect(assessment.answered_counter).to_have_text(f"1/{TOTAL} answered")

    assessment.choose(0, 2)  # change of mind: still one answer, selection moves
    expect(assessment.option(0, 1)).not_to_have_class("option-selected")
    expect(assessment.option(0, 2)).to_have_class("option-selected")
    expect(assessment.answered_counter).to_have_text(f"1/{TOTAL} answered")


def test_submit_requires_every_question_to_be_answered(assessment):
    choices = answers_with(TOTAL)
    for index in range(TOTAL - 1):
        assessment.choose(index, choices[index])
    expect(assessment.submit_button).to_be_disabled()
    assessment.choose(TOTAL - 1, choices[-1])
    expect(assessment.submit_button).to_be_enabled()


@pytest.mark.smoke
def test_perfect_score(assessment):
    assessment.answer_all(answers_with(TOTAL))
    assessment.submit()
    expect(assessment.score_percent).to_have_text("100%")
    expect(assessment.score_detail).to_have_text(f"{TOTAL}/{TOTAL} correct")
    expect(assessment.skill_headline).to_have_text("Interview ready")
    expect(assessment.correct_feedback).to_have_count(TOTAL)
    expect(assessment.wrong_feedback).to_have_count(0)


def test_zero_score(assessment):
    assessment.answer_all(answers_with(0))
    assessment.submit()
    expect(assessment.score_percent).to_have_text("0%")
    expect(assessment.skill_headline).to_have_text("Keep practicing")
    expect(assessment.wrong_feedback).to_have_count(TOTAL)


@pytest.mark.parametrize(
    ("correct", "headline"),
    [
        (16, "Interview ready"),     # 89% - above the 85% line
        (15, "Good foundation"),     # 83% - just under 85%
        (13, "Good foundation"),     # 72% - just over the 70% line
        (12, "Keep practicing"),     # 67% - just under 70%
    ],
)
def test_readiness_bands(assessment, correct: int, headline: str):
    assessment.answer_all(answers_with(correct))
    assessment.submit()
    expect(assessment.score_percent).to_have_text(f"{int(correct / TOTAL * 100 + 0.5)}%")
    expect(assessment.score_detail).to_have_text(f"{correct}/{TOTAL} correct")
    expect(assessment.skill_headline).to_have_text(headline)
    expect(assessment.correct_feedback).to_have_count(correct)
    expect(assessment.wrong_feedback).to_have_count(TOTAL - correct)


def test_feedback_contains_the_explanation(assessment):
    assessment.answer_all(answers_with(0))
    assessment.submit()
    expect(assessment.feedback.first).to_contain_text("✗ Review this one")
    expect(assessment.feedback.first).to_contain_text("—")


def test_answers_are_locked_after_submission(assessment):
    assessment.answer_all(answers_with(TOTAL))
    assessment.submit()
    assessment.choose(0, wrong_choice(KEY[0]))
    expect(assessment.option(0, KEY[0].correct)).to_have_class("option-selected")
    expect(assessment.score_percent).to_have_text("100%")


def test_reset_clears_answers_and_results(assessment):
    assessment.answer_all(answers_with(TOTAL))
    assessment.submit()
    assessment.reset()
    expect(assessment.answered_counter).to_have_text(f"0/{TOTAL} answered")
    expect(assessment.score_percent).to_have_text("—")
    expect(assessment.feedback).to_have_count(0)
    expect(assessment.submit_button).to_be_disabled()


def test_answers_survive_switching_views_in_the_same_session(app: QualivraApp, assessment):
    assessment.choose(0, 0)
    assessment.choose(1, 0)
    app.nav.go_to("automation")
    app.nav.go_to("assessment")
    expect(assessment.answered_counter).to_have_text(f"2/{TOTAL} answered")


# ---- interview-prompt card ---------------------------------------------------------
def test_interview_prompts_cycle(assessment):
    seen = [assessment.prompt.inner_text()]
    for _ in range(12):
        assessment.next_prompt_button.click()
        text = assessment.prompt.inner_text()
        if text == seen[0]:
            break
        seen.append(text)
    else:
        pytest.fail("prompts never wrapped back to the first one")
    assert len(seen) > 1 and len(set(seen)) == len(seen)


def test_prompt_answer_can_be_typed_and_cleared(assessment):
    assessment.prompt_answer.fill("Context, approach, example, trade-off, result.")
    expect(assessment.prompt_answer).to_have_value("Context, approach, example, trade-off, result.")
    assessment.clear_prompt_button.click()
    expect(assessment.prompt_answer).to_have_value("")
