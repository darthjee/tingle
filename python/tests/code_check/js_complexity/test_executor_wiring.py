"""How the config and the CLI reach file selection, and when git and Docker are consulted."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.file_size.git_ignore import GitIgnored
from code_check.js_complexity.constants import Constants
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import write_config

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- config lists and booleans reaching select_files ------------------------------------


def test_config_lists_reach_file_selection(project, capsys, selection_spy):
    write_config({"js_complexity": {"exclude": ["generated"], "ignore": ["**/*.test.ts"],
                                    "include": ["src/**"], "image": "img"}})

    assert run([str(project), "--exclude", "fixtures", "--ignore", "**/legacy/**"]) == 0

    assert selection_spy == {
        "excludes": [*Constants.DEFAULT_EXCLUDES, "generated", "fixtures"],
        "ignore": ["**/*.test.ts", "**/legacy/**"],
        "include": ["src/**"],
        "gitignore": True,
        "skip_minified": True,
    }


def test_config_no_default_excludes_drops_defaults(project, selection_spy):
    write_config({"js_complexity": {"no_default_excludes": True, "exclude": ["generated"],
                                    "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["excludes"] == ["generated"]


def test_cli_no_default_excludes_wins_over_config(project, selection_spy):
    write_config({"js_complexity": {"no_default_excludes": False, "image": "img"}})

    assert run([str(project), "--no-default-excludes", "--exclude", "x"]) == 0

    assert selection_spy["excludes"] == ["x"]


def test_config_gitignore_false_turns_it_off(project, selection_spy):
    write_config({"js_complexity": {"gitignore": False, "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["gitignore"] is False


def test_cli_no_gitignore_wins_over_config(project, selection_spy):
    write_config({"js_complexity": {"gitignore": True, "image": "img"}})

    assert run([str(project), "--no-gitignore"]) == 0

    assert selection_spy["gitignore"] is False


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
