"""Filesystem helpers shared by the code_check executor tests."""

from __future__ import annotations

import json
from pathlib import Path


def config_path() -> Path:
    """Return the config file path under the (temporary) HOME."""
    return Path.home() / ".tingle" / "code_check" / "config.json"


def write_config(content) -> Path:
    """Write `content` (JSON-dumped unless it is a str) to the config path and return it."""
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content if isinstance(content, str) else json.dumps(content))
    return path


def make_fixture_dir(root: Path, names: tuple[str, ...], content: str) -> Path:
    """Create each of `names` under `root` (in order) holding `content`; return `root`."""
    for name in names:
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)
    return root
