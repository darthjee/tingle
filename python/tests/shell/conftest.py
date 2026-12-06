"""Guards that run before any shell test: repository root and required tools."""

import os
import re
import shutil
import subprocess

import pytest

from tests.shell.support.env import SYSTEM_PATH
from tests.shell.support.repo import REPO_ROOT_VAR

REQUIRED_TOOLS = ("bash", "sh", "jq", "openssl", "curl", "zip", "unzip")
MIN_JQ_VERSION = (1, 6)


@pytest.fixture(scope="package", autouse=True)
def _repo_root_guard():
    """Fail every shell test when ``TINGLE_REPO_ROOT`` is unset or not a directory."""
    root = os.environ.get(REPO_ROOT_VAR)
    if not root or not os.path.isdir(root):
        pytest.fail(
            "TINGLE_REPO_ROOT is not set: the shell tests run only in the test images "
            "(make tests)",
            pytrace=False,
        )


def _jq_version() -> tuple[int, ...]:
    """Return the version of the system ``jq`` as a tuple of integers."""
    result = subprocess.run(
        ["jq", "--version"],
        env={"PATH": SYSTEM_PATH},
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    match = re.search(r"(\d+)\.(\d+)", result.stdout)
    if result.returncode != 0 or not match:
        pytest.fail(f"cannot parse `jq --version`: {result.stdout.strip()!r}", pytrace=False)
    return int(match.group(1)), int(match.group(2))


@pytest.fixture(scope="session", autouse=True)
def _startup_check():
    """Fail the run when a required tool is missing or ``jq`` is older than 1.6."""
    missing = [name for name in REQUIRED_TOOLS if not shutil.which(name, path=SYSTEM_PATH)]
    if missing:
        pytest.fail(
            f"required tools missing from {SYSTEM_PATH}: {', '.join(missing)}",
            pytrace=False,
        )
    version = _jq_version()
    if version < MIN_JQ_VERSION:
        pytest.fail(
            f"jq {'.'.join(map(str, MIN_JQ_VERSION))} or newer is required, found "
            f"{'.'.join(map(str, version))}",
            pytrace=False,
        )
