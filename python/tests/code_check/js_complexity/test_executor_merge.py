"""Merging of the CLI and the config section: precedence, lists, booleans and the schema."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.js_complexity.constants import Constants
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


# --- single values: default < config < CLI ----------------------------------------------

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
