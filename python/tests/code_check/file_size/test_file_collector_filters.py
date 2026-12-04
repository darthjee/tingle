"""Ignore/include/exclude glob tests for code_check.file_size.file_collector.FileCollector."""

from __future__ import annotations

from code_check.file_size.file_collector import FileCollector
from tests.code_check.file_size.projects import make_tree, rel


def test_collect_ignore_drops_unanchored_matches(tmp_path):
    make_tree(tmp_path, "a.test.js", "src/b.TEST.js", "src/c.js")

    collector = FileCollector([], None, ignore=["*.test.js"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"src/c.js"}


def test_collect_ignore_anchored_pattern(tmp_path):
    make_tree(tmp_path, "tests/fixtures/a.json", "tests/fixtures/x/b.json",
               "lib/tests/fixtures/c.json", "tests/test_a.py")

    collector = FileCollector([], None, ignore=["tests/fixtures/**"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {
        "lib/tests/fixtures/c.json", "tests/test_a.py",
    }


def test_collect_ignore_is_repeatable(tmp_path):
    make_tree(tmp_path, "docs/guide.txt", "README.md", "src/a.py")

    collector = FileCollector([], None, ignore=["docs/**", "*.md"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"src/a.py"}


def test_collect_include_keeps_only_matches(tmp_path):
    make_tree(tmp_path, "src/a.py", "src/x/b.js", "lib/c.py", "d.py")

    collector = FileCollector([], None, include=["src/**"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"src/a.py", "src/x/b.js"}


def test_collect_empty_include_list_keeps_everything(tmp_path):
    make_tree(tmp_path, "a.py", "b.js")

    collector = FileCollector([], None, include=[""])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"a.py", "b.js"}


def test_collect_include_and_ext_are_combined_with_and(tmp_path):
    make_tree(tmp_path, "src/a.py", "src/b.js", "lib/c.py")

    collector = FileCollector([], [".py"], include=["src/**"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"src/a.py"}


def test_collect_ignore_wins_over_include(tmp_path):
    make_tree(tmp_path, "src/a.py", "src/vendor/b.py", "lib/c.py")

    collector = FileCollector([], None, include=["src/**"], ignore=["src/vendor/"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"src/a.py"}


def test_collect_globs_still_skip_binary_files(tmp_path):
    make_tree(tmp_path, "src/a.py")
    (tmp_path / "src" / "b.png").write_bytes(b"\x00\x01")

    collector = FileCollector([], None, include=["src/**"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"src/a.py"}


def test_collect_single_file_ignore_matches_on_name(tmp_path):
    file_path = tmp_path / "main.py"
    file_path.write_text("x\n")

    assert FileCollector([], None, ignore=["main.*"]).collect(file_path) == []
    assert FileCollector([], None, ignore=["other.*"]).collect(file_path) == [file_path]


def test_collect_single_file_include_matches_on_name(tmp_path):
    file_path = tmp_path / "main.py"
    file_path.write_text("x\n")

    assert FileCollector([], None, include=["*.py"]).collect(file_path) == [file_path]
    assert FileCollector([], None, include=["*.js"]).collect(file_path) == []


def test_collect_exclude_ignores_components_above_target(tmp_path):
    target = tmp_path / "build" / "proj"
    make_tree(target, "a.py", "src/b.py")

    collector = FileCollector(["build"], None)

    assert rel(target, collector.collect(target)) == {"a.py", "src/b.py"}


def test_collect_exclude_matches_whole_components_only(tmp_path):
    make_tree(tmp_path, "build/x.js", "a/build/y.js", "builder/z.js", "a/rebuild.js")

    collector = FileCollector(["build"], None)

    assert rel(tmp_path, collector.collect(tmp_path)) == {"builder/z.js", "a/rebuild.js"}


def test_collect_exclude_is_case_insensitive_both_ways(tmp_path):
    make_tree(tmp_path, "Build/x.js", "a/BUILD/y.js", "keep.js")

    assert rel(tmp_path, FileCollector(["build"], None).collect(tmp_path)) == {"keep.js"}
    assert rel(tmp_path, FileCollector(["BuIlD"], None).collect(tmp_path)) == {"keep.js"}


def test_collect_single_file_inside_excluded_dir_is_returned(tmp_path):
    make_tree(tmp_path, "node_modules/pkg/index.js")
    file_path = tmp_path / "node_modules" / "pkg" / "index.js"

    collector = FileCollector(["node_modules"], None)

    assert collector.collect(file_path) == [file_path]
