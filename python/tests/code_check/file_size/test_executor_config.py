"""Tests for how CheckFileSize applies ~/.tingle/code_check/config.json (issue #253)."""

from __future__ import annotations

import pytest

from code_check.file_size.constants import Constants
from code_check.file_size.executor import CheckFileSize
from tests.code_check.file_size.projects import make_project
from tests.code_check.support.fakes import spy_file_collector
from tests.code_check.support.files import write_config

# --- single values --------------------------------------------------------------


def test_config_thresholds_apply(tmp_path, capsys):
    write_config({"file_size": {"warn": 10, "error": 20, "critical": 30}})

    CheckFileSize().run([str(make_project(tmp_path))])

    out = capsys.readouterr().out
    assert "Thresholds: warn=10 | error=20 | critical=30" in out
    assert "1 OK" in out
    assert "2 CRITICAL" in out


def test_cli_overrides_config_single_values(tmp_path, capsys):
    write_config({"file_size": {"warn": 10, "error": 20, "critical": 30}})

    CheckFileSize().run([str(make_project(tmp_path)), "--warn", "40", "--critical", "600"])

    assert "Thresholds: warn=40 | error=20 | critical=600" in capsys.readouterr().out


def test_config_top_and_min_level_apply(tmp_path, capsys):
    write_config({"file_size": {"warn": 10, "min_level": "warn", "top": 1}})

    CheckFileSize().run([str(make_project(tmp_path))])

    out = capsys.readouterr().out
    assert "big.js" in out
    assert "mid.py" not in out
    assert "small.py" not in out


def test_cli_top_and_min_level_override_config(tmp_path, capsys):
    write_config({"file_size": {"warn": 10, "min_level": "critical", "top": 1}})

    CheckFileSize().run([str(make_project(tmp_path)), "--min-level", "ok", "--top", "0"])

    out = capsys.readouterr().out
    assert all(name in out for name in ("big.js", "mid.py", "small.py"))


def test_config_fail_on_gates_exit_status(tmp_path, capsys):
    write_config({"file_size": {"fail_on": "error"}})

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(make_project(tmp_path))])

    assert exc_info.value.code == 2


def test_cli_fail_on_overrides_config(tmp_path, capsys):
    write_config({"file_size": {"fail_on": "warn"}})

    # big.js has 500 lines: reaches error but not critical.
    CheckFileSize().run([str(make_project(tmp_path)), "--fail-on", "critical"])

    assert "big.js" in capsys.readouterr().out


def test_config_fail_on_null_means_no_gate(tmp_path, capsys):
    write_config({"file_size": {"fail_on": None}})

    CheckFileSize().run([str(make_project(tmp_path))])

    assert "big.js" in capsys.readouterr().out


# --- lists ----------------------------------------------------------------------


def test_config_and_cli_lists_are_merged_and_deduplicated(tmp_path, capsys, monkeypatch):
    make_project(tmp_path)
    write_config({"file_size": {
        "exclude": ["fixtures", "tmp"],
        "ignore": ["*.lock", "a"],
        "include": ["*.py"],
        "ext": [".py"],
    }})
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([
        str(tmp_path),
        "--exclude", "tmp,extra",
        "--ignore", "a", "--ignore", "b",
        "--include", "*.js",
        "--ext", ".js", "--ext", ".py",
    ])

    assert seen["excludes"] == [*Constants.DEFAULT_EXCLUDES, "fixtures", "tmp", "extra"]
    assert seen["ignore"] == ["*.lock", "a", "b"]
    assert seen["include"] == ["*.py", "*.js"]
    assert seen["extensions"] == [".py", ".js"]


def test_config_ignore_drops_files(tmp_path, capsys):
    write_config({"file_size": {"ignore": ["*.js"]}})

    CheckFileSize().run([str(make_project(tmp_path)), "--ignore", "small.*"])

    out = capsys.readouterr().out
    assert "mid.py" in out
    assert "big.js" not in out
    assert "small.py" not in out


def test_empty_config_ext_means_no_filter(tmp_path, capsys, monkeypatch):
    write_config({"file_size": {"ext": []}})

    CheckFileSize().run([str(make_project(tmp_path))])

    out = capsys.readouterr().out
    assert "big.js" in out
    assert "small.py" in out


# --- booleans -------------------------------------------------------------------


def test_config_gitignore_false_applies(tmp_path, capsys, monkeypatch):
    write_config({"file_size": {"gitignore": False}})
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(make_project(tmp_path))])

    assert seen["gitignore"] is False


def test_cli_no_gitignore_wins_over_config_true(tmp_path, capsys, monkeypatch):
    write_config({"file_size": {"gitignore": True}})
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(make_project(tmp_path)), "--no-gitignore"])

    assert seen["gitignore"] is False


def test_config_no_default_excludes_applies(tmp_path, capsys, monkeypatch):
    write_config({"file_size": {"no_default_excludes": True, "exclude": ["x"]}})
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(make_project(tmp_path))])

    assert seen["excludes"] == ["x"]


def test_cli_no_default_excludes_wins_over_config_false(tmp_path, capsys, monkeypatch):
    write_config({"file_size": {"no_default_excludes": False}})
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(make_project(tmp_path)), "--no-default-excludes"])

    assert seen["excludes"] == []
