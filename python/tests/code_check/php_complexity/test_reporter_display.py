"""Unit tests for code_check.php_complexity.reporter.Reporter (summary, levels and colours)."""

from __future__ import annotations

import pytest

from code_check.palette import Colors, Palette
from code_check.php_complexity.output_parser import FileResult
from code_check.php_complexity.reporter import Reporter
from tests.code_check.php_complexity.reporter_support import (
    _parsed,
    _r,
    _reporter,
)
from tests.code_check.support.streams import FakeTTY, out_lines

# --- summary -----------------------------------------------------------------------


def test_summary_without_skipped(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 10), _r("b.php", 21)))

    assert out_lines(capsys)[-2:] == [
        "Summary: 2 file(s) | 1 OK | 1 WARN | 0 ERROR | 0 CRITICAL",
        "CCN: avg 15.50 | max 21.00",
    ]


def test_summary_only_parse_errors_ccn_is_na(target, capsys):
    _reporter(target).report(_parsed(parse_errors={"a.php": "m"}))

    assert out_lines(capsys)[-2:] == [
        "Summary: 1 file(s) | 0 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 1 skipped (parse error)",
        "CCN: n/a",
    ]


def test_score_line_counts_files_without_data_as_zero():
    rows = [("a", _r("a", 30)), ("b", FileResult("b", 0))]

    assert Reporter.score_line(rows) == "avg 15.00 | max 30.00"


# --- levels ------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("ccn", "label"),
    [
        (19, "✅ OK"),
        (20, "⚠️  WARN"),
        (39, "⚠️  WARN"),
        (40, "🔴 ERROR"),
        (59, "🔴 ERROR"),
        (60, "🟣 CRITICAL"),
        (250, "🟣 CRITICAL"),
    ],
)
def test_level_boundaries_on_the_total_ccn(target, capsys, ccn, label):
    _reporter(target).report(_parsed(_r("a.php", ccn)))

    assert out_lines(capsys)[2].startswith(f"{label:<16} {ccn:>5}")


def test_decimal_threshold(target, capsys):
    _reporter(target, thresholds=(2.5, 40, 60)).report(_parsed(_r("a.php", 2), _r("b.php", 3)))

    assert out_lines(capsys)[-2] == "Summary: 2 file(s) | 1 OK | 1 WARN | 0 ERROR | 0 CRITICAL"


def test_level_ignores_max_npath_and_mi(target, capsys):
    _reporter(target).report(_parsed(_r("a.php", 1, max_ccn=99, max_npath=10**9, min_mi=0.0)))

    assert out_lines(capsys)[2].startswith(f"{'✅ OK':<16}")


# --- colours -----------------------------------------------------------------------


def test_colours_on_a_tty(target, capsys, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)
    palette = Palette(FakeTTY())

    _reporter(target, palette=palette).report(
        _parsed(_r("a.php", 80), parse_errors={"p.php": "m"})
    )

    out = capsys.readouterr().out
    assert f"{Colors.MAGENTA}{Colors.BOLD}{'🟣 CRITICAL':<16}{Colors.RESET}" in out
    assert f"{Colors.GRAY}{'⛔ PARSE':<16}{Colors.RESET}" in out
    assert f"{Colors.GRAY}| 1 skipped (parse error){Colors.RESET}" in out
    assert f"{Colors.BOLD}CCN:{Colors.RESET} avg 80.00 | max 80.00" in out
