"""File-selection tests for code_check.js_complexity.executor.CheckJsComplexity.

Docker is mocked: the fake container echoes back one entry per line it reads
on stdin, so each test asserts on the file list the executor sent. git is real
(no `GitIgnore` stub here); the `.gitignore` tests live in
test_executor_selection_gitignore.py.
"""

from __future__ import annotations

from functools import partial

import pytest

from code_check.js_complexity.constants import Constants
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import write_config

IMAGE_ARGS = ["--image", "img"]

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


# --- --exclude ----------------------------------------------------------------------


def test_exclude_adds_to_the_defaults(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "test/a.js", "fixtures/b.js", "dist/c.js")

    assert run([str(tmp_path), "--exclude", "test,fixtures", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["keep.js"]


def test_second_exclude_replaces_the_first(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "test/a.js", "fixtures/b.js")

    run([str(tmp_path), "--exclude", "test", "--exclude", "fixtures", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.js", "test/a.js"]


def test_blank_exclude_entries_are_dropped(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "test/a.js")

    assert run([str(tmp_path), "--exclude", " , test ,,", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["keep.js"]


def test_default_excludes_constant_is_used(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", *(f"{name}/x.js" for name in Constants.DEFAULT_EXCLUDES))

    run([str(tmp_path), "--exclude", "extra", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["keep.js"]


# --- --no-default-excludes ----------------------------------------------------------


def test_no_default_excludes_alone(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "dist/a.js", "vendor/b.js")

    run([str(tmp_path), "--no-default-excludes", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["dist/a.js", "keep.js", "vendor/b.js"]


def test_no_default_excludes_with_exclude(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "dist/a.js", "vendor/b.js")

    run([str(tmp_path), "--no-default-excludes", "--exclude", "vendor", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["dist/a.js", "keep.js"]


def test_no_default_excludes_still_skips_declaration_files(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.ts", "types.d.ts", "dist/a.d.mts", "dist/b.ts")

    run([str(tmp_path), "--no-default-excludes", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["dist/b.ts", "keep.ts"]


# --- minified bundles ---------------------------------------------------------------


def test_minified_bundles_are_skipped_by_default(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "app.min.js", "lib/B.MIN.MJS", "c.Min.Cjs", "d.min.ts")

    assert run([str(tmp_path), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["d.min.ts", "keep.js"]


def test_no_default_excludes_keeps_minified_bundles(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "app.min.js", "lib/B.MIN.MJS", "types.d.ts")

    assert run([str(tmp_path), "--no-default-excludes", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["app.min.js", "keep.js", "lib/B.MIN.MJS"]


def test_config_no_default_excludes_keeps_minified_bundles(tmp_path, capsys, echo_docker):
    write_config({"js_complexity": {"no_default_excludes": True}})
    _touch(tmp_path, "keep.js", "app.min.js")

    assert run([str(tmp_path), *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["app.min.js", "keep.js"]


def test_include_does_not_rescue_minified_bundles(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "keep.js", "app.min.js", "lib/b.min.js")

    assert run([str(tmp_path), "--include", "**/*.min.js", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() is None
    assert CheckJsComplexity.NO_FILES_MESSAGE in capsys.readouterr().out


def test_minified_single_file_is_skipped(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "bundle.min.js")

    assert run([str(tmp_path / "bundle.min.js"), *IMAGE_ARGS]) == 0

    assert echo_docker.calls == []
    assert CheckJsComplexity.NO_FILES_MESSAGE in capsys.readouterr().out


def test_minified_single_file_with_no_default_excludes_is_analysed(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "bundle.min.js")

    assert run([str(tmp_path / "bundle.min.js"), "--no-default-excludes", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == ["bundle.min.js"]


# --- --ignore and --include ---------------------------------------------------------


def test_ignore_is_repeatable(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "src/a.ts", "src/a.test.ts", "src/b.spec.js")

    run([str(tmp_path), "--ignore", "**/*.test.ts", "--ignore", "**/*.spec.js", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["src/a.ts"]


def test_include_is_repeatable(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "src/a.ts", "lib/b.js", "scripts/c.js")

    run([str(tmp_path), "--include", "src/**", "--include", "lib/**", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["lib/b.js", "src/a.ts"]


def test_include_and_extensions_must_both_match(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "a.js", "data.json")

    assert run([str(tmp_path), "--include", "**/*.json", *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() is None
    assert "No JavaScript/TypeScript files found for analysis." in capsys.readouterr().out


def test_include_does_not_rescue_declaration_files(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "a.ts", "types.d.ts")

    run([str(tmp_path), "--include", "*.ts", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["a.ts"]


# --- single-file <path> -------------------------------------------------------------


def test_single_file_directory_excludes_do_not_apply(tmp_path, capsys, echo_docker):
    _touch(tmp_path, "test/a.js")

    run([str(tmp_path / "test" / "a.js"), "--exclude", "test,a.js", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["a.js"]


@pytest.mark.parametrize(
    ("flag", "glob", "selected"),
    [
        ("--ignore", "a.js", False),
        ("--ignore", "*.ts", True),
        ("--include", "a.*", True),
        ("--include", "test/**", False),
    ],
)
def test_single_file_globs_match_the_file_name(tmp_path, capsys, echo_docker, flag, glob, selected):
    _touch(tmp_path, "test/a.js")

    assert run([str(tmp_path / "test" / "a.js"), flag, glob, *IMAGE_ARGS]) == 0

    assert echo_docker.stdin() == (["a.js"] if selected else None)


# --- symlinks -----------------------------------------------------------------------


def test_symlinks_inside_outside_absolute_and_dangling(tmp_path, capsys, echo_docker):
    project = tmp_path / "project"
    _touch(tmp_path, "outside.js", "project/lib/real.js", "project/lib/abs.ts")
    (project / "rel.js").symlink_to("lib/real.js")
    (project / "abs_inside.ts").symlink_to(project / "lib" / "abs.ts")
    (project / "out.js").symlink_to(tmp_path / "outside.js")
    (project / "dangling.js").symlink_to(project / "missing.js")

    run([str(project), "--no-default-excludes", *IMAGE_ARGS])

    assert echo_docker.stdin() == ["lib/abs.ts", "lib/real.js"]
