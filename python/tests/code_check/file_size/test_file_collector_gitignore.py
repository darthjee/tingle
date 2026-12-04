""".gitignore handling tests for code_check.file_size.file_collector.FileCollector."""

from __future__ import annotations

from pathlib import Path

from code_check.file_size.file_collector import FileCollector
from code_check.file_size.git_ignore import GitIgnored
from tests.code_check.file_size.projects import make_tree, rel


def test_collect_gitignore_drops_ignored_files_and_directories(tmp_path, fake_git):
    make_tree(tmp_path, "main.py", "debug.log", "dist/app.js", "dist/x/y.js")
    root = tmp_path.resolve()
    fake_git["result"] = GitIgnored({root / "debug.log"}, [root / "dist"])

    results = FileCollector([], None).collect(tmp_path)

    assert rel(tmp_path, results) == {"main.py"}
    assert fake_git["calls"] == [root]


def test_collect_gitignore_disabled_keeps_files_and_skips_git(tmp_path, fake_git):
    make_tree(tmp_path, "main.py", "debug.log", "dist/app.js")
    root = tmp_path.resolve()
    fake_git["result"] = GitIgnored({root / "debug.log"}, [root / "dist"])

    results = FileCollector([], None, gitignore=False).collect(tmp_path)

    assert rel(tmp_path, results) == {"main.py", "debug.log", "dist/app.js"}
    assert fake_git["calls"] == []


def test_collect_gitignore_none_drops_nothing(tmp_path, fake_git):
    make_tree(tmp_path, "main.py", "debug.log")

    results = FileCollector([], None).collect(tmp_path)

    assert rel(tmp_path, results) == {"main.py", "debug.log"}
    assert len(fake_git["calls"]) == 1


def test_collect_gitignore_single_file_uses_parent(tmp_path, fake_git):
    make_tree(tmp_path, "debug.log", "main.py")
    root = tmp_path.resolve()
    fake_git["result"] = GitIgnored({root / "debug.log"}, [])

    assert FileCollector([], None).collect(tmp_path / "debug.log") == []
    assert FileCollector([], None).collect(tmp_path / "main.py") == [tmp_path / "main.py"]
    assert fake_git["calls"] == [root, root]


def test_collect_gitignore_single_file_disabled(tmp_path, fake_git):
    make_tree(tmp_path, "debug.log")
    fake_git["result"] = GitIgnored({tmp_path.resolve() / "debug.log"}, [])

    collector = FileCollector([], None, gitignore=False)

    assert collector.collect(tmp_path / "debug.log") == [tmp_path / "debug.log"]
    assert fake_git["calls"] == []


def test_collect_gitignore_called_once_per_collect(tmp_path, fake_git):
    make_tree(tmp_path, "a.py", "b.py", "sub/c.py", "sub/d.py")

    collector = FileCollector([], None)
    collector.collect(tmp_path)
    collector.collect(tmp_path)

    assert len(fake_git["calls"]) == 2


def test_collect_gitignore_runs_after_excludes_and_before_globs(tmp_path, fake_git):
    make_tree(tmp_path, "keep.py", "gen.py", "vendor/lib.py")
    root = tmp_path.resolve()
    fake_git["result"] = GitIgnored({root / "gen.py"}, [])

    collector = FileCollector(["vendor"], None, include=["*.py"])

    assert rel(tmp_path, collector.collect(tmp_path)) == {"keep.py"}


def test_collect_gitignore_relative_target(tmp_path, fake_git, monkeypatch):
    make_tree(tmp_path, "main.py", "debug.log")
    fake_git["result"] = GitIgnored({tmp_path.resolve() / "debug.log"}, [])
    monkeypatch.chdir(tmp_path)

    results = FileCollector([], None).collect(Path("."))

    assert {p.as_posix() for p in results} == {"main.py"}
    assert fake_git["calls"] == [tmp_path.resolve()]
