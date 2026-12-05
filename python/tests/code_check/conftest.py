"""Shared fixtures for code_check tests.

`_isolate_home` is autouse. Every other fixture here is opt-in (a test argument or
`pytestmark = pytest.mark.usefixtures(...)`) and is a thin wrapper over `support/`.
Check-bound data reaches them through provider fixtures defined in the check's own
`conftest.py` (`docker_stdout`, `echo_render`, `selection_target`).
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from code_check.docker_check import docker_runner
from tests.code_check.support.docker import (
    EchoDocker,
    FakeDocker,
    docker_state,
    install_docker,
)
from tests.code_check.support.fakes import SelectionSpy, stub_git_ignore


@pytest.fixture(autouse=True)
def _isolate_home(monkeypatch, tmp_path_factory):
    """Keep tests hermetic: point HOME at an empty temp dir so no real config is read."""
    monkeypatch.setenv("HOME", str(tmp_path_factory.mktemp("home")))


@pytest.fixture
def docker(monkeypatch, docker_stdout):
    """Install a FakeDocker (reconfigure it through `docker.configure(...)`)."""
    state = docker_state(docker_stdout)
    install_docker(monkeypatch, state)

    def configure(**kwargs):
        state["fake"] = FakeDocker(**kwargs)
        return state["fake"]

    return SimpleNamespace(configure=configure, get=lambda: state["fake"], state=state)


@pytest.fixture
def echo_docker(monkeypatch, echo_render):
    """Install an EchoDocker (echoes stdin as results; git calls pass through) and return it."""
    fake = EchoDocker(echo_render)
    install_docker(monkeypatch, {"fake": fake, "which": "/usr/bin/docker"})
    return fake


@pytest.fixture
def no_docker(monkeypatch):
    """Record any command lookup or run (none is expected)."""
    calls = []
    monkeypatch.setattr(docker_runner.shutil, "which", lambda *a, **k: calls.append(a))
    monkeypatch.setattr(docker_runner.subprocess, "run", lambda *a, **k: calls.append(a))
    return calls


@pytest.fixture
def fake_git(monkeypatch):
    """Stub GitIgnore.ignored_paths (no real git); records the roots it was called with."""
    return stub_git_ignore(monkeypatch)


@pytest.fixture
def selection_spy(monkeypatch, selection_target):
    """Replace select_files with a spy returning no files; return the kwargs it received."""
    return SelectionSpy().install(monkeypatch, selection_target)


@pytest.fixture
def target(tmp_path):
    """Empty `fixture` directory under tmp_path, used as the check target."""
    path = tmp_path / "fixture"
    path.mkdir()
    return path
