"""End-to-end CheckJsComplexity runs against a scripted Docker, including duplication data."""

from __future__ import annotations

import json
import os
from functools import partial

import pytest

from code_check.js_complexity.constants import Constants
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.js_complexity.sample_output import (
    FIXTURE_FILES,
    FIXTURE_OUTPUT,
    entry,
    output,
)
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


def test_end_to_end_report_and_warnings(fixture_dir, capsys, docker, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)

    status = run([str(fixture_dir), "--image", "darthjee/tingle_js_complexity:0.9.0"])

    assert status == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        f"Analyzing: {fixture_dir.resolve()}",
        "Thresholds: warn=50 | error=60 | critical=75",
        "Image: darthjee/tingle_js_complexity:0.9.0",
        "",
        "Status             FTA  Cyclo  Lines    Dup  Assessment         File",
        f"{'─' * 16} {'─' * 5}  {'─' * 5}  {'─' * 5}  {'─' * 5}  {'─' * 17}  {'─' * 50}",
        "🔴 ERROR           71.3    136    245      -  Needs improvement  fixture/complex.ts",
        "✅ OK               7.7      1      6      -  OK                 fixture/simple.js",
        "✅ OK               0.0      -      -      -  -                  fixture/empty.js",
        "✅ OK               0.0      -      -      -  -                  fixture/gone.js",
        "⛔ PARSE              -      -      -      -  -                  fixture/broken.js",
        "⛔ PARSE              -      -      -      -  -                  fixture/latin1.js",
        "",
        "─" * 78,
        "Summary: 6 file(s) | 3 OK | 0 WARN | 1 ERROR | 0 CRITICAL | 2 skipped (parse error)",
        "FTA score: avg 19.75 | max 71.30",
    ]
    assert captured.err.splitlines() == [
        "Warning: the image skipped gone.js: not a regular file under /src",
        "Warning: cannot parse fixture/broken.js: Expected ','",
        "Warning: cannot parse fixture/latin1.js: file is not valid UTF-8",
        (
            "Warning: jscpd failed in darthjee/tingle_js_complexity:0.9.0; "
            "duplication data is not available: jscpd failed"
        ),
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
    assert kwargs["input"] == "".join(f"{n}\n" for n in sorted(FIXTURE_FILES)).encode()


def test_end_to_end_single_file_mounts_parent(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(output([entry("complex.ts", 61.0)])))

    status = run([str(fixture_dir / "complex.ts"), "--image", "img:dev"])

    assert status == 0
    args, kwargs = docker.get().run_call()
    assert f"{fixture_dir.resolve()}:/src:ro" in args
    assert kwargs["input"] == b"complex.ts\n"
    out = capsys.readouterr().out
    assert "  complex.ts\n" in out
    assert "Summary: 1 file(s) | 0 OK | 0 WARN | 1 ERROR | 0 CRITICAL\n" in out


def test_end_to_end_default_image_from_version(fixture_dir, capsys, docker, monkeypatch, tmp_path):
    version = tmp_path / "VERSION"
    version.write_text(" 9.8.7\n")
    monkeypatch.setattr(Constants, "VERSION_FILE", version)

    run([str(fixture_dir)])

    assert docker.get().run_call()[0][-1] == "darthjee/tingle_js_complexity:9.8.7"
    assert "Image: darthjee/tingle_js_complexity:9.8.7" in capsys.readouterr().out


def test_end_to_end_decimal_thresholds_in_header(fixture_dir, capsys, docker):
    run([str(fixture_dir), "--image", "img", "--warn", "42.5", "--error", "60.0"])

    assert "Thresholds: warn=42.5 | error=60 | critical=75\n" in capsys.readouterr().out


def test_end_to_end_pulls_missing_image(fixture_dir, capsys, docker):
    fake = docker.configure(stdout=json.dumps(FIXTURE_OUTPUT), inspect=1)

    assert run([str(fixture_dir), "--image", "img"]) == 0

    assert fake.subcommands == ["info", "image", "pull", "run"]
    assert "Pulling img ..." in capsys.readouterr().err


# --- duplication (jscpd) ----------------------------------------------------------------


@pytest.mark.parametrize(("duplication", "shown"), [({"lines": 22}, "22"), ({"lines": 0}, "0")])
def test_dup_column_shows_the_duplicated_lines(fixture_dir, capsys, docker, duplication, shown):
    files = [entry("complex.ts", 10.0, duplication=duplication)]
    docker.configure(stdout=json.dumps(output(files)))

    status = run([str(fixture_dir / "complex.ts"), "--image", "img"])

    assert status == 0
    out = capsys.readouterr().out.splitlines()
    assert out[4] == "Status             FTA  Cyclo  Lines    Dup  Assessment         File"
    assert out[6] == f"✅ OK              10.0      2      6  {shown:>5}  OK                 complex.ts"


def test_jscpd_failure_is_warned_without_changing_the_exit_code(fixture_dir, capsys, docker):
    files = [entry("complex.ts", 10.0)]
    warnings = [{"tool": "jscpd", "message": "jscpd exited with status 1"}]
    docker.configure(stdout=json.dumps(output(files, warnings)))

    status = run([str(fixture_dir / "complex.ts"), "--image", "img:dev"])

    assert status == 0
    captured = capsys.readouterr()
    assert captured.err == (
        "Warning: jscpd failed in img:dev; duplication data is not available: "
        "jscpd exited with status 1\n"
    )
    assert "      -  OK                 complex.ts" in captured.out


@pytest.mark.parametrize(("score", "expected"), [(10.0, 0), (65.0, 2)])
def test_jscpd_failure_does_not_change_the_gate(fixture_dir, capsys, docker, score, expected):
    warnings = [{"tool": "jscpd", "message": "boom"}]
    docker.configure(stdout=json.dumps(output([entry("complex.ts", score)], warnings)))

    status = run([str(fixture_dir / "complex.ts"), "--image", "img", "--fail-on", "error"])

    assert status == expected
    assert "Warning: jscpd failed in img;" in capsys.readouterr().err


def test_jscpd_warning_with_a_path_is_not_printed(fixture_dir, capsys, docker):
    warnings = [{"tool": "jscpd", "path": "complex.ts", "message": "secondary"}]
    docker.configure(stdout=json.dumps(output([entry("complex.ts", 10.0)], warnings)))

    run([str(fixture_dir / "complex.ts"), "--image", "img"])

    assert capsys.readouterr().err == ""
