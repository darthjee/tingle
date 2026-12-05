"""Helpers shared by the rubycritic selection tests."""

from __future__ import annotations


def _touch(root, *rel_paths, content="x = 1\n"):
    for rel in rel_paths:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
