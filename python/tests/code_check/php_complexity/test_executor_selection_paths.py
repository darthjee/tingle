"""Single-file and symlink selection tests for CheckPhpComplexity.

Docker is mocked: the fake container echoes back one entry per line it reads
on stdin, so each test asserts on the file list the executor sent. git is real
(no `GitIgnore` stub here).
"""

from __future__ import annotations

from functools import partial

import pytest

from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import make_fixture_dir

PHP = "<?php\n"
IMAGE_ARGS = ["--image", "img"]

pytestmark = pytest.mark.usefixtures("no_git_env")

run = partial(run_exit_code, executor=CheckPhpComplexity)


@pytest.fixture
def no_git_env(monkeypatch, tmp_path):
    """Keep git hermetic: no global/system config, never look above tmp_path."""
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
    monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path.resolve().parent))


# --- single-file <path> ------------------------------------------------------------


def test_single_file_directory_excludes_do_not_apply(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("vendor/tests/a.php",), PHP)

    run([str(tmp_path / "vendor" / "tests" / "a.php"), "--exclude", "tests,a.php", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["a.php"]


@pytest.mark.parametrize(
    ("flag", "glob", "selected"),
    [
        ("--ignore", "a.php", False),
        ("--ignore", "*.inc", True),
        ("--include", "a.*", True),
        ("--include", "tests/**", False),
    ],
)
def test_single_file_globs_match_the_file_name(tmp_path, capsys, echo_docker, flag, glob, selected):
    make_fixture_dir(tmp_path, ("tests/a.php",), PHP)

    assert run([str(tmp_path / "tests" / "a.php"), flag, glob, *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == (["a.php"] if selected else None)


# --- symlinks ----------------------------------------------------------------------


def test_symlinks_inside_outside_absolute_and_dangling(tmp_path, capsys, echo_docker):
    project = tmp_path / "project"
    make_fixture_dir(tmp_path, ("outside.php", "project/lib/real.php", "project/lib/abs.php"), PHP)
    (project / "rel.php").symlink_to("lib/real.php")
    (project / "abs_inside.php").symlink_to(project / "lib" / "abs.php")
    (project / "out.php").symlink_to(tmp_path / "outside.php")
    (project / "dangling.php").symlink_to(project / "missing.php")

    run([str(project), *IMAGE_ARGS])

    assert echo_docker.stdin() == ["lib/abs.php", "lib/real.php"]


def test_symlinked_single_file_is_resolved(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("real/target.php",), PHP)
    (tmp_path / "link.php").symlink_to(tmp_path / "real" / "target.php")

    run([str(tmp_path / "link.php"), *IMAGE_ARGS])

    assert echo_docker.stdin() == ["target.php"]
