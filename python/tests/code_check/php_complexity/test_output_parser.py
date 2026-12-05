"""Unit tests for code_check.php_complexity.output_parser (sample, score, errors and tolerance)."""

from __future__ import annotations

import copy

import pytest

from code_check.php_complexity.output_parser import (
    FileResult,
    ParsedOutput,
    parse,
)
from tests.code_check.php_complexity.sample_output import (
    FILLED,
    LINES,
    SAMPLE,
    dumps,
    entry,
    output,
)

# --- the sample --------------------------------------------------------------------


def test_sample_is_parsed():
    parsed = parse(dumps(), LINES)

    assert parsed.parse_errors == {
        "attr_anon.php": "Unexpected token: #[, line: 14, col: 20",
        "broken.php": 'syntax error, unexpected token ":", expecting variable on line 10',
        "lenient.php": 'syntax error, unexpected token ";" on line 5',
    }
    assert parsed.refused == []
    assert parsed.pdepend_messages == []
    assert parsed.tool_versions == {"php": "8.5.11", "pdepend": "3.0.0", "jscpd": "5.4.1"}
    assert parsed.warnings == SAMPLE["warnings"]
    assert len(parsed.results) == 15
    assert parsed.results["Calculator.php"] == FileResult(
        "Calculator.php", 11, 7, 36, 53.875623305512, 22, True, duplication={"lines": 0}
    )
    assert parsed.results["dup_a.php"].duplication == {"lines": 13}
    assert parsed.results["bootstrap.php"] == FileResult(
        "bootstrap.php", 0, duplication={"lines": 0}
    )


def test_results_keep_sent_line_order():
    parsed = parse(dumps(), LINES)

    assert list(parsed.results) == [line for line in LINES if line not in parsed.parse_errors]


def test_filled_functions_and_duplication_are_kept():
    parsed = parse(dumps(FILLED), LINES)

    assert parsed.tool_versions["jscpd"] == "5.4.1"
    assert parsed.results["Calculator.php"].functions[2]["name"] == "Calculator::grade"
    assert parsed.results["dup_a.php"].duplication == {"lines": 13}
    assert parsed.results["bootstrap.php"].functions == []
    assert parsed.results["bootstrap.php"].duplication == {"lines": 0}


def test_empty_output():
    parsed = parse(dumps(output([])), [])

    assert parsed == ParsedOutput(
        tool_versions=SAMPLE["tool_versions"], warnings=[]
    )


# --- score -------------------------------------------------------------------------


def test_score_is_the_total_ccn():
    parsed = parse(dumps(output([entry("a.php", 42)])), ["a.php"])

    assert parsed.results["a.php"].score == 42


def test_null_pdepend_scores_zero():
    result = parse(dumps(output([entry("a.php")])), ["a.php"]).results["a.php"]

    assert result == FileResult("a.php", 0, None, None, None, None, False, None, None)


def test_pdepend_with_null_maxima():
    data = output([entry("a.php", 0, max_ccn=None, max_npath=None, min_mi=None, lloc=3)])

    result = parse(dumps(data), ["a.php"]).results["a.php"]

    assert result == FileResult("a.php", 0, None, None, None, 3, True)


def test_npath_above_two_to_the_53_stays_exact():
    big = 2**53 + 1
    data = output([entry("a.php", 5, max_npath=big)])

    assert parse(dumps(data), ["a.php"]).results["a.php"].max_npath == big


def test_integer_min_mi_is_accepted():
    data = output([entry("a.php", 1, min_mi=80)])

    assert parse(dumps(data), ["a.php"]).results["a.php"].min_mi == 80


# --- parse errors, refused lines and path-less messages ----------------------------


def test_parse_error_message_falls_back_to_unknown_error():
    data = output([entry("a.php", parse_error=True)])

    assert parse(dumps(data), ["a.php"]).parse_errors == {"a.php": "unknown error"}


@pytest.mark.parametrize("tool", ["php", "pdepend"])
def test_parse_error_message_from_tool_warning(tool):
    data = output(
        [entry("a.php", parse_error=True)],
        [
            {"tool": "entrypoint", "path": "a.php", "message": "ignored"},
            {"tool": "jscpd", "path": "a.php", "message": "ignored"},
            {"tool": tool, "path": "a.php", "message": "boom"},
        ],
    )

    assert parse(dumps(data), ["a.php"]).parse_errors == {"a.php": "boom"}


def test_parse_error_takes_first_matching_warning():
    data = output(
        [entry("a.php", parse_error=True)],
        [
            {"tool": "php", "path": "a.php", "message": "first"},
            {"tool": "pdepend", "path": "a.php", "message": "second"},
        ],
    )

    assert parse(dumps(data), ["a.php"]).parse_errors == {"a.php": "first"}


def test_refused_lines_in_warnings_order():
    data = output(
        [entry("a.php"), entry("b.php"), entry("c.php", 10)],
        [
            {"tool": "entrypoint", "path": "b.php", "message": "not a regular file under /src"},
            {"tool": "jscpd", "message": "jscpd failed"},
            {"tool": "entrypoint", "path": "a.php", "message": "duplicate line"},
            {"tool": "entrypoint", "path": "c.php", "message": "not refused: has data"},
            {"tool": "jscpd", "path": "a.php", "message": "secondary"},
        ],
    )

    assert parse(dumps(data), ["a.php", "b.php", "c.php"]).refused == [
        ("b.php", "not a regular file under /src"),
        ("a.php", "duplicate line"),
    ]


def test_file_without_data_and_without_warning_is_not_refused():
    assert parse(dumps(output([entry("empty.php")])), ["empty.php"]).refused == []


def test_pathless_pdepend_messages_in_warnings_order():
    data = output(
        [entry("a.php", 1)],
        [
            {"tool": "pdepend", "message": "first"},
            {"tool": "pdepend", "path": "a.php", "message": "per-file"},
            {"tool": "jscpd", "message": "not pdepend"},
            {"tool": "pdepend", "message": "second"},
        ],
    )

    assert parse(dumps(data), ["a.php"]).pdepend_messages == ["first", "second"]


# --- tolerance ---------------------------------------------------------------------


def test_extra_keys_are_ignored():
    data = copy.deepcopy(SAMPLE)
    data["extra"] = 1
    data["tool_versions"]["other"] = "1"
    data["files"][2]["extra"] = True
    data["files"][2]["pdepend"]["ccn2"] = 14
    data["warnings"][0]["extra"] = 2

    assert parse(dumps(data), LINES).results["Calculator.php"].score == 11


def test_whole_run_warning_without_path_is_accepted():
    data = output([entry("a.php", 1)], [{"tool": "jscpd", "message": "failed"}])

    parsed = parse(dumps(data), ["a.php"])

    assert parsed.warnings == [{"tool": "jscpd", "message": "failed"}]
    assert parsed.refused == []
    assert parsed.pdepend_messages == []
