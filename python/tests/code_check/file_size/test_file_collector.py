"""Unit tests for code_check.file_size.file_collector.FileCollector."""

from __future__ import annotations

import os

import pytest

from code_check.file_size.file_collector import FileCollector
from tests.code_check.file_size.projects import make_tree, rel


def test_collect_single_file_not_binary_returns_it(tmp_path):
    file_path = tmp_path / "sample.py"
    file_path.write_text("print('hi')\n")

    collector = FileCollector([], None)

    assert collector.collect(file_path) == [file_path]


def test_collect_single_file_binary_returns_empty(tmp_path):
    file_path = tmp_path / "image.png"
    file_path.write_bytes(b"\x00\x01\x02")

    collector = FileCollector([], None)

    assert collector.collect(file_path) == []


def test_collect_directory_recurses_and_skips_directories(tmp_path):
    (tmp_path / "sub").mkdir()
    (tmp_path / "sub" / "a.py").write_text("a\n")
    (tmp_path / "b.py").write_text("b\n")

    collector = FileCollector([], None)
    results = collector.collect(tmp_path)

    assert set(results) == {tmp_path / "sub" / "a.py", tmp_path / "b.py"}
    assert all(p.is_file() for p in results)


def test_collect_excludes_directory_component_case_insensitive(tmp_path):
    (tmp_path / "Node_Modules").mkdir()
    (tmp_path / "Node_Modules" / "lib.js").write_text("x\n")
    (tmp_path / "app.js").write_text("y\n")

    collector = FileCollector(["node_modules"], None)
    results = collector.collect(tmp_path)

    assert results == [tmp_path / "app.js"]


def test_collect_filters_by_extension_case_insensitive(tmp_path):
    (tmp_path / "a.py").write_text("a\n")
    (tmp_path / "b.JS").write_text("b\n")
    (tmp_path / "c.txt").write_text("c\n")

    collector = FileCollector([], [".py", ".js"])
    results = collector.collect(tmp_path)

    assert set(results) == {tmp_path / "a.py", tmp_path / "b.JS"}


def test_collect_no_extension_filter_when_none_passed(tmp_path):
    (tmp_path / "a.py").write_text("a\n")
    (tmp_path / "b.txt").write_text("b\n")

    collector = FileCollector([], None)
    results = collector.collect(tmp_path)

    assert set(results) == {tmp_path / "a.py", tmp_path / "b.txt"}


def test_collect_excludes_binary_files_in_directory(tmp_path):
    (tmp_path / "keep.py").write_text("a\n")
    (tmp_path / "skip.png").write_bytes(b"\x00\x01")

    collector = FileCollector([], None)
    results = collector.collect(tmp_path)

    assert results == [tmp_path / "keep.py"]


def test_collect_empty_directory_returns_empty_list(tmp_path):
    collector = FileCollector([], None)

    assert collector.collect(tmp_path) == []


def test_collect_nonexistent_path_returns_empty_list(tmp_path):
    missing = tmp_path / "does-not-exist"
    collector = FileCollector([], None)

    assert collector.collect(missing) == []


@pytest.mark.skipif(os.geteuid() == 0, reason="root ignores permission bits; run as non-root")
def test_collect_skips_permission_denied_subdirectory(tmp_path):
    denied = tmp_path / "denied"
    denied.mkdir()
    (denied / "secret.py").write_text("secret\n")
    (tmp_path / "visible.py").write_text("visible\n")

    denied.chmod(0o000)
    try:
        collector = FileCollector([], None)
        results = collector.collect(tmp_path)
    finally:
        denied.chmod(0o755)

    assert results == [tmp_path / "visible.py"]


def _non_utf8_rb(path):
    path.write_bytes(b"puts '\xff\xfe'\n")
    return path


def test_collect_binary_check_default_skips_non_utf8_file_in_directory(tmp_path):
    _non_utf8_rb(tmp_path / "bad.rb")
    (tmp_path / "good.rb").write_text("puts 1\n")

    collector = FileCollector([], [".rb"])

    assert collector.collect(tmp_path) == [tmp_path / "good.rb"]


def test_collect_binary_check_false_keeps_non_utf8_file_in_directory(tmp_path):
    bad = _non_utf8_rb(tmp_path / "bad.rb")
    good = tmp_path / "good.rb"
    good.write_text("puts 1\n")

    collector = FileCollector([], [".rb"], binary_check=False)

    assert set(collector.collect(tmp_path)) == {bad, good}


def test_collect_binary_check_default_skips_single_non_utf8_file(tmp_path):
    bad = _non_utf8_rb(tmp_path / "bad.rb")

    assert FileCollector([], [".rb"]).collect(bad) == []


def test_collect_binary_check_false_keeps_single_non_utf8_file(tmp_path):
    bad = _non_utf8_rb(tmp_path / "bad.rb")

    assert FileCollector([], [".rb"], binary_check=False).collect(bad) == [bad]


def test_collect_binary_check_false_still_applies_extension_filter(tmp_path):
    (tmp_path / "image.png").write_bytes(b"\x00\x01")
    (tmp_path / "a.rb").write_text("x\n")

    collector = FileCollector([], [".rb"], binary_check=False)

    assert collector.collect(tmp_path) == [tmp_path / "a.rb"]


# --- outside_symlinks --------------------------------------------------------------


def _symlink_tree(tmp_path):
    project = tmp_path / "project"
    make_tree(tmp_path, "outside.py", "project/a.py")
    (project / "in.py").symlink_to("a.py")
    (project / "out.py").symlink_to(tmp_path / "outside.py")
    (project / "dangling.py").symlink_to(tmp_path / "missing.py")
    return project


def test_collect_outside_symlinks_default_keeps_outside_links(tmp_path):
    project = _symlink_tree(tmp_path)

    results = FileCollector([], None, gitignore=False).collect(project)

    assert rel(project, results) == {"a.py", "in.py", "out.py"}


def test_collect_outside_symlinks_false_drops_outside_and_dangling(tmp_path):
    project = _symlink_tree(tmp_path)

    collector = FileCollector([], None, gitignore=False, outside_symlinks=False)
    results = collector.collect(project)

    assert rel(project, results) == {"a.py", "in.py"}
    # The link path itself is returned, not its target.
    assert project / "in.py" in results


def test_collect_outside_symlinks_false_single_file(tmp_path):
    project = _symlink_tree(tmp_path)
    collector = FileCollector([], None, gitignore=False, outside_symlinks=False)

    assert collector.collect(project / "out.py") == []
    assert collector.collect(project / "in.py") == [project / "in.py"]
    assert collector.collect(project / "a.py") == [project / "a.py"]


def test_collect_outside_symlinks_false_filters_on_link_path(tmp_path):
    project = _symlink_tree(tmp_path)
    collector = FileCollector(
        [], None, ignore=["a.py"], gitignore=False, outside_symlinks=False
    )

    assert rel(project, collector.collect(project)) == {"in.py"}
