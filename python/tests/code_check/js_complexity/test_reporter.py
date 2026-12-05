"""Unit tests for code_check.js_complexity.reporter.Reporter (table and filters)."""

from __future__ import annotations

import pytest

from code_check.js_complexity.output_parser import FileResult
from code_check.js_complexity.reporter import Reporter
from tests.code_check.js_complexity.reporter_support import (
    _parsed,
    _r,
    _reporter,
)
from tests.code_check.support.streams import out_lines

HEADER = (
    f"{'Status':<16} {'FTA':>5}  {'Cyclo':>5}  {'Lines':>5}  {'Dup':>5}  {'Assessment':<17}  File"
)


SEPARATOR = f"{'─' * 16} {'─' * 5}  {'─' * 5}  {'─' * 5}  {'─' * 5}  {'─' * 17}  {'─' * 50}"


RULE = "─" * 78


# Full report for the smoke-test fixture set (docs/agents/tingle-js-complexity-image.md,
# "Smoke test"; rendered in docs/guides/code_check/js_complexity.md, "Reading the output").
FULL_EXAMPLE = """\
Status             FTA  Cyclo  Lines    Dup  Assessment         File
──────────────── ─────  ─────  ─────  ─────  ─────────────────  ──────────────────────────────────────────────────
🔴 ERROR           71.3    136    245      0  Needs improvement  fixture/complex.ts
✅ OK              37.4      3     18      0  OK                 fixture/component.tsx
✅ OK              35.1      9     23     22  OK                 fixture/dup_b.js
✅ OK              35.0      9     23     22  OK                 fixture/dup_a.js
✅ OK              31.0      3     11      0  OK                 fixture/widget.jsx
✅ OK               7.7      1      6      0  OK                 fixture/simple.js
✅ OK               7.3      2      6      0  OK                 fixture/bom.ts
✅ OK               7.3      2      6      0  OK                 fixture/crlf.js
✅ OK               7.3      2      6      0  OK                 fixture/ext/UPPER.JS
✅ OK               7.3      2      6      0  OK                 fixture/ext/a.mjs
✅ OK               7.3      2      6      0  OK                 fixture/ext/b.cjs
✅ OK               7.3      2      6      0  OK                 fixture/ext/c.mts
✅ OK               7.3      2      6      0  OK                 fixture/ext/d.cts
✅ OK               6.2      5      1      0  OK                 fixture/bundle.min.js
✅ OK               3.5      1      1      0  OK                 fixture/short.js
✅ OK               0.0      -      -      0  -                  fixture/empty.js
⛔ PARSE              -      -      -      -  -                  fixture/broken.js
⛔ PARSE              -      -      -      -  -                  fixture/latin1.js

──────────────────────────────────────────────────────────────────────────────
Summary: 18 file(s) | 15 OK | 0 WARN | 1 ERROR | 0 CRITICAL | 2 skipped (parse error)
FTA score: avg 17.39 | max 71.30
"""


def _example():
    results = [
        _r("complex.ts", 71.3, 136, 245, "Needs improvement", dup=0),
        _r("component.tsx", 37.4, 3, 18, dup=0),
        _r("dup_a.js", 35.0, 9, 23, dup=22),
        _r("dup_b.js", 35.1, 9, 23, dup=22),
        _r("widget.jsx", 31.0, 3, 11, dup=0),
        _r("simple.js", 7.7, 1, 6, dup=0),
        _r("ext/d.cts", 7.3, dup=0),
        _r("ext/c.mts", 7.3, dup=0),
        _r("crlf.js", 7.3, dup=0),
        _r("ext/UPPER.JS", 7.3, dup=0),
        _r("bom.ts", 7.3, dup=0),
        _r("ext/a.mjs", 7.3, dup=0),
        _r("ext/b.cjs", 7.3, dup=0),
        _r("bundle.min.js", 6.2, 5, 1, dup=0),
        _r("short.js", 3.5, 1, 1, dup=0),
        FileResult("empty.js", 0.0, duplication={"lines": 0}),
    ]
    return _parsed(
        *results, parse_errors={"latin1.js": "not UTF-8", "broken.js": "syntax"}
    )


# --- table -------------------------------------------------------------------------


def test_full_example_layout(target, capsys):
    _reporter(target).report(_example())

    assert capsys.readouterr().out == FULL_EXAMPLE


def test_header_and_separator(target, capsys):
    _reporter(target).report(_parsed(_r("a.js", 1.0)))

    assert out_lines(capsys)[:2] == [HEADER, SEPARATOR]


def test_sort_by_score_then_line(target, capsys):
    _reporter(target).report(
        _parsed(_r("b.js", 10.0), _r("c.js", 20.0), _r("a.js", 10.0), _r("d.js", 0.0))
    )

    files = [line.split()[-1] for line in out_lines(capsys)[2:6]]
    assert files == ["fixture/c.js", "fixture/a.js", "fixture/b.js", "fixture/d.js"]


def test_sort_rows_is_static():
    rows = Reporter.sort_rows({"b": _r("b", 1.0), "a": _r("a", 1.0), "c": _r("c", 2.0)})

    assert [line for line, _ in rows] == ["c", "a", "b"]


def test_single_file_shows_the_file_name(tmp_path, capsys):
    file = tmp_path / "app.ts"
    file.write_text("x")

    _reporter(file, root=tmp_path).report(_parsed(_r("app.ts", 1.0)))

    assert out_lines(capsys)[2].endswith("  app.ts")


def test_display_path_for_a_directory_is_relative_to_its_parent(target):
    assert _reporter(target).display_path("src/a.js") == "fixture/src/a.js"


def test_dropped_file_row(target, capsys):
    _reporter(target).report(_parsed(FileResult("empty.js", 0.0)))

    assert out_lines(capsys)[2] == (
        f"{'✅ OK':<16} {'0.0':>5}  {'-':>5}  {'-':>5}  {'-':>5}  {'-':<17}  fixture/empty.js"
    )


@pytest.mark.parametrize(("dup", "shown"), [(22, "22"), (0, "0"), (None, "-")])
def test_dup_column(target, capsys, dup, shown):
    _reporter(target).report(_parsed(_r("a.js", 7.7, 1, 6, dup=dup)))

    assert out_lines(capsys)[2] == (
        f"{'✅ OK':<16} {'7.7':>5}  {'1':>5}  {'6':>5}  {shown:>5}  {'OK':<17}  fixture/a.js"
    )


def test_dup_does_not_change_the_level_or_the_summary(target, capsys):
    _reporter(target).report(_parsed(_r("a.js", 1.0, dup=500), _r("b.js", 3.0)))

    out = out_lines(capsys)
    assert out[2].startswith(f"{'✅ OK':<16}")
    assert out[-2:] == [
        "Summary: 2 file(s) | 2 OK | 0 WARN | 0 ERROR | 0 CRITICAL",
        "FTA score: avg 2.00 | max 3.00",
    ]


def test_parse_rows_are_sorted_below_level_rows(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.js", 1.0), parse_errors={"z.js": "m", "b.js": "m"})
    )

    out = out_lines(capsys)
    assert out[2].endswith("fixture/a.js")
    assert out[3] == (
        f"{'⛔ PARSE':<16} {'-':>5}  {'-':>5}  {'-':>5}  {'-':>5}  {'-':<17}  fixture/b.js"
    )
    assert out[4].endswith("fixture/z.js")


# --- filters -----------------------------------------------------------------------


def test_top_keeps_first_n_level_rows_and_all_parse_rows(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.js", 70.0), _r("b.js", 55.0), _r("c.js", 1.0), parse_errors={"p.js": "m"}),
        top=1,
    )

    out = out_lines(capsys)
    assert out[2].endswith("fixture/a.js")
    assert out[3].endswith("fixture/p.js")
    assert out[4] == ""
    assert "Summary: 4 file(s) | 1 OK | 1 WARN | 1 ERROR | 0 CRITICAL" in out[6]


def test_min_level_then_top(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.js", 80.0), _r("b.js", 65.0), _r("c.js", 55.0), _r("d.js", 1.0)),
        min_level="warn",
        top=2,
    )

    out = out_lines(capsys)
    assert [line.split()[-1] for line in out[2:4]] == ["fixture/a.js", "fixture/b.js"]
    assert out[4] == ""


def test_no_rows_left_prints_note_and_summary(target, capsys):
    _reporter(target).report(_parsed(_r("a.js", 1.0)), min_level="error")

    out = out_lines(capsys)
    assert out[0] == "No files at or above ERROR."
    assert out[1:] == [
        "",
        RULE,
        "Summary: 1 file(s) | 1 OK | 0 WARN | 0 ERROR | 0 CRITICAL",
        "FTA score: avg 1.00 | max 1.00",
    ]


def test_parse_rows_prevent_the_note(target, capsys):
    _reporter(target).report(
        _parsed(_r("a.js", 1.0), parse_errors={"p.js": "m"}), min_level="critical"
    )

    out = out_lines(capsys)
    assert out[:2] == [HEADER, SEPARATOR]
    assert out[2].endswith("fixture/p.js")
