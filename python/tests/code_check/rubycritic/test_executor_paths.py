"""Path resolution of CheckRubycritic: the target, its mount root and the readability checks."""

from __future__ import annotations

import os

import pytest

from code_check.rubycritic.errors import RubycriticError
from code_check.rubycritic.executor import CheckRubycritic

pytestmark = pytest.mark.usefixtures("fake_git")


# --- path resolution ---------------------------------------------------------------------


def test_resolve_target_directory_is_its_own_root(tmp_path):
    target, root = CheckRubycritic._resolve_target(str(tmp_path))

    assert target == tmp_path.resolve()
    assert root == tmp_path.resolve()


def test_resolve_target_file_root_is_parent(tmp_path):
    file_path = tmp_path / "a.rb"
    file_path.write_text("x\n")

    target, root = CheckRubycritic._resolve_target(str(file_path))

    assert target == file_path.resolve()
    assert root == tmp_path.resolve()


def test_resolve_target_unreadable_file(tmp_path, monkeypatch):
    file_path = tmp_path / "a.rb"
    file_path.write_text("x\n")
    modes = []

    def fake_access(path, mode):
        modes.append(mode)
        return False

    monkeypatch.setattr(os, "access", fake_access)

    with pytest.raises(RubycriticError) as exc_info:
        CheckRubycritic._resolve_target(str(file_path))

    assert exc_info.value.message == f"path not readable: {file_path.resolve()}"
    assert modes == [os.R_OK]


def test_resolve_target_directory_needs_read_and_execute(tmp_path, monkeypatch):
    modes = []

    def fake_access(path, mode):
        modes.append(mode)
        return mode == os.R_OK

    monkeypatch.setattr(os, "access", fake_access)

    with pytest.raises(RubycriticError, match="path not readable"):
        CheckRubycritic._resolve_target(str(tmp_path))

    assert modes == [os.R_OK | os.X_OK]


def test_resolve_target_colon_in_directory_root(tmp_path):
    target = tmp_path / "a:b"
    target.mkdir()

    with pytest.raises(RubycriticError) as exc_info:
        CheckRubycritic._resolve_target(str(target))

    assert exc_info.value.message == (
        f"cannot mount {target.resolve()}: Docker volume paths cannot contain ':'"
    )


def test_resolve_target_colon_in_file_parent(tmp_path):
    parent = tmp_path / "a:b"
    parent.mkdir()
    (parent / "x.rb").write_text("x\n")

    with pytest.raises(RubycriticError, match=r"cannot mount .*a:b: Docker volume"):
        CheckRubycritic._resolve_target(str(parent / "x.rb"))


def test_resolve_target_colon_in_file_name_only_is_fine(tmp_path):
    file_path = tmp_path / "a:b.rb"
    file_path.write_text("x\n")

    _target, root = CheckRubycritic._resolve_target(str(file_path))

    assert root == tmp_path.resolve()
