"""Typed, layered configuration.

Settings are validated with pydantic so a typo such as ``QA_BROWSER=chrome``
fails fast with a clear message instead of failing mysteriously mid-run.
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Literal

import yaml
from dotenv import load_dotenv
from pydantic import BaseModel, Field, field_validator

ROOT_DIR = Path(__file__).resolve().parent.parent
CONFIG_FILE = ROOT_DIR / "config" / "environments.yaml"

BrowserName = Literal["chromium", "firefox", "webkit"]
CaptureMode = Literal["off", "on", "retain-on-failure"]
ScreenshotMode = Literal["off", "on", "only-on-failure"]


class Viewport(BaseModel):
    width: int = 1440
    height: int = 900


class Settings(BaseModel):
    env: str = "local"
    base_url: str = "http://localhost:3000"
    browser: BrowserName = "chromium"
    headless: bool = True
    slow_mo_ms: int = 0
    viewport: Viewport = Field(default_factory=Viewport)
    locale: str = "en-US"
    timezone_id: str = "UTC"
    default_timeout_ms: int = 10_000
    expect_timeout_ms: int = 7_000
    navigation_timeout_ms: int = 30_000
    trace: CaptureMode = "retain-on-failure"
    video: CaptureMode = "retain-on-failure"
    screenshot: ScreenshotMode = "only-on-failure"
    console_error_ignore_patterns: list[str] = Field(default_factory=list)
    artifacts_dir: Path = ROOT_DIR / "reports" / "artifacts"

    @field_validator("base_url")
    @classmethod
    def _strip_trailing_slash(cls, value: str) -> str:
        return value.rstrip("/")


# env-var name -> settings field. Everything is optional.
_ENV_MAP = {
    "QA_BASE_URL": "base_url",
    "QA_BROWSER": "browser",
    "QA_HEADLESS": "headless",
    "QA_SLOW_MO_MS": "slow_mo_ms",
    "QA_LOCALE": "locale",
    "QA_TIMEZONE": "timezone_id",
    "QA_DEFAULT_TIMEOUT_MS": "default_timeout_ms",
    "QA_EXPECT_TIMEOUT_MS": "expect_timeout_ms",
    "QA_TRACE": "trace",
    "QA_VIDEO": "video",
    "QA_SCREENSHOT": "screenshot",
    "QA_ARTIFACTS_DIR": "artifacts_dir",
}


def _as_bool(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "on"}


def load_settings(env: str | None = None, overrides: dict[str, Any] | None = None) -> Settings:
    """Build Settings from YAML profile + .env + environment variables + explicit overrides."""
    load_dotenv(ROOT_DIR / ".env", override=False)  # real env vars always beat .env

    raw = yaml.safe_load(CONFIG_FILE.read_text(encoding="utf-8")) or {}
    env_name = env or os.getenv("QA_ENV") or "local"
    profiles = raw.get("environments", {})
    if env_name not in profiles:
        raise ValueError(f"Unknown QA_ENV '{env_name}'. Available: {', '.join(sorted(profiles))}")

    merged: dict[str, Any] = {**raw.get("default", {}), **profiles[env_name], "env": env_name}

    for var, field in _ENV_MAP.items():
        if (value := os.getenv(var)) not in (None, ""):
            merged[field] = _as_bool(value) if field == "headless" else value

    for field, value in (overrides or {}).items():
        if value is not None:
            merged[field] = value

    return Settings(**merged)
