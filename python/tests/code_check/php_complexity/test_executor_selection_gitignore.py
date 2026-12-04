"""`.gitignore` and filter-order tests for CheckPhpComplexity file selection.

Docker is mocked: the fake container echoes back one entry per line it reads
on stdin, so each test asserts on the file list the executor sent. git is real
(no `GitIgnore` stub here); the git-dependent tests are skipped without git.
"""

from __future__ import annotations

import shutil
import subprocess
from functools import partial

import pytest

from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import make_fixture_dir

REAL_RUN = subprocess.run

NO_FILES = CheckPhpComplexity.NO_FILES_MESSAGE
PHP = "<?php\n"
IMAGE_ARGS = ["--image", "img"]

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")

pytestmark = pytest.mark.usefixtures("no_git_env")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.fixture
def no_git_env(monkeypatch, tmp_path):
    """Keep git hermetic: no global/system config, never look above tmp_path."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.resolve().parent))


def _git(repo, *args):
    REAL_RUN(["git", "-C", str(repo), *args], check=True, capture_output=True)


# --- .gitignore --------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text("*.gen.php\ngenerated/\n")
    make_fixture_dir(repo, ("main.php", "skip.gen.php", "kept.gen.php", "generated/x.php"), PHP)
    _git(repo, "add", "-f", "kept.gen.php")
    return repo


@needs_git
def test_gitignore_is_on_by_default(repo, capsys, echo_docker):
    assert run([str(repo), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["kept.gen.php", "main.php"]
    assert capsys.readouterr().err == ""


@needs_git
def test_no_gitignore_keeps_ignored_files(repo, capsys, echo_docker):
    run([str(repo), "--no-gitignore", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["generated/x.php", "kept.gen.php", "main.php", "skip.gen.php"]


@needs_git
def test_gitignore_applies_to_a_single_file(repo, capsys, echo_docker):
    assert run([str(repo / "skip.gen.php"), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() is None
    assert NO_FILES in capsys.readouterr().out


@needs_git
def test_no_gitignore_keeps_an_ignored_single_file(repo, capsys, echo_docker):
    assert run([str(repo / "skip.gen.php"), "--no-gitignore", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["skip.gen.php"]


def test_outside_a_work_tree_nothing_is_skipped_or_printed(tmp_path, capsys, echo_docker):
    (tmp_path / ".gitignore").write_text("*.php\n")
    make_fixture_dir(tmp_path, ("a.php",), PHP)

    assert run([str(tmp_path), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["a.php"]
    captured = capsys.readouterr()
    assert captured.err == ""
    assert "git" not in captured.out.lower()


def test_missing_git_prints_nothing(tmp_path, capsys, echo_docker, monkeypatch):
    make_fixture_dir(tmp_path, ("a.php",), PHP)
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    assert run([str(tmp_path), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["a.php"]
    assert capsys.readouterr().err == ""


# --- filter order ------------------------------------------------------------------


@needs_git
def test_filter_order_first_rejecting_step_wins(repo, capsys, echo_docker):
    # Every candidate except lib/d.php matches several steps; all are dropped.
    make_fixture_dir(
        repo,
        ("vendor/a.php", "tests/b.php", "lib/c.php", "lib/d.php",
         "lib/e.blade.php", "lib/bootstrap/cache/f.php"),
        PHP,
    )

    run([
        str(repo), "--exclude", "tests",
        "--ignore", "vendor/**", "--ignore", "tests/**", "--ignore", "lib/c.php",
        "--include", "lib/**", "--include", "generated/**", "--include", "vendor/**",
        *IMAGE_ARGS,
    ])

    assert echo_docker.stdin() == ["lib/d.php"]
