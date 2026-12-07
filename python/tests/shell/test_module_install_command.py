"""``tingle module install --path <dir>`` end to end, through the hub (module-install "Tests").

These tests prove that the **command** wires the guard chain and the write
procedure of ``install/module.sh`` correctly: the flags reach the request
globals, the install root is the running tingle's, the origin is ``path``,
and the trust notice, the success lines, the refusals and the exit status
come through unchanged.

The guard chain and the write procedure are already covered function by
function, with their full matrices, by ``test_module_guard_chain.py``,
``test_module_replace.py`` and ``test_module_write.py``. Here each case is
covered by one representative run through ``tingle module install`` instead
of repeating those matrices. Every message is asserted exactly, and the core
command names are derived at runtime.
"""

import json
import os
import stat
import subprocess

import pytest

from tests.shell.support import fakes, signing
from tests.shell.support.install import LOCK, installed_line, msg, notice
from tests.shell.support.modules import (
    RECORD_NAME,
    core_command_names,
    integrity_record,
    tree_state,
    write_record,
)

NAME = "hello"
OLD = f"*/vendor/.{NAME}.tingle-old"
NEW = f"*/vendor/.{NAME}.tingle-new"
FOLDER = f"*/vendor/{NAME}"
STEP2_CP = f"-RP -- * {NEW}"
STEP4_MV = f"-- {NEW} {FOLDER}"
STEP6_RM = f"-rf -- {OLD}"
HUB_VERBS = ("help", "resolve", "commands")


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def module_install(tingle_env, run_tingle):
    """Return ``module_install(source, *flags, cwd=None, timeout=30)``: run the command.

    ``source`` is a ``Source`` or a path, passed as ``--path <source>`` after
    the flags.
    """

    def _install(source, *flags, cwd=None, timeout=30):
        path = getattr(source, "path", source)
        return run_tingle(
            ["module", "install", *flags, "--path", str(path)], cwd=cwd, timeout=timeout
        )

    return _install


@pytest.fixture
def refused(tingle_env, module_install):
    """Return ``refused(source, *lines, flags=(), notice_for="source")``: assert a refusal.

    Exit 1, empty stdout, stderr exactly the trust notice (of ``source``, of
    ``notice_for``, or none for ``None``) then ``lines``, and nothing written:
    the root, ``outside/`` and ``TMPDIR`` are as before, and the lock is as
    before.
    """

    def _refused(source, *lines, flags=(), notice_for="source", timeout=30):
        root = tingle_env.root
        had_lock = (root / LOCK).exists()
        before = tree_state(root)
        outside = tree_state(tingle_env.outside)

        result = module_install(source, *flags, timeout=timeout)

        expected = list(lines)
        if notice_for is not None:
            shown = getattr(source, "path", source) if notice_for == "source" else notice_for
            expected.insert(0, notice(shown))
        assert result.code == 1, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == expected
        assert tree_state(root) == before
        assert tree_state(tingle_env.outside) == outside
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert (root / LOCK).exists() == had_lock
        return result

    return _refused


@pytest.fixture
def installed(tingle_env, module_install):
    """Return ``installed(source, *flags, cwd=None)``: run the command and assert success.

    Exit 0, and neither a lock nor a temporary folder is left behind.
    """

    def _installed(source, *flags, cwd=None):
        result = module_install(source, *flags, cwd=cwd)
        assert result.code == 0, result.stderr
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not (tingle_env.root / LOCK).exists()
        return result

    return _installed


@pytest.fixture
def source(make_source):
    """The module ``hello``: commands ``hello`` and ``hi``, a version and a data file."""
    made = make_source(NAME, ["hello", "hi"], module_json={"name": NAME, "version": "0.2.0"})
    (made.path / "data.txt").write_text("data\n")
    return made


@pytest.fixture
def old(tingle_env, make_source, installed):
    """An installed ``hello`` (command ``hello`` only, a data file), from ``<tmp>/old``."""
    made = make_source(NAME, ["hello"], location=tingle_env.tmp / "old")
    (made.path / "data.txt").write_text("old data\n")
    installed(made)
    return tingle_env.root / "vendor" / NAME


def replaced(commands="hello, hi"):
    return f"Replaced hello - → - from path (commands: {commands})\n"


def would(line):
    """Return the ``--check`` form of a success line."""
    return line.replace("Installed", "Would install", 1).replace("Replaced", "Would replace", 1)


def drift(*lines):
    """Return the drift refusal: the header, the indented lines, the ``--force`` hint."""
    return [
        msg(f"{NAME} has local changes:"),
        *(f"  {line}" for line in lines),
        "use --force to replace it anyway",
    ]


def leftovers(root):
    """Return the staging entries under ``vendor/`` and ``commands/vendor/``."""
    found = []
    for folder in (root / "vendor", root / "commands" / "vendor"):
        if folder.is_dir():
            found += [path.name for path in folder.iterdir() if path.name.startswith(".")]
    return sorted(found)


def set_version(root, version):
    """Write ``<root>/tingle.json`` with ``version``."""
    (root / "tingle.json").write_text(
        json.dumps({"version": version, "repo": "x/y", "manifest": []})
    )


# --- a valid module ------------------------------------------------------------------------


def test_valid_install(root, source, installed, run_tingle, complete):
    """Code, map and record are written, and the commands show up on the next invocation."""
    result = installed(source)

    assert result.stdout == installed_line(NAME, ["hello", "hi"])
    assert result.stderr == notice(source.path) + "\n"
    folder = root / "vendor" / NAME
    assert (folder / "hello" / "main.sh").is_file()
    assert (folder / "data.txt").read_text() == "data\n"
    registered = root / "commands" / "vendor" / f"{NAME}.json"
    assert registered.read_bytes() == source.map.read_bytes()
    record = json.loads((folder / RECORD_NAME).read_text())
    assert (record["source"], record["version"], record["zip_sha256"]) == ("path", None, None)
    assert record == integrity_record(folder)
    assert leftovers(root) == []

    assert run_tingle(["hi", "x"]).stdout == "arg:run\narg:x\n"
    help_text = run_tingle(["--help"]).stdout
    modules = help_text.split("\nModules:\n", 1)[1]
    assert "  hello         hello from hello\n" in modules
    assert "  hi            hi from hello\n" in modules
    assert set(complete("h").words) == {"hello", "hi"}


def test_installs_into_the_running_tingle(tingle_env, root, source, installed):
    """The install root is the tingle that runs, whatever the current folder."""
    installed(source, cwd=tingle_env.outside)

    assert (root / "vendor" / NAME / "hello" / "main.sh").is_file()
    assert list(tingle_env.outside.iterdir()) == []


# --- the trust notice ------------------------------------------------------------------------


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_notice_without_a_terminal(tingle_env, root, source, check):
    """No TTY and stdin closed: the notice on stderr, no prompt, stdout and status unchanged."""
    flags = ["--check"] if check else []
    command = [root / "bin" / "tingle", "module", "install", *flags, "--path", source.path]

    result = signing.run_detached(tingle_env, command, timeout=30)

    assert result.code == 0, result.stderr
    line = installed_line(NAME, ["hello", "hi"])
    assert result.stdout == (would(line) if check else line)
    assert result.stderr == notice(source.path) + "\n"


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_notice_on_a_refusal(old, make_source, refused, check):
    """The already-installed refusal: the notice, then the exact text."""
    flags = ("--check",) if check else ()

    refused(
        make_source(NAME),
        msg("hello is already installed; use --replace to replace it"),
        flags=flags,
    )


# --- refusals -------------------------------------------------------------------------------


def test_core_command_collision_is_refused(root, make_source, refused):
    """Every core command name, derived at runtime (``module`` included), is taken."""
    core = core_command_names(root)
    assert "module" in core
    for command in core:
        refused(
            make_source(NAME, [NAME, command]),
            msg(f"command '{command}' is already provided by core"),
        )


def test_another_modules_command_is_refused(make_module, make_source, refused):
    make_module("other", ["shared"], module_json={"name": "other"})

    refused(
        make_source(NAME, [NAME, "shared"]),
        msg(
            "command 'shared' is already provided by other; other may be skipped by the "
            "loader, see tingle module list; to free the name use tingle module remove other"
        ),
    )


@pytest.mark.parametrize("name", [*HUB_VERBS, "module"])
@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_reserved_module_name_is_refused(make_source, refused, name, check):
    """A hub verb or a core command name (``module`` itself) as the module name."""
    flags = ("--check",) if check else ()

    refused(make_source(name, ["tool"]), msg(f"module name '{name}' is reserved"), flags=flags)


def test_zip_gets_the_unzip_hint(tingle_env, refused):
    source = tingle_env.tmp / "hello.zip"
    source.write_bytes(b"PK\x03\x04")

    refused(
        source,
        msg(f"{source} is not a directory; unzip it and pass the folder"),
        notice_for=None,
    )


@pytest.mark.parametrize("where", ["missing", "empty"])
def test_missing_path_is_refused(tingle_env, refused, where):
    source = "" if where == "empty" else str(tingle_env.tmp / "absent")

    refused(source, msg(f"{source} is not a directory"), notice_for=None)


@pytest.mark.parametrize("where", ["root", "vendor-module", "parent"])
def test_source_overlapping_the_root_is_refused(tingle_env, root, make_module, refused, where):
    make_module(NAME, module_json={"name": NAME})
    source = {
        "root": root,
        "vendor-module": root / "vendor" / NAME,
        "parent": tingle_env.tmp,
    }[where]

    refused(
        source,
        msg(f"{source} overlaps the install root {root}; use a folder outside it"),
        notice_for=None,
    )


# --- accepted forms of <dir> -------------------------------------------------------------------


@pytest.mark.parametrize("form", ["trailing-slash", "dot", "relative", "spaces", "symlink"])
def test_accepted_source_forms(tingle_env, root, make_source, installed, form):
    location = tingle_env.tmp / "my src" / "hello mod" if form == "spaces" else None
    made = make_source(NAME, location=location)
    cwd = made.path if form == "dot" else tingle_env.tmp
    argument = {
        "trailing-slash": f"{made.path}/",
        "dot": ".",
        "relative": "src/hello",
        "spaces": str(made.path),
        "symlink": str(tingle_env.tmp / "linked"),
    }[form]
    if form == "symlink":
        (tingle_env.tmp / "linked").symlink_to(made.path)

    result = installed(argument, cwd=cwd)

    assert result.stdout == installed_line()
    assert result.stderr == notice(argument) + "\n"
    assert (root / "vendor" / NAME / "hello" / "main.sh").is_file()


# --- --replace ------------------------------------------------------------------------------------


def test_replace_swaps_the_module(root, old, source, installed, run_tingle):
    """The new commands are live, the old files are gone, the record is rewritten."""
    (old / "runtime.log").write_text("made at run time\n")

    result = installed(source, "--replace")

    assert result.stdout == replaced()
    assert result.stderr == notice(source.path) + "\n"
    assert (old / "data.txt").read_text() == "data\n"
    assert not (old / "runtime.log").exists()
    assert json.loads((old / RECORD_NAME).read_text()) == integrity_record(old)
    assert run_tingle(["hi"]).stdout == "arg:run\n"
    assert leftovers(root) == []


def test_replace_drops_old_commands(tingle_env, root, make_source, installed, run_tingle):
    """A command the new version no longer ships is gone from dispatch."""
    installed(make_source(NAME, ["hello", "bye"], location=tingle_env.tmp / "first"))
    assert run_tingle(["bye"]).code == 0

    result = installed(make_source(NAME, ["hello"]), "--replace")

    assert result.stdout == replaced("hello")
    assert run_tingle(["bye"]).code != 0
    assert run_tingle(["commands"]).stdout.splitlines()[-1] == "hello"


def test_replace_on_a_module_not_installed_is_a_plain_install(source, installed):
    result = installed(source, "--replace")

    assert result.stdout == installed_line(NAME, ["hello", "hi"])


def test_drift_is_refused_then_forced(old, source, refused, installed):
    (old / "data.txt").write_text("edited\n")

    refused(source, *drift("changed: data.txt"), flags=("--replace",))

    result = installed(source, "--replace", "--force")
    assert result.stdout == replaced()
    assert (old / "data.txt").read_text() == "data\n"


@pytest.mark.parametrize("record", ["missing", "corrupt"])
def test_bad_record_is_refused_then_forced(old, source, refused, installed, record):
    path = old / RECORD_NAME
    if record == "missing":
        path.unlink()
    else:
        path.write_text("{")

    refused(source, *drift(f"{record}: {RECORD_NAME}"), flags=("--replace",))

    assert installed(source, "--replace", "--force").stdout == replaced()


def test_extra_runtime_file_alone_is_replaced(old, source, installed):
    (old / "cache").mkdir()
    (old / "cache" / "state.json").write_text("{}\n")

    assert installed(source, "--replace").stdout == replaced()
    assert not (old / "cache").exists()


def test_same_version_is_reinstalled(tingle_env, root, old, installed):
    """``--replace`` from the very same folder reinstalls it (no version check)."""
    result = installed(tingle_env.tmp / "old", "--replace")

    assert result.stdout == replaced("hello")
    assert leftovers(root) == []


# --- --check ----------------------------------------------------------------------------------------


@pytest.mark.parametrize("scenario", ["fresh", "replace", "installed-no-replace", "drift"])
def test_check_has_the_status_of_the_real_run(
    tingle_env, root, make_source, module_install, scenario
):
    """``--check``: the real run's status, the ``Would`` line, nothing written, no lock."""
    flags = []
    if scenario != "fresh":
        installed_old = make_source(NAME, ["hello"], location=tingle_env.tmp / "old")
        assert module_install(installed_old).code == 0
        if scenario != "installed-no-replace":
            flags.append("--replace")
        if scenario == "drift":
            (root / "vendor" / NAME / "hello" / "main.sh").write_text("#!/bin/sh\n")
    source = make_source(NAME, ["hello", "hi"])
    before = tree_state(root)

    dry = module_install(source, "--check", *flags)

    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert not (root / LOCK).exists()
    assert dry.stderr.splitlines()[0] == notice(source.path)

    real = module_install(source, *flags)

    assert dry.code == real.code
    if real.code == 0:
        assert dry.stdout == would(real.stdout)
        assert dry.stdout.startswith("Would ")
    else:
        assert dry.stdout == real.stdout == ""
        assert dry.stderr == real.stderr


def test_check_never_takes_the_lock(root, old, source, module_install, fake_command, calls):
    fake_command("mkdir")

    result = module_install(source, "--check", "--replace")

    assert result.code == 0, result.stderr
    assert result.stdout == would(replaced())
    assert not [call for call in calls("mkdir") if LOCK in " ".join(call)]


# --- write-procedure robustness ------------------------------------------------------------------


def test_failed_step_on_a_fresh_install(source, refused, tool_rules):
    tool_rules("cp", fakes.fail_on(STEP2_CP))

    refused(
        source, msg("could not stage hello into vendor/.hello.tingle-new/; nothing was changed")
    )


def test_failed_step_on_a_replacement(old, source, refused, tool_rules):
    tool_rules("mv", fakes.fail_on(STEP4_MV))

    refused(
        source,
        msg("could not move the new vendor/hello/ into place; nothing was changed"),
        flags=("--replace",),
    )


def test_failed_step_6_is_a_warning(root, old, source, installed, tool_rules):
    tool_rules("rm", fakes.fail_on(STEP6_RM))

    result = installed(source, "--replace")

    assert result.stdout == replaced()
    assert result.stderr.splitlines() == [
        notice(source.path),
        msg(
            "vendor/.hello.tingle-old/ was left behind; "
            "the next install or remove of hello deletes it"
        ),
    ]
    assert (root / "vendor" / f".{NAME}.tingle-old").is_dir()


def test_live_lock_is_refused(root, source, refused):
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")

    refused(
        source,
        msg(
            f"another tingle operation is in progress (pid {os.getpid()} holds {lock}); "
            "nothing was changed"
        ),
        f"if no tingle operation is running, remove {lock} by hand",
    )


def test_stale_lock_is_cleared_and_taken(root, source, installed):
    lock = root / LOCK
    lock.mkdir()
    process = subprocess.Popen(["true"])
    process.wait()
    (lock / "pid").write_text(f"{process.pid}\n")

    result = installed(source)

    assert result.stdout == installed_line(NAME, ["hello", "hi"])
    assert result.stderr.splitlines() == [
        notice(source.path),
        msg(f"clearing stale lock {lock} (process {process.pid} is not running)"),
    ]
    assert not list(root.glob(f"{LOCK}*"))


def test_replace_recovers_an_interrupted_replacement(root, source, installed, run_tingle):
    """A lone ``vendor/.hello.tingle-old/``: ``--replace`` rolls it back, then replaces it."""
    old = root / "vendor" / f".{NAME}.tingle-old"
    (old / "hello").mkdir(parents=True)
    (old / "hello" / "main.sh").write_text("#!/bin/sh\necho old\n")
    (old / "hello" / "main.sh").chmod(0o755)
    (old / "module.json").write_text(json.dumps({"name": NAME}))
    commands = {"hello": {"path": "vendor/hello/hello/main.sh", "short_help": "old"}}
    (old / "commands.json").write_text(json.dumps(commands))
    write_record(old)
    (root / "commands" / "vendor").mkdir(parents=True, exist_ok=True)
    (root / "commands" / "vendor" / f"{NAME}.json").write_text(json.dumps(commands))

    dry = installed(source, "--replace", "--check")
    assert dry.stdout.splitlines() == [
        "Would recover hello from an interrupted replacement",
        would(replaced()).rstrip("\n"),
    ]

    result = installed(source, "--replace")

    assert result.stdout == replaced()
    assert leftovers(root) == []
    assert run_tingle(["hi"]).stdout == "arg:run\n"


def test_non_writable_vendor_is_refused(root, source, refused, non_root):
    (root / "vendor").mkdir(exist_ok=True)
    (root / "vendor").chmod(0o555)

    refused(source, msg(f"{root}/vendor is not writable; fix its permissions"))


# --- compatibility ----------------------------------------------------------------------------------


def test_minimum_above_the_installed_version_is_refused(root, make_source, refused):
    set_version(root, "1.2.3")
    made = make_source(NAME, module_json={"name": NAME, "min_tingle_version": "1.10.0"})

    refused(
        made,
        msg("hello requires tingle >= 1.10.0; this is tingle 1.2.3. Run 'tingle update' first."),
    )


def test_unknown_version_warns_and_installs(root, make_source, installed):
    set_version(root, "unknown")
    made = make_source(NAME, module_json={"name": NAME, "min_tingle_version": "9.9.9"})

    result = installed(made)

    assert result.stdout == installed_line()
    assert result.stderr.splitlines() == [
        notice(made.path),
        msg("cannot check min_tingle_version of hello: tingle version unknown"),
    ]


# --- read-only folders ------------------------------------------------------------------------------


def test_read_only_folder_installs_and_is_replaced(root, source, installed, non_root):
    lib = source.path / "lib"
    lib.mkdir()
    (lib / "data.txt").write_text("ro\n")
    lib.chmod(0o555)

    assert installed(source).stdout == installed_line(NAME, ["hello", "hi"])
    folder = root / "vendor" / NAME
    assert (folder / "lib" / "data.txt").read_text() == "ro\n"
    assert stat.S_IMODE((folder / "lib").stat().st_mode) & stat.S_IWUSR

    assert installed(source, "--replace").stdout == replaced()
    assert leftovers(root) == []
