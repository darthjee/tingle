"""Guards that run before any shell test: repository root and required tools."""

import functools
import os
import re
import shutil
import subprocess

import pytest

from tests.shell.support import fakes, run, signing
from tests.shell.support.env import SYSTEM_PATH
from tests.shell.support.repo import REPO_ROOT_VAR
from tests.shell.support.root import build_template, make_layout, make_writable

REQUIRED_TOOLS = ("bash", "sh", "jq", "openssl", "curl", "zip", "unzip", "git", "ssh-keygen")
MIN_JQ_VERSION = (1, 6)


def _check_repo_root():
    """Fail when ``TINGLE_REPO_ROOT`` is unset or not a directory."""
    root = os.environ.get(REPO_ROOT_VAR)
    if not root or not os.path.isdir(root):
        pytest.fail(
            "TINGLE_REPO_ROOT is not set: the shell tests run only in the test images "
            "(make tests)",
            pytrace=False,
        )


@pytest.fixture(scope="package", autouse=True)
def _repo_root_guard():
    """Fail every shell test when ``TINGLE_REPO_ROOT`` is unset or not a directory."""
    _check_repo_root()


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


@pytest.fixture(scope="session")
def root_template(tmp_path_factory):
    """Build the read-only template of the tingle tree once per session.

    Tests never modify it; each test copies it.
    """
    _check_repo_root()
    return build_template(tmp_path_factory.mktemp("template") / "root")


@pytest.fixture
def tingle_env(tmp_path, root_template):
    """Give the test its own sandbox: a writable copy of the root and an empty environment."""
    layout = make_layout(tmp_path, root_template)
    fakes.install_guards(layout)
    yield layout
    make_writable(tmp_path)


@pytest.fixture
def run_tingle(tingle_env):
    """Return ``run_tingle(args, root=None, env=None, timeout=30, cwd=None)`` bound to the test."""
    return functools.partial(run.run_tingle, tingle_env)


@pytest.fixture
def call_fn(tingle_env):
    """Return ``call_fn(script, fn, *args, env=None, timeout=30, cwd=None)`` bound to the test."""
    return functools.partial(run.call_fn, tingle_env)


@pytest.fixture
def fake_command(tingle_env):
    """Return ``fake_command(name, mode="spy", rules=())`` bound to the test."""
    return functools.partial(fakes.fake_command, tingle_env)


@pytest.fixture
def calls(tingle_env):
    """Return ``calls(name) -> list[list[str]]``, the logged calls of a fake."""
    return functools.partial(fakes.calls, tingle_env)


@pytest.fixture
def allow_command(tingle_env):
    """Return ``allow_command(name)``, which removes a guard so the real tool runs."""
    return functools.partial(fakes.allow_command, tingle_env)


@pytest.fixture
def signing_kit(tingle_env, allow_command):
    """Return a ``SigningKit``: keys A and B, a ``file://`` release server and runners.

    Lifts the ``curl`` guard: the real ``curl`` only reads ``file://`` URLs here.
    """
    allow_command("curl")
    return signing.SigningKit(tingle_env)
