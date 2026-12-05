"""Error paths of CheckPhpComplexity: usage, CLI validation, config and path/version errors."""

from __future__ import annotations

import os
from functools import partial

import pytest

from code_check.palette import Colors, Palette
from code_check.php_complexity import executor
from code_check.php_complexity.constants import Constants
from code_check.php_complexity.errors import PhpComplexityError
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import config_path, write_config

NO_FILES = "No PHP files found for analysis."

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- class attributes ------------------------------------------------------------------


def test_class_attributes():
    assert CheckPhpComplexity.PROG == "tingle code_check php_complexity"
    assert CheckPhpComplexity.CONFIG_SECTION == "php_complexity"
    assert CheckPhpComplexity.LIST_KEYS == ("ignore", "include")
    assert CheckPhpComplexity.THRESHOLD_KEYS == ("warn", "error", "critical")
    assert CheckPhpComplexity.DEFAULT_EXCLUDES is Constants.DEFAULT_EXCLUDES
    assert CheckPhpComplexity.NO_FILES_MESSAGE == NO_FILES
    assert CheckPhpComplexity.error_class is PhpComplexityError
    assert CheckPhpComplexity.SINGLE_DEFAULTS == {
        "warn": 20, "error": 40, "critical": 60, "top": 0, "fail_on": None,
        "min_level": "ok", "image": None, "details": None,
    }


# --- help and usage errors -------------------------------------------------------------


def test_no_args_prints_help_and_exits_zero(capsys):
    assert run([]) == 0

    out = capsys.readouterr().out
    assert out.startswith("usage: tingle code_check php_complexity ")
    assert "--image" in out
    assert "--no-config" in out


def test_help_exits_zero(capsys):
    assert run(["-h"]) == 0

    assert capsys.readouterr().out.startswith("usage: tingle code_check php_complexity ")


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


# --- path and image --------------------------------------------------------------------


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


# --- config errors ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        ("[1, 2]", "top level must be an object"),
        ({"php_complexity": []}, "'php_complexity' must be an object"),
        ({"php_complexity": {"ext": [".php"]}}, "unknown key 'ext'"),
        ({"php_complexity": {"details": -1}}, "'details' must be an integer >= 0 or null"),
        ({"php_complexity": {"bogus": 1}}, "unknown key 'bogus'"),
        ({"php_complexity": {"warn": -1}}, "'warn' must be a number >= 0"),
        ({"php_complexity": {"warn": True}}, "'warn' must be a number >= 0"),
        ('{"php_complexity": {"critical": NaN}}', "'critical' must be a number >= 0"),
        ({"php_complexity": {"top": 1.5}}, "'top' must be an integer >= 0"),
        ({"php_complexity": {"image": " "}}, "'image' must be a non-empty string"),
        ({"php_complexity": {"ignore": "tests/**"}}, "'ignore' must be a list of strings"),
    ],
)
def test_config_errors_exit_one_before_anything_else(tmp_path, capsys, no_docker, content, reason):
    path = write_config(content)
    missing = tmp_path / "missing"

    # A missing path would be another error: the config is checked first.
    assert run([str(missing)]) == 1

    captured = capsys.readouterr()
    assert captured.err.strip() == f"Error: {path}: {reason}"
    assert captured.out == ""
    assert no_docker == []


def test_invalid_json_exits_one(project, capsys, no_docker):
    path = write_config("{not json")

    assert run([str(project), "--image", "img"]) == 1

    err = capsys.readouterr().err.strip()
    assert err.startswith(f"Error: {path}: invalid JSON: ")
    assert no_docker == []


def test_unreadable_config_exits_one(project, capsys, no_docker):
    path = config_path()
    path.mkdir(parents=True)  # a directory cannot be read as a file

    assert run([str(project), "--image", "img"]) == 1

    err = capsys.readouterr().err.strip()
    assert err.startswith(f"Error: {path}: cannot read file: ")
    assert no_docker == []


def test_config_error_does_not_select_files(project, capsys, monkeypatch):
    monkeypatch.setattr(executor, "select_files", lambda *a, **k: pytest.fail("selected"))
    write_config({"php_complexity": {"warn": -1}})

    assert run([str(project)]) == 1


def test_config_error_is_red(project, capsys, monkeypatch):
    monkeypatch.setattr(Palette, "supports_color", staticmethod(lambda stream: True))
    path = write_config({"php_complexity": {"ext": []}})

    assert run([str(project)]) == 1

    assert capsys.readouterr().err == (
        f"{Colors.RED}Error: {path}: unknown key 'ext'{Colors.RESET}\n"
    )


def test_cli_validation_still_applies_after_merge(tmp_path, capsys):
    write_config({"php_complexity": {"warn": 10}})

    assert run([str(tmp_path / "missing"), "--top", "-1"]) == 1

    assert capsys.readouterr().err.strip() == "Error: --top must be an integer >= 0"


def test_negative_cli_details_is_rejected_after_merge(tmp_path, capsys):
    write_config({"php_complexity": {"details": 3}})

    assert run([str(tmp_path / "missing"), "--details", "-1"]) == 1

    assert capsys.readouterr().err.strip() == "Error: --details must be an integer >= 0"
