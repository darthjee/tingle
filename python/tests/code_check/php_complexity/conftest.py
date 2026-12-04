"""Check-bound fixture providers for the php_complexity tests.

The generic fixtures in `tests/code_check/conftest.py` (`docker`, `echo_docker`,
`selection_spy`) are built on the providers defined here.
"""

from __future__ import annotations

import json

import pytest

from code_check.php_complexity import executor
from tests.code_check.php_complexity.sample_output import (
    EXTRA_FIXTURE_FILES,
    FIXTURE_OUTPUT,
    LINES,
    entry,
    output,
)
from tests.code_check.support.files import make_fixture_dir


@pytest.fixture
def docker_stdout():
    """Return the container stdout the FakeDocker answers `run` with."""
    return json.dumps(FIXTURE_OUTPUT)


@pytest.fixture
def echo_render():
    """Return the function turning the lines sent on stdin into the container stdout."""
    return lambda lines: json.dumps(output([entry(line, 1) for line in lines])).encode()


@pytest.fixture
def fixture_dir(tmp_path):
    """Create the PHP fixture tree the end-to-end tests analyse."""
    return make_fixture_dir(tmp_path / "fixture", (*LINES, *EXTRA_FIXTURE_FILES), "<?php\n")


@pytest.fixture
def selection_target():
    """Return the module whose `select_files` the `selection_spy` fixture replaces."""
    return executor
