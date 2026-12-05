"""`.gitignore` and filter-order tests for CheckJsComplexity file selection.

Docker is mocked: the fake container echoes back one entry per line it reads
on stdin, so each test asserts on the file list the executor sent. git is real
(no `GitIgnore` stub here); the git-dependent tests are skipped without git.
"""

from __future__ import annotations

import shutil
import subprocess
from functools import partial

import pytest

from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import run_exit_code

REAL_RUN = subprocess.run

IMAGE_ARGS = ["--image", "img"]

needs_git = pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")

pytestmark = pytest.mark.usefixtures("no_git_env")

run = partial(run_exit_code, executor=CheckJsComplexity)


@pytest.fixture
def no_git_env(monkeypatch, tmp_path):
    """Keep git hermetic: no global/system config, never look above tmp_path."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.resolve().parent))


def _touch(root, *rel_paths):
    for rel in rel_paths:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("const a = 1;\n")


def _git(repo, *args):
    REAL_RUN(["git", "-C", str(repo), *args], check=True, capture_output=True)


# --- .gitignore ---------------------------------------------------------------------


@pytest.fixture
def repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    (repo / ".gitignore").write_text("*.gen.js\ngenerated/\n")
    _touch(repo, "main.js", "skip.gen.js", "kept.gen.js", "generated/x.js")
    _git(repo, "add", "-f", "kept.gen.js")
    return repo


@needs_git
def test_gitignore_is_on_by_default(repo, capsys, echo_docker):
    assert run([str(repo), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["kept.gen.js", "main.js"]
    assert capsys.readouterr().err == ""


@needs_git
def test_no_gitignore_keeps_ignored_files(repo, capsys, echo_docker):
    run([str(repo), "--no-gitignore", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["generated/x.js", "kept.gen.js", "main.js", "skip.gen.js"]


@needs_git
def test_gitignore_applies_to_a_single_file(repo, capsys, echo_docker):
    assert run([str(repo / "skip.gen.js"), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() is None
    assert "No JavaScript/TypeScript files found for analysis." in capsys.readouterr().out


def test_outside_a_work_tree_nothing_is_skipped_or_printed(tmp_path, capsys, echo_docker):
    (tmp_path / ".gitignore").write_text("*.js\n")
    _touch(tmp_path, "a.js")

    assert run([str(tmp_path), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["a.js"]
    captured = capsys.readouterr()
    assert captured.err == ""
    assert "git" not in captured.out.lower()


def test_missing_git_prints_nothing(tmp_path, capsys, echo_docker, monkeypatch):
    _touch(tmp_path, "a.js")
    monkeypatch.setenv("PATH", str(tmp_path / "empty"))

    assert run([str(tmp_path), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["a.js"]
    assert capsys.readouterr().err == ""


# --- filter order -------------------------------------------------------------------


@needs_git
def test_filter_order_first_rejecting_step_wins(repo, capsys, echo_docker):
    # Every candidate except main.js matches several steps; all are dropped.
    _touch(repo, "dist/a.js", "test/b.js", "lib/c.js", "lib/d.js")

    run([
        str(repo), "--exclude", "test",
        "--ignore", "dist/**", "--ignore", "test/**", "--ignore", "lib/c.js",
        "--include", "lib/**", "--include", "generated/**",
        *IMAGE_ARGS,
    ])

    assert echo_docker.stdin() == ["lib/d.js"]


def test_include_does_not_rescue_excluded_directories(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "vendor/a.js", "lib/b.js")

    run([str(tmp_path), "--include", "vendor/**", "--include", "lib/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["lib/b.js"]
