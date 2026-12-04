"""The `--fail-on` gate of CheckPhpComplexity: which rows count and what the exit code is."""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.php_complexity.sample_output import DETAILED, LINES, entry, output
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.mark.parametrize("details", [None, "0"])
def test_details_do_not_change_the_exit_code(fixture_dir, capsys, docker, details):
    docker.configure(stdout=json.dumps(DETAILED))
    extra = [] if details is None else ["--details", details]

    assert run([str(fixture_dir), "--image", "img", "--warn", "11", "--fail-on", "warn",
                *extra]) == 2
    assert run([str(fixture_dir), "--image", "img", "--fail-on", "warn", *extra]) == 0


@pytest.mark.parametrize(
    ("args", "expected"),
    [
        (["--fail-on", "warn"], 0),
        (["--warn", "11", "--fail-on", "warn"], 2),
        (["--warn", "12", "--fail-on", "warn"], 0),
        (["--error", "11", "--fail-on", "error"], 2),
        (["--critical", "11", "--fail-on", "critical"], 2),
        (["--critical", "11.5", "--fail-on", "critical"], 0),
    ],
)
def test_fail_on(fixture_dir, capsys, docker, args, expected):
    assert run([str(fixture_dir), "--image", "img", *args]) == expected


def test_fail_on_uses_hidden_rows(fixture_dir, capsys, docker):
    status = run([
        str(fixture_dir), "--image", "img", "--warn", "5", "--error", "10",
        "--min-level", "critical", "--top", "1", "--fail-on", "error",
    ])

    assert status == 2


def test_fail_on_uses_the_total_ccn_not_max_or_npath(fixture_dir, capsys, docker):
    data = output([entry("Calculator.php", 5, max_ccn=99, max_npath=10**20, min_mi=0)])
    docker.configure(stdout=json.dumps(data))

    status = run([str(fixture_dir / "Calculator.php"), "--image", "img", "--fail-on", "warn"])

    assert status == 0


def test_parse_rows_never_fail_the_gate(fixture_dir, capsys, docker):
    files = [entry(n, parse_error=True) for n in LINES]
    docker.configure(stdout=json.dumps(output(files)))

    status = run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 0
    out = capsys.readouterr().out
    assert "Summary: 18 file(s) | 0 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 18 skipped" in out
    assert "CCN: n/a" in out


def test_files_without_data_count_for_the_gate(fixture_dir, capsys, docker):
    files = [entry(n) for n in LINES]
    docker.configure(stdout=json.dumps(output(files)))

    status = run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 2
