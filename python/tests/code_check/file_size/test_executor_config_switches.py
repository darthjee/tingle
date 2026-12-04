"""Tests for the --no-config switch and the Config: header line of CheckFileSize."""

from __future__ import annotations

import pytest

from code_check.file_size.constants import Constants
from code_check.file_size.executor import CheckFileSize
from tests.code_check.file_size.projects import make_project
from tests.code_check.support.files import write_config

# --- --no-config ----------------------------------------------------------------


def test_no_config_ignores_valid_config(tmp_path, capsys):
    write_config({"file_size": {"warn": 10}})

    CheckFileSize().run([str(make_project(tmp_path)), "--no-config"])

    out = capsys.readouterr().out
    assert f"warn={Constants.DEFAULT_WARN}" in out
    assert "Config:" not in out


def test_no_config_ignores_invalid_config(tmp_path, capsys):
    write_config("{oops")

    CheckFileSize().run([str(make_project(tmp_path)), "--no-config"])

    captured = capsys.readouterr()
    assert captured.err == ""
    assert "big.js" in captured.out


# --- Config: header line ----------------------------------------------------------


@pytest.mark.parametrize("section", [{}, {"warn": 400}])
def test_header_shows_config_line_when_section_loaded(tmp_path, capsys, section):
    path = write_config({"file_size": section})

    CheckFileSize().run([str(make_project(tmp_path))])

    lines = capsys.readouterr().out.splitlines()
    thresholds = next(i for i, line in enumerate(lines) if line.startswith("Thresholds:"))
    assert lines[thresholds + 1] == f"Config: {path}"
    assert lines[thresholds + 2] == ""


def test_header_has_no_config_line_without_file(tmp_path, capsys):
    CheckFileSize().run([str(make_project(tmp_path))])

    assert "Config:" not in capsys.readouterr().out


def test_header_has_no_config_line_without_section(tmp_path, capsys):
    write_config({"code_check": {"anything": 1}})

    CheckFileSize().run([str(make_project(tmp_path))])

    assert "Config:" not in capsys.readouterr().out
