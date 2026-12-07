"""``tingle module remove`` (module-remove.md; install-guard "Recovery step", "Lock").

``module_remove_main`` is driven through ``call_fn`` with the request globals
set after sourcing, and the whole command through ``run_tingle``. Failures of
the removal steps are injected through the ``mv``/``rm`` rules (``PATH``
shims). Escape targets are FIFOs in ``outside/``: opening one would hang the
run, so a test that finishes proves it was never opened. Every test runs on
both lanes (Debian with GNU tools, Alpine with bash 3.2 and busybox).
"""

import json
import os
import shutil
import subprocess

import pytest

from tests.shell.support import fakes
from tests.shell.support.env import base_env
from tests.shell.support.install import LOCK, remove_msg
from tests.shell.support.modules import RECORD_NAME, module_driver, tree_state, write_record
from tests.shell.test_module_write import leftovers, make_old_state, make_staging

NAME = "hello"
MAP = f"*/commands/vendor/{NAME}.json"
FOLDER = f"*/vendor/{NAME}"
TRASH = f"*/vendor/.{NAME}.tingle-trash"

# The argument shapes of each removal step (as the shims see them).
STEP1_RM = f"-f -- {MAP}"
STEP2_MV = f"-- {FOLDER} {TRASH}"
STEP3_RM = f"-rf -- {TRASH}"

REMOVED = f"Removed {NAME} (commands: hello, hi)"
ORPHAN_MAP = f"Removed orphan map for {NAME}"
ORPHAN_FOLDER = f"Removed orphan folder vendor/{NAME}/"
LEFTOVERS = f"Removed leftovers of {NAME}"
RECOVER = f"Would recover {NAME} from an interrupted replacement"
NOT_INSTALLED = remove_msg(f"{NAME} is not installed")
TRASH_WARNING = remove_msg(
    f"vendor/.{NAME}.tingle-trash/ was left behind; the next install or remove of {NAME} deletes it"
)


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def remove(tingle_env, call_fn):
    """Return ``remove(name=NAME, root=None, env=None, timeout=30, **request) -> Result``.

    Runs ``module_remove_main <root> <name>`` of the copied root's
    ``install/module.sh`` with ``check`` and ``force`` set after sourcing.
    """

    def _remove(name=NAME, root=None, env=None, timeout=30, **request):
        library = tingle_env.root / "install" / "module.sh"
        driver = module_driver(tingle_env.tmp, library, **request)
        return call_fn(
            driver, "module_remove_main", root or tingle_env.root, name, env=env, timeout=timeout
        )

    return _remove


@pytest.fixture
def removed(tingle_env, remove):
    """Return ``removed(*lines, name=NAME, **request)``: run ``remove`` and assert success.

    Exit 0, stdout exactly ``lines``, nothing on stderr, no lock and no
    temporary folder left behind.
    """

    def _removed(*lines, name=NAME, **request):
        result = remove(name, **request)
        assert result.code == 0, result.stderr
        assert result.stdout.splitlines() == list(lines)
        assert result.stderr == ""
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        return result

    return _removed


@pytest.fixture
def remove_refused(tingle_env, remove):
    """Return ``remove_refused(*lines, name=NAME, stdout="", **request)``: assert a refusal.

    Exit 1, ``stdout``, stderr exactly ``lines``, and nothing deleted: the root
    and ``outside/`` are byte-identical, ``TMPDIR`` is empty and no lock was
    left or taken away.
    """

    def _refused(*lines, name=NAME, stdout="", **request):
        had_lock = (tingle_env.root / LOCK).exists()
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)
        result = remove(name, **request)
        assert result.code == 1, result.stderr
        assert result.stdout == stdout
        assert result.stderr.splitlines() == list(lines)
        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert (tingle_env.root / LOCK).exists() == had_lock
        return result

    return _refused


@pytest.fixture
def module(tingle_env, make_source, installed):
    """An installed ``hello`` (commands ``hello`` and ``hi``, a data file); returns its folder.

    Its recorded files are ``commands.json``, ``data.txt``, ``hello/main.sh``,
    ``hi/main.sh`` and ``module.json``.
    """
    source = make_source(NAME, ["hello", "hi"], location=tingle_env.tmp / "hello-src")
    (source.path / "data.txt").write_text("data\n")
    installed(source)
    return tingle_env.root / "vendor" / NAME


def map_of(root, name=NAME):
    return root / "commands" / "vendor" / f"{name}.json"


def gone(path):
    return not os.path.lexists(path)


def drift(*lines):
    """Return the drift refusal: the header, the indented lines, the ``--force`` hint."""
    return [
        remove_msg(f"{NAME} has local changes:"),
        *(f"  {line}" for line in lines),
        "use --force to remove it anyway",
    ]


def fifo(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    os.mkfifo(path)
    return path


def would(line):
    return line.replace("Removed", "Would remove", 1)


# --- removing a module ---------------------------------------------------------------------


def test_removes_both_halves(root, module, removed, run_tingle):
    """The map and the folder are deleted; no staging entry is left behind."""
    assert run_tingle(["hi"]).code == 0

    removed(REMOVED)

    assert gone(map_of(root))
    assert gone(module)
    assert leftovers(root) == []


def test_removal_order(root, module, removed, tool_rules, calls):
    """Delete the map, rename the folder to ``.tingle-trash``, then delete the trash."""
    tool_rules("rm")
    tool_rules("mv")
    trash = root / "vendor" / f".{NAME}.tingle-trash"

    removed(REMOVED)

    assert calls("mv") == [["--", str(module), str(trash)]]
    rms = calls("rm")
    step1 = rms.index(["-f", "--", str(map_of(root))])
    step3 = rms.index(["-rf", "--", str(trash)])
    assert step1 < step3


def test_map_goes_first(root, module, remove, tool_rules):
    """Killed right before the rename: the map is gone, the folder is an orphan."""
    tool_rules("mv", fakes.kill_parent_on(STEP2_MV))

    result = remove()

    assert result.code != 0
    assert gone(map_of(root))
    assert (module / "data.txt").read_text() == "data\n"


def test_commands_are_gone_from_dispatch_help_and_completion(
    root, module, removed, run_tingle, complete
):
    assert "  hi            hi from hello\n" in run_tingle(["--help"]).stdout

    removed(REMOVED)

    assert run_tingle(["hi"]).code != 0
    help_text = run_tingle(["--help"]).stdout
    assert "hi from hello" not in help_text
    assert "hello from hello" not in help_text
    assert "hi" not in complete("h").words


def test_success_line_lists_the_commands_in_c_order(root, make_module, removed):
    """``<cmds>`` are joined with ``, `` in ``LC_ALL=C`` order."""
    make_module(NAME, ["zed", "a_b", "a-b", "b"])

    removed(f"Removed {NAME} (commands: a-b, a_b, b, zed)")


@pytest.mark.parametrize("data", ["{", "[]", b"{\x00}", ""], ids=["json", "array", "nul", "empty"])
def test_invalid_map_is_removed_with_no_commands(root, make_module, removed, data):
    """Removal does not depend on the map being valid: ``(commands: )``."""
    made = make_module(NAME)
    if isinstance(data, bytes):
        made.map.write_bytes(data)
    else:
        made.map.write_text(data)

    removed(f"Removed {NAME} (commands: )")

    assert gone(made.map)
    assert gone(made.folder)


def test_unreadable_map_is_removed_with_no_commands(root, make_module, removed, non_root):
    made = make_module(NAME)
    made.map.chmod(0o000)

    removed(f"Removed {NAME} (commands: )")

    assert gone(made.map)


@pytest.mark.parametrize("force", [False, True], ids=["plain", "force"])
def test_orphan_map_is_removed(root, write_map, removed, force):
    """A map with no folder: the map is removed; ``--force`` has no effect."""
    path = write_map(NAME, {"hello": {"path": "vendor/hello/hello/main.sh", "short_help": "x"}})

    removed(ORPHAN_MAP, force=force)

    assert gone(path)


def test_orphan_folder_is_removed(root, module, removed):
    """A folder with no map (and a matching record): the folder is removed."""
    map_of(root).unlink()

    removed(ORPHAN_FOLDER)

    assert gone(module)
    assert leftovers(root) == []


def test_orphan_folder_with_a_record_is_checked(root, module, remove_refused, removed):
    map_of(root).unlink()
    (module / "data.txt").write_text("edited\n")

    remove_refused(*drift("changed: data.txt"))

    removed(ORPHAN_FOLDER, force=True)


def test_hand_placed_folder_without_record_is_removed(root, removed):
    folder = root / "vendor" / NAME
    folder.mkdir(parents=True)
    (folder / "hand.txt").write_text("placed by hand\n")

    removed(ORPHAN_FOLDER)

    assert gone(folder)


def test_folder_half_that_is_a_file_is_removed(root, removed):
    """``vendor/<name>`` that is not a folder still counts as the folder half."""
    (root / "vendor").mkdir()
    (root / "vendor" / NAME).write_text("not a folder\n")

    removed(ORPHAN_FOLDER)

    assert gone(root / "vendor" / NAME)


def test_read_only_folders_are_removed(root, tingle_env, make_source, installed, removed, non_root):
    """A module shipping ``0555`` folders is removed with no leftover."""
    source = make_source(NAME, ["hello", "hi"], location=tingle_env.tmp / "hello-src")
    lib = source.path / "lib"
    (lib / "deep").mkdir(parents=True)
    (lib / "deep" / "x.txt").write_text("x\n")
    (lib / "deep").chmod(0o555)
    lib.chmod(0o555)
    installed(source)
    folder = root / "vendor" / NAME
    (folder / "lib" / "deep").chmod(0o555)
    (folder / "lib").chmod(0o555)

    removed(REMOVED)

    assert gone(folder)
    assert leftovers(root) == []


def test_bundled_folder_in_home_is_kept(tingle_env, module, removed):
    """``~/.tingle/<name>/`` is not part of the module: it stays."""
    data = tingle_env.home / ".tingle" / NAME
    data.mkdir(parents=True)
    (data / "state").write_text("keep\n")

    removed(REMOVED)

    assert (data / "state").read_text() == "keep\n"


def test_other_modules_are_untouched(root, module, make_source, installed, removed, run_tingle):
    other = make_source("other", ["oth"])
    installed(other)
    before = tree_state(root / "vendor" / "other")

    removed(REMOVED)

    assert tree_state(root / "vendor" / "other") == before
    assert map_of(root, "other").is_file()
    assert run_tingle(["oth"]).code == 0


# --- refusals ------------------------------------------------------------------------------


def test_unknown_name_is_refused(root, module, remove_refused):
    remove_refused(remove_msg("absent is not installed"), name="absent")


def test_absent_vendor_folders_mean_not_installed(root, remove_refused):
    """No ``vendor/`` and no ``commands/vendor/``: not installed, never "not writable"."""
    assert not (root / "vendor").exists()
    assert not (root / "commands" / "vendor").exists()

    remove_refused(NOT_INSTALLED)
    remove_refused(NOT_INSTALLED, check=True)


@pytest.mark.parametrize("name", ["update", "module", "install"])
def test_core_command_name_is_not_installed(root, remove_refused, name):
    """A core command name with no vendor half: refused; the core is not touched."""
    remove_refused(remove_msg(f"{name} is not installed"), name=name)


@pytest.mark.parametrize(
    ("name", "shown"),
    [
        pytest.param("../x", "../x", id="dot-dot"),
        pytest.param("My_Mod", "My_Mod", id="hand-placed-map"),
        pytest.param("Bad", "Bad", id="hand-placed-folder"),
        pytest.param("-x", "-x", id="leading-dash"),
        pytest.param("--x", "--x", id="double-dash"),
        pytest.param("", "", id="empty"),
        pytest.param("a/b", "a/b", id="slash"),
        pytest.param("9lives", "9lives", id="leading-digit"),
        pytest.param("x\x1by", "x?y", id="control-character"),
        pytest.param("café", "café", id="non-ascii"),
    ],
)
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_invalid_name_is_refused(root, tingle_env, write_map, remove_refused, name, shown, check):
    """The invalid-name refusal is final, also when a hand-placed entry has that name."""
    write_map("My_Mod", {"x": {"path": "vendor/My_Mod/x"}})
    (root / "vendor" / "Bad").mkdir(parents=True)
    (root / "vendor" / "Bad" / "file").write_text("x\n")
    (tingle_env.outside / "x").mkdir()

    remove_refused(remove_msg(f"invalid module name '{shown}'"), name=name, check=check)


def test_invalid_name_is_refused_before_the_lock(root, remove_refused):
    """The name check runs first: a live lock is not even looked at."""
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")

    remove_refused(remove_msg("invalid module name 'Bad'"), name="Bad")


# --- leftovers (#390) -----------------------------------------------------------------------


@pytest.mark.parametrize("kind", ["new", "trash", "smap"])
def test_leftovers_are_removed(root, removed, kind):
    """Neither half, but a staging entry of the name: deleted, ``Removed leftovers``, exit 0."""
    make_staging(root, kind)

    removed(LEFTOVERS)

    assert leftovers(root) == []


@pytest.mark.parametrize("kind", ["new", "trash", "smap"])
def test_leftovers_under_check(tingle_env, root, remove, kind):
    make_staging(root, kind)
    before = tree_state(root)

    result = remove(check=True)

    assert (result.code, result.stdout, result.stderr) == (0, would(LEFTOVERS) + "\n", "")
    assert tree_state(root) == before
    assert not (root / LOCK).exists()
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_all_leftovers_at_once(root, removed):
    for kind in ("new", "trash", "smap"):
        make_staging(root, kind)

    removed(LEFTOVERS)

    assert leftovers(root) == []


def test_lone_old_is_rolled_back_then_removed_as_an_orphan_folder(root, removed):
    """Only a ``.tingle-old``: recovery turns it into an orphan folder, which is removed."""
    make_old_state(root, folder_exists=False, map_exists=False)

    removed(ORPHAN_FOLDER)

    assert gone(root / "vendor" / NAME)
    assert leftovers(root) == []


def test_lone_old_under_check(tingle_env, root, remove):
    make_old_state(root, folder_exists=False, map_exists=False)
    before = tree_state(root)

    result = remove(check=True)

    assert result.code == 0, result.stderr
    assert result.stdout.splitlines() == [RECOVER, would(ORPHAN_FOLDER)]
    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_interrupted_replacement_is_rolled_back_then_removed(root, removed):
    """``.tingle-old`` with its map and no folder: rolled back, then the old module removed."""
    make_old_state(root, folder_exists=False)

    removed(f"Removed {NAME} (commands: hello)")

    assert gone(root / "vendor" / NAME)
    assert gone(map_of(root))
    assert leftovers(root) == []


def test_old_beside_folder_is_deleted_then_the_module_removed(root, removed):
    make_old_state(root, folder_exists=True)

    removed(f"Removed {NAME} (commands: hello)")

    assert gone(root / "vendor" / NAME)
    assert leftovers(root) == []


def test_staged_map_beside_a_module_is_removed_with_it(root, module, removed):
    make_staging(root, "smap")

    removed(REMOVED)

    assert gone(module)
    assert gone(map_of(root))
    assert leftovers(root) == []


def test_nothing_to_clean_is_not_installed(root, remove_refused):
    """Staging entries of other names are not leftovers of this one."""
    (root / "vendor" / ".other.tingle-new").mkdir(parents=True)

    remove_refused(NOT_INSTALLED)
    remove_refused(NOT_INSTALLED, check=True)


@pytest.mark.parametrize("entry", ["new", "trash", "smap", "old"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_symlinked_staging_entry_is_refused(tingle_env, root, module, remove_refused, entry, check):
    """A staging entry that is a symlink: refused by name, nothing deleted, target kept."""
    if entry == "smap":
        path = root / "commands" / "vendor" / f".{NAME}.json.tingle-new"
    else:
        path = root / "vendor" / f".{NAME}.tingle-{entry}"
    target = tingle_env.outside / "target"
    target.mkdir()
    (target / "sentinel").write_text("keep\n")
    path.symlink_to(target)
    shown = path.relative_to(root)

    remove_refused(
        remove_msg(f"{shown} is a symlink or not a folder; remove it by hand and retry"),
        check=check,
    )


# --- symlinks (#390) ------------------------------------------------------------------------


@pytest.fixture
def target(tingle_env):
    """A folder outside the root with a sentinel file and a FIFO record (never opened)."""
    path = tingle_env.outside / "target"
    path.mkdir()
    (path / "sentinel").write_text("keep\n")
    fifo(path / RECORD_NAME)
    return path


def test_symlinked_folder_is_unlinked(root, target, write_map, removed):
    """The folder link is renamed and deleted; the target and its sentinel stay."""
    write_map(NAME, {"hello": {"path": "vendor/hello/hello/main.sh"}})
    (root / "vendor").mkdir()
    (root / "vendor" / NAME).symlink_to(target)
    outside = tree_state(target)

    removed(f"Removed {NAME} (commands: hello)", timeout=10)

    assert gone(root / "vendor" / NAME)
    assert gone(map_of(root))
    assert tree_state(target) == outside
    assert (target / "sentinel").read_text() == "keep\n"
    assert leftovers(root) == []


def test_symlinked_orphan_folder_is_unlinked(root, target, removed):
    (root / "vendor").mkdir()
    (root / "vendor" / NAME).symlink_to(target)

    removed(ORPHAN_FOLDER, timeout=10)

    assert gone(root / "vendor" / NAME)
    assert (target / "sentinel").read_text() == "keep\n"


def test_symlinked_map_is_unlinked_and_never_read(tingle_env, root, module, removed):
    """The map link is deleted, never read: ``(commands: )``; the target (a FIFO) stays."""
    linked = fifo(tingle_env.outside / "map.json")
    map_of(root).unlink()
    map_of(root).symlink_to(linked)

    removed(f"Removed {NAME} (commands: )", timeout=10)

    assert gone(map_of(root))
    assert gone(module)
    assert os.path.lexists(linked)


def test_symlinked_orphan_map_is_unlinked(tingle_env, root, removed):
    linked = tingle_env.outside / "map.json"
    linked.write_text(json.dumps({"x": {"path": "vendor/hello/x"}}))
    map_of(root).parent.mkdir(parents=True)
    map_of(root).symlink_to(linked)

    removed(ORPHAN_MAP)

    assert gone(map_of(root))
    assert linked.read_text() == json.dumps({"x": {"path": "vendor/hello/x"}})


@pytest.mark.parametrize("half", ["folder", "map", "both"])
def test_dangling_links_are_unlinked(tingle_env, root, removed, half):
    (root / "vendor").mkdir()
    map_of(root).parent.mkdir(parents=True)
    if half in ("folder", "both"):
        (root / "vendor" / NAME).symlink_to(tingle_env.outside / "absent")
    if half in ("map", "both"):
        map_of(root).symlink_to(tingle_env.outside / "absent.json")
    line = {"folder": ORPHAN_FOLDER, "map": ORPHAN_MAP, "both": f"Removed {NAME} (commands: )"}

    removed(line[half])

    assert gone(root / "vendor" / NAME)
    assert gone(map_of(root))


def test_link_to_another_module_unlinks_only_the_link(
    root, make_source, installed, removed, run_tingle
):
    """``vendor/b`` -> ``vendor/a``: ``remove b`` leaves ``vendor/a`` and its record intact."""
    installed(make_source("a", ["acmd"]))
    folder = root / "vendor" / "a"
    before = tree_state(folder)
    record = (folder / RECORD_NAME).read_text()
    (root / "vendor" / "b").symlink_to("a")

    removed("Removed orphan folder vendor/b/", name="b")

    assert gone(root / "vendor" / "b")
    assert tree_state(folder) == before
    assert (folder / RECORD_NAME).read_text() == record
    assert map_of(root, "a").is_file()
    assert run_tingle(["acmd"]).code == 0


def test_symlinked_folder_under_check(tingle_env, root, target, remove):
    (root / "vendor").mkdir()
    (root / "vendor" / NAME).symlink_to(target)
    before = tree_state(root)

    result = remove(check=True, timeout=10)

    assert (result.code, result.stdout, result.stderr) == (0, would(ORPHAN_FOLDER) + "\n", "")
    assert tree_state(root) == before


# --- the drift guard ------------------------------------------------------------------------


@pytest.mark.parametrize(
    "damage, lines",
    [
        ("change", ["changed: data.txt"]),
        ("remove", ["missing: data.txt"]),
        ("both", ["missing: data.txt", "changed: hello/main.sh"]),
        ("folder", ["changed: data.txt"]),
    ],
)
def test_drift_is_refused_then_forced(root, module, remove_refused, removed, damage, lines):
    """A changed or missing recorded file refuses; ``--force`` removes."""
    if damage == "change":
        (module / "data.txt").write_text("edited\n")
    if damage in ("remove", "both"):
        (module / "data.txt").unlink()
    if damage == "both":
        (module / "hello" / "main.sh").write_text("#!/bin/sh\necho edited\n")
    if damage == "folder":
        (module / "data.txt").unlink()
        (module / "data.txt").mkdir()

    remove_refused(*drift(*lines))
    remove_refused(*drift(*lines), check=True)

    removed(would(REMOVED), check=True, force=True)
    removed(REMOVED, force=True)
    assert gone(module)
    assert gone(map_of(root))


def test_recorded_symlink_is_changed_and_never_followed(tingle_env, module, remove_refused):
    (module / "data.txt").unlink()
    (module / "data.txt").symlink_to(fifo(tingle_env.outside / "data"))

    remove_refused(*drift("changed: data.txt"), timeout=10)


def test_drift_paths_are_sanitized(module, remove_refused):
    (module / "e\x1bvil.txt").write_text("x\n")
    write_record(module)
    (module / "e\x1bvil.txt").unlink()

    remove_refused(*drift("missing: e?vil.txt"))


def test_extra_runtime_files_are_not_drift(module, removed):
    (module / "cache").mkdir()
    (module / "cache" / "state.json").write_text("{}\n")
    (module / "run.log").write_text("x\n")

    removed(REMOVED)

    assert gone(module)


def test_force_without_drift_has_no_effect(module, removed):
    removed(REMOVED, force=True)


@pytest.mark.parametrize(
    "record",
    [
        None,
        "{",
        '{"format": 2, "files": []}',
        '{"format": 1, "files": {}}',
        "[]",
        b'{"format": 1, \x00"files": []}',
        "folder",
        "symlink",
    ],
    ids=[
        "missing",
        "invalid-json",
        "unknown-format",
        "files-not-array",
        "array",
        "raw-nul",
        "folder",
        "symlink",
    ],
)
def test_missing_or_corrupt_record_is_removed_without_force(
    tingle_env, root, module, removed, record
):
    """Unlike ``install --replace``, a bad record does not need ``--force``."""
    (module / "data.txt").write_text("edited, but the record cannot tell\n")
    path = module / RECORD_NAME
    path.unlink()
    if record == "folder":
        path.mkdir()
    elif record == "symlink":
        path.symlink_to(fifo(tingle_env.outside / "record"))
    elif isinstance(record, bytes):
        path.write_bytes(record)
    elif record is not None:
        path.write_text(record)
    outside = tree_state(tingle_env.outside)

    removed(REMOVED, timeout=10)

    assert gone(module)
    assert tree_state(tingle_env.outside) == outside


@pytest.mark.parametrize("unsafe", ["absolute", "dot-dot", "empty", "symlinked-folder"])
def test_unsafe_record_path_is_removed_without_force(tingle_env, module, removed, unsafe):
    """A record with an unsafe path is corrupt: removed, and nothing outside is opened."""
    secret = fifo(tingle_env.outside / "dir" / "secret")
    paths = {
        "absolute": str(secret),
        "dot-dot": "../../../outside/dir/secret",
        "empty": "",
        "symlinked-folder": "link/secret",
    }
    (module / "link").symlink_to(tingle_env.outside / "dir")
    record = json.loads((module / RECORD_NAME).read_text())
    record["files"].insert(0, {"path": paths[unsafe], "sha256": "00" * 32})
    record["files"].append({"path": "data.txt", "sha256": "11" * 32})
    (module / RECORD_NAME).write_text(json.dumps(record))

    removed(REMOVED, timeout=10)

    assert gone(module)
    assert os.path.lexists(secret)


# --- the dry run ----------------------------------------------------------------------------

SCENARIOS = [
    "both",
    "orphan-map",
    "orphan-folder",
    "unknown",
    "drift",
    "drift-forced",
    "leftovers",
    "interrupted-replacement",
    "bad-record",
]


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_check_has_the_status_of_the_real_run(tingle_env, root, module, remove, scenario):
    """``--check`` prints the ``Would ...`` form, exits as the real run, and writes nothing."""
    request = {}
    if scenario == "orphan-map":
        shutil.rmtree(module)
    elif scenario == "orphan-folder":
        map_of(root).unlink()
    elif scenario == "unknown":
        shutil.rmtree(module)
        map_of(root).unlink()
    elif scenario.startswith("drift"):
        (module / "data.txt").write_text("edited\n")
        request["force"] = scenario == "drift-forced"
    elif scenario == "leftovers":
        shutil.rmtree(module)
        map_of(root).unlink()
        make_staging(root, "trash")
        make_staging(root, "smap")
    elif scenario == "interrupted-replacement":
        shutil.rmtree(module)
        map_of(root).unlink()
        make_old_state(root, folder_exists=False)
    else:
        (module / RECORD_NAME).write_text("{")
    before = tree_state(root)

    dry = remove(check=True, **request)

    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert not (root / LOCK).exists()

    real = remove(**request)

    assert dry.code == real.code
    if real.code == 0:
        expected = [would(line) for line in real.stdout.splitlines()]
        if scenario == "interrupted-replacement":
            expected.insert(0, RECOVER)
        assert dry.stdout.splitlines() == expected
        assert dry.stderr == real.stderr == ""
    else:
        assert dry.stdout == real.stdout == ""
        assert dry.stderr == real.stderr


def test_check_takes_no_lock(root, module, remove, fake_command, calls):
    """``--check`` creates no lock folder and leaves a stale lock alone."""
    fake_command("mkdir")
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text("not-a-pid\n")
    before = tree_state(root)

    result = remove(check=True)

    assert (result.code, result.stdout, result.stderr) == (0, would(REMOVED) + "\n", "")
    assert tree_state(root) == before
    assert not [call for call in calls("mkdir") if LOCK in " ".join(call)]


# --- removal steps that fail ----------------------------------------------------------------


def test_failing_map_delete_deletes_nothing_else(root, module, remove_refused, tool_rules):
    tool_rules("rm", fakes.fail_on(STEP1_RM))

    remove_refused(
        remove_msg(f"could not delete commands/vendor/{NAME}.json; fix its permissions and retry")
    )


def test_failing_rename_leaves_an_orphan_folder_that_a_retry_removes(
    tingle_env, root, module, remove, removed, tool_rules, call_fn, module_lib
):
    """Step 2 fails: exit 1, an orphan folder whose record matches; a retry needs no --force."""
    tool_rules("mv", fakes.fail_on(STEP2_MV))

    result = remove()

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        remove_msg(f"could not move vendor/{NAME}/ aside; fix the permissions of vendor/ and retry")
    ]
    assert gone(map_of(root))
    assert call_fn(module_lib, "module_rehash", module).code == 0
    assert not (root / LOCK).exists()
    assert list(tingle_env.tmpdir.iterdir()) == []

    tool_rules("mv")
    removed(ORPHAN_FOLDER)
    assert leftovers(root) == []


def test_failing_trash_delete_is_a_warning(tingle_env, root, module, remove, removed, tool_rules):
    """Step 3 fails: the success line, the exact warning, exit 0; the next run deletes it."""
    tool_rules("rm", fakes.fail_on(STEP3_RM))

    result = remove()

    assert result.code == 0, result.stderr
    assert result.stdout == REMOVED + "\n"
    assert result.stderr.splitlines() == [TRASH_WARNING]
    assert gone(map_of(root))
    assert gone(module)
    assert (root / "vendor" / f".{NAME}.tingle-trash" / "data.txt").is_file()
    assert not (root / LOCK).exists()

    tool_rules("rm")
    removed(LEFTOVERS)
    assert leftovers(root) == []


def test_interrupted_after_the_rename_leaves_a_trash_folder(
    tingle_env, root, module, remove, removed, tool_rules, run_tingle
):
    """Killed before deleting the trash: nothing is registered; the next remove cleans it."""
    tool_rules("rm", fakes.kill_parent_on(STEP3_RM))

    result = remove()

    assert result.code != 0
    assert gone(map_of(root))
    assert gone(module)
    assert (root / "vendor" / f".{NAME}.tingle-trash").is_dir()
    assert run_tingle(["hi"]).code != 0

    # The crash ran no trap: clear what it left outside the module itself.
    tool_rules("rm")
    shutil.rmtree(root / LOCK)
    for child in tingle_env.tmpdir.iterdir():
        shutil.rmtree(child)
    removed(LEFTOVERS)
    assert leftovers(root) == []


# --- the lock -------------------------------------------------------------------------------


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_live_lock_is_refused(root, module, remove_refused, check):
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")

    remove_refused(
        remove_msg(
            f"another tingle operation is in progress (pid {os.getpid()} holds {lock}); "
            "nothing was changed"
        ),
        f"if no tingle operation is running, remove {lock} by hand",
        check=check,
    )


@pytest.mark.parametrize("content", ["dead", None], ids=["dead-pid", "no-pid-file"])
def test_stale_lock_is_cleared_with_a_message(root, module, remove, content):
    lock = root / LOCK
    lock.mkdir()
    pid = ""
    if content == "dead":
        process = subprocess.Popen(["true"])
        process.wait()
        pid = str(process.pid)
        (lock / "pid").write_text(f"{pid}\n")

    result = remove()

    assert result.code == 0, result.stderr
    assert result.stdout == REMOVED + "\n"
    assert result.stderr.splitlines() == [
        remove_msg(f"clearing stale lock {lock} (process {pid or 'unknown'} is not running)")
    ]
    assert not list(root.glob(f"{LOCK}*"))


# --- writability ----------------------------------------------------------------------------


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_unwritable_root_is_refused_before_the_lock(root, module, remove_refused, non_root, check):
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")
    root.chmod(0o555)

    remove_refused(remove_msg(f"{root} is not writable; fix its permissions"), check=check)


@pytest.mark.parametrize("folder", ["vendor", "commands/vendor"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_unwritable_vendor_folders_are_refused(
    root, module, remove_refused, non_root, folder, check
):
    (root / folder).chmod(0o555)

    remove_refused(remove_msg(f"{root}/{folder} is not writable; fix its permissions"), check=check)


@pytest.mark.parametrize("half", ["orphan-map", "orphan-folder"])
def test_unwritable_folder_refuses_an_orphan_half_too(root, module, remove_refused, non_root, half):
    """Both folders are tested whatever half exists."""
    if half == "orphan-map":
        shutil.rmtree(module)
        (root / "vendor").chmod(0o555)
        shown = "vendor"
    else:
        map_of(root).unlink()
        (root / "commands" / "vendor").chmod(0o555)
        shown = "commands/vendor"

    remove_refused(remove_msg(f"{root}/{shown} is not writable; fix its permissions"))


# --- the whole command ----------------------------------------------------------------------


@pytest.mark.parametrize("assume_yes", [None, "1"], ids=["plain", "assume-yes"])
def test_command_needs_no_tty_and_ignores_assume_yes(tingle_env, root, module, assume_yes):
    """``tingle module remove`` with stdin closed and no controlling terminal; no prompt."""
    env = base_env(tingle_env)
    if assume_yes is not None:
        env["TINGLE_ASSUME_YES"] = assume_yes
    completed = subprocess.run(
        [str(root / "bin" / "tingle"), "module", "remove", NAME],
        env=env,
        cwd=str(tingle_env.outside),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
        start_new_session=True,
    )

    assert completed.returncode == 0, completed.stderr
    assert completed.stdout == REMOVED + "\n"
    assert completed.stderr == ""
    assert gone(module)
    assert gone(map_of(root))


def test_command_flags_reach_the_library(root, module, run_tingle):
    (module / "data.txt").write_text("edited\n")
    before = tree_state(root)

    dry = run_tingle(["module", "remove", "--check", "--force", NAME])

    assert (dry.code, dry.stdout, dry.stderr) == (0, would(REMOVED) + "\n", "")
    assert tree_state(root) == before

    refused = run_tingle(["module", "remove", NAME])

    assert refused.code == 1
    assert refused.stderr.splitlines() == drift("changed: data.txt")

    forced = run_tingle(["module", "remove", "--force", "--", NAME])

    assert (forced.code, forced.stdout, forced.stderr) == (0, REMOVED + "\n", "")
    assert gone(module)


def test_command_dash_name_is_an_invalid_name(root, run_tingle):
    before = tree_state(root)

    result = run_tingle(["module", "remove", "--", "--x"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == remove_msg("invalid module name '--x'") + "\n"
    assert tree_state(root) == before
