"""How the config and the CLI reach file selection, and when git and Docker are consulted."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.palette import Palette
from code_check.rubycritic import executor
from code_check.rubycritic.constants import Constants
from code_check.rubycritic.executor import CheckRubycritic
from code_check.rubycritic.selection import Selection
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import write_config

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- config lists and booleans reaching select_files -------------------------------------


def test_config_lists_reach_file_selection(project, capsys, selection_spy):
    write_config({"rubycritic": {"exclude": ["db"], "ignore": ["spec/fixtures/**"],
                                 "include": ["app/**"], "image": "img"}})

    assert run([str(project), "--exclude", "tmp2", "--ignore", "**/legacy/**"]) == 0

    assert selection_spy == {
        "excludes": [*Constants.DEFAULT_EXCLUDES, "db", "tmp2"],
        "ignore": ["spec/fixtures/**", "**/legacy/**"],
        "include": ["app/**"],
        "gitignore": True,
    }


def test_config_no_default_excludes_drops_defaults(project, selection_spy):
    write_config({"rubycritic": {"no_default_excludes": True, "exclude": ["db"],
                                 "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["excludes"] == ["db"]


def test_cli_no_default_excludes_wins_over_config(project, selection_spy):
    write_config({"rubycritic": {"no_default_excludes": False, "image": "img"}})

    assert run([str(project), "--no-default-excludes", "--exclude", "x"]) == 0

    assert selection_spy["excludes"] == ["x"]


def test_config_gitignore_false_turns_it_off(project, selection_spy):
    write_config({"rubycritic": {"gitignore": False, "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["gitignore"] is False


def test_cli_no_gitignore_wins_over_config(project, selection_spy):
    write_config({"rubycritic": {"gitignore": True, "image": "img"}})

    assert run([str(project), "--no-gitignore"]) == 0

    assert selection_spy["gitignore"] is False


# --- no files to analyse -----------------------------------------------------------------


def test_run_no_ruby_files_exits_zero_without_docker(tmp_path, capsys, no_docker):
    (tmp_path / "a.py").write_text("x\n")
    (tmp_path / "tmp").mkdir()
    (tmp_path / "tmp" / "skip.rb").write_text("x\n")

    assert run([str(tmp_path), "--image", "img:dev"]) == 0

    captured = capsys.readouterr()
    assert captured.out == (
        f"Analyzing: {tmp_path.resolve()}\n"
        "Thresholds: warn=100 | error=200 | critical=400\n"
        "Image: img:dev\n"
        "\n"
        "No Ruby files found for analysis.\n"
    )
    assert captured.err == ""
    assert no_docker == []


def test_run_single_non_ruby_file_exits_zero_without_docker(tmp_path, capsys, no_docker):
    file_path = tmp_path / "a.py"
    file_path.write_text("x\n")

    assert run([str(file_path), "--image", "img:dev"]) == 0

    assert "No Ruby files found for analysis." in capsys.readouterr().out
    assert no_docker == []


def test_select_warns_about_unsendable_names(tmp_path, capsys, monkeypatch):
    monkeypatch.setattr(
        executor,
        "select_files",
        lambda target, root, **kwargs: Selection(
            root, [], ["skipping file with a newline in its name: 'a'"]
        ),
    )

    with pytest.raises(SystemExit) as exc_info:
        CheckRubycritic._select(Palette(), tmp_path, tmp_path, {})

    assert exc_info.value.code == 0
    captured = capsys.readouterr()
    assert captured.err == "Warning: skipping file with a newline in its name: 'a'\n"
    assert captured.out == "No Ruby files found for analysis.\n"
