"""The write procedure of ``install/module.sh``: staging, the record, recovery and rollback.

module.md "Write procedure", "Recovery step", "Failed write and rollback" and
"Interruption guarantee" (#385, #386, #390). Failures and
interruptions are injected through the ``mv``/``cp``/``rm`` rules (``PATH``
shims): a rule fails a step, sends TERM to the orchestrator, or kills it
(KILL: a crash, no trap runs). Interrupted states for the recovery step are
built directly on disk.

The ``tingle module remove`` (#397) half of the recovery matrix is in
``test_module_remove.py``.
"""

import contextlib
import json
import os
import shutil
import signal
import stat

import pytest

from tests.shell.support import fakes
from tests.shell.support.install import LOCK, installed_line, msg, notice
from tests.shell.support.modules import integrity_record, tree_state, write_record
from tests.shell.support.root import make_writable

NAME = "hello"
NEW = f"*/vendor/.{NAME}.tingle-new"
OLD = f"*/vendor/.{NAME}.tingle-old"
FOLDER = f"*/vendor/{NAME}"
SMAP = f"*/commands/vendor/.{NAME}.json.tingle-new"
MAP = f"*/commands/vendor/{NAME}.json"

# The argument shapes of each write step (as the shims see them).
STEP2_CP = f"-RP -- * {NEW}"
STEP3_MV = f"-- {FOLDER} {OLD}"
STEP4_MV = f"-- {NEW} {FOLDER}"
STEP5_CP = f"-- */commands.json {SMAP}"
STEP5_MV = f"-f -- {SMAP} {MAP}"
STEP6_RM = f"-rf -- {OLD}"
FAILED = {
    "2": "could not stage hello into vendor/.hello.tingle-new/",
    "3": "could not move vendor/hello/ aside",
    "4": "could not move the new vendor/hello/ into place",
    "5": "could not write commands/vendor/hello.json",
}


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def source(make_source):
    """The module ``hello``: two commands, ``module.json`` and a data file."""
    made = make_source(NAME, ["hello", "hi"], module_json={"name": NAME, "version": "0.2.0"})
    (made.path / "data.txt").write_text("data\n")
    return made


@pytest.fixture
def old_module(tingle_env, make_source, installed):
    """An installed ``hello`` (old code), from ``<tmp>/old``; returns its folder."""
    old = make_source(NAME, ["hello"], location=tingle_env.tmp / "old")
    (old.path / "old.txt").write_text("old code\n")
    installed(old)
    return tingle_env.root / "vendor" / NAME


def leftovers(root):
    """Return the staging entries of any name under ``vendor/`` and ``commands/vendor/``."""
    found = []
    for folder in (root / "vendor", root / "commands" / "vendor"):
        if folder.is_dir():
            found += [path.name for path in folder.iterdir() if path.name.startswith(".")]
    return sorted(found)


def replaced_line(commands="hello, hi"):
    return f"Replaced hello - → - from path (commands: {commands})\n"


def would(line):
    """Return the ``--check`` form of a success line."""
    line = line.rstrip("\n")
    return line.replace("Replaced", "Would replace", 1).replace("Installed", "Would install", 1)


# --- a valid install ------------------------------------------------------------------


def test_valid_install_writes_code_then_map(root, source, installed, calls, tool_rules, run_tingle):
    """Code and map are both present; the map is renamed into place last."""
    tool_rules("mv")
    tool_rules("cp")

    result = installed(source)

    assert result.stdout == installed_line(NAME, ["hello", "hi"])
    assert result.stderr == notice(source.path) + "\n"
    folder = root / "vendor" / NAME
    assert (folder / "hello" / "main.sh").is_file()
    assert (root / "commands" / "vendor" / f"{NAME}.json").is_file()
    moves = calls("mv")
    assert moves[-1] == [
        "-f",
        "--",
        str(root / "commands" / "vendor" / f".{NAME}.json.tingle-new"),
        str(root / "commands" / "vendor" / f"{NAME}.json"),
    ]
    assert moves[-2] == ["--", str(root / "vendor" / f".{NAME}.tingle-new"), str(folder)]
    copies = calls("cp")
    assert copies[-1][-1] == str(root / "commands" / "vendor" / f".{NAME}.json.tingle-new")
    assert leftovers(root) == []
    assert run_tingle(["hi", "x"]).stdout == "arg:run\narg:x\n"


def test_registered_map_is_the_shipped_commands_json(root, source, installed):
    """The registered map is byte-identical to ``commands.json``; both files are installed."""
    installed(source)

    folder = root / "vendor" / NAME
    registered = (root / "commands" / "vendor" / f"{NAME}.json").read_bytes()
    assert registered == source.map.read_bytes()
    assert (folder / "commands.json").read_bytes() == registered
    assert (folder / "module.json").read_bytes() == source.module_json.read_bytes()
    record = json.loads((folder / ".tingle-integrity.json").read_text())
    paths = [entry["path"] for entry in record["files"]]
    assert "commands.json" in paths
    assert "module.json" in paths


@contextlib.contextmanager
def umask(value):
    """Set the umask the install subprocess inherits; always restore it."""
    previous = os.umask(value)
    try:
        yield
    finally:
        os.umask(previous)


def mode_of(path):
    return stat.S_IMODE(path.stat().st_mode)


@pytest.mark.parametrize("mask", [0o022, 0o077, 0o002], ids=["022", "077", "002"])
@pytest.mark.parametrize("shipped", [0o600, 0o444, 0o644, 0o755], ids=oct)
def test_map_and_record_follow_the_umask(root, source, installed, shipped, mask):
    """The map and the record get ``0666 & ~umask``, whatever mode the module ships."""
    source.map.chmod(shipped)

    with umask(mask):
        installed(source)

    registered = root / "commands" / "vendor" / f"{NAME}.json"
    record = root / "vendor" / NAME / ".tingle-integrity.json"
    assert mode_of(registered) == 0o666 & ~mask
    assert mode_of(record) == 0o666 & ~mask
    assert registered.read_bytes() == source.map.read_bytes()
    assert leftovers(root) == []


def test_replaced_map_does_not_keep_the_old_mode(root, source, old_module, installed):
    """The staged map is a new file: the mode of the installed map is not inherited."""
    registered = root / "commands" / "vendor" / f"{NAME}.json"
    registered.chmod(0o600)

    with umask(0o022):
        result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert mode_of(registered) == 0o644
    assert registered.read_bytes() == source.map.read_bytes()
    assert leftovers(root) == []


@pytest.mark.parametrize("mask", [0o022, 0o002, 0o077, 0o000], ids=["022", "002", "077", "000"])
def test_installed_modes_drop_the_write_bits_of_the_umask(root, source, installed, mask):
    """Files and folders get the shipped rwx bits minus ``umask & 022``; read and execute stay."""
    lib = source.path / "lib"
    lib.mkdir()
    shipped = {"a": 0o777, "b": 0o666, "c": 0o775, "d": 0o644, "e": 0o555}
    for name, mode in shipped.items():
        (lib / name).write_text(name)
        (lib / name).chmod(mode)
    lib.chmod(0o777)
    source.path.chmod(0o777)

    with umask(mask):
        installed(source)

    folder = root / "vendor" / NAME
    drop = mask & 0o022
    assert mode_of(folder) == 0o777 & ~drop
    assert mode_of(folder / "lib") == 0o777 & ~drop
    for name, mode in shipped.items():
        assert mode_of(folder / "lib" / name) == mode & ~drop
    assert leftovers(root) == []


def test_replace_does_not_keep_group_and_other_write(root, tingle_env, make_source, installed):
    """A module installed under umask ``000`` is replaced under ``022`` with no such bit left."""
    old = make_source(NAME, ["hello"], location=tingle_env.tmp / "old")
    (old.path / "old.txt").write_text("old\n")
    (old.path / "old.txt").chmod(0o666)
    old.entrypoint("hello").chmod(0o777)
    with umask(0o000):
        installed(old)
    folder = root / "vendor" / NAME
    assert mode_of(folder / "old.txt") == 0o666

    new = make_source(NAME, ["hello"], location=tingle_env.tmp / "new")
    (new.path / "new.txt").write_text("new\n")
    (new.path / "new.txt").chmod(0o666)
    new.entrypoint("hello").chmod(0o777)
    (new.path / "lib").mkdir()
    (new.path / "lib").chmod(0o777)
    with umask(0o022):
        installed(new, replace=True)

    assert not (folder / "old.txt").exists()
    for path in [folder, *folder.rglob("*")]:
        assert not mode_of(path) & 0o022, path
    assert mode_of(folder / "new.txt") == 0o644
    assert leftovers(root) == []


# --- the integrity record -----------------------------------------------------------------


def test_integrity_record(tingle_env, root, source, installed, call_fn):
    """``format: 1``, one entry per regular file in ``LC_ALL=C`` order, ``tingle_sha256``."""
    for name in ("B.txt", "a b.txt", "a-b.txt", "a.txt", "lib/z.sh", "lib/A", "é.txt"):
        path = source.path / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(f"{name}\n")
    (source.path / "empty").mkdir()

    installed(source)

    folder = root / "vendor" / NAME
    text = (folder / ".tingle-integrity.json").read_text()
    record = json.loads(text)
    assert record["format"] == 1
    assert (record["source"], record["version"], record["zip_sha256"]) == ("path", None, None)
    paths = [entry["path"] for entry in record["files"]]
    expected = sorted(
        (
            str(path.relative_to(folder))
            for path in folder.rglob("*")
            if path.is_file() and path.name != ".tingle-integrity.json"
        ),
        key=str.encode,
    )
    assert paths == expected
    assert "a b.txt" in paths
    assert ".tingle-integrity.json" not in paths
    manifest = root / "install" / "manifest.sh"
    for entry in record["files"]:
        hashed = call_fn(manifest, "tingle_sha256", folder / entry["path"])
        assert entry["sha256"] == hashed.stdout.strip()
    assert record == integrity_record(folder)


def test_named_origin_is_recorded(root, source, installed):
    """An install by name records its origin, version and (lowercase) zip hash."""
    digest = "ab" * 32

    result = installed(source, origin="mysource", version="1.2.0", sha256=digest)

    assert result.stdout == "Installed hello 1.2.0 from mysource (commands: hello, hi)\n"
    assert result.stderr == ""
    record = json.loads((root / "vendor" / NAME / ".tingle-integrity.json").read_text())
    assert (record["source"], record["version"], record["zip_sha256"]) == (
        "mysource",
        "1.2.0",
        digest,
    )


def test_setuid_bit_is_stripped(root, source, installed):
    """A setuid file in the source is installed without the bit; execute bits are kept."""
    entry = source.entrypoint("hello")
    entry.chmod(0o4755)
    if not entry.stat().st_mode & stat.S_ISUID:
        pytest.skip("this file system does not keep the setuid bit")

    installed(source)

    mode = stat.S_IMODE((root / "vendor" / NAME / "hello" / "main.sh").stat().st_mode)
    assert mode == 0o755


def test_read_only_folder_is_staged_owner_writable(tingle_env, root, source, installed, non_root):
    """A ``0555`` folder installs ``u+w``; files keep their bits; replacing leaves nothing."""
    lib = source.path / "lib"
    lib.mkdir()
    (lib / "data.txt").write_text("ro\n")
    (lib / "data.txt").chmod(0o444)
    lib.chmod(0o555)
    expected = integrity_record(source.path)

    installed(source)

    folder = root / "vendor" / NAME
    assert stat.S_IMODE((folder / "lib").stat().st_mode) == 0o755
    assert stat.S_IMODE((folder / "lib" / "data.txt").stat().st_mode) == 0o444
    record = json.loads((folder / ".tingle-integrity.json").read_text())
    assert record["files"] == expected["files"]

    result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert leftovers(root) == []


# --- the recovery step ------------------------------------------------------------------


def make_old_state(root, folder_exists, map_exists=True):
    """Build ``vendor/.hello.tingle-old`` (a complete module with its record) on disk."""
    old = root / "vendor" / f".{NAME}.tingle-old"
    (old / "hello").mkdir(parents=True)
    (old / "hello" / "main.sh").write_text("#!/bin/sh\necho old\n")
    (old / "hello" / "main.sh").chmod(0o755)
    (old / "module.json").write_text(json.dumps({"name": NAME}))
    commands = {"hello": {"path": "vendor/hello/hello/main.sh", "short_help": "old"}}
    (old / "commands.json").write_text(json.dumps(commands))
    write_record(old)
    if map_exists:
        maps = root / "commands" / "vendor"
        maps.mkdir(parents=True, exist_ok=True)
        (maps / f"{NAME}.json").write_text(json.dumps(commands))
    if folder_exists:
        new = root / "vendor" / NAME
        new.mkdir()
        (new / "new.txt").write_text("new\n")
        write_record(new)
    return old


def make_staging(root, kind):
    """Build a lone staging entry: ``new``, ``trash`` or ``smap``."""
    if kind == "smap":
        path = root / "commands" / "vendor" / f".{NAME}.json.tingle-new"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{}\n")
    else:
        path = root / "vendor" / f".{NAME}.tingle-{kind}"
        (path / "deep").mkdir(parents=True)
        (path / "deep" / "x").write_text("x\n")
        (path / "deep").chmod(0o555)
    return path


STATES = {
    "old-without-folder": "Would recover",
    "old-beside-folder": None,
    "lone-new": None,
    "lone-trash": None,
    "lone-staged-map": None,
    "staged-map-beside-module": None,
    "only-old": "Would recover",
}


def build_state(root, state, installed, source):
    """Build ``state`` on disk; return the expected success line of ``--replace``."""
    if state == "old-without-folder":
        make_old_state(root, folder_exists=False)
        return replaced_line()
    if state == "old-beside-folder":
        make_old_state(root, folder_exists=True)
        return replaced_line()
    if state == "only-old":
        make_old_state(root, folder_exists=False, map_exists=False)
        return replaced_line()
    if state == "staged-map-beside-module":
        installed(source)
        make_staging(root, "smap")
        return replaced_line()
    make_staging(root, {"lone-new": "new", "lone-trash": "trash", "lone-staged-map": "smap"}[state])
    return installed_line(NAME, ["hello", "hi"])


@pytest.mark.parametrize("state", STATES.keys())
def test_recovery_then_replace(root, source, installed, run_tingle, state, non_root):
    """``install --replace``: the recovery step repairs the state, then the normal result."""
    expected = build_state(root, state, installed, source)

    result = installed(source, replace=True)

    assert result.stdout == expected
    assert result.stderr == notice(source.path) + "\n"
    assert leftovers(root) == []
    assert (root / "vendor" / NAME / "data.txt").read_text() == "data\n"
    assert run_tingle(["hi"]).stdout == "arg:run\n"


@pytest.mark.parametrize("state", STATES.keys())
def test_recovery_under_check_writes_nothing(
    tingle_env, root, source, installed, install_module, state, non_root
):
    """``install --check``: the ``Would recover`` line when it would roll back; nothing written."""
    replace_line = build_state(root, state, installed, source)
    before = tree_state(root)

    result = install_module(source, replace=True, check=True)

    assert result.code == 0, result.stderr
    lines = result.stdout.splitlines()
    if STATES[state]:
        assert lines == ["Would recover hello from an interrupted replacement", would(replace_line)]
    else:
        assert lines == [would(replace_line)]
    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert not (root / LOCK).exists()


def test_recovery_runs_without_replace(root, source, installed):
    """A plain install also runs the recovery step for its name first."""
    make_staging(root, "new")
    make_staging(root, "smap")

    result = installed(source)

    assert result.stdout == installed_line(NAME, ["hello", "hi"])
    assert leftovers(root) == []


def test_recovery_only_touches_its_own_name(root, source, installed):
    """Staging entries of other names are never cleaned."""
    other = root / "vendor" / ".other.tingle-new"
    other.mkdir(parents=True)
    (root / "commands" / "vendor").mkdir(parents=True)
    (root / "commands" / "vendor" / ".other.json.tingle-new").write_text("{}\n")

    installed(source)

    assert leftovers(root) == [".other.json.tingle-new", ".other.tingle-new"]


@pytest.mark.parametrize("entry", ["old", "new", "trash", "smap"])
@pytest.mark.parametrize("kind", ["symlink", "wrong-type"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_bad_staging_entry_is_refused(tingle_env, root, source, refused, entry, kind, check):
    """A staging entry that is a symlink or not a folder: refused by name, nothing deleted."""
    make_staging(root, "new" if entry != "new" else "trash")
    if entry == "smap":
        path = root / "commands" / "vendor" / f".{NAME}.json.tingle-new"
    else:
        path = root / "vendor" / f".{NAME}.tingle-{entry}"
    path.parent.mkdir(parents=True, exist_ok=True)
    if kind == "symlink":
        target = tingle_env.outside / "target"
        target.mkdir()
        (target / "sentinel").write_text("keep\n")
        path.symlink_to(target)
    elif entry == "smap":
        path.mkdir()
    else:
        path.write_text("not a folder\n")
    shown = path.relative_to(root)

    refused(
        source,
        msg(f"{shown} is a symlink or not a folder; remove it by hand and retry"),
        replace=True,
        check=check,
    )


def test_module_recover_dry_run(tingle_env, root, call_fn, module_lib):
    """``module_recover --dry-run`` only reports the roll-back."""
    make_old_state(root, folder_exists=False)
    make_staging(root, "trash")
    before = tree_state(root)

    result = call_fn(module_lib, "module_recover", root, NAME, "--dry-run")

    assert result.code == 0
    assert result.stdout == "Would recover hello from an interrupted replacement\n"
    assert tree_state(root) == before


def test_module_recover_rolls_back(root, call_fn, module_lib, non_root):
    """``module_recover`` without ``--dry-run``: roll back, then delete the leftovers."""
    old = make_old_state(root, folder_exists=False)
    record = (old / ".tingle-integrity.json").read_text()
    make_staging(root, "new")
    make_staging(root, "trash")
    make_staging(root, "smap")

    result = call_fn(module_lib, "module_recover", root, NAME)

    assert (result.code, result.stdout, result.stderr) == (0, "", "")
    assert (root / "vendor" / NAME / ".tingle-integrity.json").read_text() == record
    assert leftovers(root) == []


# --- failed write steps and the rollback ---------------------------------------------------

FAIL_RULES = {
    "2": ("cp", STEP2_CP),
    "3": ("mv", STEP3_MV),
    "4": ("mv", STEP4_MV),
    "5-stage": ("cp", STEP5_CP),
    "5-rename": ("mv", STEP5_MV),
}


@pytest.mark.parametrize(
    "step, replace",
    [(step, replace) for replace in (False, True) for step in FAIL_RULES if replace or step != "3"],
    ids=lambda value: value if isinstance(value, str) else ("replace" if value else "fresh"),
)
def test_failed_step_rolls_back(
    tingle_env, root, make_source, installed, refused, tool_rules, step, replace
):
    """Steps 2 to 5 fail: exit 1, the refusal, and the tree exactly as before the run.

    A fresh install has no step 3 (nothing to move aside).
    """
    if replace:
        old = make_source(NAME, ["hello"], location=tingle_env.tmp / "old")
        installed(old)
    tool, match = FAIL_RULES[step]
    tool_rules(tool, fakes.fail_on(match))
    source = make_source(NAME, ["hello", "hi"])

    refused(source, msg(f"{FAILED[step[0]]}; nothing was changed"), replace=replace)


def test_failed_map_rename_on_replace_goes_through_trash(
    tingle_env, root, old_module, make_source, refused, tool_rules, calls
):
    """The step-5 rollback of a replacement: new folder to ``.tingle-trash``, old back, trash deleted."""
    tool_rules("mv", fakes.fail_on(STEP5_MV))
    tool_rules("rm")
    source = make_source(NAME, ["hello", "hi"])

    refused(source, msg(f"{FAILED['5']}; nothing was changed"), replace=True)

    folder = str(root / "vendor" / NAME)
    trash = str(root / "vendor" / f".{NAME}.tingle-trash")
    old = str(root / "vendor" / f".{NAME}.tingle-old")
    moves = calls("mv")
    assert moves[-2:] == [["--", folder, trash], ["--", old, folder]]
    assert ["-rf", "--", trash] in calls("rm")


def test_failed_rollback_says_what_was_left(
    tingle_env, root, old_module, make_source, install_module, installed, tool_rules
):
    """The rollback itself fails: what was left is printed; the next run repairs it."""
    tool_rules("mv", fakes.fail_on(STEP4_MV), fakes.fail_on(f"-- {OLD} {FOLDER}"))
    source = make_source(NAME, ["hello", "hi"])

    result = install_module(source, replace=True)

    old = root / "vendor" / f".{NAME}.tingle-old"
    assert result.code == 1
    assert result.stderr.splitlines()[-1] == msg(
        f"{FAILED['4']}; the rollback left {old} behind; retry the install to clean it up"
    )
    assert old.is_dir()
    assert not (root / "vendor" / NAME).exists()
    assert not (root / LOCK).exists()

    tool_rules("mv")
    result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert leftovers(root) == []


def test_failed_step_6_is_a_warning(
    tingle_env, root, old_module, make_source, installed, tool_rules
):
    """Step 6 fails: success line, the warning, exit 0; the next run deletes ``.tingle-old``."""
    tool_rules("rm", fakes.fail_on(STEP6_RM))
    source = make_source(NAME, ["hello", "hi"])

    result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert result.stderr.splitlines() == [
        notice(source.path),
        msg(
            "vendor/.hello.tingle-old/ was left behind; "
            "the next install or remove of hello deletes it"
        ),
    ]
    assert (root / "vendor" / f".{NAME}.tingle-old" / "old.txt").is_file()

    tool_rules("rm")
    installed(source, replace=True)

    assert leftovers(root) == []


# --- signals and crashes -----------------------------------------------------------------------


@pytest.mark.parametrize("replace", [False, True], ids=["fresh", "replace"])
def test_term_during_step_2_rolls_back(
    tingle_env, root, make_source, installed, refused, tool_rules, replace
):
    """TERM while staging: the rollback runs, exit 1, the tree as before."""
    if replace:
        installed(make_source(NAME, ["hello"], location=tingle_env.tmp / "old"))
    tool_rules("cp", fakes.term_parent_on(STEP2_CP))

    refused(
        make_source(NAME, ["hello", "hi"]), msg("interrupted; nothing was changed"), replace=replace
    )


@pytest.mark.parametrize(
    "tool, match",
    [("mv", STEP3_MV), ("mv", STEP4_MV), ("cp", STEP5_CP), ("mv", STEP5_MV)],
    ids=["step-3", "step-4", "step-5-stage", "step-5-rename"],
)
def test_term_during_steps_3_to_5_is_ignored(
    tingle_env, root, old_module, make_source, installed, tool_rules, run_tingle, tool, match
):
    """TERM during the renames is ignored: the replacement completes."""
    tool_rules(tool, fakes.term_parent_on(match))
    source = make_source(NAME, ["hello", "hi"])

    result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert leftovers(root) == []
    assert run_tingle(["hi"]).code == 0


def test_term_during_the_rollback_does_not_interrupt_it(
    tingle_env, root, old_module, make_source, refused, tool_rules
):
    """TERM sent while the rollback moves ``.tingle-old`` back: the rollback completes."""
    tool_rules("mv", fakes.fail_on(STEP4_MV), fakes.term_parent_on(f"-- {OLD} {FOLDER}"))
    tool_rules("rm", fakes.term_parent_on(f"-rf -- {NEW}"))

    refused(
        make_source(NAME, ["hello", "hi"]), msg(f"{FAILED['4']}; nothing was changed"), replace=True
    )


def crash(tingle_env, install_module, source, **request):
    """Run an install that a ``kill_parent_on`` rule kills; drop its temporary folder."""
    result = install_module(source, **request)
    assert result.code == -signal.SIGKILL, result
    for child in tingle_env.tmpdir.iterdir():
        make_writable(child)
        shutil.rmtree(child)


def test_fresh_install_cut_off_before_the_map(
    tingle_env, root, source, install_module, installed, tool_rules, run_tingle, call_fn, module_lib
):
    """Killed between the code copy and the map write: no command; the folder matches its record."""
    tool_rules("cp", fakes.kill_parent_on(STEP5_CP))

    crash(tingle_env, install_module, source)

    folder = root / "vendor" / NAME
    assert folder.is_dir()
    assert not (root / "commands" / "vendor" / f"{NAME}.json").exists()
    assert "hi" not in run_tingle(["commands"]).stdout.split()
    rehash = call_fn(module_lib, "module_rehash", folder)
    assert (rehash.code, rehash.stdout) == (0, "")

    tool_rules("cp")
    pid = (root / LOCK / "pid").read_text().strip()
    result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert msg(f"clearing stale lock {root / LOCK} (process {pid} is not running)") in (
        result.stderr.splitlines()
    )
    assert run_tingle(["hi"]).code == 0


def test_replacement_cut_off_between_steps_3_and_4(
    tingle_env, root, old_module, make_source, install_module, installed, tool_rules, run_tingle
):
    """Killed after the old folder was moved aside: the next run rolls it back first."""
    tool_rules("mv", fakes.kill_parent_on(STEP4_MV))
    source = make_source(NAME, ["hello", "hi"])

    crash(tingle_env, install_module, source, replace=True)

    assert not (root / "vendor" / NAME).exists()
    assert (root / "vendor" / f".{NAME}.tingle-old" / "old.txt").is_file()
    assert (root / "vendor" / f".{NAME}.tingle-new").is_dir()

    tool_rules("mv")
    check = install_module(source, replace=True, check=True)
    assert check.stdout.splitlines()[0] == "Would recover hello from an interrupted replacement"
    result = installed(source, replace=True)

    assert result.stdout == replaced_line()
    assert leftovers(root) == []


def test_old_code_is_kept_until_the_map_is_written(
    tingle_env, root, old_module, make_source, install_module, tool_rules
):
    """Killed right before the map rename: ``.tingle-old`` and the old map are still there."""
    old_map = (root / "commands" / "vendor" / f"{NAME}.json").read_bytes()
    tool_rules("mv", fakes.kill_parent_on(STEP5_MV))

    crash(tingle_env, install_module, make_source(NAME, ["hello", "hi"]), replace=True)

    assert (root / "vendor" / f".{NAME}.tingle-old" / "old.txt").is_file()
    assert (root / "vendor" / NAME / "hi" / "main.sh").is_file()
    assert (root / "commands" / "vendor" / f"{NAME}.json").read_bytes() == old_map


def test_temporary_folder_is_removed(tingle_env, source, installed, install_module):
    """The snapshot folder is gone after success, refusal and ``--check``."""
    installed(source, check=True)
    installed(source)
    refusal = install_module(source)

    assert refusal.code == 1
    assert list(tingle_env.tmpdir.iterdir()) == []


@pytest.mark.parametrize("outcome", ["success", "refusal"])
def test_cleanup_paths_are_removed(tingle_env, source, install_module, outcome):
    """``MODULE_CLEANUP_PATHS`` entries are removed by the trap, on success and refusal."""
    work = [tingle_env.tmp / "work1", tingle_env.tmp / "work 2"]
    for folder in work:
        (folder / "x").mkdir(parents=True)
    os.chmod(work[1] / "x", 0o555)

    result = install_module(source, cleanup=work, force=outcome == "refusal")

    assert result.code == (0 if outcome == "success" else 1), result.stderr
    assert not any(folder.exists() for folder in work)
