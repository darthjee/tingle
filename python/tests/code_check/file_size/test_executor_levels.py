"""Threshold and --fail-on gate tests for code_check.file_size.executor.CheckFileSize."""

from __future__ import annotations

import pytest

from code_check.file_size.executor import CheckFileSize
from code_check.file_size.file_analyzer import FileAnalyzer
from tests.code_check.file_size.projects import THRESHOLDS


def _project(tmp_path, *line_counts):
    target = tmp_path / "project"
    target.mkdir()
    for i, count in enumerate(line_counts):
        (target / f"f{i}.py").write_text("1\n" * count)
    return target


@pytest.mark.parametrize(
    "level, lines",
    [("warn", 3), ("error", 5), ("critical", 10)],
)
def test_run_fail_on_exits_two_when_level_reached(tmp_path, capsys, level, lines):
    target = _project(tmp_path, 1, lines)

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run(
            [str(target), "--warn", "3", "--error", "5", "--critical", "10", "--fail-on", level]
        )

    assert exc_info.value.code == 2
    out = capsys.readouterr().out
    assert "Summary:" in out
    assert "Total:" in out


@pytest.mark.parametrize(
    "level, lines",
    [("warn", 2), ("error", 4), ("critical", 9)],
)
def test_run_fail_on_passes_below_level(tmp_path, capsys, level, lines):
    target = _project(tmp_path, 1, lines)

    CheckFileSize().run(
        [str(target), "--warn", "3", "--error", "5", "--critical", "10", "--fail-on", level]
    )

    assert "Summary:" in capsys.readouterr().out


def test_run_fail_on_still_fails_when_offender_hidden_by_top(tmp_path, capsys):
    target = tmp_path / "project"
    target.mkdir()
    (target / "shown.py").write_text("1\n" * 30)
    (target / "hidden.py").write_text("1\n" * 28)

    # --top 1 hides hidden.py, which also breaches the gate; the report is
    # still printed in full before exiting 2.
    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run(
            [str(target), "--warn", "25", "--error", "100", "--critical", "200",
             "--top", "1", "--fail-on", "warn"]
        )

    assert exc_info.value.code == 2
    out = capsys.readouterr().out
    assert "shown.py" in out
    assert "hidden.py" not in out
    # --top only cuts the displayed rows; the summary counts every file.
    assert "2 file(s)" in out


def test_run_without_fail_on_never_exits_non_zero(tmp_path, capsys):
    target = _project(tmp_path, 50)

    CheckFileSize().run([str(target), "--warn", "3", "--error", "5", "--critical", "10"])

    assert "1 CRITICAL" in capsys.readouterr().out


def test_run_fail_on_with_no_files_exits_zero(tmp_path, capsys):
    empty_dir = tmp_path / "empty"
    empty_dir.mkdir()

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(empty_dir), "--fail-on", "warn"])

    assert exc_info.value.code == 0
    assert "No files found for analysis." in capsys.readouterr().out


def test_analyze_sorts_descending_and_drops_unreadable(monkeypatch):
    counts = {"a": 5, "b": -1, "c": 20, "d": 0}
    analyzer = FileAnalyzer(300, 500, 1000)
    monkeypatch.setattr(analyzer, "count_lines", lambda f: counts[f])

    results = CheckFileSize._analyze(analyzer, ["a", "b", "c", "d"])

    assert results == [("c", 20), ("a", 5), ("d", 0)]


@pytest.mark.parametrize(
    ("fail_on", "lines", "expected"),
    [
        (None, 5000, False),
        ("error", 499, False),
        ("error", 500, True),
        ("error", 501, True),
    ],
)
def test_gate_failed(fail_on, lines, expected):
    analyzer = FileAnalyzer(300, 500, 1000)
    results = [("small.py", 1), ("big.py", lines)]

    assert CheckFileSize._gate_failed(analyzer, results, fail_on) is expected


def test_gate_failed_with_no_results_is_false():
    analyzer = FileAnalyzer(300, 500, 1000)

    assert CheckFileSize._gate_failed(analyzer, [], "warn") is False


def test_run_min_level_does_not_affect_fail_on_gate(tmp_path, capsys):
    target = tmp_path / "project"
    target.mkdir()
    (target / "warn.py").write_text("1\n" * 30)

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run(
            [str(target), *THRESHOLDS, "--min-level", "critical", "--fail-on", "warn"]
        )

    assert exc_info.value.code == 2
    out = capsys.readouterr().out
    assert "No files at or above CRITICAL." in out
    assert "1 WARN" in out
