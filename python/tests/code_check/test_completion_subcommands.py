"""Unit tests for code_check.completion.complete (subcommand flags)."""

from __future__ import annotations

import pytest

from code_check.completion import FILES_SENTINEL, complete
from code_check.js_complexity.flags import FLAGS as JS_COMPLEXITY_FLAGS
from code_check.php_complexity.flags import FLAGS as PHP_COMPLEXITY_FLAGS
from code_check.rubycritic.flags import FLAGS as RUBYCRITIC_FLAGS

# --- rubycritic -------------------------------------------------------------------

RUBYCRITIC_EXPECTED_FLAGS = [f["name"] for f in RUBYCRITIC_FLAGS if f["name"].startswith("-")]


def test_rubycritic_flag_names():
    assert RUBYCRITIC_EXPECTED_FLAGS == [
        "--warn", "--error", "--critical", "--top", "--min-level", "--fail-on", "--details",
        "--image", "--web", "--port", "--exclude", "--no-default-excludes", "--no-gitignore",
        "--ignore", "--include", "--no-config",
    ]


@pytest.mark.parametrize("current", ["", "app", "./ap"])
def test_rubycritic_without_path_returns_file_sentinel(current):
    assert complete(["rubycritic", current]) == [FILES_SENTINEL]


def test_help_then_rubycritic_behaves_like_rubycritic():
    assert complete(["-h", "rubycritic", ""]) == [FILES_SENTINEL]


@pytest.mark.parametrize("current", ["-", "--i"])
def test_rubycritic_dash_word_returns_every_flag(current):
    assert complete(["rubycritic", current]) == RUBYCRITIC_EXPECTED_FLAGS


def test_rubycritic_after_path_returns_every_flag():
    assert complete(["rubycritic", "app", ""]) == RUBYCRITIC_EXPECTED_FLAGS


@pytest.mark.parametrize(
    ("flag", "choices"),
    [
        ("--min-level", ["ok", "warn", "error", "critical"]),
        ("--fail-on", ["warn", "error", "critical"]),
    ],
)
def test_rubycritic_choice_flags_return_choices(flag, choices):
    assert complete(["rubycritic", "app", flag, ""]) == choices


@pytest.mark.parametrize(
    "flag",
    [
        "--warn", "--error", "--critical", "--top", "--details", "--image", "--port",
        "--exclude", "--ignore", "--include",
    ],
)
def test_rubycritic_free_value_flags_return_nothing(flag):
    assert complete(["rubycritic", "app", flag, ""]) == []


@pytest.mark.parametrize("flag", ["--web", "--no-default-excludes", "--no-gitignore"])
def test_rubycritic_store_true_flags_take_no_value(flag):
    assert complete(["rubycritic", "app", flag, ""]) == RUBYCRITIC_EXPECTED_FLAGS
    assert complete(["rubycritic", flag, ""]) == [FILES_SENTINEL]


def test_rubycritic_value_flag_before_path_does_not_count_as_path():
    assert complete(["rubycritic", "--image", "img:dev", ""]) == [FILES_SENTINEL]


def test_rubycritic_does_not_offer_file_size_only_flags():
    flags = complete(["rubycritic", "app", ""])

    assert "--ext" not in flags


# --- js_complexity ----------------------------------------------------------------

JS_COMPLEXITY_EXPECTED_FLAGS = [
    f["name"] for f in JS_COMPLEXITY_FLAGS if f["name"].startswith("-")
]


def test_js_complexity_is_offered_as_a_subcommand():
    assert "js_complexity" in complete([""])


def test_js_complexity_flag_names():
    assert JS_COMPLEXITY_EXPECTED_FLAGS == [
        "--warn", "--error", "--critical", "--top", "--min-level", "--fail-on", "--web", "--port",
        "--details", "--image", "--exclude", "--no-default-excludes", "--no-gitignore",
        "--ignore", "--include", "--no-config",
    ]


@pytest.mark.parametrize("current", ["", "src", "./sr"])
def test_js_complexity_without_path_returns_file_sentinel(current):
    assert complete(["js_complexity", current]) == [FILES_SENTINEL]


def test_help_then_js_complexity_behaves_like_js_complexity():
    assert complete(["-h", "js_complexity", ""]) == [FILES_SENTINEL]


@pytest.mark.parametrize("current", ["-", "--i"])
def test_js_complexity_dash_word_returns_every_flag(current):
    assert complete(["js_complexity", current]) == JS_COMPLEXITY_EXPECTED_FLAGS


def test_js_complexity_after_path_returns_every_flag():
    assert complete(["js_complexity", "src", ""]) == JS_COMPLEXITY_EXPECTED_FLAGS


@pytest.mark.parametrize(
    ("flag", "choices"),
    [
        ("--min-level", ["ok", "warn", "error", "critical"]),
        ("--fail-on", ["warn", "error", "critical"]),
    ],
)
def test_js_complexity_choice_flags_return_choices(flag, choices):
    assert complete(["js_complexity", "src", flag, ""]) == choices


@pytest.mark.parametrize(
    "flag",
    [
        "--warn", "--error", "--critical", "--top", "--port", "--image", "--exclude",
        "--ignore", "--include",
    ],
)
def test_js_complexity_free_value_flags_return_nothing(flag):
    assert complete(["js_complexity", "src", flag, ""]) == []


@pytest.mark.parametrize("flag", ["--web", "--no-default-excludes", "--no-gitignore"])
def test_js_complexity_store_true_flags_take_no_value(flag):
    assert complete(["js_complexity", "src", flag, ""]) == JS_COMPLEXITY_EXPECTED_FLAGS
    assert complete(["js_complexity", flag, ""]) == [FILES_SENTINEL]


def test_js_complexity_value_flag_before_path_does_not_count_as_path():
    assert complete(["js_complexity", "--image", "img:dev", ""]) == [FILES_SENTINEL]


# --- php_complexity ---------------------------------------------------------------

PHP_COMPLEXITY_EXPECTED_FLAGS = [
    f["name"] for f in PHP_COMPLEXITY_FLAGS if f["name"].startswith("-")
]


def test_php_complexity_is_offered_as_a_subcommand():
    assert complete([""])[-1] == "php_complexity"


def test_php_complexity_flag_names():
    assert PHP_COMPLEXITY_EXPECTED_FLAGS == [
        "--warn", "--error", "--critical", "--top", "--min-level", "--fail-on", "--details",
        "--image", "--exclude", "--no-default-excludes", "--no-gitignore", "--ignore",
        "--include", "--no-config",
    ]


@pytest.mark.parametrize("current", ["", "src", "./sr"])
def test_php_complexity_without_path_returns_file_sentinel(current):
    assert complete(["php_complexity", current]) == [FILES_SENTINEL]


def test_help_then_php_complexity_behaves_like_php_complexity():
    assert complete(["-h", "php_complexity", ""]) == [FILES_SENTINEL]


@pytest.mark.parametrize("current", ["-", "--i"])
def test_php_complexity_dash_word_returns_every_flag(current):
    assert complete(["php_complexity", current]) == PHP_COMPLEXITY_EXPECTED_FLAGS


def test_php_complexity_after_path_returns_every_flag():
    assert complete(["php_complexity", "src", ""]) == PHP_COMPLEXITY_EXPECTED_FLAGS


@pytest.mark.parametrize(
    ("flag", "choices"),
    [
        ("--min-level", ["ok", "warn", "error", "critical"]),
        ("--fail-on", ["warn", "error", "critical"]),
    ],
)
def test_php_complexity_choice_flags_return_choices(flag, choices):
    assert complete(["php_complexity", "src", flag, ""]) == choices


@pytest.mark.parametrize(
    "flag",
    [
        "--warn", "--error", "--critical", "--top", "--details", "--image", "--exclude",
        "--ignore", "--include",
    ],
)
def test_php_complexity_free_value_flags_return_nothing(flag):
    assert complete(["php_complexity", "src", flag, ""]) == []


@pytest.mark.parametrize("flag", ["--no-default-excludes", "--no-gitignore", "--no-config"])
def test_php_complexity_store_true_flags_take_no_value(flag):
    assert complete(["php_complexity", "src", flag, ""]) == PHP_COMPLEXITY_EXPECTED_FLAGS
    assert complete(["php_complexity", flag, ""]) == [FILES_SENTINEL]


def test_php_complexity_value_flag_before_path_does_not_count_as_path():
    assert complete(["php_complexity", "--image", "img:dev", ""]) == [FILES_SENTINEL]


def test_php_complexity_details_is_a_free_value_flag():
    assert complete(["php_complexity", "src", "--details", ""]) == []
    assert complete(["php_complexity", "--details", "3", ""]) == [FILES_SENTINEL]
