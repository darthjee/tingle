"""Unit tests for code_check.js_complexity.web_report.render."""

from __future__ import annotations

import re

import pytest

from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.js_complexity.output_parser import FileResult, ParsedOutput
from code_check.js_complexity.web_report import render

THRESHOLDS = (50, 60, 75)
EVIL = '<script>alert("x")</script> & \'q\''


def result(line, score, functions=None, **changes):
    fields = {"cyclo": 3, "lines": 20, "assessment": "OK", "duplication": {"lines": 4}}
    fields.update(changes)
    return FileResult(line, score, functions=functions, **fields)


def page(*results, parse_errors=None, warnings=None, thresholds=THRESHOLDS, jscpd_link=False,
         versions=None, display_path=lambda line: line):
    parsed = ParsedOutput(
        results={r.line: r for r in results},
        parse_errors=dict(parse_errors or {}),
        tool_versions=versions or {"fta": "3.1.0", "jscpd": None, "escomplex": None},
        warnings=list(warnings or []),
    )
    return render(parsed, FileAnalyzer(*thresholds), display_path, jscpd_link=jscpd_link)


def test_is_a_self_contained_html_document():
    html = page(result("a.js", 10.0))

    assert html.startswith("<!DOCTYPE html>")
    assert '<meta charset="utf-8">' in html
    assert "<script" not in html
    assert "http://" not in html and "https://" not in html
    assert "<link" not in html


def test_shows_the_tool_versions():
    html = page(versions={"fta": "3.1.0", "jscpd": "5.4.1", "escomplex": None})

    assert "FTA 3.1.0 · jscpd 5.4.1" in html
    assert "escomplex" not in html


def test_files_are_sorted_by_score_descending():
    html = page(result("low.js", 10.0), result("high.js", 80.0), result("mid.js", 55.0))

    assert html.index("high.js") < html.index("mid.js") < html.index("low.js")


def test_equal_scores_are_sorted_by_path():
    html = page(result("b.js", 30.0), result("a.js", 30.0))

    assert html.index("a.js") < html.index("b.js")


@pytest.mark.parametrize(
    ("score", "level", "label"),
    [(49.9, "ok", "✅ OK"), (50, "warn", "WARN"), (60, "error", "ERROR"),
     (75, "critical", "CRITICAL")],
)
def test_levels_follow_the_thresholds(score, level, label):
    html = page(result("a.js", score))

    assert f'<td class="{level}">' in html
    assert label in html


def test_user_thresholds_change_the_labels():
    default = page(result("a.js", 30.0))
    strict = page(result("a.js", 30.0), thresholds=(20, 40, 60))

    assert '<td class="ok">' in default
    assert '<td class="warn">' in strict
    assert "Thresholds: warn=20 | error=40 | critical=60" in strict


def test_summary_counts_every_file_per_level():
    html = page(
        result("a.js", 10.0), result("b.js", 55.0), result("c.js", 99.0),
        parse_errors={"d.js": "boom"},
    )

    assert "4 file(s)" in html
    assert '<span class="ok">1 OK</span>' in html
    assert '<span class="warn">1 WARN</span>' in html
    assert '<span class="error">0 ERROR</span>' in html
    assert '<span class="critical">1 CRITICAL</span>' in html
    assert "1 skipped (parse error)" in html
    assert "avg 54.67 | max 99.00" in html


def test_row_shows_the_figures():
    html = page(result("a.js", 12.34, cyclo=7, lines=99, assessment="Could be better",
                       duplication={"lines": 5}))

    row = re.search(r"<tr><td class=\"ok\".*?</tr>", html, re.DOTALL).group(0)
    for text in (">12.3<", ">7<", ">99<", ">5<", "Could be better", "a.js"):
        assert text in row


def test_missing_figures_show_a_dash():
    html = page(FileResult("e.js", 0.0))

    row = re.search(r"<tr><td class=\"ok\".*?</tr>", html, re.DOTALL).group(0)
    assert row.count(">-<") == 4


def test_display_path_is_used():
    html = page(result("a.js", 1.0), display_path=lambda line: f"src/{line}")

    assert "<code>src/a.js</code>" in html


def test_no_file_analysed():
    html = page()

    assert "No file was analysed." in html
    assert "FTA score: n/a" in html


# --- functions --------------------------------------------------------------------


FUNCTIONS = [
    {"name": "small", "line": 3, "cyclo": 1, "sloc": 2},
    {"name": "big", "line": 10, "cyclo": 12, "sloc": 40},
    {"name": "middle", "line": 5, "cyclo": 4, "sloc": 9},
]


def test_functions_are_collapsible_and_sorted_by_cyclo():
    html = page(result("a.js", 10.0, functions=FUNCTIONS))

    assert "<details><summary>3 function(s)</summary>" in html
    assert html.index("big") < html.index("middle") < html.index("small")
    assert "cyclo 12, sloc 40 <code>big</code>" in html
    assert "(a.js:10)" in html


def test_all_functions_are_listed():
    many = [{"name": f"f{i}", "line": i, "cyclo": 1, "sloc": 1} for i in range(1, 30)]

    html = page(result("a.js", 10.0, functions=many))

    assert html.count("<li>cyclo") == 29


def test_missing_function_data_is_noted():
    html = page(result("a.js", 10.0, functions=None))

    assert "(per-function data unavailable)" in html
    assert "<details>" not in html


def test_a_file_without_functions_has_no_block():
    html = page(result("a.js", 10.0, functions=[]))

    assert "<details>" not in html
    assert "unavailable" not in html


# --- parse errors, warnings and the jscpd link -------------------------------------


def test_parse_errors_are_listed_with_their_message():
    html = page(parse_errors={"z.js": "bad token", "a.js": "worse"})

    assert "Files that could not be parsed" in html
    assert html.index("a.js") < html.index("z.js")
    assert "<li><code>z.js</code>: bad token</li>" in html


def test_no_parse_section_without_errors():
    assert "could not be parsed" not in page(result("a.js", 1.0))


def test_warnings_are_listed_but_parse_error_ones_are_not_repeated():
    html = page(
        result("a.js", 1.0),
        parse_errors={"z.js": "bad token"},
        warnings=[
            {"tool": "fta", "path": "z.js", "message": "bad token"},
            {"tool": "jscpd", "message": "jscpd exploded"},
            {"tool": "escomplex", "path": "a.js", "message": "no functions"},
        ],
    )

    assert "<li>jscpd: jscpd exploded</li>" in html
    assert "<li>escomplex: a.js: no functions</li>" in html
    assert html.count("bad token") == 1


def test_no_warnings_section_without_warnings():
    assert "<h2>Warnings</h2>" not in page(result("a.js", 1.0))


def test_jscpd_link_is_relative_and_only_when_asked():
    with_link = page(result("a.js", 1.0), jscpd_link=True)
    without = page(result("a.js", 1.0), jscpd_link=False)

    assert '<a href="jscpd-report.html">' in with_link
    assert "not available" not in with_link
    assert "jscpd-report.html" not in without
    assert "Duplication detail is not available for this run." in without


# --- escaping ---------------------------------------------------------------------


def test_every_value_from_the_code_is_escaped():
    function = {"name": EVIL, "line": 1, "cyclo": 2, "sloc": 3}
    html = page(
        result(EVIL, 10.0, functions=[function], assessment=EVIL),
        parse_errors={EVIL + "2": EVIL},
        warnings=[{"tool": "jscpd", "path": EVIL, "message": EVIL}],
        display_path=lambda line: line,
        versions={"fta": EVIL, "jscpd": None, "escomplex": None},
    )

    assert "<script" not in html
    assert "alert(" in html  # only as escaped text
    assert "&lt;script&gt;alert(&quot;x&quot;)&lt;/script&gt; &amp; &#x27;q&#x27;" in html
