"""Layout checks. The app has breakpoints at 1050/850/650/430px (see globals.css)."""
from __future__ import annotations

import pytest
from playwright.sync_api import Page, expect

from framework.app import QualivraApp
from framework.components.top_nav import VIEW_LABELS

pytestmark = [pytest.mark.responsive, pytest.mark.regression]

VIEWPORTS = {
    "phone-small": (360, 740),
    "phone": (390, 844),
    "tablet": (768, 1024),
    "laptop": (1280, 720),
}


def has_horizontal_overflow(page: Page) -> bool:
    return page.evaluate("() => document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")


@pytest.mark.parametrize("view", list(VIEW_LABELS), ids=list(VIEW_LABELS))
@pytest.mark.parametrize("size", VIEWPORTS.values(), ids=VIEWPORTS.keys())
def test_no_horizontal_page_scroll(page: Page, app_closed: QualivraApp, size, view):
    page.set_viewport_size({"width": size[0], "height": size[1]})
    app = app_closed.open()
    app.nav.go_to(view)
    expect(app.nav.active_button).to_have_text(VIEW_LABELS[view])
    assert not has_horizontal_overflow(page), f"{view} overflows horizontally at {size}"


@pytest.mark.device("iPhone 13")
class TestOnPhone:
    def test_every_nav_button_is_reachable(self, app: QualivraApp):
        # the nav strip scrolls horizontally on small screens, so buttons may start off-screen
        for view, label in VIEW_LABELS.items():
            button = app.nav.button(view)
            button.scroll_into_view_if_needed()
            button.tap()
            expect(app.nav.active_button).to_have_text(label)

    def test_sidebar_stacks_above_the_lesson_and_offers_a_back_link(self, app: QualivraApp):
        app.nav.go_to("automation")
        expect(app.learn.mobile_breadcrumb).to_be_visible()  # hidden on desktop
        app.learn.mobile_breadcrumb.tap()
        expect(app.nav.active_button).to_have_text("Learning path")

    def test_a_lesson_can_be_completed_by_touch(self, app: QualivraApp):
        app.learning_path.start_python.tap()
        app.learn.complete_button.scroll_into_view_if_needed()
        app.learn.complete_button.tap()
        expect(app.learn.complete_button).to_have_text("✓ Lesson completed")

    def test_assessment_quiz_is_usable_on_a_phone(self, app: QualivraApp):
        app.nav.go_to("assessment")
        app.assessment.option(0, 0).scroll_into_view_if_needed()
        app.assessment.option(0, 0).tap()
        expect(app.assessment.option(0, 0)).to_have_class("option-selected")


def test_mobile_breadcrumb_is_hidden_on_desktop(app: QualivraApp):
    app.nav.go_to("automation")
    expect(app.learn.mobile_breadcrumb).to_be_hidden()
