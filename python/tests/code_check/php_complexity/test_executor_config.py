"""Tests for how CheckPhpComplexity applies ~/.tingle/code_check/config.json (issue #350)."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.palette import Palette
from code_check.php_complexity import executor
from code_check.php_complexity.constants import Constants
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import config_path, write_config

DEFAULT_THRESHOLDS = "Thresholds: warn=20 | error=40 | critical=60"

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- --no-config -----------------------------------------------------------------------


def test_no_config_ignores_a_broken_file(project, capsys, no_docker):
    write_config("{not json")

    assert run([str(project), "--no-config", "--image", "img"]) == 0

    captured = capsys.readouterr()
    assert "Config:" not in captured.out
    assert DEFAULT_THRESHOLDS in captured.out
    assert captured.err == ""


def test_no_config_ignores_a_valid_section(project, capsys, no_docker):
    write_config({"php_complexity": {"warn": 1, "image": "img:config"}})

    assert run([str(project), "--no-config", "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "warn=20" in out
    assert "Image: img\n" in out
    assert "Config:" not in out


def test_load_config_no_config_does_not_read_the_file(monkeypatch):
    monkeypatch.setattr(executor, "load_section", lambda *a, **k: pytest.fail("file read"))

    assert CheckPhpComplexity._load_config(True) == ({}, None)


def test_broken_config_file_is_skipped_with_no_config(tmp_path, capsys, no_docker):
    write_config("{ broken")

    assert run([str(tmp_path), "--image", "img", "--no-config"]) == 0

    captured = capsys.readouterr()
    assert "Config:" not in captured.out
    assert captured.err == ""


# --- missing file, missing section, empty section --------------------------------------


def test_missing_file_uses_defaults_without_config_line(project, capsys, no_docker):
    assert not config_path().exists()

    assert run([str(project), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "Config:" not in out
    assert DEFAULT_THRESHOLDS in out


@pytest.mark.parametrize(
    "content",
    [
        {"file_size": {"warn": 1}},
        {"rubycritic": {"warn": 1}},
        {"js_complexity": {"warn": 1, "details": 3}},
        {"file_size": {"warn": 1, "ext": [".py"]}, "rubycritic": {"warn": 1, "details": 3},
         "js_complexity": {"warn": 1, "details": 3}},
    ],
)
def test_other_sections_only_use_defaults_without_config_line(project, capsys, no_docker,
                                                              content):
    write_config(content)

    assert run([str(project), "--image", "img"]) == 0

    captured = capsys.readouterr()
    assert "Config:" not in captured.out
    assert DEFAULT_THRESHOLDS in captured.out
    assert captured.err == ""


def test_invalid_other_section_is_ignored(project, capsys, no_docker):
    write_config({"rubycritic": {"warn": -1, "bogus": 1}, "file_size": [],
                   "js_complexity": {"ext": [".js"]}})

    assert run([str(project), "--image", "img"]) == 0

    assert capsys.readouterr().err == ""


def test_empty_section_prints_config_line(project, capsys, no_docker):
    path = write_config({"php_complexity": {}})

    assert run([str(project), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert f"Config: {path}\n" in out
    assert "warn=20" in out


def test_load_config_returns_section_and_path():
    path = write_config({"php_complexity": {"top": 2}})

    assert CheckPhpComplexity._load_config(False) == ({"top": 2}, path)


# --- image and VERSION -----------------------------------------------------------------


def test_config_image_avoids_the_version_read(project, capsys, monkeypatch, no_docker):
    monkeypatch.setattr(Constants, "VERSION_FILE", project / "no-such-VERSION")
    write_config({"php_complexity": {"image": "darthjee/tingle_php_complexity:0.9.0"}})

    assert run([str(project)]) == 0

    captured = capsys.readouterr()
    assert "Image: darthjee/tingle_php_complexity:0.9.0" in captured.out
    assert captured.err == ""


def test_missing_version_without_image_still_fails(project, capsys, monkeypatch):
    monkeypatch.setattr(Constants, "VERSION_FILE", project / "no-such-VERSION")
    write_config({"php_complexity": {"warn": 10}})

    assert run([str(project)]) == 1

    assert "cannot read the tingle version" in capsys.readouterr().err


# --- header ----------------------------------------------------------------------------


def test_print_header_with_config(tmp_path, capsys):
    config = tmp_path / "config.json"

    CheckPhpComplexity._print_header(
        Palette(), tmp_path, {"warn": 1, "error": 2, "critical": 3}, "img:1", config
    )

    assert capsys.readouterr().out == (
        f"Analyzing: {tmp_path}\n"
        "Thresholds: warn=1 | error=2 | critical=3\n"
        "Image: img:1\n"
        f"Config: {config}\n"
        "\n"
    )


def test_print_header_without_config(tmp_path, capsys):
    CheckPhpComplexity._print_header(
        Palette(), tmp_path, {"warn": 1, "error": 2, "critical": 3}, "img:1"
    )

    assert "Config:" not in capsys.readouterr().out


def test_print_header(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)

    CheckPhpComplexity._print_header(
        Palette(), tmp_path, {"warn": 20, "error": 12.5, "critical": 60.0}, "img:1"
    )

    assert capsys.readouterr().out == (
        f"Analyzing: {tmp_path}\nThresholds: warn=20 | error=12.5 | critical=60\nImage: img:1\n\n"
    )
