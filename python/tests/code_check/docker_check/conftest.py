"""Fixtures for the docker_check executor tests."""

from __future__ import annotations

import pytest

from tests.code_check.docker_check.fake_check import FakeCheck


@pytest.fixture
def reset_fake(monkeypatch):
    """Reset the fake check's mutable class state (opt-in: `usefixtures("reset_fake")`)."""
    monkeypatch.setattr(FakeCheck, "lines", ["a.js"])
    monkeypatch.setattr(FakeCheck, "scores", [5])
    monkeypatch.setattr(FakeCheck, "calls", [])
