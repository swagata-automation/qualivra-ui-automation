"""Application-specific fixtures."""
from __future__ import annotations

import pytest
from playwright.sync_api import Page

from framework.app import QualivraApp
from framework.utils import data_loader


@pytest.fixture
def app(page: Page) -> QualivraApp:
    """A fresh, opened app (clean localStorage - every test gets its own browser context)."""
    return QualivraApp(page).open()


@pytest.fixture
def app_closed(page: Page) -> QualivraApp:
    """The app object without navigating, for tests that must prepare the page first
    (install a fake clock, seed localStorage, register route mocks...)."""
    return QualivraApp(page)


@pytest.fixture(scope="session")
def answer_key() -> list[data_loader.AssessmentQuestion]:
    return data_loader.assessment_questions()
