"""Error paths of CheckJsComplexity: usage, CLI validation, config and path/version errors."""

from __future__ import annotations

import os
from functools import partial

import pytest

from code_check.js_complexity.constants import Constants
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


# --- help and usage errors --------------------------------------------------------------

def test_no_args_prints_help_and_exits_zero(capsys):
    assert run([]) == 0

    out = capsys.readouterr().out
    assert out.startswith("usage: tingle code_check js_complexity ")
    assert "--image" in out
    assert "--no-config" in out


def test_help_exits_zero(capsys):
    assert run(["-h"]) == 0

    assert capsys.readouterr().out.startswith("usage: tingle code_check js_complexity ")


@pytest.mark.parametrize(
    "args",
    [
        [".", "--warn", "x"],
        [".", "--top", "1.5"],
        [".", "--min-level", "bad"],
        [".", "--fail-on", "ok"],
        [".", "--details", "x"],
        [".", "--unknown"],
    ],
)
def test_argparse_usage_errors_exit_one(capsys, args):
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
def test_validation_errors_exit_one(tmp_path, capsys, args, message):
    assert run([str(tmp_path / "missing"), *args]) == 1

    captured = capsys.readouterr()
    assert captured.err.strip() == message
    assert captured.out == ""


# --- path and image ---------------------------------------------------------------------

def test_path_not_found_exits_one(tmp_path, capsys):
    missing = tmp_path / "missing"

    assert run([str(missing), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == f"Error: path not found: {missing.resolve()}"


def test_unreadable_path_exits_one(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(os, "access", lambda path, mode: False)

    assert run([str(tmp_path), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == f"Error: path not readable: {tmp_path.resolve()}"


def test_mount_root_with_colon_exits_one(tmp_path, capsys):
    target = tmp_path / "a:b"
    target.mkdir()

    assert run([str(target), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == (
        f"Error: cannot mount {target.resolve()}: Docker volume paths cannot contain ':'"
    )


def test_unreadable_version_file_exits_one(tmp_path, capsys, monkeypatch):
    missing = tmp_path / "VERSION"
    monkeypatch.setattr(Constants, "VERSION_FILE", missing)

    assert run([str(tmp_path)]) == 1

    assert capsys.readouterr().err.strip() == (
        f"Error: cannot read the tingle version from {missing}; use --image to choose the image"
    )
