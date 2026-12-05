"""Docker doubles shared by the code_check executor tests."""

from __future__ import annotations

import subprocess
from types import SimpleNamespace

from code_check.docker_check import docker_runner

REAL_RUN = subprocess.run


class FakeDocker:
    """Scripted `docker`: answers info, image inspect, pull and run by sub-command."""

    def __init__(self, stdout="", run_status=0, stderr=b"", info=0, inspect=0, pull=0):
        self.calls = []
        self.stdout = stdout.encode() if isinstance(stdout, str) else stdout
        self.statuses = {"info": info, "image": inspect, "pull": pull, "run": run_status}
        self.stderr = stderr

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        status = self.statuses[args[1]]
        if isinstance(status, BaseException):
            raise status
        if args[1] == "run":
            return SimpleNamespace(returncode=status, stdout=self.stdout, stderr=self.stderr)
        return SimpleNamespace(returncode=status, stdout=b"", stderr=b"")

    @property
    def subcommands(self):
        return [args[1] for args, _ in self.calls]

    def run_call(self):
        return next((a, k) for a, k in self.calls if a[1] == "run")


class EchoDocker:
    """Scripted `docker`: every sub-command succeeds and `run` echoes stdin as results."""

    def __init__(self, render):
        self._render = render
        self.calls = []

    def __call__(self, args, **kwargs):
        if args[0] != "docker":  # `subprocess` is shared: let the git calls through
            return REAL_RUN(args, **kwargs)
        self.calls.append((args, kwargs))
        if args[1] != "run":
            return SimpleNamespace(returncode=0, stdout=b"", stderr=b"")
        lines = kwargs["input"].decode().splitlines()
        return SimpleNamespace(returncode=0, stdout=self._render(lines), stderr=b"")

    def stdin(self):
        """Return the lines sent to the container, or None when it never ran."""
        runs = [k for a, k in self.calls if a[1] == "run"]
        if not runs:
            return None
        return runs[0]["input"].decode().splitlines()


def docker_state(stdout: str) -> dict:
    """Return the mutable state `install_docker` closes over."""
    return {"fake": FakeDocker(stdout), "which": "/usr/bin/docker"}


def install_docker(monkeypatch, state: dict) -> None:
    """Patch the docker lookup and run so they answer from `state` (swappable mid-test)."""
    monkeypatch.setattr(docker_runner.shutil, "which", lambda name: state["which"])
    monkeypatch.setattr(docker_runner.subprocess, "run", lambda *a, **k: state["fake"](*a, **k))
