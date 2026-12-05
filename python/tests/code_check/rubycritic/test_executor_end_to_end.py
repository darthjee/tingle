"""End-to-end runs of CheckRubycritic with Docker mocked: report, docker calls and image."""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.rubycritic.constants import Constants
from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.rubycritic.sample_output import (
    FIXTURE_FILES,
    FIXTURE_OUTPUT,
    module,
    sample,
)
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


# --- end to end (Docker mocked) ----------------------------------------------------------


def test_end_to_end_full_example(fixture_dir, capsys, docker, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)

    status = run([
        str(fixture_dir), "--warn", "10", "--error", "50", "--critical", "100",
        "--image", "darthjee/tingle_rubycritic:0.6.0",
    ])

    assert status == 0
    captured = capsys.readouterr()
    assert captured.out.splitlines() == [
        f"Analyzing: {fixture_dir.resolve()}",
        "Thresholds: warn=10 | error=50 | critical=100",
        "Image: darthjee/tingle_rubycritic:0.6.0",
        "",
        "Status           Complexity  Rating  Smells  Duplication  File",
        f"{'─' * 16} {'─' * 10}  {'─' * 6}  {'─' * 6}  {'─' * 11}  {'─' * 50}",
        "🔴 ERROR               72.25  B           14            0  fixture/complex.rb",
        "⚠️  WARN              15.11  C           11           39  fixture/dup_a.rb",
        "⚠️  WARN              15.11  C           11           39  fixture/dup_b.rb",
        "✅ OK                   0.00  A            0            0  fixture/constants_only.rb",
        "✅ OK                   0.00  A            0            0  fixture/empty.rb",
        "✅ OK                   0.00  A            1            0  fixture/simple.rb",
        "⛔ PARSE                   -  -            -            -  fixture/broken.rb",
        "",
        "─" * 78,
        "Summary: 7 file(s) | 3 OK | 2 WARN | 1 ERROR | 0 CRITICAL | 1 skipped (parse error)",
        "Score: 83.23/100 (RubyCritic)",
    ]
    assert captured.err == "Warning: cannot parse fixture/broken.rb: unexpected token tSTRING\n"


def test_end_to_end_docker_calls_and_stdin(fixture_dir, capsys, docker):
    run([str(fixture_dir), "--image", "img:dev"])

    fake = docker.get()
    assert fake.subcommands == ["info", "image", "run"]
    args, kwargs = fake.run_call()
    assert args[-1] == "img:dev"
    assert f"{fixture_dir.resolve()}:/src:ro" in args
    assert kwargs["input"] == "".join(f"{n}\n" for n in sorted(FIXTURE_FILES)).encode()


def test_end_to_end_single_file_mounts_parent(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(sample(
        analysed_modules=[module("complex.rb", 72.25, "B", 2, 0)], parse_errors=[],
    )))

    status = run([str(fixture_dir / "complex.rb"), "--image", "img:dev"])

    assert status == 0
    args, kwargs = docker.get().run_call()
    assert f"{fixture_dir.resolve()}:/src:ro" in args
    assert kwargs["input"] == b"complex.rb\n"
    out = capsys.readouterr().out
    assert "  complex.rb\n" in out
    assert "Summary: 1 file(s) | 1 OK | 0 WARN | 0 ERROR | 0 CRITICAL\n" in out


def test_end_to_end_default_image_from_version(fixture_dir, capsys, docker, monkeypatch, tmp_path):
    version = tmp_path / "VERSION"
    version.write_text(" 9.8.7\n")
    monkeypatch.setattr(Constants, "VERSION_FILE", version)

    run([str(fixture_dir)])

    assert docker.get().run_call()[0][-1] == "darthjee/tingle_rubycritic:9.8.7"
    assert "Image: darthjee/tingle_rubycritic:9.8.7" in capsys.readouterr().out


def test_end_to_end_pull_when_missing(fixture_dir, capsys, docker):
    fake = docker.configure(stdout=json.dumps(FIXTURE_OUTPUT), inspect=1)

    assert run([str(fixture_dir), "--image", "img"]) == 0

    assert fake.subcommands == ["info", "image", "pull", "run"]
    assert "Pulling img ...\n" in capsys.readouterr().err


def test_end_to_end_unsendable_name_is_skipped(fixture_dir, capsys, docker):
    (fixture_dir / "new\nline.rb").write_text("x\n")

    run([str(fixture_dir), "--image", "img"])

    _args, kwargs = docker.get().run_call()
    assert b"line.rb" not in kwargs["input"]
    captured = capsys.readouterr()
    assert "Warning: skipping file with a newline in its name: 'new\\nline.rb'\n" in captured.err
    assert "Summary: 7 file(s) |" in captured.out
