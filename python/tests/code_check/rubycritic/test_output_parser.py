"""Unit tests for code_check.rubycritic.output_parser (sample and structural checks)."""

from __future__ import annotations

import pytest

from code_check.rubycritic.output_parser import (
    MISSING_RESULT,
    FileResult,
    parse,
)
from tests.code_check.rubycritic.parser_support import _module, _reason
from tests.code_check.rubycritic.sample_output import SENT, dumps, sample

# --- the sample --------------------------------------------------------------------


def test_parse_sample():
    parsed = parse(dumps(), SENT)

    assert parsed.results == {
        "complex.rb": FileResult(72.25, "B", 2, 0),
        "dup_a.rb": FileResult(15.11, "C", 1, 39),
        "empty.rb": FileResult(0.0, "A", 0, 0),
    }
    assert parsed.parse_errors == {"broken.rb": "unexpected token tSTRING"}
    assert parsed.score == 83.23


def test_results_follow_sent_order():
    assert list(parse(dumps(), SENT).results) == ["complex.rb", "dup_a.rb", "empty.rb"]


# --- structural checks -------------------------------------------------------------


def test_invalid_json():
    assert _reason("not json").startswith("invalid JSON: ")


def test_empty_stdout_is_invalid_json():
    assert _reason("").startswith("invalid JSON: ")


@pytest.mark.parametrize("stdout", ["[]", "1", '"x"', "null"])
def test_not_an_object(stdout):
    assert _reason(stdout) == "expected a JSON object"


@pytest.mark.parametrize("value", [None, {}, "x"])
def test_analysed_modules_not_a_list(value):
    assert _reason(dumps(sample(analysed_modules=value))) == "unexpected analysed_modules"


def test_analysed_modules_missing():
    data = sample()
    del data["analysed_modules"]

    assert _reason(dumps(data)) == "unexpected analysed_modules"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("complexity", "1"),
        ("complexity", True),
        ("complexity", None),
        ("rating", 1),
        ("smells", {}),
        ("duplication", False),
        ("duplication", "0"),
    ],
)
def test_bad_module_field_names_the_path(field, value):
    modules = [_module("a.rb"), _module("b.rb", **{field: value})]

    assert _reason(dumps(sample(analysed_modules=modules))) == (
        "unexpected analysed_modules entry: b.rb"
    )


@pytest.mark.parametrize("field", ["complexity", "rating", "smells", "duplication"])
def test_missing_module_field(field):
    entry = _module("a.rb")
    del entry[field]

    assert _reason(dumps(sample(analysed_modules=[entry]))) == (
        "unexpected analysed_modules entry: a.rb"
    )


@pytest.mark.parametrize("entry", [{"complexity": 1}, {"path": 3}, "a.rb", None])
def test_bad_module_without_path_names_the_index(entry):
    modules = [_module("a.rb"), entry]

    assert _reason(dumps(sample(analysed_modules=modules))) == (
        "unexpected analysed_modules entry: 1"
    )


@pytest.mark.parametrize("value", ["83", True, [], {}])
def test_bad_score(value):
    assert _reason(dumps(sample(score=value))) == "unexpected score"


def test_null_score():
    assert parse(dumps(sample(score=None)), SENT).score is None


def test_integer_score():
    assert parse(dumps(sample(score=80)), SENT).score == 80


@pytest.mark.parametrize(
    "value",
    [
        {},
        "x",
        ["broken.rb"],
        [{"path": "broken.rb"}],
        [{"message": "m"}],
        [{"path": 1, "message": "m"}],
        [{"path": "broken.rb", "message": None}],
    ],
)
def test_bad_parse_errors(value):
    assert _reason(dumps(sample(parse_errors=value))) == "unexpected parse_errors"


def test_missing_parse_errors_means_none():
    data = sample()
    del data["parse_errors"]

    parsed = parse(dumps(data), SENT)

    assert parsed.parse_errors == {}
    assert parsed.results["broken.rb"] == MISSING_RESULT


# --- html_report -------------------------------------------------------------------


@pytest.mark.parametrize("value", [True, False])
def test_html_report_is_exposed(value):
    assert parse(dumps(sample(html_report=value)), SENT).html_report is value


def test_html_report_absent_is_none():
    assert parse(dumps(), SENT).html_report is None


@pytest.mark.parametrize("value", [None, 1, 0, "true", [], {}])
def test_bad_html_report(value):
    assert _reason(dumps(sample(html_report=value))) == "unexpected html_report"
