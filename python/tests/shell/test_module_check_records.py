"""``tingle module check``: hostile trees and records, and how files are hashed.

- A symlink or a folder at a recorded path is reported as changed and never
  followed.
- A ``vendor/<name>`` that is itself a symlink is corrupt as a whole.
- A record with an absolute path, a ``..`` path, an empty path or a path
  through a symlinked folder is corrupt, and no file outside
  ``vendor/<name>/`` is opened (the escape targets are FIFOs: opening one
  would hang the run).
- A module of many files is hashed in one batch: the number of hashing
  processes does not grow with the file count.
"""

import json
import os

import pytest

from tests.shell.support.install import CONTROL_RE, LOCK
from tests.shell.support.modules import RECORD_NAME, tree_state, write_record

REMEDY = "  → tingle module install --replace --force hello"


@pytest.fixture
def check(tingle_env, run_tingle):
    """Return ``check(*names) -> Result``: run ``tingle module check``, asserting it is read-only."""

    def _check(*names):
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)

        result = run_tingle(["module", "check", *names])

        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not CONTROL_RE.search(result.stdout)
        return result

    return _check


@pytest.fixture
def hello(make_module):
    """A module ``hello`` with one extra file ``lib.sh`` and a matching record."""
    made = make_module("hello")
    (made.folder / "lib.sh").write_text("lib\n")
    write_record(made.folder, source="default")
    return made


def lines(result):
    return result.stdout.splitlines()


def write_raw_record(made, *paths):
    """Replace the record of ``made`` with one that lists ``paths`` (any hash)."""
    files = [{"path": path, "sha256": "0" * 64} for path in paths]
    record = {"format": 1, "source": "default", "version": None, "zip_sha256": None}
    (made.folder / RECORD_NAME).write_text(json.dumps({**record, "files": files}))


# --- Symlinks and folders at a recorded path ------------------------------------------------


def test_a_symlink_at_a_recorded_path_is_changed(check, hello, tingle_env):
    target = tingle_env.outside / "lib.sh"
    target.write_text("lib\n")
    (hello.folder / "lib.sh").unlink()
    (hello.folder / "lib.sh").symlink_to(target)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        ["hello: drifted", "  changed: lib.sh"],
        "",
    )


def test_a_dangling_symlink_at_a_recorded_path_is_changed(check, hello, tingle_env):
    (hello.folder / "lib.sh").unlink()
    (hello.folder / "lib.sh").symlink_to(tingle_env.outside / "nowhere")

    assert lines(check()) == ["hello: drifted", "  changed: lib.sh"]


def test_a_symlink_to_a_pipe_is_never_opened(check, hello, tingle_env):
    pipe = tingle_env.outside / "pipe"
    os.mkfifo(pipe)
    (hello.folder / "lib.sh").unlink()
    (hello.folder / "lib.sh").symlink_to(pipe)

    assert lines(check()) == ["hello: drifted", "  changed: lib.sh"]


def test_a_folder_at_a_recorded_path_is_changed(check, hello):
    (hello.folder / "lib.sh").unlink()
    (hello.folder / "lib.sh").mkdir()

    assert lines(check()) == ["hello: drifted", "  changed: lib.sh"]


def test_a_pipe_at_a_recorded_path_is_changed(check, hello):
    (hello.folder / "lib.sh").unlink()
    os.mkfifo(hello.folder / "lib.sh")

    assert lines(check()) == ["hello: drifted", "  changed: lib.sh"]


# --- A symlinked module folder --------------------------------------------------------------


def test_a_symlinked_module_folder_is_corrupt(check, hello, tingle_env):
    """Nothing is read through ``vendor/<name>``, whatever the folder it points to holds."""
    elsewhere = tingle_env.outside / "hello"
    hello.folder.rename(elsewhere)
    hello.folder.symlink_to(elsewhere)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        ["hello: corrupt integrity record", REMEDY],
        "",
    )


def test_a_symlinked_module_folder_is_corrupt_when_named(check, hello, tingle_env):
    elsewhere = tingle_env.outside / "hello"
    hello.folder.rename(elsewhere)
    hello.folder.symlink_to(elsewhere)

    assert lines(check("hello")) == ["hello: corrupt integrity record", REMEDY]


def test_a_dangling_module_folder_symlink_is_corrupt(check, hello, tingle_env):
    hello.folder.rename(tingle_env.tmp / "gone")
    hello.folder.symlink_to(tingle_env.tmp / "gone-for-good")

    assert lines(check("hello")) == ["hello: corrupt integrity record", REMEDY]


def test_a_module_folder_that_is_a_file_is_corrupt(check, hello, tingle_env):
    hello.folder.rename(tingle_env.tmp / "gone")
    hello.folder.write_text("not a folder")

    assert lines(check("hello")) == ["hello: corrupt integrity record", REMEDY]


# --- Unsafe record paths --------------------------------------------------------------------


UNSAFE = {
    "absolute": "{outside}/pipe",
    "dotdot": "../../../outside/pipe",
    "dotdot-inside": "sub/../lib.sh",
    "empty": "",
    "through-symlink": "link/pipe",
}


@pytest.mark.parametrize("kind", sorted(UNSAFE))
def test_an_unsafe_path_makes_the_record_corrupt(check, hello, tingle_env, kind):
    """No file outside ``vendor/hello/`` is opened: the pipe in ``outside/`` would hang."""
    os.mkfifo(tingle_env.outside / "pipe")
    (hello.folder / "link").symlink_to(tingle_env.outside)
    write_raw_record(hello, "lib.sh", UNSAFE[kind].format(outside=tingle_env.outside))

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        ["hello: corrupt integrity record", REMEDY],
        "",
    )


def test_a_record_with_a_newline_in_a_path_is_corrupt(check, hello):
    write_raw_record(hello, "lib\nsh")

    assert lines(check()) == ["hello: corrupt integrity record", REMEDY]


def test_a_safe_path_with_a_dotdot_inside_a_name_is_fine(check, make_module):
    """``..`` only counts as a whole component: ``a..b`` is an ordinary name."""
    made = make_module("hello")
    (made.folder / "a..b").write_text("x")
    write_record(made.folder, source="default")

    assert lines(check()) == ["hello: ok"]


# --- Batched hashing ------------------------------------------------------------------------


@pytest.mark.parametrize("count", [3, 120])
def test_files_are_hashed_in_one_batch(check, make_module, fake_command, calls, count):
    """One ``sha256sum`` process, whatever the number of files."""
    made = make_module("hello")
    for number in range(count):
        (made.folder / f"file_{number:03}.sh").write_text(f"{number}\n")
    write_record(made.folder, source="default")
    fake_command("sha256sum", mode="spy")

    result = check()

    assert (result.code, lines(result)) == (0, ["hello: ok"])
    assert len(calls("sha256sum")) == 1
    assert len(calls("sha256sum")[0]) >= count


def test_a_drifted_file_among_many_is_found(check, make_module, fake_command, calls):
    made = make_module("hello")
    for number in range(60):
        (made.folder / f"file_{number:03}.sh").write_text(f"{number}\n")
    write_record(made.folder, source="default")
    (made.folder / "file_042.sh").write_text("edited\n")
    fake_command("sha256sum", mode="spy")

    result = check()

    assert (result.code, lines(result)) == (1, ["hello: drifted", "  changed: file_042.sh"])
    assert len(calls("sha256sum")) == 1
