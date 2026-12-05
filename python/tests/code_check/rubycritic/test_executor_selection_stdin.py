"""How the selection options and .gitignore shape the file list sent to the container."""

from __future__ import annotations

from functools import partial

import pytest

from code_check.file_size.git_ignore import GitIgnored
from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.rubycritic.sample_output import FIXTURE_FILES
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


# --- file list on stdin ------------------------------------------------------------------


def _stdin(docker):
    _args, kwargs = docker.get().run_call()
    return kwargs["input"].decode().splitlines()


def test_end_to_end_exclude_and_ignore_reflected_in_stdin(fixture_dir, capsys, docker):
    (fixture_dir / "spec").mkdir()
    (fixture_dir / "spec" / "a_spec.rb").write_text("x\n")
    (fixture_dir / "lib").mkdir()
    (fixture_dir / "lib" / "keep.rb").write_text("x\n")
    (fixture_dir / "lib" / "skip_me.rb").write_text("x\n")

    run([
        str(fixture_dir), "--image", "img", "--exclude", "spec",
        "--ignore", "lib/skip_*", "--ignore", "dup_*.rb",
    ])

    expected = sorted({*FIXTURE_FILES, "lib/keep.rb"} - {"dup_a.rb", "dup_b.rb"})
    assert _stdin(docker) == expected


def test_end_to_end_include_reflected_in_stdin(fixture_dir, capsys, docker):
    run([str(fixture_dir), "--image", "img", "--include", "dup_*", "--include", "*.txt"])

    assert _stdin(docker) == ["dup_a.rb", "dup_b.rb"]


def test_end_to_end_gitignore_on_by_default(fixture_dir, capsys, docker, fake_git):
    root = fixture_dir.resolve()
    fake_git["result"] = GitIgnored({root / "broken.rb"}, [])

    run([str(fixture_dir), "--image", "img"])

    assert "broken.rb" not in _stdin(docker)
    assert fake_git["calls"] == [root]


def test_end_to_end_no_gitignore_skips_git(fixture_dir, capsys, docker, fake_git):
    fake_git["result"] = GitIgnored({fixture_dir.resolve() / "broken.rb"}, [])

    run([str(fixture_dir), "--image", "img", "--no-gitignore"])

    assert "broken.rb" in _stdin(docker)
    assert fake_git["calls"] == []


def test_end_to_end_symlink_stdin_line_is_its_target(tmp_path, capsys, docker):
    root = tmp_path / "proj"
    (root / "lib").mkdir(parents=True)
    (root / "lib" / "real.rb").write_text("x\n")
    (root / "link.rb").symlink_to(root / "lib" / "real.rb")
    outside = tmp_path / "outside.rb"
    outside.write_text("x\n")
    (root / "out.rb").symlink_to(outside)

    run([str(root), "--image", "img"])

    assert _stdin(docker) == ["lib/real.rb"]
