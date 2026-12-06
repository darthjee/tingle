"""Location of the repository under test."""

import os
from pathlib import Path

REPO_ROOT_VAR = "TINGLE_REPO_ROOT"


def repo_root() -> Path:
    """Return the repository root, read from ``TINGLE_REPO_ROOT`` only.

    There is no fallback to this file's own path: the shell tests run only in
    the test images, where the variable points at the read-only repository mount.
    """
    return Path(os.environ.get(REPO_ROOT_VAR, ""))
