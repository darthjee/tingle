"""Shared project data for the file_size executor tests."""

from __future__ import annotations

from pathlib import Path

THRESHOLDS = ["--warn", "25", "--error", "100", "--critical", "200"]


def make_project(root: Path) -> Path:
    """Build files with 5, 50 and 500 lines."""
    for name, lines in (("small.py", 5), ("mid.py", 50), ("big.js", 500)):
        (root / name).write_text("\n".join("x" for _ in range(lines)))
    return root
