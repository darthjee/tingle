"""How the config and the CLI reach file selection, and when git and Docker are consulted."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.file_size.git_ignore import GitIgnored
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


# --- gitignore --------------------------------------------------------------------------

def test_gitignore_is_consulted_by_default(tmp_path, capsys, no_docker, fake_git):
    fake_git["result"] = GitIgnored(set(), [])

    run([str(tmp_path), "--image", "img"])

    assert fake_git["calls"] == [tmp_path.resolve()]


def test_no_gitignore_does_not_consult_git(tmp_path, capsys, no_docker, fake_git):
    run([str(tmp_path), "--image", "img", "--no-gitignore"])

    assert fake_git["calls"] == []


# --- nothing selected -------------------------------------------------------------------

def test_nothing_selected_exits_zero_without_docker(tmp_path, capsys, no_docker):
    (tmp_path / "a.py").write_text("x\n")
    (tmp_path / "types.d.ts").write_text("x\n")
    (tmp_path / "node_modules").mkdir()
    (tmp_path / "node_modules" / "skip.js").write_text("x\n")

    assert run([str(tmp_path), "--image", "img:dev"]) == 0

    captured = capsys.readouterr()
    assert captured.out == (
        f"Analyzing: {tmp_path.resolve()}\n"
        "Thresholds: warn=50 | error=60 | critical=75\n"
        "Image: img:dev\n"
        "\n"
        "No JavaScript/TypeScript files found for analysis.\n"
    )
    assert captured.err == ""
    assert no_docker == []


@pytest.mark.parametrize("name", ["a.py", "types.d.ts"])
def test_single_unsupported_file_exits_zero_without_docker(tmp_path, capsys, no_docker, name):
    (tmp_path / name).write_text("x\n")

    assert run([str(tmp_path / name), "--image", "img"]) == 0

    assert "No JavaScript/TypeScript files found for analysis." in capsys.readouterr().out
    assert no_docker == []


def test_unsendable_name_is_warned(tmp_path, capsys, no_docker):
    (tmp_path / "a\nb.js").write_text("x\n")

    assert run([str(tmp_path), "--image", "img"]) == 0

    captured = capsys.readouterr()
    assert captured.err == "Warning: skipping file with a newline in its name: 'a\\nb.js'\n"
    assert "No JavaScript/TypeScript files found for analysis." in captured.out
