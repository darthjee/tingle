"""Unit tests for code_check.php_complexity.reporter.Reporter (table and filters)."""

from __future__ import annotations

import pytest

from code_check.php_complexity.output_parser import FileResult, parse
from code_check.php_complexity.reporter import Reporter
from tests.code_check.php_complexity.reporter_support import (
    _fn,
    _parsed,
    _r,
    _reporter,
    _unit,
)
from tests.code_check.php_complexity.sample_output import LINES, dumps
from tests.code_check.support.streams import out_lines

HEADER = (
    f"{'Status':<16} {'CCN':>5}  {'Max':>5}  {'NPath':>7}  {'MI':>5}  {'Lines':>5}  {'Dup':>5}  File"
)


SEPARATOR = (
    f"{'─' * 16} {'─' * 5}  {'─' * 5}  {'─' * 7}  {'─' * 5}  {'─' * 5}  {'─' * 5}  {'─' * 50}"
)


RULE = "─" * 78


# Full report for the smoke-test fixture set (docs/guides/code_check/php_complexity.md,
# "Examples" and "Duplicated lines"), table and summary.
FULL_EXAMPLE = """\
Status             CCN    Max    NPath     MI  Lines    Dup  File
──────────────── ─────  ─────  ───────  ─────  ─────  ─────  ──────────────────────────────────────────────────
✅ OK                11      7       36     54     22      0  fixture/Calculator.php
✅ OK                 6      2        2     78     11      0  fixture/Shapes.php
✅ OK                 4      3        4     66     12      0  fixture/helpers.php
✅ OK                 3      3        4     58      9     13  fixture/dup_a.php
✅ OK                 3      3        4     58      9     13  fixture/dup_b.php
✅ OK                 2      2        4     66      6      0  fixture/Anon.php
✅ OK                 2      2        2     80      2      0  fixture/CVS/legacy.php
✅ OK                 2      1        1     79     11      0  fixture/Modern.php
✅ OK                 2      2        2     78      2      0  fixture/UPPER.PHP
✅ OK                 2      2        2     80      2      0  fixture/bom.php
✅ OK                 2      2        2     80      2      0  fixture/crlf.php
✅ OK                 2      2        2     90      4      0  fixture/page.php
✅ OK                 1      1        1     83      2      0  fixture/latin1.php
✅ OK                 0      -        -      -      -      0  fixture/bootstrap.php
✅ OK                 0      -        -      -      -      0  fixture/empty.php
⛔ PARSE              -      -        -      -      -      -  fixture/attr_anon.php
⛔ PARSE              -      -        -      -      -      -  fixture/broken.php
⛔ PARSE              -      -        -      -      -      -  fixture/lenient.php

──────────────────────────────────────────────────────────────────────────────
Summary: 18 file(s) | 15 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 3 skipped (parse error)
CCN: avg 2.80 | max 11.00
"""


# The same data with --warn 4 --error 6 --critical 10 --min-level warn.
FILTERED_EXAMPLE = """\
Status             CCN    Max    NPath     MI  Lines    Dup  File
──────────────── ─────  ─────  ───────  ─────  ─────  ─────  ──────────────────────────────────────────────────
🟣 CRITICAL          11      7       36     54     22      0  fixture/Calculator.php
🔴 ERROR              6      2        2     78     11      0  fixture/Shapes.php
⚠️  WARN             4      3        4     66     12      0  fixture/helpers.php
⛔ PARSE              -      -        -      -      -      -  fixture/attr_anon.php
⛔ PARSE              -      -        -      -      -      -  fixture/broken.php
⛔ PARSE              -      -        -      -      -      -  fixture/lenient.php

──────────────────────────────────────────────────────────────────────────────
Summary: 18 file(s) | 12 OK | 1 WARN | 1 ERROR | 1 CRITICAL | 3 skipped (parse error)
CCN: avg 2.80 | max 11.00
"""


# --- table -------------------------------------------------------------------------


def test_full_example_layout(target, capsys):
    _reporter(target).report(parse(dumps(), LINES))

    assert capsys.readouterr().out == FULL_EXAMPLE


def test_full_example_with_low_thresholds_and_min_level(target, capsys):
    _reporter(target, thresholds=(4, 6, 10)).report(parse(dumps(), LINES), min_level="warn")

    assert capsys.readouterr().out == FILTERED_EXAMPLE


def test_header_and_separator(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1)))

    assert out_lines(capsys)[:2] == [HEADER, SEPARATOR]


def test_sort_by_ccn_then_line(target, capsys):
    _reporter(target).report(
        _parsed(_r("b.php", 10), _r("c.php", 20), _r("a.php", 10), _r("d.php", 0))
    )

    files = [line.split()[-1] for line in out_lines(capsys)[2:6]]
    assert files == ["fixture/c.php", "fixture/a.php", "fixture/b.php", "fixture/d.php"]


def test_sort_rows_is_static():
    rows = Reporter.sort_rows({"b": _r("b", 1), "a": _r("a", 1), "c": _r("c", 2)})

    assert [line for line, _ in rows] == ["c", "a", "b"]


def test_single_file_shows_the_file_name(tmp_path, capsys):
    file = tmp_path / "app.php"
    file.write_text("x")

    _reporter(file, root=tmp_path).report(_parsed(_r("app.php", 1)))

    assert out_lines(capsys)[2].endswith("  app.php")


def test_display_path_for_a_directory_is_relative_to_its_parent(target):
    assert _reporter(target).display_path("src/a.php") == "fixture/src/a.php"


def test_row_without_pdepend_data(target, capsys):
    _reporter(target).report(_parsed(FileResult("empty.php", 0)))

    assert out_lines(capsys)[2] == (
        f"{'✅ OK':<16} {0:>5}  {'-':>5}  {'-':>7}  {'-':>5}  {'-':>5}  {'-':>5}  "
        "fixture/empty.php"
    )


def test_row_with_null_maxima(target, capsys):
    result = FileResult("Iface.php", 0, None, None, None, 7, True)

    _reporter(target).report(_parsed(result))

    assert out_lines(capsys)[2] == (
        f"{'✅ OK':<16} {0:>5}  {'-':>5}  {'-':>7}  {'-':>5}  {7:>5}  {'-':>5}  "
        "fixture/Iface.php"
    )


@pytest.mark.parametrize(
    ("mi", "shown"), [(79.502485917776, "80"), (79.49, "79"), (53.875, "54"), (100, "100")]
)
def test_mi_is_rounded_to_an_integer(target, capsys, mi, shown):
    _reporter(target).report(_parsed(_r("a.php", 1, min_mi=mi)))

    assert out_lines(capsys)[2].split()[5] == shown


def test_large_npath_is_printed_in_full(target, capsys):
    big = 2**53 + 1

    _reporter(target).report(_parsed(_r("a.php", 1, max_npath=big)))

    assert f"  {big}  " in out_lines(capsys)[2]


def test_parse_rows_are_sorted_below_level_rows(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.php", 1), parse_errors={"z.php": "m", "b.php": "m"})
    )

    out = out_lines(capsys)
    assert out[2].endswith("fixture/a.php")
    assert out[3] == (
        f"{'⛔ PARSE':<16} {'-':>5}  {'-':>5}  {'-':>7}  {'-':>5}  {'-':>5}  {'-':>5}  "
        "fixture/b.php"
    )
    assert out[4].endswith("fixture/z.php")


@pytest.mark.parametrize(
    ("duplication", "shown"), [({"lines": 13}, "13"), ({"lines": 0}, "0"), (None, "-")]
)
def test_dup_column(target, capsys, duplication, shown):
    _reporter(target).report(_parsed(_r("a.php", 1, lloc=7, duplication=duplication)))

    assert out_lines(capsys)[2] == (
        f"{'✅ OK':<16} {1:>5}  {2:>5}  {4:>7}  {66:>5}  {7:>5}  {shown:>5}  fixture/a.php"
    )


def test_dup_large_value_is_printed_in_full(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1, duplication={"lines": 1234567})))

    assert "  1234567  fixture/a.php" in out_lines(capsys)[2]


def test_dup_does_not_change_the_level_or_the_summary(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1, duplication={"lines": 10**6})))

    out = out_lines(capsys)
    assert out[2].startswith(f"{'✅ OK':<16}")
    assert out[-2] == "Summary: 1 file(s) | 1 OK | 0 WARN | 0 ERROR | 0 CRITICAL"


def test_dup_column_with_details(target, capsys):
    functions = [_fn("f", 3, 2)]

    _reporter(target).report(
        _parsed(_r("a.php", 2, functions=functions, duplication={"lines": 5})), details=0
    )

    out = out_lines(capsys)
    assert out[:2] == [HEADER, SEPARATOR]
    assert out[2].endswith(f"{5:>5}  fixture/a.php")
    assert out[3] == _unit("f", "fixture/a.php", 3, 2)


# --- filters -----------------------------------------------------------------------


def test_top_keeps_first_n_level_rows_and_all_parse_rows(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.php", 50), _r("b.php", 25), _r("c.php", 1), parse_errors={"p.php": "m"}),
        top=1,
    )

    out = out_lines(capsys)
    assert out[2].endswith("fixture/a.php")
    assert out[3].endswith("fixture/p.php")
    assert out[4] == ""
    assert "Summary: 4 file(s) | 1 OK | 1 WARN | 1 ERROR | 0 CRITICAL" in out[6]


def test_min_level_then_top(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.php", 70), _r("b.php", 45), _r("c.php", 25), _r("d.php", 1)),
        min_level="warn",
        top=2,
    )

    out = out_lines(capsys)
    assert [line.split()[-1] for line in out[2:4]] == ["fixture/a.php", "fixture/b.php"]
    assert out[4] == ""


def test_no_rows_left_prints_note_and_summary(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1)), min_level="error")

    out = out_lines(capsys)
    assert out[0] == "No files at or above ERROR."
    assert out[1:] == [
        "",
        RULE,
        "Summary: 1 file(s) | 1 OK | 0 WARN | 0 ERROR | 0 CRITICAL",
        "CCN: avg 1.00 | max 1.00",
    ]


def test_parse_rows_prevent_the_note(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.php", 1), parse_errors={"p.php": "m"}), min_level="critical"
    )

    out = out_lines(capsys)
    assert out[:2] == [HEADER, SEPARATOR]
    assert out[2].endswith("fixture/p.php")
