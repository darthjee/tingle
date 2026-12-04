"""Unit tests for code_check.php_complexity.executor.CheckPhpComplexity (Docker is mocked).

HOME points at an empty temp dir (autouse fixture in tests/code_check/conftest.py),
so no config is loaded; the config tests live in test_executor_config.py.
`GitIgnore.ignored_paths` is stubbed (autouse), so no real git runs here.
"""

from __future__ import annotations

import json
import os
import subprocess
from types import SimpleNamespace

import pytest

from code_check.file_size.git_ignore import GitIgnore
from code_check.php_complexity import docker_runner
from code_check.php_complexity.constants import Constants
from code_check.php_complexity.errors import PhpComplexityError
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.php_complexity.sample_output import (
    DETAILED,
    LINES,
    SAMPLE,
    entry,
    output,
)

NO_FILES = "No PHP files found for analysis."


@pytest.fixture(autouse=True)
def fake_git(monkeypatch):
    """Stub GitIgnore.ignored_paths (no real git); records the roots it was called with."""
    state = {"calls": [], "result": None}

    def ignored_paths(root):
        state["calls"].append(root)
        return state["result"]

    monkeypatch.setattr(GitIgnore, "ignored_paths", staticmethod(ignored_paths))
    return state


def _run(args):
    try:
        CheckPhpComplexity().run(args)
    except SystemExit as exc:
        return exc.code
    return 0


# --- class attributes --------------------------------------------------------------


# --- help and usage errors ---------------------------------------------------------


# --- path and image ----------------------------------------------------------------


# --- nothing selected --------------------------------------------------------------


# --- end to end (Docker mocked) ----------------------------------------------------


# Full smoke-test example: the fixture files tingle sends and the image's output.


FIXTURE_OUTPUT = SAMPLE


EXTRA_FIXTURE_FILES = ("welcome.blade.php", "notes.txt")


class FakeDocker:
    """Scripted `docker`: answers info, image inspect, pull and run by sub-command."""

    def __init__(self, stdout="", run_status=0, stderr=b"", info=0, inspect=0, pull=0):
        self.calls = []
        self.stdout = stdout.encode() if isinstance(stdout, str) else stdout
        self.statuses = {"info": info, "image": inspect, "pull": pull, "run": run_status}
        self.stderr = stderr

    def __call__(self, args, **kwargs):
        self.calls.append((args, kwargs))
        status = self.statuses[args[1]]
        if isinstance(status, BaseException):
            raise status
        if args[1] == "run":
            return SimpleNamespace(returncode=status, stdout=self.stdout, stderr=self.stderr)
        return SimpleNamespace(returncode=status, stdout=b"", stderr=b"")

    @property
    def subcommands(self):
        return [args[1] for args, _ in self.calls]

    def run_call(self):
        return next((a, k) for a, k in self.calls if a[1] == "run")


@pytest.fixture
def fixture_dir(tmp_path):
    root = tmp_path / "fixture"
    for name in (*LINES, *EXTRA_FIXTURE_FILES):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<?php\n")
    return root


@pytest.fixture
def docker(monkeypatch):
    """Install a FakeDocker (reconfigure it through `docker.configure(...)`)."""
    state = {"fake": FakeDocker(json.dumps(FIXTURE_OUTPUT)), "which": "/usr/bin/docker"}

    def configure(**kwargs):
        state["fake"] = FakeDocker(**kwargs)
        return state["fake"]

    monkeypatch.setattr(docker_runner.shutil, "which", lambda name: state["which"])
    monkeypatch.setattr(docker_runner.subprocess, "run", lambda *a, **k: state["fake"](*a, **k))
    return SimpleNamespace(configure=configure, get=lambda: state["fake"], state=state)


def test_end_to_end_full_example(fixture_dir, capsys, docker, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)

    status = _run([str(fixture_dir), "--image", "darthjee/tingle_php_complexity:0.9.0"])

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
    _run([str(fixture_dir), "--image", "img:dev"])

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

    status = _run([str(fixture_dir / "Calculator.php"), "--image", "img:dev"])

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

    _run([str(fixture_dir)])

    assert docker.get().run_call()[0][-1] == "darthjee/tingle_php_complexity:9.8.7"
    assert "Image: darthjee/tingle_php_complexity:9.8.7" in capsys.readouterr().out


def test_end_to_end_decimal_thresholds_in_header(fixture_dir, capsys, docker):
    _run([str(fixture_dir), "--image", "img", "--warn", "2.5", "--error", "40.0"])

    assert "Thresholds: warn=2.5 | error=40 | critical=60\n" in capsys.readouterr().out


def test_end_to_end_low_thresholds_and_min_level(fixture_dir, capsys, docker):
    status = _run([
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

    status = _run([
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

    assert _run([str(fixture_dir / "Calculator.php"), "--image", "img", "--details"]) == 0

    out = capsys.readouterr().out
    assert [f"f{i}  (Calculator.php:{i})" in out for i in range(1, 9)] == [True] * 5 + [False] * 3


def test_end_to_end_details_zero_lists_every_unit(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(DETAILED))

    assert _run([str(fixture_dir), "--image", "img", "--details", "0"]) == 0

    out = capsys.readouterr().out
    for name in ("Square::__construct", "Square::area", "Circle::__construct",
                 "Circle::area", "Describes::describe"):
        assert f"  {name}  (fixture/Shapes.php:" in out


def test_end_to_end_without_details_prints_no_unit_lines(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(DETAILED))

    assert _run([str(fixture_dir), "--image", "img"]) == 0

    out = capsys.readouterr().out
    assert "Calculator::grade" not in out
    assert "unavailable" not in out


def test_end_to_end_details_with_an_older_image_shows_the_note(fixture_dir, capsys, docker):
    # SAMPLE is what an image older than #351 emits: `functions: null` everywhere.
    status = _run([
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


@pytest.mark.parametrize("details", [None, "0"])
def test_details_do_not_change_the_exit_code(fixture_dir, capsys, docker, details):
    docker.configure(stdout=json.dumps(DETAILED))
    extra = [] if details is None else ["--details", details]

    assert _run([str(fixture_dir), "--image", "img", "--warn", "11", "--fail-on", "warn",
                 *extra]) == 2
    assert _run([str(fixture_dir), "--image", "img", "--fail-on", "warn", *extra]) == 0


def test_end_to_end_pulls_missing_image(fixture_dir, capsys, docker):
    fake = docker.configure(stdout=json.dumps(FIXTURE_OUTPUT), inspect=1)

    assert _run([str(fixture_dir), "--image", "img"]) == 0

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

    assert _run([str(tmp_path), "--image", "img"]) == 0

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

    assert _run([str(tmp_path), "--image", "img:dev"]) == 0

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

    assert _run([str(tmp_path), "--image", "img", "--fail-on", "warn"]) == 2
    assert "Warning: jscpd failed in img; " in capsys.readouterr().err


def test_no_jscpd_warning_without_a_jscpd_failure(fixture_dir, capsys, docker):
    assert _run([str(fixture_dir), "--image", "img"]) == 0

    assert "jscpd" not in capsys.readouterr().err


# --- Docker failures ---------------------------------------------------------------


def test_docker_not_on_path(fixture_dir, capsys, docker):
    docker.state["which"] = None

    assert _run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == (
        "Error: docker not found on PATH; "
        "tingle code_check php_complexity needs Docker to run PDepend"
    )
    assert docker.get().calls == []


@pytest.mark.parametrize("info", [1, subprocess.TimeoutExpired(["docker", "info"], 30)])
def test_daemon_not_responding(fixture_dir, capsys, docker, info):
    docker.configure(info=info)

    assert _run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == (
        "Error: the Docker daemon is not responding (docker info failed); start Docker and retry"
    )


def test_pull_failure(fixture_dir, capsys, docker):
    docker.configure(inspect=1, pull=1)

    assert _run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines()[-1] == "Error: could not pull image img"


@pytest.mark.parametrize("stderr", [b"docker: mounts denied\n", b"path is not shared from the host\n"])
def test_mount_failure(fixture_dir, capsys, docker, stderr):
    docker.configure(run_status=125, stderr=stderr)

    assert _run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines() == [
        stderr.decode().strip(),
        (
            f"Error: Docker could not mount {fixture_dir.resolve()}; on Docker Desktop, share it "
            "(or a parent folder) under Settings > Resources > File sharing, then retry"
        ),
    ]


@pytest.mark.parametrize("status", [1, 3, 137])
def test_container_failure(fixture_dir, capsys, docker, status):
    docker.configure(run_status=status, stderr=b"tingle_php_complexity: boom\n")

    assert _run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines() == [
        "tingle_php_complexity: boom",
        f"Error: PDepend failed in img (exit {status})",
    ]


def _bad_tool_versions():
    return json.dumps(output([], None) | {"tool_versions": {"php": "8.5.11"}})


def _bad_entry():
    data = json.loads(json.dumps(SAMPLE))
    data["files"][0]["parse_error"] = 1
    return json.dumps(data)


def _bad_warnings():
    data = json.loads(json.dumps(SAMPLE))
    data["warnings"].append({"tool": "phpstan", "message": "m"})
    return json.dumps(data)


@pytest.mark.parametrize(
    ("stdout", "reason"),
    [
        ("nope", "invalid JSON: "),
        ("[]", "expected a JSON object"),
        (_bad_tool_versions(), "unexpected tool_versions"),
        (json.dumps(output([])), "files do not match the sent lines"),
        (_bad_entry(), "unexpected files entry: 0"),
        (_bad_warnings(), "unexpected warnings"),
    ],
)
def test_unparsable_output(fixture_dir, capsys, docker, stdout, reason):
    docker.configure(stdout=stdout, stderr=b"container noise\n")

    assert _run([str(fixture_dir), "--image", "img"]) == 1

    err = capsys.readouterr().err.splitlines()
    assert err[0] == "container noise"
    assert err[1].startswith(f"Error: could not parse the output of img: {reason}")


def test_parse_output_raises_with_reason():
    proc = SimpleNamespace(returncode=0, stdout=b"[]", stderr=b"")

    with pytest.raises(PhpComplexityError) as exc_info:
        CheckPhpComplexity._parse_output(proc, ["a.php"], "img")

    assert exc_info.value.message == "could not parse the output of img: expected a JSON object"


# --- gate --------------------------------------------------------------------------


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
    assert _run([str(fixture_dir), "--image", "img", *args]) == expected


def test_fail_on_uses_hidden_rows(fixture_dir, capsys, docker):
    status = _run([
        str(fixture_dir), "--image", "img", "--warn", "5", "--error", "10",
        "--min-level", "critical", "--top", "1", "--fail-on", "error",
    ])

    assert status == 2


def test_fail_on_uses_the_total_ccn_not_max_or_npath(fixture_dir, capsys, docker):
    data = output([entry("Calculator.php", 5, max_ccn=99, max_npath=10**20, min_mi=0)])
    docker.configure(stdout=json.dumps(data))

    status = _run([str(fixture_dir / "Calculator.php"), "--image", "img", "--fail-on", "warn"])

    assert status == 0


def test_parse_rows_never_fail_the_gate(fixture_dir, capsys, docker):
    files = [entry(n, parse_error=True) for n in LINES]
    docker.configure(stdout=json.dumps(output(files)))

    status = _run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 0
    out = capsys.readouterr().out
    assert "Summary: 18 file(s) | 0 OK | 0 WARN | 0 ERROR | 0 CRITICAL | 18 skipped" in out
    assert "CCN: n/a" in out


def test_files_without_data_count_for_the_gate(fixture_dir, capsys, docker):
    files = [entry(n) for n in LINES]
    docker.configure(stdout=json.dumps(output(files)))

    status = _run([str(fixture_dir), "--image", "img", "--warn", "0", "--fail-on", "warn"])

    assert status == 2
