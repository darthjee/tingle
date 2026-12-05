"""CLI usage, argument-error and help tests for code_check.file_size.executor.CheckFileSize."""

from __future__ import annotations

import pytest

from code_check.file_size.constants import Constants
from code_check.file_size.executor import CheckFileSize


def test_run_no_args_prints_help_and_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([])

    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "usage" in out.lower()
    assert out.startswith("usage: tingle code_check file_size ")


def test_run_path_not_found_prints_error_and_exits_one(tmp_path, capsys):
    missing = tmp_path / "does_not_exist"

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(missing)])

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "Error: path not found" in captured.err
    assert "Error: path not found" not in captured.out
    assert "\033[" not in captured.err


def test_run_no_files_found_prints_message_and_exits_zero(tmp_path, capsys):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(empty_dir)])

    assert exc_info.value.code == 0
    out = capsys.readouterr().out
    assert "No files found for analysis." in out


@pytest.mark.parametrize(
    "extra",
    [["--top", "abc"], ["--unknown-option"], ["--warn", "x"]],
)
def test_run_usage_error_exits_one_on_stderr(tmp_path, capsys, extra):
    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(tmp_path), *extra])

    assert exc_info.value.code == 1
    captured = capsys.readouterr()
    assert "usage" in captured.err.lower()
    assert captured.out == ""


def test_run_help_flag_still_exits_zero(capsys):
    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run(["--help"])

    assert exc_info.value.code == 0
    assert "usage" in capsys.readouterr().out.lower()


def test_run_fail_on_invalid_value_exits_one(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(tmp_path), "--fail-on", "foo"])

    assert exc_info.value.code == 1
    assert "invalid choice" in capsys.readouterr().err


def test_parse_excludes_strips_whitespace_and_drops_empty_entries():
    assert CheckFileSize._parse_excludes(" a , ,b,, c ") == ["a", "b", "c"]



def test_parse_excludes_empty_string_returns_empty_list():
    assert CheckFileSize._parse_excludes("") == []


@pytest.mark.parametrize(
    ("exclude", "no_defaults", "expected"),
    [
        (None, False, Constants.DEFAULT_EXCLUDES),
        ("x", False, [*Constants.DEFAULT_EXCLUDES, "x"]),
        (None, True, []),
        ("x", True, ["x"]),
        (" x, ,y", True, ["x", "y"]),
        ("dist", False, Constants.DEFAULT_EXCLUDES),
        ("x,x", True, ["x"]),
        ("", False, Constants.DEFAULT_EXCLUDES),
        (",", False, Constants.DEFAULT_EXCLUDES),
    ],
)
def test_resolve_excludes(exclude, no_defaults, expected):
    extra = CheckFileSize._parse_excludes(exclude or "")

    assert CheckFileSize._resolve_excludes(extra, no_defaults) == expected


def test_resolve_excludes_does_not_mutate_defaults():
    before = list(Constants.DEFAULT_EXCLUDES)

    CheckFileSize._resolve_excludes(["x"], False)

    assert before == Constants.DEFAULT_EXCLUDES


def test_help_says_exclude_adds_to_defaults(capsys):
    with pytest.raises(SystemExit):
        CheckFileSize().run(["--help"])

    out = " ".join(capsys.readouterr().out.split())
    assert "added to the defaults" in out
    assert "--no-default-excludes" in out


def test_help_mentions_no_gitignore(capsys):
    with pytest.raises(SystemExit):
        CheckFileSize().run(["--help"])

    out = " ".join(capsys.readouterr().out.split())
    assert "--no-gitignore" in out
    assert "Do not skip files ignored by git" in out


def test_run_min_level_invalid_value_exits_one(tmp_path, capsys):
    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(tmp_path), "--min-level", "foo"])

    assert exc_info.value.code == 1
    assert "invalid choice" in capsys.readouterr().err
