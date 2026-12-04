"""The `--fail-on` gate of CheckJsComplexity: which rows count and what the exit code is."""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.js_complexity.sample_output import FIXTURE_FILES, entry, output
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


@pytest.mark.parametrize(("fail_on", "expected"), [("warn", 2), ("error", 2), ("critical", 0)])
def test_fail_on(fixture_dir, capsys, docker, fail_on, expected):
    assert run([str(fixture_dir), "--image", "img", "--fail-on", fail_on]) == expected


def test_fail_on_uses_hidden_rows(fixture_dir, capsys, docker):
    status = run([
        str(fixture_dir), "--image", "img", "--min-level", "critical", "--fail-on", "error",
    ])

    assert status == 2


def test_fail_on_uses_the_rounded_score(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(output([entry("complex.ts", 59.96)])))

    status = run([str(fixture_dir / "complex.ts"), "--image", "img", "--fail-on", "error"])

    assert status == 2
    assert "🔴 ERROR           60.0" in capsys.readouterr().out


def test_parse_rows_never_fail_the_gate(fixture_dir, capsys, docker):
    files = [entry(n, parse_error=True) for n in sorted(FIXTURE_FILES)]
    docker.configure(stdout=json.dumps(output(files)))

    status = run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 0
    out = capsys.readouterr().out
    assert "Summary: 6 file(s) | 0 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 6 skipped" in out
    assert "FTA score: n/a" in out


def test_dropped_files_count_for_the_gate(fixture_dir, capsys, docker):
    files = [entry(n) for n in sorted(FIXTURE_FILES)]
    docker.configure(stdout=json.dumps(output(files)))

    status = run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 2
