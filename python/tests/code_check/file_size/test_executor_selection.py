"""File-selection tests (--ignore/--include/--exclude/--no-gitignore) for CheckFileSize."""

from __future__ import annotations

import pytest

from code_check.file_size.constants import Constants
from code_check.file_size.executor import CheckFileSize
from tests.code_check.support.fakes import spy_file_collector
from tests.code_check.support.files import make_fixture_dir

PROJECT_FILES = (
    "src/main.py", "src/util.js", "src/extern/lib.py", "docs/guide.txt", "README.md",
    "app.test.js",
)
EXCLUDED_PROJECT_FILES = ("src/main.py", "node_modules/pkg/index.js", "fixtures/data.txt")


def test_run_ignore_flag_is_repeatable_and_drops_matches(tmp_path, capsys):
    make_fixture_dir(tmp_path, PROJECT_FILES, "x\n")

    CheckFileSize().run([str(tmp_path), "--ignore", "*.test.js", "--ignore", "docs/**"])

    out = capsys.readouterr().out
    assert "main.py" in out
    assert "README.md" in out
    assert "app.test.js" not in out
    assert "guide.txt" not in out


def test_run_include_flag_combines_with_ext(tmp_path, capsys):
    make_fixture_dir(tmp_path, PROJECT_FILES, "x\n")

    CheckFileSize().run([str(tmp_path), "--include", "src/**", "--ext", ".py"])

    out = capsys.readouterr().out
    assert "main.py" in out
    assert "lib.py" in out
    assert "util.js" not in out
    assert "README.md" not in out


def test_run_ignore_wins_over_include(tmp_path, capsys):
    make_fixture_dir(tmp_path, PROJECT_FILES, "x\n")

    CheckFileSize().run([str(tmp_path), "--include", "src/**", "--ignore", "src/extern/"])

    out = capsys.readouterr().out
    assert "main.py" in out
    assert "util.js" in out
    assert "lib.py" not in out


def test_run_passes_glob_lists_to_collector(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path), "--ignore", "a", "--ignore", "b", "--include", "*.py"])

    assert (seen["ignore"], seen["include"], seen["gitignore"]) == (["a", "b"], ["*.py"], True)


def test_run_passes_empty_glob_lists_when_flags_absent(tmp_path, monkeypatch):
    (tmp_path / "a.py").write_text("x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path)])

    assert (seen["ignore"], seen["include"], seen["gitignore"]) == ([], [], True)


def test_run_everything_filtered_out_prints_no_files_and_exits_zero(tmp_path, capsys):
    file_path = tmp_path / "main.py"
    file_path.write_text("x\n")

    with pytest.raises(SystemExit) as exc_info:
        CheckFileSize().run([str(file_path), "--ignore", "main.*"])

    assert exc_info.value.code == 0
    assert "No files found for analysis." in capsys.readouterr().out


def test_run_exclude_adds_to_defaults(tmp_path, capsys, monkeypatch):
    make_fixture_dir(tmp_path, EXCLUDED_PROJECT_FILES, "x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path), "--exclude", "fixtures"])

    assert seen["excludes"] == [*Constants.DEFAULT_EXCLUDES, "fixtures"]
    out = capsys.readouterr().out
    assert "main.py" in out
    assert "index.js" not in out
    assert "data.txt" not in out


def test_run_without_exclude_uses_defaults(tmp_path, capsys, monkeypatch):
    make_fixture_dir(tmp_path, EXCLUDED_PROJECT_FILES, "x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path)])

    assert seen["excludes"] == Constants.DEFAULT_EXCLUDES
    out = capsys.readouterr().out
    assert "data.txt" in out
    assert "index.js" not in out


def test_run_no_default_excludes_walks_default_dirs(tmp_path, capsys, monkeypatch):
    make_fixture_dir(tmp_path, EXCLUDED_PROJECT_FILES, "x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path), "--no-default-excludes"])

    assert seen["excludes"] == []
    out = capsys.readouterr().out
    assert "index.js" in out
    assert "data.txt" in out


def test_run_no_default_excludes_with_exclude_only_skips_given(tmp_path, capsys):
    make_fixture_dir(tmp_path, EXCLUDED_PROJECT_FILES, "x\n")

    CheckFileSize().run([str(tmp_path), "--no-default-excludes", "--exclude", "fixtures"])

    out = capsys.readouterr().out
    assert "index.js" in out
    assert "main.py" in out
    assert "data.txt" not in out


def test_run_no_gitignore_reaches_collector_as_false(tmp_path, capsys, monkeypatch):
    (tmp_path / "a.py").write_text("x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path), "--no-gitignore"])

    assert seen["gitignore"] is False


def test_run_gitignore_is_on_by_default(tmp_path, capsys, monkeypatch):
    (tmp_path / "a.py").write_text("x\n")
    seen = spy_file_collector(monkeypatch)

    CheckFileSize().run([str(tmp_path)])

    assert seen["gitignore"] is True
