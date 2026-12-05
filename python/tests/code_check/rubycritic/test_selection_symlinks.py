"""Unit tests for code_check.rubycritic.selection (single file with flags, and symlinks)."""

from __future__ import annotations

import pytest

from code_check.file_size.git_ignore import GitIgnored
from code_check.rubycritic.selection import (
    select_files,
)
from tests.code_check.rubycritic.selection_support import _touch

pytestmark = pytest.mark.usefixtures("fake_git")


# --- single file with flags --------------------------------------------------------


def test_single_file_extra_excludes_do_not_apply(tmp_path):
    _touch(tmp_path, "spec/a.rb")
    target = tmp_path / "spec" / "a.rb"

    selection = select_files(target, target.parent, excludes=["spec", "a.rb"])

    assert selection.lines == ["a.rb"]


def test_single_file_globs_match_the_file_name(tmp_path):
    _touch(tmp_path, "lib/a_spec.rb")
    target = tmp_path / "lib" / "a_spec.rb"

    assert select_files(target, target.parent, ignore=["*_spec.rb"]).lines == []
    assert select_files(target, target.parent, ignore=["lib/*_spec.rb"]).lines == ["a_spec.rb"]
    assert select_files(target, target.parent, include=["a_*"]).lines == ["a_spec.rb"]
    assert select_files(target, target.parent, include=["lib/**"]).lines == []


def test_single_file_gitignore_uses_parent(tmp_path, fake_git):
    _touch(tmp_path, "ignored.rb", "kept.rb")
    root = tmp_path.resolve()
    fake_git["result"] = GitIgnored({root / "ignored.rb"}, [])

    assert select_files(tmp_path / "ignored.rb", tmp_path).lines == []
    assert select_files(tmp_path / "kept.rb", tmp_path).lines == ["kept.rb"]
    assert fake_git["calls"] == [root, root]


# --- symlinks ----------------------------------------------------------------------


def test_relative_symlink_inside_is_reported_as_target_once(tmp_path):
    _touch(tmp_path, "lib/real.rb")
    (tmp_path / "link.rb").symlink_to("lib/real.rb")

    assert select_files(tmp_path, tmp_path).lines == ["lib/real.rb"]


def test_symlink_inside_kept_when_target_filtered_out(tmp_path):
    _touch(tmp_path, "tmp/real.rb")
    (tmp_path / "link.rb").symlink_to("tmp/real.rb")

    assert select_files(tmp_path, tmp_path).lines == ["tmp/real.rb"]


def test_absolute_symlink_inside_is_kept_as_target(tmp_path):
    _touch(tmp_path, "lib/real.rb")
    (tmp_path / "app").mkdir()
    (tmp_path / "app" / "link.rb").symlink_to((tmp_path / "lib" / "real.rb").resolve())

    assert select_files(tmp_path, tmp_path, ignore=["lib/**"]).lines == ["lib/real.rb"]


def test_symlink_outside_is_skipped(tmp_path):
    project = tmp_path / "project"
    _touch(tmp_path, "outside.rb", "project/a.rb")
    (project / "out.rb").symlink_to(tmp_path / "outside.rb")

    assert select_files(project, project).lines == ["a.rb"]


def test_dangling_symlink_is_skipped(tmp_path):
    _touch(tmp_path, "a.rb")
    (tmp_path / "dangling.rb").symlink_to(tmp_path / "missing.rb")

    assert select_files(tmp_path, tmp_path).lines == ["a.rb"]


def test_directory_symlink_is_not_walked(tmp_path):
    _touch(tmp_path, "lib/a.rb")
    (tmp_path / "linked").symlink_to(tmp_path / "lib", target_is_directory=True)

    assert select_files(tmp_path, tmp_path).lines == ["lib/a.rb"]


def test_single_file_symlink_outside_root_is_skipped(tmp_path):
    _touch(tmp_path, "outside.rb")
    (tmp_path / "project").mkdir()
    link = tmp_path / "project" / "link.rb"
    link.symlink_to(tmp_path / "outside.rb")

    assert select_files(link, link.parent).lines == []


def test_non_utf8_ruby_file_is_kept_with_flags(tmp_path):
    (tmp_path / "lib").mkdir()
    (tmp_path / "lib" / "bad.rb").write_bytes(b"\xff\xfe" + "é".encode() * 600)

    assert select_files(tmp_path, tmp_path, include=["lib/**"]).lines == ["lib/bad.rb"]
