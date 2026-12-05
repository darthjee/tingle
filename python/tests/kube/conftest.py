"""Shared fixtures for kube tests."""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest


@pytest.fixture(autouse=True)
def _clear_aws_env_credentials(monkeypatch):
    """Keep tests hermetic: drop any AWS credentials exported in the host environment."""
    for name in ("AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY", "AWS_SESSION_TOKEN"):
        monkeypatch.delenv(name, raising=False)


def _patch_executor(monkeypatch, *names):
    """Replace each named ``kube.executor`` attribute with a fresh mock."""
    mocks = {name: MagicMock(name=name) for name in names}
    for name, mock in mocks.items():
        monkeypatch.setattr(f"kube.executor.{name}", mock)
    return mocks


@pytest.fixture
def pods_patches(monkeypatch):
    """Patch the executor's scope detection, pod listing and AWS credential check."""
    return SimpleNamespace(
        **_patch_executor(monkeypatch, "detect_active_scope", "list_pods", "check_aws_credentials")
    )


@pytest.fixture
def shell_patches(pods_patches, monkeypatch):
    """Extend ``pods_patches`` with pod lookup and shell execution mocks."""
    return SimpleNamespace(
        **vars(pods_patches), **_patch_executor(monkeypatch, "get_pod", "exec_shell")
    )
