"""Error paths of CheckRubycritic: usage, CLI validation, config and path/version errors."""

from __future__ import annotations

import os
from functools import partial

import pytest

from code_check.rubycritic.constants import Constants
from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


# --- help and usage errors ---------------------------------------------------------------


def test_run_no_args_prints_help_and_exits_zero(capsys):
    assert run([]) == 0

    out = capsys.readouterr().out
    assert out.startswith("usage: tingle code_check rubycritic ")
    assert "--image" in out


def test_run_help_exits_zero(capsys):
    assert run(["-h"]) == 0

    assert capsys.readouterr().out.startswith("usage: tingle code_check rubycritic ")


@pytest.mark.parametrize(
    "args",
    [
        [".", "--warn", "x"],
        [".", "--top", "1.5"],
        [".", "--details", "x"],
        [".", "--min-level", "bad"],
        [".", "--fail-on", "ok"],
        [".", "--unknown"],
    ],
)
def test_run_argparse_usage_errors_exit_one(capsys, args):
    assert run(args) == 1

    assert "usage:" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("args", "message"),
    [
        (["--warn", "-1"], "Error: --warn must be a number >= 0"),
        (["--error", "-0.5"], "Error: --error must be a number >= 0"),
        (["--critical", "-3"], "Error: --critical must be a number >= 0"),
        (["--warn", "nan"], "Error: --warn must be a number >= 0"),
        (["--top", "-1"], "Error: --top must be an integer >= 0"),
        (["--details", "-1"], "Error: --details must be an integer >= 0"),
        (["--image", ""], "Error: --image must not be empty"),
    ],
)
def test_run_validation_errors_exit_one(tmp_path, capsys, args, message):
    missing = tmp_path / "missing"

    assert run([str(missing), *args]) == 1

    captured = capsys.readouterr()
    # Validation runs before the path is resolved.
    assert captured.err.strip() == message
    assert captured.out == ""


# --- path and version errors -------------------------------------------------------------


def test_run_path_not_found_exits_one(tmp_path, capsys):
    missing = tmp_path / "missing"

    assert run([str(missing), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == f"Error: path not found: {missing.resolve()}"


def test_run_unreadable_path_exits_one(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(os, "access", lambda path, mode: False)

    assert run([str(tmp_path), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == f"Error: path not readable: {tmp_path.resolve()}"


def test_run_unreadable_version_file_exits_one(tmp_path, capsys, monkeypatch):
    missing = tmp_path / "VERSION"
    monkeypatch.setattr(Constants, "VERSION_FILE", missing)

    assert run([str(tmp_path)]) == 1

    assert capsys.readouterr().err.strip() == (
        f"Error: cannot read the tingle version from {missing}; use --image to choose the image"
    )
