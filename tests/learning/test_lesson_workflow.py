from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.utils import data_loader

pytestmark = [pytest.mark.learning, pytest.mark.regression]
PYTHON = data_loader.track("python")
PYTEST = data_loader.track("pytest")


def js_round(value: float) -> int:  # JavaScript Math.round (half up), unlike Python's banker's round
    return int(value + 0.5)


@pytest.fixture
def python_lessons(app: QualivraApp):
    return app.open_track(PYTHON.label)


def test_lesson_has_all_six_learning_steps(python_lessons):
    content = python_lessons.content
    for step in ("STEP 1", "STEP 2", "STEP 3", "STEP 4", "STEP 5", "STEP 6"):
        expect(content.get_by_text(re.compile(rf"^{step} ·"))).to_be_visible()
    expect(content.get_by_text("Remember this")).to_be_visible()
    expect(python_lessons.answer_box).to_be_visible()


def test_open_a_lesson_from_the_sidebar(python_lessons):
    python_lessons.lesson_items.nth(2).click()
    expect(python_lessons.position_pill).to_have_text(f"PYTHON · 3 OF {PYTHON.lesson_count}")
    expect(python_lessons.active_lesson_item).to_have_count(1)
    expect(python_lessons.active_lesson_item).to_contain_text(python_lessons.lesson_items.nth(2).locator("strong").inner_text())
    expect(python_lessons.title).to_have_text(python_lessons.lesson_items.nth(2).locator("strong").inner_text())


def test_previous_is_disabled_on_the_first_lesson(python_lessons):
    expect(python_lessons.previous_button).to_be_disabled()
    expect(python_lessons.next_button).to_have_text("Next topic →")


def test_next_and_previous_walk_through_lessons(python_lessons):
    first_title = python_lessons.title.inner_text()
    python_lessons.next()
    expect(python_lessons.position_pill).to_have_text(f"PYTHON · 2 OF {PYTHON.lesson_count}")
    expect(python_lessons.title).not_to_have_text(first_title)
    expect(python_lessons.previous_button).to_be_enabled()
    python_lessons.previous()
    expect(python_lessons.title).to_have_text(first_title)


def test_last_lesson_offers_finish_module_which_returns_to_the_path(app: QualivraApp):
    learn = app.open_track(PYTEST.label)
    learn.lesson_items.last.click()
    expect(learn.title).to_have_text(PYTEST.last_lesson_title)
    expect(learn.next_button).to_have_text("Finish module →")
    learn.next()
    expect(app.nav.active_button).to_have_text("Learning path")


def test_challenge_solution_can_be_toggled(python_lessons):
    expect(python_lessons.solution).to_have_count(0)
    python_lessons.show_solution_button.click()
    expect(python_lessons.solution).to_be_visible()
    expect(python_lessons.solution).to_contain_text("Model solution")
    expect(python_lessons.show_solution_button).to_have_text("Hide solution")
    python_lessons.show_solution_button.click()
    expect(python_lessons.solution).to_have_count(0)


def test_answer_box_and_solution_reset_when_changing_lesson(python_lessons):
    python_lessons.write_answer("my draft answer")
    python_lessons.show_solution_button.click()
    expect(python_lessons.answer_box).to_have_value("my draft answer")
    python_lessons.next()
    expect(python_lessons.answer_box).to_have_value("")
    expect(python_lessons.solution).to_have_count(0)


def test_mark_complete_updates_button_sidebar_progress_and_toast(python_lessons):
    python_lessons.mark_complete()

    expect(python_lessons.toast).to_have_text("Lesson completed. Your progress is saved.")
    expect(python_lessons.complete_button).to_have_text("✓ Lesson completed")
    expect(python_lessons.lesson_items.first.locator(".lesson-number")).to_have_text("✓")
    expect(python_lessons.progress_count).to_have_text(f"1/{PYTHON.lesson_count} complete")
    expect(python_lessons.progress_percent).to_have_text(f"{js_round(100 / PYTHON.lesson_count)}%")


def test_marking_the_same_lesson_twice_does_not_double_count(python_lessons):
    python_lessons.mark_complete()
    python_lessons.mark_complete()
    expect(python_lessons.progress_count).to_have_text(f"1/{PYTHON.lesson_count} complete")
    assert python_lessons.stored_progress("python") == [PYTHON.first_lesson_id]


def test_toast_disappears_on_its_own(python_lessons):
    python_lessons.mark_complete()
    expect(python_lessons.toast).to_be_visible()
    expect(python_lessons.toast).to_be_hidden(timeout=7_000)  # app auto-dismisses after ~3.6s


def test_completing_the_final_lesson_celebrates_the_module(app: QualivraApp):
    learn = app.open_track(PYTEST.label)
    learn.lesson_items.last.click()
    learn.mark_complete()
    expect(learn.toast).to_have_text("Module complete — great work!")


def test_completing_a_run_of_lessons_updates_the_learning_path(app: QualivraApp):
    learn = app.open_track(PYTHON.label)
    for _ in range(3):
        learn.complete_current_and_advance()
    app.nav.go_to("path")

    expect(app.learning_path.start_python).to_have_text("Continue Python →")
    expect(app.learning_path.roadmap_progress_text).to_be_visible()
    done, total = map(int, re.search(r"(\d+)/(\d+) Python", app.learning_path.roadmap_progress_text.inner_text()).groups())
    assert done == 3 and total > 0
    expect(app.learning_path.progress_circle).to_contain_text(f"{js_round(done / total * 100)}%")


def test_progress_survives_switching_views(app: QualivraApp):
    learn = app.open_track(PYTHON.label)
    learn.mark_complete()
    app.nav.go_to("assessment")
    app.nav.go_to("automation")
    expect(learn.lesson_items.first.locator(".lesson-number")).to_have_text("✓")


def test_breadcrumb_and_footer_return_to_the_learning_path(app: QualivraApp):
    learn = app.open_track(PYTHON.label)
    learn.breadcrumb_path_button.click()
    expect(app.nav.active_button).to_have_text("Learning path")
    app.nav.go_to("automation")
    learn.footer_path_button.click()
    expect(app.nav.active_button).to_have_text("Learning path")
