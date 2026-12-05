"""Tests for how CheckRubycritic applies ~/.tingle/code_check/config.json (issue #297)."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.palette import Palette
from code_check.rubycritic import executor
from code_check.rubycritic.constants import Constants
from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import config_path, write_config

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- --no-config -------------------------------------------------------------------------


def test_no_config_ignores_a_broken_file(project, capsys, no_docker):
    write_config("{not json")

    assert run([str(project), "--no-config", "--image", "img"]) == 0

    captured = capsys.readouterr()
    assert "Config:" not in captured.out
    assert "Thresholds: warn=100 | error=200 | critical=400" in captured.out
    assert captured.err == ""


def test_no_config_ignores_a_valid_section(project, capsys, no_docker):
    write_config({"rubycritic": {"warn": 1, "image": "img:config"}})

    assert run([str(project), "--no-config", "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "warn=100" in out
    assert "Image: img\n" in out
    assert "Config:" not in out


def test_load_config_no_config_does_not_read_the_file(monkeypatch):
    monkeypatch.setattr(executor, "load_section", lambda *a, **k: pytest.fail("file read"))

    assert CheckRubycritic._load_config(True) == ({}, None)


# --- missing file, missing section, empty section ----------------------------------------


def test_missing_file_uses_defaults_without_config_line(project, capsys, no_docker):
    assert not config_path().exists()

    assert run([str(project), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "Config:" not in out
    assert "Thresholds: warn=100 | error=200 | critical=400" in out


def test_missing_section_uses_defaults_without_config_line(project, capsys, no_docker):
    write_config({"file_size": {"warn": 1}})

    assert run([str(project), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "Config:" not in out
    assert "warn=100" in out


def test_empty_section_prints_config_line(project, capsys, no_docker):
    path = write_config({"rubycritic": {}})

    assert run([str(project), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert f"Config: {path}\n" in out
    assert "warn=100" in out


def test_load_config_returns_section_and_path():
    path = write_config({"rubycritic": {"top": 2}})

    assert CheckRubycritic._load_config(False) == ({"top": 2}, path)


# --- image and VERSION -------------------------------------------------------------------


def test_config_image_avoids_the_version_read(project, capsys, monkeypatch, no_docker):
    monkeypatch.setattr(Constants, "VERSION_FILE", project / "no-such-VERSION")
    write_config({"rubycritic": {"image": "darthjee/tingle_rubycritic:0.6.0"}})

    assert run([str(project)]) == 0

    captured = capsys.readouterr()
    assert "Image: darthjee/tingle_rubycritic:0.6.0" in captured.out
    assert captured.err == ""


def test_missing_version_without_image_still_fails(project, capsys, monkeypatch):
    missing = project / "no-such-VERSION"
    monkeypatch.setattr(Constants, "VERSION_FILE", missing)
    write_config({"rubycritic": {"warn": 10}})

    assert run([str(project)]) == 1

    assert "cannot read the tingle version" in capsys.readouterr().err


# --- header ------------------------------------------------------------------------------


def test_print_header(tmp_path, capsys, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    options = {"warn": 100, "error": 12.5, "critical": 400.0}

    CheckRubycritic._print_header(Palette(), tmp_path, options, "img:1")

    assert capsys.readouterr().out == (
        f"Analyzing: {tmp_path}\n"
        "Thresholds: warn=100 | error=12.5 | critical=400\n"
        "Image: img:1\n"
        "\n"
    )


def test_print_header_with_config(tmp_path, capsys):
    config = tmp_path / "config.json"

    CheckRubycritic._print_header(
        Palette(), tmp_path, {"warn": 1, "error": 2, "critical": 3}, "img:1", config
    )

    assert capsys.readouterr().out == (
        f"Analyzing: {tmp_path}\n"
        "Thresholds: warn=1 | error=2 | critical=3\n"
        "Image: img:1\n"
        f"Config: {config}\n"
        "\n"
    )
