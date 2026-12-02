"""Regenerate test_data/*.json from the Qualivra application source.

The UI tests are black-box, but they need a *contract* to compare against
(track names, first lesson of each track, the assessment answer key...).
Instead of hand-copying that data (and letting it rot), this script reads it
straight from the app repository.

Usage:
    python tools/sync_app_data.py --app-path ../Qualivra-Automation
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

# Track -> lesson data files that make up that track (mirrors LESSONS in learning-app.tsx)
TRACK_FILES: dict[str, list[str]] = {
    "python": ["python-lessons.ts", "python-system-design-lessons.ts"],
    "pytest": ["pytest-lessons.ts"],
    "api": ["api-lessons.ts"],
    "web-automation": ["web-automation-lessons.ts"],
    "playwright": ["playwright-lessons.ts"],
    "framework": ["framework-lessons.ts"],
    "sql": ["sql-lessons.ts"],
    "devtools": ["devtools-lessons.ts"],
    "interview": ["interview-lessons.ts"],
}

STRING = r'"((?:[^"\\]|\\.)*)"'
LESSON_RE = re.compile(r'"?\bid"?:\s*(\d+)\s*,\s*"?title"?:\s*' + STRING)
TRACK_RE = re.compile(
    r'\{\s*id:\s*"([\w-]+)",\s*label:\s*"([^"]+)",\s*short:\s*"([^"]+)",\s*icon:\s*"([^"]+)"'
)
QUESTION_RE = re.compile(
    r'id:\s*"([\w-]+)",\s*topic:\s*"([^"]+)",\s*difficulty:\s*"(\w+)",\s*question:\s*' + STRING
    + r",\s*options:\s*(\[.*?\]),\s*correctAnswer:\s*(\d+)",
    re.DOTALL,
)


def _js(text: str) -> str:
    return json.loads(f'"{text}"') if "\\" in text else text


def read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def build_tracks(app: Path) -> list[dict]:
    src = read(app / "app" / "learning-app.tsx")
    tracks = [
        {"id": m[0], "label": m[1], "short": m[2], "icon": m[3]} for m in TRACK_RE.findall(src)
    ]
    for track in tracks:
        lessons: list[tuple[int, str]] = []
        for name in TRACK_FILES[track["id"]]:
            lessons += [(int(i), _js(t)) for i, t in LESSON_RE.findall(read(app / "src" / "data" / name))]
        track["lesson_count"] = len(lessons)
        track["first_lesson_id"], track["first_lesson_title"] = lessons[0]
        track["last_lesson_title"] = lessons[-1][1]
    return tracks


def build_assessment(app: Path) -> list[dict]:
    src = read(app / "src" / "data" / "assessment-data.ts")
    return [
        {
            "id": m[0], "topic": m[1], "difficulty": m[2], "question": _js(m[3]),
            "options": json.loads(m[4]), "correct": int(m[5]),
        }
        for m in QUESTION_RE.findall(src)
    ]


def build_mock(app: Path) -> dict:
    data = read(app / "src" / "data" / "mock-interview-data.ts")
    center = read(app / "app" / "mock-interview-center.tsx")
    bands = re.findall(r'\{\s*id:\s*"([^"]+)",\s*title:\s*"([^"]+)",\s*subtitle:\s*"([^"]+)"', data)
    arrays = {
        name: json.loads(re.search(rf"const {name}\s*(?::[^=]+)?=\s*(\[.*?\]);", center, re.DOTALL).group(1))
        for name in ("roles", "rounds", "durations")
    }
    return {"experience_bands": [{"id": b[0], "title": b[1], "subtitle": b[2]} for b in bands], **arrays}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--app-path", required=True, type=Path)
    parser.add_argument("--out", default=Path(__file__).parent.parent / "test_data", type=Path)
    args = parser.parse_args()

    out: Path = args.out
    out.mkdir(parents=True, exist_ok=True)
    payloads = {
        "tracks.json": build_tracks(args.app_path),
        "assessment_key.json": build_assessment(args.app_path),
        "mock_interview.json": build_mock(args.app_path),
    }
    for name, payload in payloads.items():
        (out / name).write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {out / name} ({len(payload)} entries)")


if __name__ == "__main__":
    main()
