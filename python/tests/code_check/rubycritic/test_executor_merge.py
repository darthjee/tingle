"""Merging and validation of CheckRubycritic options, and the file selection options."""

from __future__ import annotations

import pytest

from code_check.rubycritic.constants import Constants
from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.support.cli import cli_options

pytestmark = pytest.mark.usefixtures("fake_git")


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
                       "no_default_excludes": False, "gitignore": True}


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
