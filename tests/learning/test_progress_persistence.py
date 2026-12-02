"""Progress lives in localStorage (no backend). These tests protect that contract."""
from __future__ import annotations

import json

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.pages.learn_automation_page import LEGACY_PROGRESS_KEYS, PROGRESS_KEYS
from framework.utils import data_loader

pytestmark = [pytest.mark.learning, pytest.mark.regression]
PYTHON = data_loader.track("python")
PYTEST = data_loader.track("pytest")


def test_progress_is_written_to_the_versioned_storage_key(app: QualivraApp):
    learn = app.open_track(PYTHON.label)
    learn.mark_complete()
    expect(learn.progress_count).to_have_text(f"1/{PYTHON.lesson_count} complete")
    assert learn.stored_progress("python") == [PYTHON.first_lesson_id]


def test_progress_survives_a_reload(app: QualivraApp):
    learn = app.open_track(PYTHON.label)
    learn.complete_current_and_advance()
    learn.complete_current_and_advance()

    app.reload()
    app.nav.go_to("automation")
    expect(learn.progress_count).to_have_text(f"2/{PYTHON.lesson_count} complete")
    expect(learn.lesson_items.nth(0).locator(".lesson-number")).to_have_text("✓")
    expect(learn.lesson_items.nth(1).locator(".lesson-number")).to_have_text("✓")


def test_progress_is_tracked_per_track(app: QualivraApp):
    learn = app.open_track(PYTHON.label)
    learn.mark_complete()
    learn.select_track(PYTEST.label)
    expect(learn.progress_count).to_have_text(f"0/{PYTEST.lesson_count} complete")
    assert learn.stored_progress("pytest") == []


def test_legacy_storage_key_is_migrated(app: QualivraApp):
    legacy = LEGACY_PROGRESS_KEYS["python"]
    app.set_local_storage(legacy, json.dumps([PYTHON.first_lesson_id, PYTHON.first_lesson_id + 1]))
    app.page.evaluate("(k) => localStorage.removeItem(k)", PROGRESS_KEYS["python"])
    app.reload()

    app.nav.go_to("automation")
    expect(app.learn.progress_count).to_have_text(f"2/{PYTHON.lesson_count} complete")
    assert app.learn.stored_progress("python") == [PYTHON.first_lesson_id, PYTHON.first_lesson_id + 1]


def test_duplicate_ids_in_storage_are_ignored(app: QualivraApp):
    app.set_local_storage(PROGRESS_KEYS["python"], json.dumps([PYTHON.first_lesson_id] * 3))
    app.reload()
    app.nav.go_to("automation")
    expect(app.learn.progress_count).to_have_text(f"1/{PYTHON.lesson_count} complete")


@pytest.mark.parametrize("corrupt", ["{not json", "null-ish", ""], ids=["malformed", "garbage", "empty"])
def test_corrupt_storage_does_not_break_the_app(app: QualivraApp, corrupt: str):
    app.set_local_storage(PROGRESS_KEYS["python"], corrupt)
    app.reload()

    expect(app.learning_path.heading).to_be_visible()
    app.nav.go_to("automation")
    expect(app.learn.progress_count).to_have_text(f"0/{PYTHON.lesson_count} complete")
    app.learn.mark_complete()  # and it still works afterwards
    expect(app.learn.progress_count).to_have_text(f"1/{PYTHON.lesson_count} complete")


def test_progress_is_isolated_between_browser_contexts(browser, browser_factory, app: QualivraApp):
    app.open_track(PYTHON.label).mark_complete()

    other = browser_factory.new_context(browser)
    try:
        fresh = QualivraApp(other.new_page()).open()
        fresh.nav.go_to("automation")
        expect(fresh.learn.progress_count).to_have_text(f"0/{PYTHON.lesson_count} complete")
    finally:
        other.close()
