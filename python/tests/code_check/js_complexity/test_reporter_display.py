"""Unit tests for code_check.js_complexity.reporter.Reporter (summary, levels and colours)."""

from __future__ import annotations

import pytest

from code_check.js_complexity.output_parser import FileResult
from code_check.js_complexity.reporter import Reporter
from code_check.palette import Colors, Palette
from tests.code_check.js_complexity.reporter_support import (
    _parsed,
    _r,
    _reporter,
)
from tests.code_check.support.streams import FakeTTY, out_lines

# --- summary -----------------------------------------------------------------------


def test_summary_without_skipped(target, capsys):
    _reporter(target).report(_parsed(_r("a.js", 10.0), _r("b.js", 20.0)))

    assert out_lines(capsys)[-2:] == [
        "Summary: 2 file(s) | 2 OK | 0 WARN | 0 ERROR | 0 CRITICAL",
        "FTA score: avg 15.00 | max 20.00",
    ]


def test_summary_only_parse_errors_score_is_na(target, capsys):
    _reporter(target).report(_parsed(parse_errors={"a.js": "m"}))

    assert out_lines(capsys)[-2:] == [
        "Summary: 1 file(s) | 0 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 1 skipped (parse error)",
        "FTA score: n/a",
    ]


def test_score_line_counts_dropped_files_as_zero():
    rows = [("a", _r("a", 30.0)), ("b", FileResult("b", 0.0))]

    assert Reporter.score_line(rows) == "avg 15.00 | max 30.00"


def test_score_above_100_is_critical(target, capsys):
    _reporter(target).report(_parsed(_r("big.js", 180.4)))

    out = out_lines(capsys)
    assert out[2].startswith(f"{'🟣 CRITICAL':<16} 180.4")
    assert out[-1] == "FTA score: avg 180.40 | max 180.40"


# --- levels ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("score", "label"),
    [
        (49.9, "✅ OK"),
        (50.0, "⚠️  WARN"),
        (59.9, "⚠️  WARN"),
        (60.0, "🔴 ERROR"),
        (74.9, "🔴 ERROR"),
        (75.0, "🟣 CRITICAL"),
    ],
)
def test_level_boundaries_on_the_rounded_score(target, capsys, score, label):
    _reporter(target).report(_parsed(_r("a.js", score)))

    assert out_lines(capsys)[2].startswith(f"{label:<16} {score:>5.1f}")


def test_float_thresholds(target, capsys):
    _reporter(target, thresholds=(10.5, 20.25, 30.75)).report(
        _parsed(_r("a.js", 10.5), _r("b.js", 20.2), _r("c.js", 30.8))
    )

    assert out_lines(capsys)[-2] == "Summary: 3 file(s) | 0 OK | 2 WARN | 0 ERROR | 1 CRITICAL"


# --- colours -----------------------------------------------------------------------


def test_colours_on_a_tty(target, capsys, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    palette = Palette(FakeTTY())

    _reporter(target, palette=palette).report(
        _parsed(_r("a.js", 80.0), parse_errors={"p.js": "m"})
    )

    out = capsys.readouterr().out
    assert f"{Colors.MAGENTA}{Colors.BOLD}{'🟣 CRITICAL':<16}{Colors.RESET}" in out
    assert f"{Colors.GRAY}{'⛔ PARSE':<16}{Colors.RESET}" in out
    assert f"{Colors.GRAY}| 1 skipped (parse error){Colors.RESET}" in out
    assert f"{Colors.BOLD}FTA score:{Colors.RESET} avg 80.00 | max 80.00" in out
