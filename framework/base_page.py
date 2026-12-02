"""Base class for every page object / component."""
from __future__ import annotations

from playwright.sync_api import Locator, Page

from framework.logger import get_logger

# React stamps a ``__reactProps$<id>`` key on every DOM node it has hydrated.
# Clicking before that happens does nothing, which is the #1 cause of "flaky"
# first-click failures on Next.js apps - so we wait for it explicitly.
_HYDRATED_JS = """
() => {
  const el = document.querySelector('nav[aria-label="Main navigation"] button');
  return !!el && Object.keys(el).some(k => k.startsWith('__reactProps$'));
}
"""


class BasePage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.log = get_logger(type(self).__name__)

    # -- helpers shared by all pages -------------------------------------------------
    def by_test_id(self, test_id: str) -> Locator:
        """Preferred locator once the app adds ``data-testid`` attributes."""
        return self.page.get_by_test_id(test_id)

    def wait_for_hydration(self) -> None:
        self.page.wait_for_function(_HYDRATED_JS)

    def local_storage(self, key: str) -> str | None:
        return self.page.evaluate("(k) => window.localStorage.getItem(k)", key)

    def set_local_storage(self, key: str, value: str) -> None:
        self.page.evaluate("([k, v]) => window.localStorage.setItem(k, v)", [key, value])

    def reload(self) -> None:
        self.page.reload()
        self.wait_for_hydration()
