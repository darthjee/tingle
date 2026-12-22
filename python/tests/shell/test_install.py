"""``tingle install``: the marker block in ``~/.bashrc`` (``shell/install/executor.sh``)."""

import os
import stat

from tests.shell.support.bashrc import END, START, block

NEW = "tingle installed. Run 'source {bashrc}' or restart your shell to start using it."
SAME = "tingle is already installed in {bashrc}"
UPDATED = (
    "tingle install updated in {bashrc} (now pointing to {folder}). "
    "Run 'source {bashrc}' or restart your shell to pick it up."
)
OLD_FOLDER = "/old/place/tingle"


def test_creates_bashrc_with_the_block(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"

    result = run_tingle(["install"])

    assert result.code == 0, result.stderr
    assert result.stdout == NEW.format(bashrc=bashrc) + "\n"
    assert bashrc.read_text() == "\n" + block(tingle_env.root)


def test_appends_the_block_to_an_existing_bashrc(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    bashrc.write_text("alias ll='ls -l'\n")

    result = run_tingle(["install"])

    assert result.code == 0, result.stderr
    assert result.stdout == NEW.format(bashrc=bashrc) + "\n"
    assert bashrc.read_text() == "alias ll='ls -l'\n\n" + block(tingle_env.root)


def test_already_installed_leaves_bashrc_untouched(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    content = "export A=1\n\n" + block(tingle_env.root) + "export B=2\n"
    bashrc.write_text(content)

    result = run_tingle(["install"])

    assert result.code == 0, result.stderr
    assert result.stdout == SAME.format(bashrc=bashrc) + "\n"
    assert bashrc.read_bytes() == content.encode()


def test_block_for_another_folder_is_rewritten_in_place(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    before = "export A=1\n\n"
    after = "export B=2\n"
    bashrc.write_text(before + block(OLD_FOLDER) + after)

    result = run_tingle(["install"])

    assert result.code == 0, result.stderr
    assert result.stdout == UPDATED.format(bashrc=bashrc, folder=tingle_env.root) + "\n"
    assert bashrc.read_text() == before + block(tingle_env.root) + after


def test_start_marker_without_end_marker_fails_and_changes_nothing(tingle_env, run_tingle):
    bashrc = tingle_env.home / ".bashrc"
    content = f"export A=1\n{START}\nexport PATH=/x\n"
    bashrc.write_text(content)

    result = run_tingle(["install"])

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
    target.write_text("export A=1\n")
    target.chmod(0o640)
    bashrc = tingle_env.home / ".bashrc"
    bashrc.symlink_to(target)

    result = run_tingle(["install"])

    assert result.code == 0, result.stderr
    assert bashrc.is_symlink()
    assert os.readlink(bashrc) == str(target)
    assert target.read_text() == "export A=1\n\n" + block(tingle_env.root)
    assert stat.S_IMODE(target.stat().st_mode) == 0o640
