"""Failure evidence: where it goes and how it is named."""
from __future__ import annotations

import re
from pathlib import Path


def safe_name(nodeid: str) -> str:
    """tests/a/test_x.py::TestY::test_z[param] -> tests_a_test_x.py__TestY__test_z_param_"""
    return re.sub(r"[^A-Za-z0-9._-]+", "_", nodeid.replace("::", "__"))[:150]


def artifact_dir(root: Path, nodeid: str) -> Path:
    path = root / safe_name(nodeid)
    path.mkdir(parents=True, exist_ok=True)
    return path
