"""The --details option of CheckRubycritic and the per-method data it needs."""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.rubycritic.sample_output import FIXTURE_OUTPUT, sample
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


# --- per-method data ---------------------------------------------------------------------


def _without_methods():
    data = sample(analysed_modules=FIXTURE_OUTPUT["analysed_modules"])
    del data["methods"]
    return json.dumps(data)


def test_end_to_end_missing_methods_with_details_fails(fixture_dir, capsys, docker):
    docker.configure(stdout=_without_methods())

    assert run([str(fixture_dir), "--image", "img", "--details"]) == 1

    captured = capsys.readouterr()
    assert captured.err.endswith(
        "Error: the RubyCritic output from img has no per-method data; "
        "--details needs a newer tingle_rubycritic image\n"
    )
    assert "Summary:" not in captured.out


def test_end_to_end_missing_methods_without_details_is_fine(fixture_dir, capsys, docker):
    docker.configure(stdout=_without_methods())

    assert run([str(fixture_dir), "--image", "img"]) == 0

    assert "Summary: 7 file(s)" in capsys.readouterr().out


def test_end_to_end_malformed_methods_fails_without_details(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(sample(methods="x")))

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err == (
        "Error: could not parse the RubyCritic output from img: unexpected methods\n"
    )


def test_end_to_end_details(fixture_dir, capsys, docker, monkeypatch):
    monkeypatch.delenv("NO_COLOR", raising=False)

    status = run([
        str(fixture_dir), "--image", "img", "--warn", "10", "--error", "50", "--details", "1",
    ])

    assert status == 0
    out = capsys.readouterr().out.splitlines()
    index = out.index("🔴 ERROR               72.25  B           14            0  fixture/complex.rb")
    assert out[index + 1] == f"{'':<16} {72.25:>10.2f}  Complex#run  (fixture/complex.rb:2)"
    assert out[index + 2].startswith("⚠️  WARN")
    assert "  DupA#a  (fixture/dup_a.rb:2)" in out[index + 3]
    assert out[index + 4].endswith("fixture/dup_b.rb")
