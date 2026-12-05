"""Config error and legacy-section tests for CheckFileSize (issue #253)."""

from __future__ import annotations

import pytest

from code_check.file_size.constants import Constants
from code_check.file_size.executor import CheckFileSize
from tests.code_check.file_size.projects import make_project
from tests.code_check.support.files import write_config

# --- errors ---------------------------------------------------------------------


@pytest.mark.parametrize(
    ("content", "reason"),
    [
        ("{oops", "invalid JSON"),
        ("[]", "top level must be an object"),
        ('{"file_size": []}', "'file_size' must be an object"),
        ('{"file_size": {"path": "."}}', "unknown key 'path'"),
        ('{"file_size": {"top": true}}', "'top' must be an integer >= 0"),
        (
            '{"file_size": {"fail_on": "ok"}}',
            "'fail_on' must be one of warn, error, critical or null",
        ),
    ],
)
def test_config_error_prints_to_stderr_and_exits_one(tmp_path, capsys, content, reason):
    path = write_config(content)

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(make_project(tmp_path))])

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.startswith(f"Error: {path}: ")
    assert reason in captured.err
    assert "\033[" not in captured.err


def test_config_is_validated_even_when_cli_sets_every_value(tmp_path, capsys):
    write_config({"file_size": {"warn": -1}})

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(make_project(tmp_path)), "--warn", "10"])

    assert exc_info.value.code == 1
    assert "'warn' must be an integer >= 0" in capsys.readouterr().err


def test_config_error_reported_before_path_not_found(tmp_path, capsys):
    write_config("{oops")

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(tmp_path / "missing")])

    assert exc_info.value.code == 1
    assert "invalid JSON" in capsys.readouterr().err


def test_no_args_prints_help_even_with_invalid_config(capsys):
    write_config("{oops")

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([])

    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert "--no-config" in captured.out
    assert captured.err == ""


# --- leftover check_file_size section is ignored ------------------------------------


def test_legacy_only_section_is_not_read(tmp_path, capsys):
    write_config({"check_file_size": {"warn": 10, "fail_on": "warn"}})

    # big.js reaches the default warn level, so an applied fail_on would exit 2.
    CheckFileSize().run([str(make_project(tmp_path))])

    captured = capsys.readouterr()
    assert captured.err == ""
    assert (
        f"Thresholds: warn={Constants.DEFAULT_WARN} | "
        f"error={Constants.DEFAULT_ERROR} | "
        f"critical={Constants.DEFAULT_CRITICAL}"
    ) in captured.out
    assert "Config:" not in captured.out


@pytest.mark.parametrize("section", ["not an object", [], {"warn": "x"}])
def test_invalid_legacy_section_is_ignored(tmp_path, capsys, section):
    write_config({"check_file_size": section})

    CheckFileSize().run([str(make_project(tmp_path))])

    captured = capsys.readouterr()
    assert captured.err == ""
    assert "big.js" in captured.out
    assert "Config:" not in captured.out


@pytest.mark.parametrize(
    "other",
    [{"other": {"x": 1}}, {"check_file_size": {"warn": 99}}],
    ids=["other", "check_file_size"],
)
def test_file_size_section_ignores_other_top_level_keys(tmp_path, capsys, other):
    path = write_config({"file_size": {"warn": 10}, **other})

    CheckFileSize().run([str(make_project(tmp_path))])

    captured = capsys.readouterr()
    assert captured.err == ""
    assert "Thresholds: warn=10 |" in captured.out
    assert f"Config: {path}" in captured.out
