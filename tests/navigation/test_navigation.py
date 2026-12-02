from __future__ import annotations

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.components.top_nav import VIEW_LABELS
from framework.utils import data_loader

pytestmark = [pytest.mark.navigation, pytest.mark.regression]


def test_four_views_available_in_order(app: QualivraApp):
    expect(app.nav.nav.get_by_role("button")).to_have_text(list(VIEW_LABELS.values()))


def test_learning_path_is_the_default_view(app: QualivraApp):
    expect(app.nav.active_button).to_have_text("Learning path")


@pytest.mark.parametrize("view", ["automation", "assessment", "studio"])
def test_brand_button_returns_to_learning_path(app: QualivraApp, view: str):
    app.nav.go_to(view)
    app.nav.go_home()
    expect(app.nav.active_button).to_have_text("Learning path")
    expect(app.learning_path.heading).to_be_visible()


def test_active_nav_state_follows_the_clicked_view(app: QualivraApp):
    for view in ("assessment", "studio", "automation", "path"):
        app.nav.go_to(view)
        expect(app.nav.active_button).to_have_count(1)
        expect(app.nav.active_button).to_have_text(VIEW_LABELS[view])


@pytest.mark.parametrize("view", list(VIEW_LABELS), ids=list(VIEW_LABELS))
def test_footnote_present_on_every_view(app: QualivraApp, view: str):
    app.nav.go_to(view)
    expect(app.nav.footnote).to_have_text("Qualivra-Automation · QA Automation Academy · Progress is saved in this browser")


def test_roadmap_has_a_card_for_every_track(app: QualivraApp):
    expect(app.learning_path.roadmap_cards).to_have_count(len(data_loader.tracks()))


@pytest.mark.parametrize("track", data_loader.tracks(), ids=str)
def test_roadmap_card_opens_its_track(app: QualivraApp, track: data_loader.TrackInfo):
    app.learning_path.open_roadmap_card(track.label)
    expect(app.nav.active_button).to_have_text("Learn Automation")
    expect(app.learn.track_heading).to_have_text(track.label)
    expect(app.learn.title).to_have_text(track.first_lesson_title)


@pytest.mark.parametrize(
    ("action_text", "track_label"),
    [
        ("I'm new to coding", "Python for Testers"),
        ("I know some coding", "API Automation"),
        ("I need interview practice", "Interview Lab"),
    ],
)
def test_quick_start_actions_route_to_the_right_track(app: QualivraApp, action_text: str, track_label: str):
    app.learning_path.quick_action(action_text).click()
    expect(app.learn.track_heading).to_have_text(track_label)


def test_hero_preview_pytest_and_interview_banner(app: QualivraApp):
    app.learning_path.preview_pytest.click()
    expect(app.learn.track_heading).to_have_text("pytest for Testers")
    app.nav.go_home()
    app.learning_path.open_interview_lab.click()
    expect(app.learn.track_heading).to_have_text("Interview Lab")


def test_java_card_announces_the_planned_track(app: QualivraApp):
    message = app.learning_path.click_java_and_capture_alert()
    assert message == "Java is the next language track planned for Qualivra-Automation."
    expect(app.learning_path.heading).to_be_visible()  # alert must not navigate away


def test_python_card_starts_python(app: QualivraApp):
    app.learning_path.python_card.click()
    expect(app.learn.track_heading).to_have_text("Python for Testers")
