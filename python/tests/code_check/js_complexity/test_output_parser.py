"""Unit tests for code_check.js_complexity.output_parser (sample, score, errors and tolerance)."""

from __future__ import annotations

import copy

import pytest

from code_check.js_complexity.output_parser import (
    FileResult,
    ParsedOutput,
    parse,
)
from tests.code_check.js_complexity.sample_output import (
    FILLED,
    LINES,
    SAMPLE,
    SFC,
    SFC_COFFEE_MESSAGE,
    SFC_LINES,
    dumps,
    entry,
    output,
    sample,
)

# --- the sample --------------------------------------------------------------------


def test_sample_is_parsed():
    parsed = parse(dumps(), LINES)

    assert parsed == ParsedOutput(
        results={
            "complex.ts": FileResult("complex.ts", 71.3, 136, 245, "Needs improvement"),
            "simple.js": FileResult("simple.js", 7.7, 1, 6, "OK"),
            "empty.js": FileResult("empty.js", 0.0),
            "../outside.js": FileResult("../outside.js", 0.0),
        },
        parse_errors={
            "broken.js": 'Error { error: (36..37, Expected(",", "numeric literal (1, 1)")) }',
            "latin1.js": "file is not valid UTF-8",
        },
        refused=[("../outside.js", "path has a '..' segment")],
        tool_versions={"fta": "3.1.0", "jscpd": None, "escomplex": None},
        warnings=SAMPLE["warnings"],
    )


def test_results_keep_sent_line_order():
    assert list(parse(dumps(), LINES).results) == [
        "complex.ts", "simple.js", "empty.js", "../outside.js",
    ]


def test_filled_duplication_and_functions_are_kept():
    parsed = parse(dumps(FILLED), LINES)

    assert parsed.tool_versions == {"fta": "3.1.0", "jscpd": "5.4.1", "escomplex": "0.1.0"}
    assert parsed.results["complex.ts"].duplication == {"lines": 0}
    assert parsed.results["complex.ts"].functions[0]["name"] == "reducer"
    assert parsed.results["simple.js"].functions == []
    assert parsed.results["empty.js"].duplication == {"lines": 0}


def test_empty_output():
    parsed = parse(dumps(output([])), [])

    assert parsed.results == {}
    assert parsed.parse_errors == {}
    assert parsed.refused == []


# --- score -------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("raw", "expected"),
    [(59.96, 60.0), (59.94, 59.9), (7.25, 7.2), (100, 100.0), (0, 0.0), (180.04, 180.0)],
)
def test_score_is_rounded_to_one_decimal(raw, expected):
    parsed = parse(dumps(output([entry("a.js", raw)])), ["a.js"])

    assert parsed.results["a.js"].score == expected


def test_null_fta_scores_zero():
    result = parse(dumps(output([entry("a.js")])), ["a.js"]).results["a.js"]

    assert result == FileResult("a.js", 0.0, None, None, None, None, None)


# --- parse errors and refused lines ------------------------------------------------


def test_parse_error_message_falls_back_to_unknown_error():
    data = output([entry("a.js", parse_error=True)])

    assert parse(dumps(data), ["a.js"]).parse_errors == {"a.js": "unknown error"}


def test_parse_error_message_from_entrypoint_warning():
    data = output(
        [entry("a.vue", parse_error=True)],
        [
            {"tool": "jscpd", "path": "a.vue", "message": "ignored"},
            {"tool": "entrypoint", "path": "a.vue", "message": "cannot extract script"},
        ],
    )

    assert parse(dumps(data), ["a.vue"]).parse_errors == {"a.vue": "cannot extract script"}


def test_parse_error_takes_first_matching_warning():
    data = output(
        [entry("a.js", parse_error=True)],
        [
            {"tool": "fta", "path": "a.js", "message": "first"},
            {"tool": "fta", "path": "a.js", "message": "second"},
        ],
    )

    assert parse(dumps(data), ["a.js"]).parse_errors == {"a.js": "first"}


def test_refused_lines_in_warnings_order():
    data = output(
        [entry("a.js"), entry("b.js"), entry("c.js", 10)],
        [
            {"tool": "entrypoint", "path": "b.js", "message": "not a regular file under /src"},
            {"tool": "jscpd", "message": "jscpd failed"},
            {"tool": "entrypoint", "path": "a.js", "message": "duplicate line"},
            {"tool": "entrypoint", "path": "c.js", "message": "not refused: has data"},
            {"tool": "jscpd", "path": "a.js", "message": "secondary"},
        ],
    )

    assert parse(dumps(data), ["a.js", "b.js", "c.js"]).refused == [
        ("b.js", "not a regular file under /src"),
        ("a.js", "duplicate line"),
    ]


def test_dropped_file_without_warning_is_not_refused():
    assert parse(dumps(output([entry("empty.js")])), ["empty.js"]).refused == []


# --- tolerance ---------------------------------------------------------------------


def test_extra_keys_are_ignored():
    data = copy.deepcopy(SAMPLE)
    data["extra"] = 1
    data["tool_versions"]["other"] = "1"
    data["files"][0]["extra"] = True
    data["files"][0]["fta"]["halstead"] = {}
    data["warnings"][0]["extra"] = 2

    assert parse(dumps(data), LINES).results["complex.ts"].score == 71.3


def test_integer_score_is_accepted():
    data = output([entry("a.js", 50)])

    assert parse(dumps(data), ["a.js"]).results["a.js"].score == 50.0


def test_whole_run_warning_without_path_is_accepted():
    data = output([entry("a.js", 1)], [{"tool": "escomplex", "message": "failed"}])

    parsed = parse(dumps(data), ["a.js"])

    assert parsed.warnings == [{"tool": "escomplex", "message": "failed"}]
    assert parsed.refused == []


# --- single-file components (#326) -------------------------------------------------


def test_sfc_row_keeps_the_original_path_and_lines():
    result = parse(dumps(SFC), SFC_LINES).results["src/Cart.vue"]

    assert result == FileResult(
        "src/Cart.vue", 30.7, 3, 11, "OK", {"lines": 0}, SFC["files"][0]["functions"]
    )
    assert [f["line"] for f in result.functions] == [13, 17]


def test_sfc_without_script_scores_zero():
    result = parse(dumps(SFC), SFC_LINES).results["src/NoScript.vue"]

    assert result == FileResult("src/NoScript.vue", 0.0, None, None, None, {"lines": 0}, [])


def test_sfc_extraction_error_is_a_parse_error_not_a_refused_line():
    parsed = parse(dumps(SFC), SFC_LINES)

    assert parsed.parse_errors == {"src/Coffee.vue": SFC_COFFEE_MESSAGE}
    assert "src/Coffee.vue" not in parsed.results
    assert parsed.refused == []


# --- html_report -------------------------------------------------------------------


@pytest.mark.parametrize("value", [True, False])
def test_html_report_is_exposed(value):
    assert parse(dumps(sample(html_report=value)), LINES).html_report is value


def test_html_report_absent_is_none():
    assert parse(dumps(), LINES).html_report is None
