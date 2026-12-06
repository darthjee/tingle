"""Guards that run before any shell test: repository root and required tools."""

import functools
import os
import re
import shutil
import subprocess

import pytest

from tests.shell.support import completion, fakes, hub, modules, run, signing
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


@pytest.fixture
def write_map(tingle_env):
    """Return ``write_map(name, data, core=False, root=None) -> Path`` for the copied root.

    Writes ``commands/vendor/<name>.json`` (``core=True``: ``commands/<name>.json``)
    from a ``dict``, or raw ``str``/``bytes`` for a broken map.
    """

    def _write_map(name, data, core=False, root=None):
        return modules.write_map(root or tingle_env.root, name, data, core)

    return _write_map


@pytest.fixture
def make_module(tingle_env):
    """Return ``make_module(name, commands=None, root=None, **options) -> Module``.

    Writes a vendor map and its tree under ``vendor/<name>/`` in the copied root
    (or ``root``): one executable entry point per command, which prints one
    ``arg:<value>`` line per argument and exits with ``status``. See
    ``support/modules.py`` for ``missing``, ``module_json`` and ``integrity``.
    """

    def _make_module(name, commands=None, root=None, **options):
        return modules.make_module(root or tingle_env.root, name, commands, **options)

    return _make_module


class JqCounter:
    """The call-counting ``jq``: a spy shim first on ``PATH`` that execs the real ``jq``."""

    def __init__(self, layout):
        self.layout = layout
        fakes.fake_command(layout, "jq")

    def calls(self) -> list[list[str]]:
        """Return every logged ``jq`` call, each as its exact argument list."""
        return fakes.calls(self.layout, "jq")

    @property
    def count(self) -> int:
        """Return the number of ``jq`` processes started since the last reset."""
        return len(self.calls())

    def reset(self) -> None:
        """Forget the calls logged so far."""
        (self.layout.calls_dir / "jq").unlink(missing_ok=True)


@pytest.fixture
def counting_jq(tingle_env):
    """Return a ``JqCounter``: every ``jq`` process the shell under test starts is logged."""
    return JqCounter(tingle_env)


@pytest.fixture
def installed_root(signing_kit):
    """Return the root of a real install of release 1.0.0, made by ``install/installer.sh``.

    ``install/bootstrap.sh`` verifies a signed zip of the copied root and hands
    off to the real installer, which writes ``tingle.json`` (with the manifest
    and the key pin) and ``MANIFEST``. The root is ``signing_kit.install_dir``;
    request ``signing_kit`` too to publish and run ``tingle update``. What the
    install left in ``TMPDIR`` is removed, so a test can check for leftovers.
    """
    signing_kit.install("1.0.0")
    for child in signing_kit.layout.tmpdir.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()
    return signing_kit.install_dir


@pytest.fixture
def hub_functions(tingle_env):
    """Return a script holding the reader and the name/path checks of the copied hub.

    ``bin/tingle`` runs the hub when sourced, so its ``JQ_MAP_PROGRAM``,
    ``read_command_map`` and the three checks are copied out for ``call_fn``.
    """
    return hub.extract_functions(
        tingle_env.root / "bin" / "tingle", tingle_env.tmp / "hub_functions.sh"
    )


@pytest.fixture
def complete(tingle_env):
    """Return ``complete(*words, root=None, env=None) -> Completion`` for bash completion.

    Sources the root's ``completions/bash/`` scripts in a fresh bash, completes
    ``tingle <words...>`` (level one for one word, level two for more) and
    returns ``Completion(code, words, stderr)`` with ``COMPREPLY`` as ``words``.
    """
    return functools.partial(completion.complete, tingle_env)
