"""Replacement, the drift guard, ``module_rehash``, orphans, the lock and the dry run.

install-guard "Replacement and the drift guard", "The re-hash routine", "Dry
run", "Lock" and "Tests" (#385, #386, #387, #390). Escape targets of the
malicious records are FIFOs in ``outside/``: opening one would hang the run,
so a test that finishes proves it was never opened.
"""

import json
import os
import subprocess

import pytest

from tests.shell.support.install import LOCK, installed_line, msg, notice
from tests.shell.support.modules import RECORD_NAME, set_version, tree_state, write_record

NAME = "hello"
FILES = ("commands.json", "data.txt", "hello/main.sh", "lib/x.txt", "module.json")


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def new_source(tingle_env, make_source):
    """The replacement source: ``hello`` with commands ``hello`` and ``hi``."""
    return make_source(NAME, ["hello", "hi"], location=tingle_env.tmp / "new")


@pytest.fixture
def install_old(tingle_env, make_source, installed):
    """Return ``install_old(**request) -> Path``: install the old ``hello``, return its folder.

    Its recorded files are ``FILES`` (LC_ALL=C order).
    """

    def _install_old(**request):
        old = make_source(NAME, ["hello"], location=tingle_env.tmp / "old")
        (old.path / "data.txt").write_text("data\n")
        (old.path / "lib").mkdir()
        (old.path / "lib" / "x.txt").write_text("x\n")
        installed(old, **request)
        return tingle_env.root / "vendor" / NAME

    return _install_old


@pytest.fixture
def old(install_old):
    return install_old()


def replaced(old_version="-", new_version="-", origin="path", commands="hello, hi"):
    return f"Replaced hello {old_version} → {new_version} from {origin} (commands: {commands})\n"


def drift(*lines):
    """Return the drift refusal: the header, the indented lines, the ``--force`` hint."""
    return [
        msg(f"{NAME} has local changes:"),
        *(f"  {line}" for line in lines),
        "use --force to replace it anyway",
    ]


def record_of(folder):
    return json.loads((folder / RECORD_NAME).read_text())


def fifo(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    os.mkfifo(path)
    return path


# --- replacement -----------------------------------------------------------------------


def test_replace_on_a_module_not_installed_is_a_plain_install(new_source, installed):
    result = installed(new_source, replace=True)

    assert result.stdout == installed_line(NAME, ["hello", "hi"])


def test_replacement_swaps_the_whole_folder(root, old, new_source, installed, run_tingle):
    """Nothing of the old folder (run-time files included) is carried over."""
    (old / "runtime.log").write_text("made at run time\n")

    result = installed(new_source, replace=True)

    assert result.stdout == replaced()
    assert result.stderr == notice(new_source.path) + "\n"
    assert not (old / "runtime.log").exists()
    assert not (old / "data.txt").exists()
    assert sorted(entry["path"] for entry in record_of(old)["files"]) == [
        "commands.json",
        "hello/main.sh",
        "hi/main.sh",
        "module.json",
    ]
    assert run_tingle(["hi"]).code == 0
    assert not list((root / "vendor").glob(".*"))


@pytest.mark.parametrize(
    "first, second, line",
    [
        (
            {"origin": "default", "version": "1.0.0", "sha256": "aa" * 32},
            {},
            replaced("1.0.0", "-"),
        ),
        (
            {},
            {"origin": "mysource", "version": "2.0.0", "sha256": "bb" * 32},
            replaced("-", "2.0.0", "mysource"),
        ),
        (
            {"origin": "default", "version": "1.0.0", "sha256": "aa" * 32},
            {"origin": "other", "version": "1.1.0", "sha256": "cc" * 32},
            replaced("1.0.0", "1.1.0", "other"),
        ),
    ],
    ids=["named-to-path", "path-to-named", "named-to-named"],
)
def test_record_swaps_with_the_folder(install_old, new_source, installed, first, second, line):
    """No field of the old record survives, including when the origin changes."""
    folder = install_old(**first)
    before = record_of(folder)
    assert before["source"] == first.get("origin", "path")

    result = installed(new_source, replace=True, **second)

    assert result.stdout == line
    after = record_of(folder)
    assert after["source"] == second.get("origin", "path")
    assert after["version"] == second.get("version")
    assert after["zip_sha256"] == second.get("sha256")
    assert "data.txt" not in [entry["path"] for entry in after["files"]]
    assert after["format"] == 1
    assert set(after) == {"format", "source", "version", "zip_sha256", "files"}


def test_same_version_and_hash_reinstalls(install_old, installed, tingle_env):
    """``--replace`` with the same version and zip hash reinstalls; ``--force`` repairs drift."""
    origin = {"origin": "default", "version": "1.0.0", "sha256": "aa" * 32}
    folder = install_old(**origin)
    (folder / "data.txt").write_text("edited\n")
    source = tingle_env.tmp / "old"

    result = installed(source, replace=True, force=True, **origin)

    assert result.stdout == replaced("1.0.0", "1.0.0", "default", "hello")
    assert (folder / "data.txt").read_text() == "data\n"
    assert result.stderr == ""


def test_force_without_drift_has_no_effect(old, new_source, installed):
    result = installed(new_source, replace=True, force=True)

    assert result.stdout == replaced()


# --- the drift guard ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "damage, lines",
    [
        ("change", ["changed: data.txt"]),
        ("remove", ["missing: data.txt"]),
        ("both", ["missing: data.txt", "changed: hello/main.sh"]),
        ("map", ["changed: commands.json"]),
    ],
)
def test_drift_is_refused_then_forced(old, new_source, refused, installed, damage, lines):
    """A changed or missing recorded file refuses the replacement; ``--force`` replaces."""
    if damage in ("change", "map"):
        (old / ("data.txt" if damage == "change" else "commands.json")).write_text("edited\n")
    if damage in ("remove", "both"):
        (old / "data.txt").unlink()
    if damage == "both":
        (old / "hello" / "main.sh").write_text("#!/bin/sh\necho edited\n")

    refused(new_source, *drift(*lines), replace=True)
    refused(new_source, *drift(*lines), replace=True, check=True)

    result = installed(new_source, replace=True, force=True)
    assert result.stdout == replaced()


def test_extra_runtime_file_is_not_drift(old, new_source, installed):
    (old / "cache").mkdir()
    (old / "cache" / "state.json").write_text("{}\n")

    assert installed(new_source, replace=True).stdout == replaced()


@pytest.mark.parametrize(
    "record, shown",
    [
        (None, "missing"),
        ("{", "corrupt"),
        ('{"format": 2, "files": []}', "corrupt"),
        ('{"format": "1", "files": []}', "corrupt"),
        ('{"format": 1, "files": {}}', "corrupt"),
        ('{"format": 1, "files": [{"path": 1, "sha256": "x"}]}', "corrupt"),
        ("[]", "corrupt"),
        (b'{"format": 1, \x00"files": []}', "corrupt"),
        ("folder", "corrupt"),
        ("symlink", "corrupt"),
    ],
    ids=[
        "missing",
        "invalid-json",
        "unknown-format",
        "string-format",
        "files-not-array",
        "path-not-string",
        "array",
        "raw-nul",
        "folder",
        "symlink",
    ],
)
def test_bad_record_is_refused_then_forced(
    tingle_env, old, new_source, refused, installed, record, shown
):
    """A missing, corrupt or unknown-``format`` record is drift; ``--force`` replaces."""
    path = old / RECORD_NAME
    path.unlink()
    if record == "folder":
        path.mkdir()
    elif record == "symlink":
        path.symlink_to(fifo(tingle_env.outside / "record"))
    elif isinstance(record, bytes):
        path.write_bytes(record)
    elif record is not None:
        path.write_text(record)

    refused(new_source, *drift(f"{shown}: {RECORD_NAME}"), replace=True, timeout=10)

    assert installed(new_source, replace=True, force=True).stdout == replaced()


@pytest.mark.parametrize("unsafe", ["absolute", "dot-dot", "empty", "symlinked-folder"])
def test_unsafe_record_path_is_corrupt(tingle_env, old, new_source, refused, unsafe):
    """An absolute, ``..``, empty or symlinked-folder path: corrupt, nothing outside opened."""
    target = fifo(tingle_env.outside / "dir" / "secret")
    paths = {
        "absolute": str(target),
        "dot-dot": "../../../outside/dir/secret",
        "empty": "",
        "symlinked-folder": "link/secret",
    }
    (old / "link").symlink_to(tingle_env.outside / "dir")
    record = record_of(old)
    record["files"].insert(0, {"path": paths[unsafe], "sha256": "00" * 32})
    (old / RECORD_NAME).write_text(json.dumps(record))

    refused(new_source, *drift(f"corrupt: {RECORD_NAME}"), replace=True, timeout=10)


@pytest.mark.parametrize("now", ["symlink", "folder", "fifo"])
def test_recorded_path_that_is_no_longer_a_file_is_changed(
    tingle_env, old, new_source, refused, installed, now
):
    """A recorded path that is now a symlink, a folder or a FIFO: changed, never followed."""
    data = old / "data.txt"
    data.unlink()
    if now == "symlink":
        data.symlink_to(fifo(tingle_env.outside / "data"))
    elif now == "folder":
        data.mkdir()
    else:
        os.mkfifo(data)

    refused(new_source, *drift("changed: data.txt"), replace=True, timeout=10)

    assert installed(new_source, replace=True, force=True, timeout=10).stdout == replaced()


def test_unreadable_recorded_file_is_changed(old, new_source, refused, non_root):
    (old / "data.txt").chmod(0o000)

    refused(new_source, *drift("changed: data.txt"), replace=True)


def test_drift_paths_are_sanitized(old, new_source, refused):
    """A recorded path with a control character is printed with ``?``."""
    (old / "e\x1bvil.txt").write_text("x\n")
    write_record(old)
    (old / "e\x1bvil.txt").unlink()

    refused(new_source, *drift("missing: e?vil.txt"), replace=True)


# --- orphans (#385) -----------------------------------------------------------------------


@pytest.mark.parametrize("force", [False, True])
def test_replace_over_an_orphan_map(write_map, new_source, installed, force):
    """``--replace`` over an orphan map replaces it; ``--force`` has no effect."""
    write_map(NAME, {"hello": {"path": "vendor/hello/hello/main.sh", "short_help": "o"}})

    result = installed(new_source, replace=True, force=force)

    assert result.stdout == replaced()


def test_replace_over_an_orphan_folder_with_a_matching_record(root, old, new_source, installed):
    """The orphan folder of an interrupted fresh install (matching record) is replaced."""
    (root / "commands" / "vendor" / f"{NAME}.json").unlink()

    assert installed(new_source, replace=True).stdout == replaced()


@pytest.mark.parametrize("record", [None, "{", '{"format": 9, "files": []}'])
def test_orphan_folder_without_a_good_record(root, new_source, refused, installed, record):
    """No record, or a bad one: refused, then replaced with ``--force``."""
    folder = root / "vendor" / NAME
    folder.mkdir(parents=True)
    (folder / "hand.txt").write_text("placed by hand\n")
    if record is not None:
        (folder / RECORD_NAME).write_text(record)
    shown = "missing" if record is None else "corrupt"

    refused(new_source, *drift(f"{shown}: {RECORD_NAME}"), replace=True)

    assert installed(new_source, replace=True, force=True).stdout == replaced()
    assert not (folder / "hand.txt").exists()


# --- module_rehash ------------------------------------------------------------------------


@pytest.fixture
def module_dir(tingle_env):
    """A module folder with a matching record: ``FILES``."""
    folder = tingle_env.tmp / "mod"
    for name in FILES:
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(f"{name}\n")
    write_record(folder)
    return folder


@pytest.fixture
def rehash(call_fn, module_lib):
    def _rehash(folder, timeout=10):
        return call_fn(module_lib, "module_rehash", folder, timeout=timeout)

    return _rehash


def records(*pairs):
    return "".join(f"{kind}\t{path}\0" for kind, path in pairs)


def test_rehash_match(module_dir, rehash):
    result = rehash(module_dir)

    assert (result.code, result.stdout, result.stderr) == (0, "", "")


def test_rehash_extras_only(tingle_env, module_dir, rehash):
    """Extra entries (files and symlinks) are listed in ``LC_ALL=C`` order; status 0."""
    (module_dir / "z.log").write_text("x\n")
    (module_dir / "B c.txt").write_text("x\n")
    (module_dir / "lib" / "new.txt").write_text("x\n")
    (module_dir / "link").symlink_to(tingle_env.outside)

    result = rehash(module_dir)

    assert result.code == 0
    assert result.stdout == records(
        ("extra", "B c.txt"), ("extra", "lib/new.txt"), ("extra", "link"), ("extra", "z.log")
    )


def test_rehash_drift_in_record_order_extras_last(module_dir, rehash):
    (module_dir / "module.json").write_text("edited\n")
    (module_dir / "data.txt").unlink()
    (module_dir / "commands.json").write_text("edited\n")
    (module_dir / "a-extra").write_text("x\n")

    result = rehash(module_dir)

    assert result.code == 1
    assert result.stdout == records(
        ("changed", "commands.json"),
        ("missing", "data.txt"),
        ("changed", "module.json"),
        ("extra", "a-extra"),
    )


@pytest.mark.parametrize(
    "damage",
    ["missing", "corrupt", "unknown-format", "unsafe-path", "not-a-folder", "record-symlink"],
)
def test_rehash_status_2(tingle_env, module_dir, rehash, damage):
    """A missing, corrupt or unknown-``format`` record, or no folder: status 2, nothing on stdout."""
    record = module_dir / RECORD_NAME
    folder = module_dir
    if damage == "missing":
        record.unlink()
    elif damage == "corrupt":
        record.write_text('{"format": 1, "files": [')
    elif damage == "unknown-format":
        data = json.loads(record.read_text())
        record.write_text(json.dumps({**data, "format": 2}))
    elif damage == "unsafe-path":
        data = json.loads(record.read_text())
        data["files"].append({"path": "../outside", "sha256": "00" * 32})
        record.write_text(json.dumps(data))
    elif damage == "not-a-folder":
        folder = module_dir / "data.txt"
    else:
        record.unlink()
        record.symlink_to(fifo(tingle_env.outside / "record"))

    result = rehash(folder)

    assert result.code == 2
    assert result.stdout == ""
    assert result.stderr.startswith("module_rehash: ")
    assert len(result.stderr.splitlines()) == 1


def test_rehash_ignores_unknown_record_fields(module_dir, rehash):
    """Fields may be added within ``format: 1``; readers ignore them."""
    record = module_dir / RECORD_NAME
    data = json.loads(record.read_text())
    data["future"] = {"x": 1}
    data["files"][0]["mode"] = 755
    record.write_text(json.dumps(data))

    assert rehash(module_dir).code == 0


# --- the lock in the orchestrator ----------------------------------------------------------


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_live_lock_is_refused(root, new_source, refused, check):
    """A lock held by a running process: the busy text, the remove-by-hand line, exit 1."""
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")

    refused(
        new_source,
        msg(
            f"another tingle operation is in progress (pid {os.getpid()} holds {lock}); "
            "nothing was changed"
        ),
        f"if no tingle operation is running, remove {lock} by hand",
        check=check,
    )


@pytest.mark.parametrize(
    "content", ["dead", "", "abc", None], ids=["dead-pid", "empty", "letters", "no-pid-file"]
)
def test_stale_lock_is_cleared_with_a_message(root, new_source, installed, content):
    """A stale lock is cleared with a warning and taken; ``.stale.*`` leftovers are removed."""
    lock = root / LOCK
    lock.mkdir()
    pid = ""
    if content == "dead":
        process = subprocess.Popen(["true"])
        process.wait()
        pid = str(process.pid)
        (lock / "pid").write_text(f"{pid}\n")
    elif content is not None:
        (lock / "pid").write_text(content)
    (root / f"{LOCK}.stale.7").mkdir()

    result = installed(new_source)

    assert result.stderr.splitlines() == [
        notice(new_source.path),
        msg(f"clearing stale lock {lock} (process {pid or 'unknown'} is not running)"),
    ]
    assert not list(root.glob(f"{LOCK}*"))


def test_check_never_takes_the_lock(root, old, new_source, install_module, fake_command, calls):
    """``--check`` creates no lock folder and leaves a stale lock alone."""
    fake_command("mkdir")
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text("not-a-pid\n")
    before = tree_state(root)

    result = install_module(new_source, replace=True, check=True)

    assert result.code == 0, result.stderr
    assert result.stdout == "Would replace hello - → - from path (commands: hello, hi)\n"
    assert tree_state(root) == before
    assert not [call for call in calls("mkdir") if LOCK in " ".join(call)]


def test_refused_replacement_releases_the_lock(old, new_source, refused):
    """A refused ``--replace`` leaves the old module untouched and releases the lock."""
    (old / "data.txt").write_text("edited\n")

    refused(new_source, *drift("changed: data.txt"), replace=True)


@pytest.mark.parametrize("check", [False, True], ids=["real", "check"])
def test_replace_refused_by_the_minimum_keeps_the_old_module(
    tingle_env, root, old, make_source, refused, check
):
    """A ``min_tingle_version`` above the installed one refuses ``--replace``.

    ``refused`` asserts the old module is untouched and the lock is as before.
    ``1.10.0`` is above ``1.2.3`` only when compared as integers.
    """
    set_version(root, "1.2.3")
    source = make_source(
        NAME,
        module_json={"name": NAME, "min_tingle_version": "1.10.0"},
        location=tingle_env.tmp / "new",
    )

    refused(
        source,
        msg("hello requires tingle >= 1.10.0; this is tingle 1.2.3. Run 'tingle update' first."),
        replace=True,
        check=check,
    )


# --- the dry run ------------------------------------------------------------------------------

SCENARIOS = ["fresh", "replace", "installed-no-replace", "drift", "drift-forced", "collision"]


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_check_has_the_status_of_the_real_run(
    tingle_env, root, install_old, new_source, make_module, install_module, scenario
):
    """``--check`` exits as the real run would, and leaves the root byte-identical."""
    request = {}
    if scenario != "fresh" and scenario != "collision":
        folder = install_old()
        request["replace"] = scenario != "installed-no-replace"
        if scenario.startswith("drift"):
            (folder / "data.txt").write_text("edited\n")
        if scenario == "drift-forced":
            request["force"] = True
    if scenario == "collision":
        make_module("other", ["hi"], module_json={"name": "other"})
    before = tree_state(root)

    dry = install_module(new_source, check=True, **request)

    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert not (root / LOCK).exists()
    assert dry.stderr.splitlines()[0] == notice(new_source.path)

    real = install_module(new_source, **request)

    assert dry.code == real.code
    if real.code == 0:
        assert dry.stdout == real.stdout.replace("Installed", "Would install").replace(
            "Replaced", "Would replace"
        )
    else:
        assert dry.stderr == real.stderr
