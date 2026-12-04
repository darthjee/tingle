"""Shared project data for the file_size executor tests."""

from __future__ import annotations

from pathlib import Path

from tests.code_check.support.files import make_fixture_dir

THRESHOLDS = ["--warn", "25", "--error", "100", "--critical", "200"]


def make_project(root: Path) -> Path:
    """Build files with 5, 50 and 500 lines."""
    for name, lines in (("small.py", 5), ("mid.py", 50), ("big.js", 500)):
        (root / name).write_text("\n".join("x" for _ in range(lines)))
    return root


def make_tree(root: Path, *rel_paths: str) -> None:
    """Create each of `rel_paths` under `root`, holding "x\n"."""
    make_fixture_dir(root, rel_paths, "x\n")


def rel(root: Path, paths) -> set[str]:
    """Return `paths` as a set of POSIX paths relative to `root`."""
    return {p.relative_to(root).as_posix() for p in paths}
