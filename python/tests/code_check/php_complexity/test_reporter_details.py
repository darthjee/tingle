"""Unit tests for code_check.php_complexity.reporter.Reporter (per-function details)."""

from __future__ import annotations

from code_check.palette import Colors, Palette
from code_check.php_complexity.output_parser import parse
from code_check.php_complexity.reporter import Reporter
from tests.code_check.php_complexity.reporter_support import (
    _fn,
    _parsed,
    _r,
    _reporter,
    _unit,
)
from tests.code_check.php_complexity.sample_output import DETAILED, LINES, dumps
from tests.code_check.support.streams import FakeTTY, out_lines

# The same data with --warn 4 --error 6 --critical 10
# --min-level warn --details 2.
DETAILS_EXAMPLE = """\
Status             CCN    Max    NPath     MI  Lines    Dup  File
──────────────── ─────  ─────  ───────  ─────  ─────  ─────  ──────────────────────────────────────────────────
🟣 CRITICAL          11      7       36     54     22      0  fixture/Calculator.php
                 ccn   7  npath      36  Calculator::grade  (fixture/Calculator.php:22)
                 ccn   3  npath       3  Calculator::sign  (fixture/Calculator.php:12)
🔴 ERROR              6      2        2     78     11      0  fixture/Shapes.php
                 ccn   2  npath       2  Circle::area  (fixture/Shapes.php:28)
                 ccn   1  npath       1  Square::__construct  (fixture/Shapes.php:12)
⚠️  WARN             4      3        4     66     12      0  fixture/helpers.php
                 ccn   3  npath       4  clamp  (fixture/helpers.php:3)
                 ccn   1  npath       1  greet  (fixture/helpers.php:14)
⛔ PARSE              -      -        -      -      -      -  fixture/attr_anon.php
⛔ PARSE              -      -        -      -      -      -  fixture/broken.php
⛔ PARSE              -      -        -      -      -      -  fixture/lenient.php

──────────────────────────────────────────────────────────────────────────────
Summary: 18 file(s) | 12 OK | 1 WARN | 1 ERROR | 1 CRITICAL | 3 skipped (parse error)
CCN: avg 2.80 | max 11.00
"""


UNAVAILABLE = f"{'':<16} (per-function data unavailable)"


# --- details -----------------------------------------------------------------------


def test_details_spec_example(target, capsys):
    _reporter(target, thresholds=(4, 6, 10)).report(
        parse(dumps(DETAILED), LINES), min_level="warn", details=2
    )

    assert capsys.readouterr().out == DETAILS_EXAMPLE


def test_details_none_prints_no_function_lines(target, capsys):
    _reporter(target, thresholds=(4, 6, 10)).report(parse(dumps(DETAILED), LINES), min_level="warn")

    assert "ccn " not in capsys.readouterr().out


def test_details_zero_lists_every_unit_of_shapes(target, capsys):
    _reporter(target, thresholds=(4, 6, 10)).report(
        parse(dumps(DETAILED), LINES), min_level="error", details=0
    )

    out = out_lines(capsys)
    start = out.index(next(o for o in out if o.endswith("fixture/Shapes.php")))
    assert out[start + 1:start + 6] == [
        _unit("Circle::area", "fixture/Shapes.php", 28, 2, 2),
        _unit("Square::__construct", "fixture/Shapes.php", 12, 1),
        _unit("Square::area", "fixture/Shapes.php", 16, 1),
        _unit("Circle::__construct", "fixture/Shapes.php", 24, 1),
        _unit("Describes::describe", "fixture/Shapes.php", 36, 1),
    ]
    assert out[start + 6].startswith("⛔ PARSE")


def test_details_default_five(target, capsys):
    functions = [_fn(f"f{i}", i, 10 - i) for i in range(1, 8)]

    _reporter(target).report(_parsed(_r("a.php", 49, functions=functions)), details=5)

    out = out_lines(capsys)
    assert out[3:8] == [_unit(f"f{i}", "fixture/a.php", i, 10 - i) for i in range(1, 6)]
    assert out[8] == ""


def test_details_n_keeps_the_first_n(target, capsys):
    functions = [_fn("a", 1, 1), _fn("b", 2, 5), _fn("c", 3, 3)]

    _reporter(target).report(_parsed(_r("a.php", 9, functions=functions)), details=1)

    out = out_lines(capsys)
    assert out[3] == _unit("b", "fixture/a.php", 2, 5)
    assert out[4] == ""


def test_details_larger_than_the_list_keeps_all(target, capsys):
    functions = [_fn("a", 1, 1), _fn("b", 2, 5)]

    _reporter(target).report(_parsed(_r("a.php", 6, functions=functions)), details=9)

    assert out_lines(capsys)[3:5] == [
        _unit("b", "fixture/a.php", 2, 5), _unit("a", "fixture/a.php", 1, 1),
    ]


def test_select_functions_sorts_by_ccn_then_line_then_name():
    functions = [
        _fn("zeta", 10, 2), _fn("alpha", 10, 2), _fn("beta", 3, 2), _fn("top", 50, 9),
        _fn("low", 1, 1),
    ]

    names = [f["name"] for f in Reporter.select_functions(functions, 0)]

    assert names == ["top", "beta", "alpha", "zeta", "low"]


def test_select_functions_keeps_n_or_all():
    functions = [_fn("a", 1, 3), _fn("b", 2, 2), _fn("c", 3, 1)]

    assert [f["name"] for f in Reporter.select_functions(functions, 2)] == ["a", "b"]
    assert [f["name"] for f in Reporter.select_functions(functions, 0)] == ["a", "b", "c"]
    assert Reporter.select_functions([], 3) == []


def test_select_functions_does_not_mutate_the_input():
    functions = [_fn("a", 1, 1), _fn("b", 2, 5)]

    Reporter.select_functions(functions, 1)

    assert [f["name"] for f in functions] == ["a", "b"]


def test_details_only_under_rows_kept_by_top(target, capsys):
    _reporter(target).report(
        _parsed(
            _r("a.php", 9, functions=[_fn("fa", 1, 9)]),
            _r("b.php", 5, functions=[_fn("fb", 1, 5)]),
        ),
        top=1,
        details=0,
    )

    out = "\n".join(out_lines(capsys))
    assert "fa  (fixture/a.php:1)" in out
    assert "fb" not in out


def test_details_only_under_rows_kept_by_min_level(target, capsys):
    _reporter(target, thresholds=(4, 6, 10)).report(
        _parsed(
            _r("a.php", 9, functions=[_fn("fa", 1, 9)]),
            _r("b.php", 1, functions=[_fn("fb", 1, 1)]),
            _r("c.php", 2, functions=None),
        ),
        min_level="warn",
        details=0,
    )

    out = "\n".join(out_lines(capsys))
    assert "fa  (fixture/a.php:1)" in out
    assert "fb" not in out
    assert "unavailable" not in out


def test_details_never_under_parse_rows(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.php", 1, functions=[]), parse_errors={"p.php": "m"}), details=0
    )

    out = out_lines(capsys)
    assert out[2].endswith("fixture/a.php")
    assert out[3].startswith("⛔ PARSE")
    assert out[4] == ""


def test_details_null_functions_prints_the_unavailable_note(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1, functions=None)), details=5)

    out = out_lines(capsys)
    assert out[3] == UNAVAILABLE
    assert out[4] == ""


def test_details_empty_functions_prints_nothing(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1, functions=[])), details=5)

    out = out_lines(capsys)
    assert out[2].endswith("fixture/a.php")
    assert out[3] == ""


def test_details_unavailable_row_keeps_its_level(target, capsys):
    _reporter(target, thresholds=(4, 6, 10)).report(
        _parsed(_r("a.php", 7, functions=None)), details=0
    )

    out = out_lines(capsys)
    assert out[2].startswith(f"{'🔴 ERROR':<16}")
    assert out[3] == UNAVAILABLE


def test_details_large_npath_is_printed_in_full(target, capsys):
    npath = 2**53 + 1

    _reporter(target).report(
        _parsed(_r("a.php", 9, functions=[_fn("big", 4, 9, npath), _fn("mid", 8, 1, 12345678)])),
        details=0,
    )

    out = out_lines(capsys)
    assert out[3] == f"{'':<16} ccn   9  npath {npath}  big  (fixture/a.php:4)"
    assert out[4] == f"{'':<16} ccn   1  npath 12345678  mid  (fixture/a.php:8)"


def test_details_large_ccn_is_printed_in_full(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.php", 1234, functions=[_fn("huge", 1, 1234)])), details=0
    )

    assert out_lines(capsys)[3] == f"{'':<16} ccn 1234  npath       1  huge  (fixture/a.php:1)"


def test_details_single_file_uses_the_file_name(tmp_path, capsys):
    file = tmp_path / "one.php"
    file.write_text("<?php\n")

    _reporter(file, root=tmp_path).report(
        _parsed(_r("one.php", 2, functions=[_fn("f", 3, 2)])), details=0
    )

    assert out_lines(capsys)[3] == _unit("f", "one.php", 3, 2)


def test_details_lines_are_dim_on_a_tty(target, capsys, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    palette = Palette(FakeTTY())

    _reporter(target, palette=palette).report(
        _parsed(_r("a.php", 2, functions=[_fn("f", 3, 2)]), _r("b.php", 1, functions=None)),
        details=0,
    )

    out = capsys.readouterr().out
    assert f"{Colors.DIM}{_unit('f', 'fixture/a.php', 3, 2)}{Colors.RESET}" in out
    assert f"{Colors.DIM}{UNAVAILABLE}{Colors.RESET}" in out


def test_details_do_not_change_the_summary(target, capsys):
    parsed = parse(dumps(DETAILED), LINES)
    _reporter(target, thresholds=(4, 6, 10)).report(parsed, details=0)
    with_details = out_lines(capsys)[-3:]

    _reporter(target, thresholds=(4, 6, 10)).report(parsed)

    assert out_lines(capsys)[-3:] == with_details
