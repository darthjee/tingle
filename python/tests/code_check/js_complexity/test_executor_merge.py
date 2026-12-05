"""Merging of the CLI and the config section: precedence, lists, booleans and the schema."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.js_complexity.constants import Constants
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import cli_options, run_exit_code
from tests.code_check.support.files import config_path, write_config

NO_FILES = "No JavaScript/TypeScript files found for analysis."

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- single values: default < config < CLI ----------------------------------------------


def test_config_thresholds_and_image_apply(project, capsys, no_docker):
    path = write_config({"js_complexity": {"warn": 10, "error": 20.5, "critical": 30,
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
    write_config({"js_complexity": {"warn": 10, "error": 20, "critical": 30,
                                    "image": "img:config"}})

    assert run([str(project), "--warn", "40", "--critical", "90", "--image", "img:cli"]) == 0

    out = capsys.readouterr().out
    assert "Thresholds: warn=40 | error=20 | critical=90" in out
    assert "Image: img:cli" in out


@pytest.mark.parametrize(
    ("key", "default", "config_value", "cli_value"),
    [
        ("warn", 50, 10, 5.0),
        ("error", 60, 20.5, 7.0),
        ("critical", 75, 30, 9.0),
        ("top", 0, 3, 1),
        ("fail_on", None, "error", "critical"),
        ("min_level", "ok", "warn", "error"),
        ("image", None, "img:config", "img:cli"),
        ("details", None, 3, 7),
    ],
)
def test_single_value_precedence(key, default, config_value, cli_value):
    assert CheckJsComplexity._merge(cli_options(), {})[key] == default
    assert CheckJsComplexity._merge(cli_options(), {key: config_value})[key] == config_value
    merged = CheckJsComplexity._merge(cli_options(**{key: cli_value}), {key: config_value})
    assert merged[key] == cli_value


def test_cli_zero_top_wins_over_config():
    assert CheckJsComplexity._merge(cli_options(top=0), {"top": 5})["top"] == 0


def test_cli_zero_details_wins_over_config():
    assert CheckJsComplexity._merge(cli_options(details=0), {"details": 5})["details"] == 0


def test_config_null_details_means_off():
    assert CheckJsComplexity._merge(cli_options(), {"details": None})["details"] is None


def test_config_details_reaches_execute(monkeypatch):
    write_config({"js_complexity": {"details": 2}})
    seen = {}

    def fake_execute(self, options, config_file=None):
        seen.update(options=options)
        return 0

    monkeypatch.setattr(CheckJsComplexity, "_execute", fake_execute)

    assert run(["src"]) == 0
    assert seen["options"]["details"] == 2


def test_config_null_means_unset():
    merged = CheckJsComplexity._merge(cli_options(), {"fail_on": None})

    assert merged["fail_on"] is None


def test_config_fail_on_gates_the_run(monkeypatch):
    write_config({"js_complexity": {"fail_on": "warn"}})
    seen = {}

    def fake_execute(self, options, config_file=None):
        seen.update(options=options, config_file=config_file)
        return 0

    monkeypatch.setattr(CheckJsComplexity, "_execute", fake_execute)

    assert run(["src"]) == 0
    assert seen["options"]["fail_on"] == "warn"
    assert seen["config_file"] == config_path()


def test_merge_fills_the_built_in_defaults():
    cli = {"path": "x", "warn": None, "error": 55.5, "critical": None, "top": None,
           "min_level": None, "fail_on": None, "image": None, "details": None,
           "no_config": False}

    options = CheckJsComplexity._merge(cli, {})

    assert {k: options[k] for k in CheckJsComplexity.SINGLE_DEFAULTS} == {
        "warn": 50, "error": 55.5, "critical": 75, "top": 0, "fail_on": None,
        "min_level": "ok", "image": None, "details": None,
    }


# --- lists ------------------------------------------------------------------------------


def test_lists_are_concatenated_config_first_and_deduplicated():
    config = {"exclude": ["generated", "test"], "ignore": ["a/**", "b/**"],
              "include": ["src/**"]}
    cli = cli_options(exclude=" test, tmp2 ,generated", ignore=["b/**", "c/**"],
                      include=["lib/**", "src/**"])

    merged = CheckJsComplexity._merge(cli, config)

    assert merged["exclude"] == ["generated", "test", "tmp2"]
    assert merged["ignore"] == ["a/**", "b/**", "c/**"]
    assert merged["include"] == ["src/**", "lib/**"]


def test_selection_options_defaults():
    assert CheckJsComplexity._selection_options({}) == {
        "excludes": Constants.DEFAULT_EXCLUDES,
        "ignore": [],
        "include": [],
        "gitignore": True,
        "skip_minified": True,
    }


def test_selection_options_from_flags():
    options = {"exclude": ["test", "dist"], "no_default_excludes": False, "ignore": ["a"],
               "include": ["b"], "gitignore": False}

    assert CheckJsComplexity._selection_options(options) == {
        "excludes": [*Constants.DEFAULT_EXCLUDES, "test"],
        "ignore": ["a"],
        "include": ["b"],
        "gitignore": False,
        "skip_minified": True,
    }


def test_selection_options_no_default_excludes():
    options = {"exclude": ["vendor"], "no_default_excludes": True}

    selection_options = CheckJsComplexity._selection_options(options)

    assert selection_options["excludes"] == ["vendor"]
    assert selection_options["skip_minified"] is False


# --- booleans ---------------------------------------------------------------------------


def test_merge_resolves_the_selection_options():
    cli = {"path": "x", "exclude": "test,,fixtures,test", "no_default_excludes": False,
           "no_gitignore": False, "ignore": ["a", "b", "a"], "include": ["c", "c"],
           "no_config": False}

    options = CheckJsComplexity._merge(cli, {})

    assert options["exclude"] == ["test", "fixtures"]
    assert options["no_default_excludes"] is False
    assert options["gitignore"] is True
    assert options["ignore"] == ["a", "b"]
    assert options["include"] == ["c"]


def test_merge_no_gitignore_turns_gitignore_off():
    options = CheckJsComplexity._merge({"path": "x", "no_gitignore": True}, {})

    assert options["gitignore"] is False


def test_boolean_merge_defaults():
    merged = CheckJsComplexity._merge(cli_options(), {})

    assert merged["no_default_excludes"] is False
    assert merged["gitignore"] is True
