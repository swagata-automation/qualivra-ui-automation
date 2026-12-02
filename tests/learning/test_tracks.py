"""Every track must open correctly. Expectations come from test_data/tracks.json (synced from the app source)."""
from __future__ import annotations

import pytest
from playwright.sync_api import expect

from framework.app import QualivraApp
from framework.utils import data_loader

pytestmark = [pytest.mark.learning, pytest.mark.regression]
TRACKS = data_loader.tracks()


def expected_pill(track: data_loader.TrackInfo, position: int = 1) -> str:
    prefix = "WEB · TOOL-NEUTRAL" if track.id == "web-automation" else track.short.upper()
    return f"{prefix} · {position} OF {track.lesson_count}"


def test_track_switcher_lists_all_tracks(app: QualivraApp):
    app.nav.go_to("automation")
    expect(app.learn.track_switch.get_by_role("button")).to_have_count(len(TRACKS))
    for track in TRACKS:
        expect(app.learn.track_button(track.label)).to_be_visible()


@pytest.mark.smoke
@pytest.mark.parametrize("track", TRACKS, ids=str)
def test_selecting_a_track_shows_its_first_lesson(app: QualivraApp, track: data_loader.TrackInfo):
    learn = app.open_track(track.label)

    expect(learn.track_heading).to_have_text(track.label)
    expect(learn.active_track_button).to_have_count(1)
    expect(learn.active_track_button).to_have_attribute("title", track.label)
    expect(learn.title).to_have_text(track.first_lesson_title)
    expect(learn.position_pill).to_have_text(expected_pill(track))
    expect(learn.progress_count).to_have_text(f"0/{track.lesson_count} complete")
    expect(learn.progress_percent).to_have_text("0%")


@pytest.mark.parametrize("track", TRACKS, ids=str)
def test_sidebar_lists_every_lesson(app: QualivraApp, track: data_loader.TrackInfo):
    learn = app.open_track(track.label)
    expect(learn.lesson_count_label).to_have_text(f"{track.lesson_count} topics")
    expect(learn.lesson_items).to_have_count(track.lesson_count)
    expect(learn.lesson_items.first).to_contain_text(track.first_lesson_title)
    expect(learn.lesson_items.last).to_contain_text(track.last_lesson_title)
    expect(learn.active_lesson_item).to_have_count(1)


def test_switching_tracks_resets_to_the_first_lesson_of_the_new_track(app: QualivraApp):
    python, pytest_track = data_loader.track("python"), data_loader.track("pytest")
    learn = app.open_track(python.label)
    learn.lesson_items.nth(3).click()
    expect(learn.position_pill).to_have_text(expected_pill(python, 4))

    learn.select_track(pytest_track.label)
    expect(learn.title).to_have_text(pytest_track.first_lesson_title)
    expect(learn.position_pill).to_have_text(expected_pill(pytest_track))


def test_python_track_contains_the_system_design_section(app: QualivraApp):
    learn = app.open_track("Python for Testers")
    expect(learn.sidebar.get_by_text("PYTHON SYSTEM DESIGN")).to_be_visible()


def test_web_automation_track_is_grouped_into_sections(app: QualivraApp):
    learn = app.open_track("Web Automation")
    expect(learn.sidebar.locator(".lesson-section-divider")).to_have_count(7)
    expect(learn.sidebar.get_by_text("FOUNDATIONS", exact=True)).to_be_visible()
