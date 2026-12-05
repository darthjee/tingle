"""Run-flow and header tests for code_check.docker_check.executor.DockerCheck (fake check)."""

from __future__ import annotations

from functools import partial
from types import SimpleNamespace

import pytest

from code_check.docker_check.selection import Selection
from code_check.file_size.file_analyzer import FileAnalyzer
from tests.code_check.docker_check.fake_check import FakeCheck, resolved_options
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("reset_fake")

run = partial(run_exit_code, executor=FakeCheck)

# --- run: help and parse -----------------------------------------------------------


def test_no_args_prints_help_and_exits_zero(capsys):
    assert run([]) == 0
    assert capsys.readouterr().out.startswith("usage: tingle code_check fake ")


def test_argparse_error_exits_one(tmp_path, capsys):
    assert run([str(tmp_path), "--warn", "x"]) == 1
    assert "usage: tingle code_check fake" in capsys.readouterr().err


def test_help_exits_zero(capsys):
    assert run(["--help"]) == 0


# --- run: full flow ----------------------------------------------------------------


def test_success_returns_without_exit(tmp_path, capsys):
    FakeCheck().run([str(tmp_path)])

    out = capsys.readouterr().out
    assert f"Analyzing: {tmp_path.resolve()}" in out
    assert "Thresholds: warn=10 | error=20 | critical=40" in out
    assert "Image: fake:1" in out


def test_no_files_prints_message_and_exits_zero(tmp_path, capsys):
    FakeCheck.lines = []

    assert run([str(tmp_path)]) == 0
    assert "No fake files found for analysis." in capsys.readouterr().out


def test_skipped_names_are_warned(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        FakeCheck,
        "_select_files",
        classmethod(lambda cls, target, root, **kw: Selection(root, ["a.js"], ["skip me"])),
    )

    FakeCheck().run([str(tmp_path)])

    assert "Warning: skip me" in capsys.readouterr().err


@pytest.mark.parametrize(
    ("score", "fail_on", "status"),
    [(5, "warn", None), (10, "warn", 2), (25, "error", 2), (25, "critical", None)],
)
def test_fail_on_gate_uses_gate_value(tmp_path, score, fail_on, status):
    FakeCheck.scores = [1, score]

    if status is None:
        FakeCheck().run([str(tmp_path), "--fail-on", fail_on])
    else:
        assert run([str(tmp_path), "--fail-on", fail_on]) == status


def test_gate_without_fail_on_never_fails():
    analyzer = FileAnalyzer(1, 2, 3)

    assert FakeCheck._gate_failed(analyzer, [SimpleNamespace(score=99)], None) is False


def test_error_class_prints_error_and_exits_one(tmp_path, capsys):
    assert run([str(tmp_path / "missing")]) == 1
    assert capsys.readouterr().err == f"Error: path not found: {(tmp_path / 'missing')}\n"


def test_validation_error_exits_one(tmp_path, capsys):
    assert run([str(tmp_path), "--warn", "-1"]) == 1
    assert capsys.readouterr().err == "Error: --warn must be a number >= 0\n"


# --- header ------------------------------------------------------------------------


def test_print_header_without_config(tmp_path, capsys):
    out = SimpleNamespace(CYAN="", BOLD="", RESET="", DIM="")

    FakeCheck._print_header(out, tmp_path, resolved_options(warn=1.5), "img:1")

    assert capsys.readouterr().out == (
        f"Analyzing: {tmp_path}\n"
        "Thresholds: warn=1.5 | error=2 | critical=3\n"
        "Image: img:1\n"
        "\n"
    )
