"""Critical-path checks. If these fail, nothing else is worth running."""
from __future__ import annotations

import re

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.components.top_nav import VIEW_LABELS

pytestmark = pytest.mark.smoke


def test_app_loads_with_title_and_hero(app: QualivraApp, page):
    expect(page).to_have_title(re.compile("Qualivra-Automation"))
    expect(app.learning_path.heading).to_have_text("From zero coding knowledge to automation tester.")
    expect(app.nav.footnote).to_contain_text("QA Automation Academy")


def test_no_console_errors_on_load(page, console_errors):
    app = QualivraApp(page).open()
    expect(app.learning_path.heading).to_be_visible()
    assert console_errors == [], f"console.error during load: {console_errors}"


@pytest.mark.parametrize("view", list(VIEW_LABELS), ids=list(VIEW_LABELS))
def test_every_view_renders(app: QualivraApp, view: str):
    app.nav.go_to(view)
    expect(app.nav.active_button).to_have_text(VIEW_LABELS[view])
    headline = {
        "path": app.learning_path.heading,
        "automation": app.learn.title,
        "assessment": app.assessment.heading,
        "studio": app.studio.heading,
    }[view]
    expect(headline).to_be_visible()


def test_student_can_start_first_python_lesson(app: QualivraApp):
    app.learning_path.start_python.click()
    expect(app.learn.track_heading).to_have_text("Python for Testers")
    expect(app.learn.position_pill).to_contain_text("PYTHON · 1 OF")
    expect(app.learn.title).to_be_visible()
