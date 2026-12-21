"""Merging and validation of CheckRubycritic options, and the file selection options."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.rubycritic.constants import Constants
from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.support.cli import cli_options, run_exit_code
from tests.code_check.support.files import config_path, write_config

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- validation and merge ----------------------------------------------------------------


def test_validate_accepts_zero_and_inf():
    options = {"warn": 0.0, "error": float("inf"), "critical": 0.0, "top": 0, "image": None}

    assert CheckRubycritic._validate(options) is options


@pytest.mark.parametrize("details", [0, 5])
def test_validate_accepts_details(details):
    options = {"warn": 0.0, "error": 0.0, "critical": 0.0, "top": 0, "image": None,
               "details": details}

    assert CheckRubycritic._validate(options) is options


def test_merge_without_config_fills_unset_values():
    options = CheckRubycritic._merge(cli_options(error=5.0), {})

    assert options == {"path": "x", "warn": 100, "error": 5.0, "critical": 400, "top": 0,
                       "min_level": "ok", "fail_on": None, "image": None, "details": None,
                       "ignore": [], "include": [], "exclude": [],
                       "no_default_excludes": False, "gitignore": True,
                       "web": False, "port": None}


# --- single values: default < config < CLI -----------------------------------------------


def test_config_thresholds_and_image_apply(project, capsys, no_docker):
    path = write_config({"rubycritic": {"warn": 10, "error": 20.5, "critical": 30,
                                        "image": "img:config"}})

    assert run([str(project)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        f"Analyzing: {project.resolve()}",
        "Thresholds: warn=10 | error=20.5 | critical=30",
        "Image: img:config",
        f"Config: {path}",
        "",
        "No Ruby files found for analysis.",
    ]
    assert no_docker == []


def test_cli_overrides_config_single_values(project, capsys, no_docker):
    write_config({"rubycritic": {"warn": 10, "error": 20, "critical": 30,
                                 "image": "img:config"}})

    assert run([str(project), "--warn", "40", "--critical", "600", "--image", "img:cli"]) == 0

    out = capsys.readouterr().out
    assert "Thresholds: warn=40 | error=20 | critical=600" in out
    assert "Image: img:cli" in out


@pytest.mark.parametrize(
    ("key", "default", "config_value", "cli_key", "cli_value"),
    [
        ("warn", 100, 10, "warn", 5.0),
        ("error", 200, 20.5, "error", 7.0),
        ("critical", 400, 30, "critical", 9.0),
        ("top", 0, 3, "top", 1),
        ("fail_on", None, "error", "fail_on", "critical"),
        ("min_level", "ok", "warn", "min_level", "error"),
        ("image", None, "img:config", "image", "img:cli"),
        ("details", None, 5, "details", 2),
    ],
)
def test_single_value_precedence(key, default, config_value, cli_key, cli_value):
    assert CheckRubycritic._merge(cli_options(), {})[key] == default
    assert CheckRubycritic._merge(cli_options(), {key: config_value})[key] == config_value
    merged = CheckRubycritic._merge(cli_options(**{cli_key: cli_value}), {key: config_value})
    assert merged[key] == cli_value


def test_config_details_zero_means_all_methods():
    assert CheckRubycritic._merge(cli_options(), {"details": 0})["details"] == 0


def test_cli_details_zero_wins_over_config():
    assert CheckRubycritic._merge(cli_options(details=0), {"details": 5})["details"] == 0


def test_config_null_means_unset():
    merged = CheckRubycritic._merge(cli_options(), {"fail_on": None, "details": None})

    assert merged["fail_on"] is None
    assert merged["details"] is None


def test_config_fail_on_gates_the_run(monkeypatch):
    write_config({"rubycritic": {"fail_on": "warn"}})
    seen = {}

    def fake_execute(self, options, config_file=None):
        seen.update(options=options, config_file=config_file)
        return 0

    monkeypatch.setattr(CheckRubycritic, "_execute", fake_execute)

    assert run(["app"]) == 0
    assert seen["options"]["fail_on"] == "warn"
    assert seen["config_file"] == config_path()


# --- web mode ----------------------------------------------------------------------------


def test_web_and_port_come_from_the_command_line_only():
    merged = CheckRubycritic._merge(cli_options(), {"web": True, "port": 9000})

    assert merged["web"] is False
    assert merged["port"] is None


def test_web_drops_a_config_fail_on():
    merged = CheckRubycritic._merge(cli_options(web=True, port=9000), {"fail_on": "warn"})

    assert merged["fail_on"] is None
    assert merged["web"] is True
    assert merged["port"] == 9000


@pytest.mark.parametrize(("args", "port"), [(["--web"], 8080), (["--web", "--port", "1"], 1),
                                            (["--web", "--port", "65535"], 65535)])
def test_web_options_reach_execute(monkeypatch, args, port):
    write_config({"rubycritic": {"fail_on": "warn"}})
    seen = {}

    def fake_execute(self, options, config_file=None):
        seen.update(options)
        return 0

    monkeypatch.setattr(CheckRubycritic, "_execute", fake_execute)

    assert run(["app", *args]) == 0
    assert (seen["web"], seen["port"], seen["fail_on"]) == (True, port, None)


# --- lists and booleans ------------------------------------------------------------------


def test_lists_are_concatenated_config_first_and_deduplicated():
    config = {"exclude": ["db", "spec"], "ignore": ["a/**", "b/**"], "include": ["app/**"]}
    cli = cli_options(exclude=" spec, tmp2 ,db", ignore=["b/**", "c/**"], include=["lib/**", "app/**"])

    merged = CheckRubycritic._merge(cli, config)

    assert merged["exclude"] == ["db", "spec", "tmp2"]
    assert merged["ignore"] == ["a/**", "b/**", "c/**"]
    assert merged["include"] == ["app/**", "lib/**"]


def test_boolean_merge_defaults():
    merged = CheckRubycritic._merge(cli_options(), {})

    assert merged["no_default_excludes"] is False
    assert merged["gitignore"] is True


# --- file selection options --------------------------------------------------------------


def test_selection_options_defaults():
    assert CheckRubycritic._selection_options({}) == {
        "excludes": Constants.DEFAULT_EXCLUDES,
        "ignore": [],
        "include": [],
        "gitignore": True,
    }


def test_selection_options_from_flags():
    options = {
        "exclude": ["spec", "tmp", "db"],
        "no_default_excludes": False,
        "ignore": ["*_spec.rb"],
        "include": ["app/**"],
        "gitignore": False,
    }

    assert CheckRubycritic._selection_options(options) == {
        "excludes": [*Constants.DEFAULT_EXCLUDES, "spec", "db"],
        "ignore": ["*_spec.rb"],
        "include": ["app/**"],
        "gitignore": False,
    }


def test_selection_options_no_default_excludes():
    options = {"exclude": ["spec"], "no_default_excludes": True}

    assert CheckRubycritic._selection_options(options)["excludes"] == ["spec"]
