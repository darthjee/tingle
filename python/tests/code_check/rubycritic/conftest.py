"""Check-bound fixture providers for the rubycritic tests.

The generic fixtures in `tests/code_check/conftest.py` (`docker`, `selection_spy`) are
built on the providers defined here.
"""

from __future__ import annotations

import json

import pytest

from code_check.rubycritic import executor
from tests.code_check.rubycritic.sample_output import FIXTURE_FILES, FIXTURE_OUTPUT
from tests.code_check.support.files import make_fixture_dir


@pytest.fixture
def docker_stdout():
    """Return the container stdout the FakeDocker answers `run` with."""
    return json.dumps(FIXTURE_OUTPUT)


@pytest.fixture
def fixture_dir(tmp_path):
    """Create the Ruby fixture tree the end-to-end tests analyse."""
    return make_fixture_dir(tmp_path / "fixture", FIXTURE_FILES, "x = 1\n")


@pytest.fixture
def selection_target():
    """Return the module whose `select_files` the `selection_spy` fixture replaces."""
    return executor
