"""End-to-end runs of CheckFileSize inside a temporary git repository."""

from __future__ import annotations

import shutil
import subprocess

import pytest

from code_check.file_size.executor import CheckFileSize


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
class TestRunInGitRepository:
    """End-to-end runs inside a temporary git repository."""

    @pytest.fixture
    def repo(self, tmp_path, monkeypatch):
        monkeypatch.setenv("GIT_CONFIG_GLOBAL", "/dev/null")
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        repo = tmp_path / "repo"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q"], check=True, capture_output=True)
        (repo / ".gitignore").write_text("*.log\n")
        (repo / "main.py").write_text("print('hi')\n")
        (repo / "debug.log").write_text("noise\n")
        (repo / "keep.log").write_text("tracked\n")
        subprocess.run(
            ["git", "-C", str(repo), "add", "-f", "keep.log"], check=True, capture_output=True
        )
        return repo

    def test_ignored_untracked_file_is_skipped_by_default(self, repo, capsys):
        CheckFileSize().run([str(repo)])

        out = capsys.readouterr().out
        assert "main.py" in out
        assert "keep.log" in out
        assert "debug.log" not in out

    def test_no_gitignore_analyses_ignored_file(self, repo, capsys):
        CheckFileSize().run([str(repo), "--no-gitignore"])

        assert "debug.log" in capsys.readouterr().out

    def test_ignored_single_file_target_finds_nothing(self, repo, capsys):
        with pytest.raises(SystemExit) as exc:
            CheckFileSize().run([str(repo / "debug.log")])

        assert exc.value.code == 0
        assert "No files found" in capsys.readouterr().out

    def test_relative_path_target(self, repo, capsys, monkeypatch):
        monkeypatch.chdir(repo)

        CheckFileSize().run(["."])

        out = capsys.readouterr().out
        assert "main.py" in out
        assert "debug.log" not in out
