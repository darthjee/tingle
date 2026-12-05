"""The --fail-on gate of CheckRubycritic, with Docker mocked."""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.rubycritic.sample_output import FIXTURE_FILES, sample
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


# --- --fail-on gate ----------------------------------------------------------------------


@pytest.mark.parametrize(("fail_on", "expected"), [("warn", 2), ("error", 2), ("critical", 0)])
def test_end_to_end_fail_on(fixture_dir, capsys, docker, fail_on, expected):
    status = run([
        str(fixture_dir), "--image", "img", "--warn", "10", "--error", "50",
        "--critical", "100", "--fail-on", fail_on,
    ])

    assert status == expected


def test_end_to_end_fail_on_uses_hidden_rows(fixture_dir, capsys, docker):
    status = run([
        str(fixture_dir), "--image", "img", "--warn", "10", "--error", "50",
        "--min-level", "critical", "--top", "1", "--fail-on", "error",
    ])

    assert status == 2
    assert "No files at or above CRITICAL." not in capsys.readouterr().out  # PARSE row shown


def test_end_to_end_parse_rows_never_fail_the_gate(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(sample(
        analysed_modules=[],
        parse_errors=[{"path": n, "message": "bad"} for n in FIXTURE_FILES],
        score=None,
    )))

    status = run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 0
    out = capsys.readouterr().out
    assert "Summary: 7 file(s) | 0 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 7 skipped" in out
    assert "Score: n/a (RubyCritic)" in out


def test_end_to_end_dropped_files_count_for_the_gate(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(sample(analysed_modules=[], parse_errors=[])))

    status = run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 2
    assert "Summary: 7 file(s) | 0 OK | 7 WARN" in capsys.readouterr().out
