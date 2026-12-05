"""Tests for CheckFileSize._merge (CLI over config over built-in defaults)."""

from __future__ import annotations

import pytest

from code_check.file_size.constants import Constants
from code_check.file_size.executor import CheckFileSize

# --- _merge ---------------------------------------------------------------------

EMPTY_CLI = {
    "path": ".",
    "warn": None,
    "error": None,
    "critical": None,
    "top": None,
    "fail_on": None,
    "min_level": None,
    "exclude": None,
    "ignore": None,
    "include": None,
    "ext": None,
    "no_default_excludes": False,
    "no_gitignore": False,
    "no_config": False,
}


def test_merge_with_nothing_gives_builtin_defaults():
    assert CheckFileSize._merge(dict(EMPTY_CLI), {}) == {
        "path": ".",
        "warn": Constants.DEFAULT_WARN,
        "error": Constants.DEFAULT_ERROR,
        "critical": Constants.DEFAULT_CRITICAL,
        "top": 0,
        "fail_on": None,
        "min_level": "ok",
        "exclude": [],
        "ignore": [],
        "include": [],
        "ext": [],
        "no_default_excludes": False,
        "gitignore": True,
    }


@pytest.mark.parametrize(
    ("key", "cli", "config", "expected"),
    [
        ("warn", None, 7, 7),
        ("warn", 9, 7, 9),
        ("warn", 0, 7, 0),
        ("top", None, 3, 3),
        ("top", 0, 3, 0),
        ("fail_on", None, "warn", "warn"),
        ("fail_on", "critical", "warn", "critical"),
        ("fail_on", "error", None, "error"),
        ("min_level", None, "error", "error"),
        ("min_level", "ok", "error", "ok"),
    ],
)
def test_merge_single_values(key, cli, config, expected):
    merged = CheckFileSize._merge({**EMPTY_CLI, key: cli}, {key: config})

    assert merged[key] == expected


@pytest.mark.parametrize("key", ["ignore", "include", "ext"])
@pytest.mark.parametrize(
    ("cli", "config", "expected"),
    [
        (None, ["a"], ["a"]),
        (["b"], [], ["b"]),
        (["b", "a"], ["a", "c"], ["a", "c", "b"]),
        (["a", "a"], None, ["a"]),
    ],
)
def test_merge_lists(key, cli, config, expected):
    section = {} if config is None else {key: config}

    assert CheckFileSize._merge({**EMPTY_CLI, key: cli}, section)[key] == expected


@pytest.mark.parametrize(
    ("cli", "config", "expected"),
    [
        (None, ["a"], ["a"]),
        ("b, a", ["a"], ["a", "b"]),
        ("a,,b", [], ["a", "b"]),
    ],
)
def test_merge_exclude(cli, config, expected):
    merged = CheckFileSize._merge({**EMPTY_CLI, "exclude": cli}, {"exclude": config})

    assert merged["exclude"] == expected


@pytest.mark.parametrize(
    ("cli_flag", "config", "expected"),
    [
        (False, {}, True),
        (False, {"gitignore": True}, True),
        (False, {"gitignore": False}, False),
        (True, {"gitignore": True}, False),
        (True, {}, False),
    ],
)
def test_merge_gitignore(cli_flag, config, expected):
    merged = CheckFileSize._merge({**EMPTY_CLI, "no_gitignore": cli_flag}, config)

    assert merged["gitignore"] is expected


@pytest.mark.parametrize(
    ("cli_flag", "config", "expected"),
    [
        (False, {}, False),
        (False, {"no_default_excludes": True}, True),
        (True, {"no_default_excludes": False}, True),
    ],
)
def test_merge_no_default_excludes(cli_flag, config, expected):
    merged = CheckFileSize._merge({**EMPTY_CLI, "no_default_excludes": cli_flag}, config)

    assert merged["no_default_excludes"] is expected


def test_merge_does_not_mutate_config_lists():
    config = {"ignore": ["a"], "exclude": ["x"]}

    CheckFileSize._merge({**EMPTY_CLI, "ignore": ["b"], "exclude": "y"}, config)

    assert config == {"ignore": ["a"], "exclude": ["x"]}
