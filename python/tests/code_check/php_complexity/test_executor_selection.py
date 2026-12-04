"""File-selection tests for code_check.php_complexity.executor.CheckPhpComplexity.

Docker is mocked: the fake container echoes back one entry per line it reads
on stdin, so each test asserts on the file list the executor sent. git is real
(no `GitIgnore` stub here); the `.gitignore` tests live in
test_executor_selection_gitignore.py.
"""

from __future__ import annotations

from functools import partial

import pytest

from code_check.php_complexity.constants import Constants
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import make_fixture_dir

NO_FILES = CheckPhpComplexity.NO_FILES_MESSAGE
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


# --- --exclude ---------------------------------------------------------------------


def test_exclude_adds_to_the_defaults(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", "tests/a.php", "fixtures/b.php", "vendor/c.php"), PHP)

    assert run([str(tmp_path), "--exclude", "tests,fixtures", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["keep.php"]


def test_second_exclude_replaces_the_first(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", "tests/a.php", "fixtures/b.php"), PHP)

    run([str(tmp_path), "--exclude", "tests", "--exclude", "fixtures", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.php", "tests/a.php"]


def test_blank_exclude_entries_are_dropped(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", "tests/a.php"), PHP)

    assert run([str(tmp_path), "--exclude", " , tests ,,", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["keep.php"]


def test_exclude_is_case_insensitive(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", "Tests/a.php"), PHP)

    run([str(tmp_path), "--exclude", "tests", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.php"]


def test_exclude_bootstrap_cache_matches_nothing(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("bootstrap/cache/services.php", "keep.php"), PHP)

    run([str(tmp_path), "--no-default-excludes", "--exclude", "bootstrap/cache", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["bootstrap/cache/services.php", "keep.php"]


def test_default_excludes_constant_is_used(tmp_path, capsys, echo_docker):
    excluded = (f"{name}/x.php" for name in Constants.DEFAULT_EXCLUDES)
    make_fixture_dir(tmp_path, ("keep.php", *excluded), PHP)

    run([str(tmp_path), "--exclude", "extra", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.php"]


# --- --no-default-excludes ---------------------------------------------------------


DEFAULT_SKIPPED = ("vendor/a.php", "storage/b.php", "bootstrap/cache/services.php")


def test_default_run_skips_vendor_storage_and_bootstrap_cache(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", *DEFAULT_SKIPPED), PHP)

    run([str(tmp_path), *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.php"]


def test_no_default_excludes_alone(tmp_path, capsys, echo_docker):
    names = ("keep.php", "welcome.blade.php", "views/V.BLADE.PHP", *DEFAULT_SKIPPED)
    make_fixture_dir(tmp_path, names, PHP)

    run([str(tmp_path), "--no-default-excludes", *IMAGE_ARGS])

    assert echo_docker.stdin() == [
        "bootstrap/cache/services.php", "keep.php", "storage/b.php", "vendor/a.php",
    ]


def test_no_default_excludes_with_exclude(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", "welcome.blade.php", *DEFAULT_SKIPPED), PHP)

    run([str(tmp_path), "--no-default-excludes", "--exclude", "vendor", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["bootstrap/cache/services.php", "keep.php", "storage/b.php"]


# --- Blade templates ---------------------------------------------------------------


@pytest.mark.parametrize("name", ["welcome.blade.php", "View.BLADE.PHP", "x.Blade.Php"])
def test_blade_templates_are_skipped_in_any_case(tmp_path, capsys, echo_docker, name):
    make_fixture_dir(tmp_path, ("keep.php", f"views/{name}"), PHP)

    run([str(tmp_path), *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.php"]


def test_include_does_not_rescue_blade_templates(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("keep.php", "views/welcome.blade.php", "View.BLADE.PHP"), PHP)

    assert run([str(tmp_path), "--include", "**/*.blade.php", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() is None
    assert NO_FILES in capsys.readouterr().out


@pytest.mark.parametrize("extra", [[], ["--no-default-excludes"]])
def test_blade_single_file_is_skipped(tmp_path, capsys, echo_docker, extra):
    make_fixture_dir(tmp_path, ("welcome.blade.php",), PHP)

    assert run([str(tmp_path / "welcome.blade.php"), *extra, *IMAGE_ARGS]) == 0

    assert echo_docker.calls == []
    assert NO_FILES in capsys.readouterr().out


# --- bootstrap/cache ---------------------------------------------------------------


@pytest.mark.parametrize(
    ("rel", "selected"),
    [
        ("bootstrap/cache/services.php", False),
        ("app/Bootstrap/Cache/x.php", False),
        ("bootstrap/cache/deep/x.php", False),
        ("bootstrap/app.php", True),
        ("cache/bootstrap/x.php", True),
        ("bootstrap/other/cache/x.php", True),
        ("bootstrap/cache.php", True),
    ],
)
def test_bootstrap_cache_rule(tmp_path, capsys, echo_docker, rel, selected):
    make_fixture_dir(tmp_path, ("keep.php", rel), PHP)

    run([str(tmp_path), *IMAGE_ARGS])

    assert echo_docker.stdin() == sorted(["keep.php", *([rel] if selected else [])])


def test_path_inside_a_cache_directory_keeps_its_files(tmp_path, capsys, echo_docker):
    names = ("app/bootstrap/cache/services.php", "app/bootstrap/cache/packages.php")
    make_fixture_dir(tmp_path, names, PHP)

    run([str(tmp_path / "app" / "bootstrap" / "cache"), *IMAGE_ARGS])

    assert echo_docker.stdin() == ["packages.php", "services.php"]


def test_single_file_under_bootstrap_cache_is_analysed(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("bootstrap/cache/services.php",), PHP)

    assert run([str(tmp_path / "bootstrap" / "cache" / "services.php"), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["services.php"]


# --- --ignore and --include --------------------------------------------------------


def test_ignore_is_repeatable(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("src/a.php", "src/aTest.php", "tests/b.php"), PHP)

    run([str(tmp_path), "--ignore", "**/*Test.php", "--ignore", "tests/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["src/a.php"]


def test_include_is_repeatable(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("src/a.php", "lib/b.php", "scripts/c.php"), PHP)

    run([str(tmp_path), "--include", "src/**", "--include", "lib/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["lib/b.php", "src/a.php"]


def test_globs_are_case_insensitive(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("Src/A.php", "lib/b.php"), PHP)

    run([str(tmp_path), "--include", "src/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["Src/A.php"]


def test_include_and_extension_must_both_match(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("a.php", "data.json", "page.phtml", "lib.inc"), PHP)

    args = ["--include", "**/*.json", "--include", "*.phtml", "--include", "*.inc"]
    assert run([str(tmp_path), *args, *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() is None
    assert NO_FILES in capsys.readouterr().out


def test_ignore_wins_over_include(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("src/a.php", "src/b.php"), PHP)

    run([str(tmp_path), "--include", "src/**", "--ignore", "src/b.php", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["src/a.php"]


def test_include_does_not_rescue_excluded_directories(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("vendor/a.php", "lib/b.php"), PHP)

    run([str(tmp_path), "--include", "vendor/**", "--include", "lib/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["lib/b.php"]


def test_include_does_not_rescue_bootstrap_cache(tmp_path, capsys, echo_docker):
    make_fixture_dir(tmp_path, ("bootstrap/cache/services.php", "bootstrap/app.php"), PHP)

    run([str(tmp_path), "--include", "bootstrap/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["bootstrap/app.php"]


# --- extensions --------------------------------------------------------------------


def test_upper_case_extension_is_selected(tmp_path, capsys, echo_docker):
    names = ("UPPER.PHP", "Mixed.Php", "a.php3", "b.php8", "c.phtml", "d.inc")
    make_fixture_dir(tmp_path, names, PHP)

    run([str(tmp_path), *IMAGE_ARGS])

    assert echo_docker.stdin() == ["Mixed.Php", "UPPER.PHP"]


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
