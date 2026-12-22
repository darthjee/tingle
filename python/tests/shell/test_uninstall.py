"""``tingle uninstall``: removing the marker block from ``~/.bashrc`` (``shell/uninstall/executor.sh``)."""

import os
import stat

from tests.shell.support.bashrc import END, START, block

NOT_INSTALLED = "tingle is not installed in {bashrc}"
REMOVED = (
    "tingle uninstalled from {bashrc}. Restart your shell to drop it from PATH. "
    "The tingle folder ({folder}) was left in place; delete it manually if you no longer need it."
)


def test_no_bashrc_reports_not_installed_and_creates_nothing(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"

    result = run_tingle(["uninstall"])

    assert result.code == 0, result.stderr
    assert result.stdout == NOT_INSTALLED.format(bashrc=bashrc) + "\n"
    assert not bashrc.exists()


def test_bashrc_without_block_is_left_untouched(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    content = "export A=1\n\nalias ll='ls -l'\n"
    bashrc.write_text(content)

    result = run_tingle(["uninstall"])

    assert result.code == 0, result.stderr
    assert result.stdout == NOT_INSTALLED.format(bashrc=bashrc) + "\n"
    assert bashrc.read_bytes() == content.encode()


def test_removes_the_block_and_the_blank_line_before_it(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    bashrc.write_text("export A=1\n\n\n" + block(tingle_env.root) + "export B=2\n")

    result = run_tingle(["uninstall"])

    assert result.code == 0, result.stderr
    assert result.stdout == REMOVED.format(bashrc=bashrc, folder=tingle_env.root) + "\n"
    assert bashrc.read_text() == "export A=1\n\nexport B=2\n"
    assert tingle_env.root.is_dir()


def test_start_marker_without_end_marker_fails_and_changes_nothing(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    content = f"export A=1\n\n{START}\nexport PATH=/x\n"
    bashrc.write_text(content)

    result = run_tingle(["uninstall"])

    assert result.code != 0
    assert result.stdout == ""
    assert result.stderr.startswith("Error: ")
    assert f"'{START}'" in result.stderr
    assert f"'{END}'" in result.stderr
    assert f"Fix {bashrc} by hand" in result.stderr
    assert bashrc.read_text() == content


def test_symlinked_bashrc_is_written_through(tingle_env, run_tingle):
    target = tingle_env.tmp / "dotfiles" / "bashrc"
    target.parent.mkdir()
    target.write_text("export A=1\n\n" + block(tingle_env.root))
    target.chmod(0o640)
    bashrc = tingle_env.home / ".bashrc"
    bashrc.symlink_to(target)

    result = run_tingle(["uninstall"])

    assert result.code == 0, result.stderr
    assert bashrc.is_symlink()
    assert os.readlink(bashrc) == str(target)
    assert target.read_text() == "export A=1\n"
    assert stat.S_IMODE(target.stat().st_mode) == 0o640


def test_install_then_uninstall_restores_the_original_bytes(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    original = b"# my rc\nexport A=1\n\nalias ll='ls -l'\n"
    bashrc.write_bytes(original)

    assert run_tingle(["install"]).code == 0
    assert bashrc.read_bytes() != original
    result = run_tingle(["uninstall"])

    assert result.code == 0, result.stderr
    assert bashrc.read_bytes() == original
