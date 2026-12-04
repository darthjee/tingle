"""How the config and the CLI reach file selection, and when git and Docker are consulted."""

from __future__ import annotations

from functools import partial
from pathlib import Path

import pytest

from code_check.docker_check.selection import Selection
from code_check.file_size.git_ignore import GitIgnored
from code_check.php_complexity import executor
from code_check.php_complexity.constants import Constants
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import write_config

NO_FILES = "No PHP files found for analysis."

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "project"
    root.mkdir()
    return root


# --- config lists and booleans reaching select_files -----------------------------------


def test_config_lists_reach_file_selection(project, capsys, selection_spy):
    write_config({"php_complexity": {"exclude": ["generated"], "ignore": ["tests/**"],
                                     "include": ["src/**"], "image": "img"}})

    assert run([str(project), "--exclude", "fixtures", "--ignore", "**/legacy/**"]) == 0

    assert selection_spy == {
        "excludes": [*Constants.DEFAULT_EXCLUDES, "generated", "fixtures"],
        "ignore": ["tests/**", "**/legacy/**"],
        "include": ["src/**"],
        "gitignore": True,
        "skip_bootstrap_cache": True,
    }


def test_config_no_default_excludes_drops_defaults(project, selection_spy):
    write_config({"php_complexity": {"no_default_excludes": True, "exclude": ["generated"],
                                     "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["excludes"] == ["generated"]


def test_config_no_default_excludes_drops_the_bootstrap_cache_skip(project, selection_spy):
    write_config({"php_complexity": {"no_default_excludes": True, "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["skip_bootstrap_cache"] is False


def _real_selection_lines(monkeypatch) -> list:
    """Spy on the real select_files; return its lines but send no file (exit 0)."""
    real = executor.select_files
    seen = []

    def spy(target, root, **kwargs):
        seen.extend(real(target, root, **kwargs).lines)
        return Selection(root, [], [])

    monkeypatch.setattr(executor, "select_files", spy)
    return seen


def _php_tree(project: Path) -> None:
    for rel in ("app/A.php", "vendor/lib/V.php", "bootstrap/cache/services.php",
                "resources/views/welcome.blade.php"):
        path = project / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("<?php\n")


def test_default_selection_skips_vendor_bootstrap_cache_and_blade(project, monkeypatch):
    _php_tree(project)
    lines = _real_selection_lines(monkeypatch)
    write_config({"php_complexity": {"image": "img"}})

    assert run([str(project)]) == 0

    assert sorted(lines) == ["app/A.php"]


@pytest.mark.parametrize(
    ("config", "args"),
    [
        ({"no_default_excludes": True}, []),
        ({}, ["--no-default-excludes"]),
    ],
)
def test_no_default_excludes_keeps_the_blade_skip(project, monkeypatch, config, args):
    _php_tree(project)
    lines = _real_selection_lines(monkeypatch)
    write_config({"php_complexity": {**config, "image": "img"}})

    assert run([str(project), *args]) == 0

    assert sorted(lines) == ["app/A.php", "bootstrap/cache/services.php", "vendor/lib/V.php"]


def test_cli_no_default_excludes_wins_over_config(project, selection_spy):
    write_config({"php_complexity": {"no_default_excludes": False, "image": "img"}})

    assert run([str(project), "--no-default-excludes", "--exclude", "x"]) == 0

    assert selection_spy["excludes"] == ["x"]
    assert selection_spy["skip_bootstrap_cache"] is False


def test_config_gitignore_false_turns_it_off(project, selection_spy):
    write_config({"php_complexity": {"gitignore": False, "image": "img"}})

    assert run([str(project)]) == 0

    assert selection_spy["gitignore"] is False


def test_cli_no_gitignore_wins_over_config(project, selection_spy):
    write_config({"php_complexity": {"gitignore": True, "image": "img"}})

    assert run([str(project), "--no-gitignore"]) == 0

    assert selection_spy["gitignore"] is False


# --- gitignore -------------------------------------------------------------------------


def test_gitignore_is_consulted_by_default(tmp_path, capsys, no_docker, fake_git):
    fake_git["result"] = GitIgnored(set(), [])

    run([str(tmp_path), "--image", "img"])

    assert len(fake_git["calls"]) == 1


def test_no_gitignore_does_not_consult_git(tmp_path, capsys, no_docker, fake_git):
    fake_git["result"] = GitIgnored(set(), [])

    run([str(tmp_path), "--no-gitignore", "--image", "img"])

    assert fake_git["calls"] == []


# --- nothing selected ------------------------------------------------------------------


def test_nothing_selected_exits_zero_without_docker(tmp_path, capsys, no_docker):
    (tmp_path / "a.py").write_text("x\n")
    (tmp_path / "welcome.blade.php").write_text("x\n")
    for rel in ("vendor/skip.php", "storage/skip.php", "bootstrap/cache/services.php"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / rel).write_text("<?php\n")

    assert run([str(tmp_path), "--image", "img:dev"]) == 0

    captured = capsys.readouterr()
    assert captured.out == (
        f"Analyzing: {tmp_path.resolve()}\n"
        "Thresholds: warn=20 | error=40 | critical=60\n"
        "Image: img:dev\n"
        "\n"
        f"{NO_FILES}\n"
    )
    assert captured.err == ""
    assert no_docker == []


@pytest.mark.parametrize("name", ["a.py", "welcome.blade.php", "W.BLADE.PHP"])
def test_single_unsupported_file_exits_zero_without_docker(tmp_path, capsys, no_docker, name):
    (tmp_path / name).write_text("x\n")

    assert run([str(tmp_path / name), "--image", "img"]) == 0

    assert NO_FILES in capsys.readouterr().out
    assert no_docker == []


def test_unsendable_name_is_warned(tmp_path, capsys, no_docker):
    (tmp_path / "a\nb.php").write_text("x\n")

    assert run([str(tmp_path), "--image", "img"]) == 0

    captured = capsys.readouterr()
    assert captured.err == "Warning: skipping file with a newline in its name: 'a\\nb.php'\n"
    assert NO_FILES in captured.out
