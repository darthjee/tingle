"""Merging of the CLI and the config section: precedence, lists, booleans and the schema."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.php_complexity.constants import Constants
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import cli_options, run_exit_code
from tests.code_check.support.files import config_path, write_config

NO_FILES = "No PHP files found for analysis."

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- single values: default < config < CLI ---------------------------------------------


def test_config_thresholds_and_image_apply(project, capsys, no_docker):
    path = write_config({"php_complexity": {"warn": 10, "error": 20.5, "critical": 30,
                                           "image": "img:config"}})

    assert run([str(project)]) == 0

    assert capsys.readouterr().out.splitlines() == [
        f"Analyzing: {project.resolve()}",
        "Thresholds: warn=10 | error=20.5 | critical=30",
        "Image: img:config",
        f"Config: {path}",
        "",
        NO_FILES,
    ]
    assert no_docker == []


def test_cli_overrides_config_single_values(project, capsys, no_docker):
    write_config({"php_complexity": {"warn": 10, "error": 20, "critical": 30,
                                    "image": "img:config"}})

    assert run([str(project), "--warn", "40", "--critical", "90", "--image", "img:cli"]) == 0

    out = capsys.readouterr().out
    assert "Thresholds: warn=40 | error=20 | critical=90" in out
    assert "Image: img:cli" in out


@pytest.mark.parametrize(
    ("key", "default", "config_value", "cli_value"),
    [
        ("warn", 20, 10, 5.0),
        ("error", 40, 20.5, 7.0),
        ("critical", 60, 30, 9.0),
        ("top", 0, 3, 1),
        ("fail_on", None, "error", "critical"),
        ("min_level", "ok", "warn", "error"),
        ("image", None, "img:config", "img:cli"),
        ("details", None, 3, 7),
    ],
)
def test_single_value_precedence(key, default, config_value, cli_value):
    assert CheckPhpComplexity._merge(cli_options(), {})[key] == default
    assert CheckPhpComplexity._merge(cli_options(), {key: config_value})[key] == config_value
    merged = CheckPhpComplexity._merge(cli_options(**{key: cli_value}), {key: config_value})
    assert merged[key] == cli_value


def test_cli_zero_top_wins_over_config():
    assert CheckPhpComplexity._merge(cli_options(top=0), {"top": 5})["top"] == 0


def test_cli_zero_details_wins_over_config():
    assert CheckPhpComplexity._merge(cli_options(details=0), {"details": 5})["details"] == 0


def test_config_null_details_means_off():
    assert CheckPhpComplexity._merge(cli_options(), {"details": None})["details"] is None


def test_config_details_reaches_the_reporter(monkeypatch):
    write_config({"php_complexity": {"details": 2}})
    seen = {}

    def fake_execute(self, options, config_file=None):
        seen.update(options=options)
        return 0

    monkeypatch.setattr(CheckPhpComplexity, "_execute", fake_execute)

    assert run(["src"]) == 0
    assert seen["options"]["details"] == 2

    assert run(["src", "--details"]) == 0
    assert seen["options"]["details"] == Constants.DEFAULT_DETAILS


def test_config_null_means_unset():
    merged = CheckPhpComplexity._merge(cli_options(), {"fail_on": None})

    assert merged["fail_on"] is None


def test_config_fail_on_gates_the_run(monkeypatch):
    write_config({"php_complexity": {"fail_on": "warn"}})
    seen = {}

    def fake_execute(self, options, config_file=None):
        seen.update(options=options, config_file=config_file)
        return 0

    monkeypatch.setattr(CheckPhpComplexity, "_execute", fake_execute)

    assert run(["src"]) == 0
    assert seen["options"]["fail_on"] == "warn"
    assert seen["config_file"] == config_path()


def test_merge_fills_the_built_in_defaults():
    cli = {"path": "x", "warn": None, "error": 35.5, "critical": None, "top": None,
           "min_level": None, "fail_on": None, "image": None, "details": None,
           "no_config": False}

    options = CheckPhpComplexity._merge(cli, {})

    assert {k: options[k] for k in CheckPhpComplexity.SINGLE_DEFAULTS} == {
        "warn": 20, "error": 35.5, "critical": 60, "top": 0, "fail_on": None,
        "min_level": "ok", "image": None, "details": None,
    }


# --- lists -----------------------------------------------------------------------------


def test_lists_are_concatenated_config_first_and_deduplicated():
    config = {"exclude": ["generated", "test"], "ignore": ["a/**", "b/**"],
              "include": ["src/**"]}
    cli = cli_options(exclude=" test, tmp2 ,generated", ignore=["b/**", "c/**"],
                      include=["lib/**", "src/**"])

    merged = CheckPhpComplexity._merge(cli, config)

    assert merged["exclude"] == ["generated", "test", "tmp2"]
    assert merged["ignore"] == ["a/**", "b/**", "c/**"]
    assert merged["include"] == ["src/**", "lib/**"]


def test_selection_options_use_the_merged_options():
    options = {"exclude": ["x"], "no_default_excludes": False, "ignore": ["a"],
               "include": ["b"], "gitignore": True}

    assert CheckPhpComplexity._selection_options(options) == {
        "excludes": [*Constants.DEFAULT_EXCLUDES, "x"],
        "ignore": ["a"],
        "include": ["b"],
        "gitignore": True,
        "skip_bootstrap_cache": True,
    }


def test_no_default_excludes_drops_defaults_and_bootstrap_cache_rule():
    options = {"exclude": ["x"], "no_default_excludes": True, "ignore": [],
               "include": [], "gitignore": False}

    assert CheckPhpComplexity._selection_options(options) == {
        "excludes": ["x"],
        "ignore": [],
        "include": [],
        "gitignore": False,
        "skip_bootstrap_cache": False,
    }


# --- booleans --------------------------------------------------------------------------


def test_merge_carries_the_selection_options():
    cli = {"path": ".", "exclude": " a, ,b", "no_default_excludes": True,
           "no_gitignore": True, "ignore": ["x", "x"], "include": ["y"]}

    merged = CheckPhpComplexity._merge(cli, {})

    assert merged["exclude"] == ["a", "b"]
    assert merged["no_default_excludes"] is True
    assert merged["gitignore"] is False
    assert merged["ignore"] == ["x"]
    assert merged["include"] == ["y"]


def test_merge_defaults_turn_gitignore_on():
    merged = CheckPhpComplexity._merge({"path": "."}, {})

    assert merged["exclude"] == []
    assert merged["no_default_excludes"] is False
    assert merged["gitignore"] is True
    assert merged["ignore"] == []
    assert merged["include"] == []


def test_boolean_merge_defaults():
    merged = CheckPhpComplexity._merge(cli_options(), {})

    assert merged["no_default_excludes"] is False
    assert merged["gitignore"] is True


# --- schema ----------------------------------------------------------------------------


def test_validate_config_uses_the_php_complexity_schema(tmp_path):
    from code_check.config import ConfigError

    assert CheckPhpComplexity.validate_config({"warn": 1}, tmp_path / "c.json") == {"warn": 1}
    assert CheckPhpComplexity.validate_config({"details": 1}, tmp_path / "c.json") == {
        "details": 1,
    }
    with pytest.raises(ConfigError, match="unknown key 'ext'"):
        CheckPhpComplexity.validate_config({"ext": [".php"]}, tmp_path / "c.json")
