"""End-to-end CheckPhpComplexity runs against a scripted Docker, including Docker failures."""

from __future__ import annotations

import json
import os
from functools import partial

import pytest

from code_check.php_complexity.constants import Constants
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.php_complexity.sample_output import (
    DETAILED,
    FIXTURE_OUTPUT,
    LINES,
    entry,
    output,
)
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


def test_end_to_end_full_example(fixture_dir, capsys, docker, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)

    status = run([str(fixture_dir), "--image", "darthjee/tingle_php_complexity:0.9.0"])

    assert status == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        f"Analyzing: {fixture_dir.resolve()}",
        "Thresholds: warn=20 | error=40 | critical=60",
        "Image: darthjee/tingle_php_complexity:0.9.0",
        "",
        "Status             CCN    Max    NPath     MI  Lines    Dup  File",
        (
            f"{'─' * 16} {'─' * 5}  {'─' * 5}  {'─' * 7}  {'─' * 5}  "
            f"{'─' * 5}  {'─' * 5}  {'─' * 50}"
        ),
        "✅ OK                11      7       36     54     22      0  fixture/Calculator.php",
        "✅ OK                 6      2        2     78     11      0  fixture/Shapes.php",
        "✅ OK                 4      3        4     66     12      0  fixture/helpers.php",
        "✅ OK                 3      3        4     58      9     13  fixture/dup_a.php",
        "✅ OK                 3      3        4     58      9     13  fixture/dup_b.php",
        "✅ OK                 2      2        4     66      6      0  fixture/Anon.php",
        "✅ OK                 2      2        2     80      2      0  fixture/CVS/legacy.php",
        "✅ OK                 2      1        1     79     11      0  fixture/Modern.php",
        "✅ OK                 2      2        2     78      2      0  fixture/UPPER.PHP",
        "✅ OK                 2      2        2     80      2      0  fixture/bom.php",
        "✅ OK                 2      2        2     80      2      0  fixture/crlf.php",
        "✅ OK                 2      2        2     90      4      0  fixture/page.php",
        "✅ OK                 1      1        1     83      2      0  fixture/latin1.php",
        "✅ OK                 0      -        -      -      -      0  fixture/bootstrap.php",
        "✅ OK                 0      -        -      -      -      0  fixture/empty.php",
        "⛔ PARSE              -      -        -      -      -      -  fixture/attr_anon.php",
        "⛔ PARSE              -      -        -      -      -      -  fixture/broken.php",
        "⛔ PARSE              -      -        -      -      -      -  fixture/lenient.php",
        "",
        "─" * 78,
        "Summary: 18 file(s) | 15 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 3 skipped (parse error)",
        "CCN: avg 2.80 | max 11.00",
    ]
    assert captured.err.splitlines() == [
        "Warning: cannot parse fixture/attr_anon.php: Unexpected token: #[, line: 14, col: 20",
        (
            "Warning: cannot parse fixture/broken.php: "
            'syntax error, unexpected token ":", expecting variable on line 10'
        ),
        'Warning: cannot parse fixture/lenient.php: syntax error, unexpected token ";" on line 5',
    ]


def test_end_to_end_docker_calls_and_stdin(fixture_dir, capsys, docker):
    run([str(fixture_dir), "--image", "img:dev"])

    fake = docker.get()
    assert fake.subcommands == ["info", "image", "run"]
    args, kwargs = fake.run_call()
    assert args == [
        "docker", "run", "--rm", "-i", "--pull", "never", "--network", "none",
        "--security-opt", "no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{fixture_dir.resolve()}:/src:ro",
        "-w", "/src",
        "img:dev",
    ]
    assert kwargs["input"] == "".join(f"{n}\n" for n in LINES).encode()


def test_end_to_end_single_file_mounts_parent(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(output([entry("Calculator.php", 45)])))

    status = run([str(fixture_dir / "Calculator.php"), "--image", "img:dev"])

    assert status == 0
    args, kwargs = docker.get().run_call()
    assert f"{fixture_dir.resolve()}:/src:ro" in args
    assert kwargs["input"] == b"Calculator.php\n"
    out = capsys.readouterr().out
    assert "  Calculator.php\n" in out
    assert "Summary: 1 file(s) | 0 OK | 0 WARN | 1 ERROR | 0 CRITICAL\n" in out


def test_end_to_end_default_image_from_version(fixture_dir, capsys, docker, monkeypatch, tmp_path):
    version = tmp_path / "VERSION"
    version.write_text(" 9.8.7\n")
    monkeypatch.setattr(Constants, "VERSION_FILE", version)

    run([str(fixture_dir)])

    assert docker.get().run_call()[0][-1] == "darthjee/tingle_php_complexity:9.8.7"
    assert "Image: darthjee/tingle_php_complexity:9.8.7" in capsys.readouterr().out


def test_end_to_end_decimal_thresholds_in_header(fixture_dir, capsys, docker):
    run([str(fixture_dir), "--image", "img", "--warn", "2.5", "--error", "40.0"])

    assert "Thresholds: warn=2.5 | error=40 | critical=60\n" in capsys.readouterr().out


def test_end_to_end_low_thresholds_and_min_level(fixture_dir, capsys, docker):
    status = run([
        str(fixture_dir), "--image", "img",
        "--warn", "4", "--error", "6", "--critical", "10", "--min-level", "warn",
    ])

    assert status == 0
    out = capsys.readouterr().out.splitlines()
    assert out[6:9] == [
        "🟣 CRITICAL          11      7       36     54     22      0  fixture/Calculator.php",
        "🔴 ERROR              6      2        2     78     11      0  fixture/Shapes.php",
        "⚠️  WARN             4      3        4     66     12      0  fixture/helpers.php",
    ]
    assert out[-2] == (
        "Summary: 18 file(s) | 12 OK | 1 WARN | 1 ERROR | 1 CRITICAL | 3 skipped (parse error)"
    )


def test_end_to_end_details_under_shown_rows(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(DETAILED))

    status = run([
        str(fixture_dir), "--image", "img",
        "--warn", "4", "--error", "6", "--critical", "10", "--min-level", "warn",
        "--details", "2",
    ])

    assert status == 0
    out = capsys.readouterr().out.splitlines()
    pad = " " * 16
    assert out[6:18] == [
        "🟣 CRITICAL          11      7       36     54     22      0  fixture/Calculator.php",
        f"{pad} ccn   7  npath      36  Calculator::grade  (fixture/Calculator.php:22)",
        f"{pad} ccn   3  npath       3  Calculator::sign  (fixture/Calculator.php:12)",
        "🔴 ERROR              6      2        2     78     11      0  fixture/Shapes.php",
        f"{pad} ccn   2  npath       2  Circle::area  (fixture/Shapes.php:28)",
        f"{pad} ccn   1  npath       1  Square::__construct  (fixture/Shapes.php:12)",
        "⚠️  WARN             4      3        4     66     12      0  fixture/helpers.php",
        f"{pad} ccn   3  npath       4  clamp  (fixture/helpers.php:3)",
        f"{pad} ccn   1  npath       1  greet  (fixture/helpers.php:14)",
        "⛔ PARSE              -      -        -      -      -      -  fixture/attr_anon.php",
        "⛔ PARSE              -      -        -      -      -      -  fixture/broken.php",
        "⛔ PARSE              -      -        -      -      -      -  fixture/lenient.php",
    ]


def test_end_to_end_details_alone_means_five(fixture_dir, capsys, docker):
    functions = [
        {"name": f"f{i}", "line": i, "ccn": 1, "npath": 1} for i in range(1, 9)
    ]
    data = output([entry("Calculator.php", 8, functions=functions)])
    docker.configure(stdout=json.dumps(data))

    assert run([str(fixture_dir / "Calculator.php"), "--image", "img", "--details"]) == 0

    out = capsys.readouterr().out
    assert [f"f{i}  (Calculator.php:{i})" in out for i in range(1, 9)] == [True] * 5 + [False] * 3


def test_end_to_end_details_zero_lists_every_unit(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(DETAILED))

    assert run([str(fixture_dir), "--image", "img", "--details", "0"]) == 0

    out = capsys.readouterr().out
    for name in ("Square::__construct", "Square::area", "Circle::__construct",
                 "Circle::area", "Describes::describe"):
        assert f"  {name}  (fixture/Shapes.php:" in out


def test_end_to_end_without_details_prints_no_unit_lines(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(DETAILED))

    assert run([str(fixture_dir), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "Calculator::grade" not in out
    assert "unavailable" not in out


def test_end_to_end_details_with_an_older_image_shows_the_note(fixture_dir, capsys, docker):
    # SAMPLE is what an image older than #351 emits: `functions: null` everywhere.
    status = run([
        str(fixture_dir), "--image", "img:old", "--min-level", "ok", "--top", "1",
        "--details",
    ])

    assert status == 0
    out = capsys.readouterr().out.splitlines()
    assert out[6] == (
        "✅ OK                11      7       36     54     22      0  fixture/Calculator.php"
    )
    assert out[7] == f"{' ' * 16} (per-function data unavailable)"
    assert out[8].startswith("⛔ PARSE")


def test_end_to_end_pulls_missing_image(fixture_dir, capsys, docker):
    fake = docker.configure(stdout=json.dumps(FIXTURE_OUTPUT), inspect=1)

    assert run([str(fixture_dir), "--image", "img"]) == 0

    assert fake.subcommands == ["info", "image", "pull", "run"]
    assert "Pulling img ..." in capsys.readouterr().err


def test_warning_order(tmp_path, capsys, docker):
    names = ("a.php", "b.php", "c.php", "d.php")
    for name in names:
        (tmp_path / name).write_text("<?php\n")
    data = output(
        [
            entry("a.php", parse_error=True),
            entry("b.php"),
            entry("c.php", parse_error=True),
            entry("d.php", 3),
        ],
        [
            {"tool": "php", "path": "c.php", "message": "syntax error"},
            {"tool": "entrypoint", "path": "b.php", "message": "not a regular file under /src"},
            {"tool": "pdepend", "message": "Something odd"},
            {"tool": "pdepend", "path": "a.php", "message": "Unexpected token"},
            {"tool": "jscpd", "path": "d.php", "message": "per-file, not printed"},
        ],
    )
    docker.configure(stdout=json.dumps(data))

    assert run([str(tmp_path), "--image", "img"]) == 0

    folder = tmp_path.name
    assert capsys.readouterr().err.splitlines() == [
        "Warning: the image skipped b.php: not a regular file under /src",
        f"Warning: cannot parse {folder}/a.php: Unexpected token",
        f"Warning: cannot parse {folder}/c.php: syntax error",
        "Warning: PDepend reported: Something odd",
    ]


def _jscpd_failure(tmp_path, docker, warnings):
    for name in ("a.php", "b.php"):
        (tmp_path / name).write_text("<?php\n")
    data = output(
        [
            entry("a.php", 30, duplication=None),
            entry("b.php", 1, duplication=None),
        ],
        warnings,
    )
    docker.configure(stdout=json.dumps(data))


def test_jscpd_failure_prints_a_warning(tmp_path, capsys, docker):
    _jscpd_failure(tmp_path, docker, [
        {"tool": "pdepend", "message": "Something odd"},
        {"tool": "jscpd", "message": "jscpd exited with status 2"},
    ])

    assert run([str(tmp_path), "--image", "img:dev"]) == 0

    captured = capsys.readouterr()
    assert captured.err.splitlines() == [
        "Warning: PDepend reported: Something odd",
        (
            "Warning: jscpd failed in img:dev; duplication data is not available: "
            "jscpd exited with status 2"
        ),
    ]
    folder = tmp_path.name
    assert f"     30      2        4     66      6      -  {folder}/a.php" in captured.out


def test_jscpd_failure_keeps_the_gate_exit_code(tmp_path, capsys, docker):
    _jscpd_failure(tmp_path, docker, [{"tool": "jscpd", "message": "jscpd killed by SIGKILL"}])

    assert run([str(tmp_path), "--image", "img", "--fail-on", "warn"]) == 2
    assert "Warning: jscpd failed in img; " in capsys.readouterr().err


def test_no_jscpd_warning_without_a_jscpd_failure(fixture_dir, capsys, docker):
    assert run([str(fixture_dir), "--image", "img"]) == 0

    assert "jscpd" not in capsys.readouterr().err
