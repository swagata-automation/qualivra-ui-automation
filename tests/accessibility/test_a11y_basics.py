"""Lightweight semantic checks that need no extra dependency.

For full WCAG scanning add axe-core (see README -> "Next steps") and call it from here.
"""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.components.top_nav import VIEW_LABELS

pytestmark = [pytest.mark.a11y, pytest.mark.regression]

# Does every <button> expose a non-empty accessible name (text content or aria-label)?
UNNAMED_BUTTONS_JS = """
() => [...document.querySelectorAll('button')]
  .filter(b => !(b.getAttribute('aria-label') || b.textContent || '').trim())
  .map(b => b.outerHTML.slice(0, 120))
"""


def test_document_declares_a_language(app: QualivraApp, page):
    expect(page.locator("html")).to_have_attribute("lang", "en")


@pytest.mark.parametrize("view", list(VIEW_LABELS), ids=list(VIEW_LABELS))
def test_every_view_has_a_main_landmark_and_heading(app: QualivraApp, page, view):
    app.nav.go_to(view)
    expect(page.get_by_role("main")).to_have_count(1)
    expect(page.get_by_role("heading", level=1).first).to_be_visible()


@pytest.mark.parametrize("view", list(VIEW_LABELS), ids=list(VIEW_LABELS))
def test_buttons_have_accessible_names(app: QualivraApp, page, view):
    app.nav.go_to(view)
    assert page.evaluate(UNNAMED_BUTTONS_JS) == []


def test_main_navigation_is_a_labelled_landmark(app: QualivraApp):
    expect(app.nav.nav).to_be_visible()


def test_lesson_answer_box_has_an_accessible_label(app: QualivraApp):
    app.open_track("Python for Testers")
    expect(app.learn.answer_box).to_be_visible()  # found via aria-label "Your solution"


def test_keyboard_can_operate_the_navigation(app: QualivraApp, page):
    app.nav.button("assessment").focus()
    page.keyboard.press("Enter")
    expect(app.nav.active_button).to_have_text("Assessment")
    page.keyboard.press("Shift+Tab")
    page.keyboard.press("Enter")
    expect(app.nav.active_button).to_have_text("Learn Automation")
