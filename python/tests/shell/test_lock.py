"""The write lock shared by ``tingle update`` and the module commands (``install/lock.sh``).

install-guard "Lock" (#386): one ``<root>/.tingle-update.lock/`` per install
root, an atomic ``mkdir`` with the owner's pid in ``pid``; a live holder is
refused at once; a stale lock (no pid file, a pid that is not all digits, a
dead pid) is cleared through an atomic rename to ``<lock>.stale.<pid>`` and
taken; leftover ``.stale.*`` folders are removed. ``tingle update`` uses the
same helper, with its generalized busy message.
"""

import os
import subprocess

import pytest

from tests.shell.support import fakes
from tests.shell.support.env import SYSTEM_PATH, base_env

LOCK = ".tingle-update.lock"
INSTALLED = "1.0.0"
TARGET = "1.1.0"

# Sourced by call_fn: the lock library, a stale hook that reports its
# arguments, and ``take <root> [<hold seconds>]``, which reports what
# tingle_lock_take did, optionally holds the lock (and checks it was not
# taken away meanwhile), then releases it twice.
PROBE = """
. "@LOCK_SH@"
tingle_lock_on_stale() { printf 'hook=%s|%s\\n' "$1" "$2"; }
take() {
    local status=0
    tingle_lock_take "$1" || status=$?
    printf 'status=%s\\nself=%s\\ndir=%s\\nholder=%s\\n' \\
        "$status" "$$" "$TINGLE_LOCK_DIR" "$TINGLE_LOCK_HOLDER"
    if [ -n "$TINGLE_LOCK_DIR" ]; then
        printf 'pid=%s\\n' "$(cat "$TINGLE_LOCK_DIR/pid")"
    fi
    if [ -n "${2:-}" ] && [ -n "$TINGLE_LOCK_DIR" ]; then
        sleep "$2"
        if [ "$(cat "$TINGLE_LOCK_DIR/pid" 2>/dev/null)" = "$$" ]; then
            echo "hold=kept"
        else
            echo "hold=stolen"
        fi
    fi
    tingle_lock_release
    tingle_lock_release
    printf 'released=%s\\n' "${TINGLE_LOCK_DIR:-yes}"
}
"""


def parse(stdout):
    """Return the ``key=value`` lines of the probe as a dict (``hook`` as a list)."""
    found = {"hook": []}
    for line in stdout.splitlines():
        key, _, value = line.partition("=")
        if key == "hook":
            found["hook"].append(value)
        else:
            found[key] = value
    return found


def dead_pid():
    """Return the pid of a process that has already exited."""
    process = subprocess.Popen(["true"])
    process.wait()
    return process.pid


@pytest.fixture
def probe(tingle_env):
    path = tingle_env.tmp / "lock_probe.sh"
    lock_sh = tingle_env.root / "install" / "lock.sh"
    path.write_text("#!/usr/bin/env bash\n" + PROBE.replace("@LOCK_SH@", str(lock_sh)))
    return path


@pytest.fixture
def root(tingle_env):
    """An install root to lock: the copied root."""
    return tingle_env.root


def stale_leftovers(root):
    return sorted(path.name for path in root.glob(f"{LOCK}.stale.*"))


def write_lock(root, pid=None):
    """Plant a lock; ``pid`` is the ``pid`` file's text (``None``: no pid file)."""
    lock = root / LOCK
    lock.mkdir()
    if pid is not None:
        (lock / "pid").write_text(f"{pid}\n" if pid else "")
    return lock


def test_free_lock_is_taken_and_released(root, call_fn, probe):
    """A free lock is taken with the caller's pid, and released (twice, safely)."""
    result = call_fn(probe, "take", root)

    found = parse(result.stdout)
    assert result.stderr == ""
    assert found["status"] == "0"
    assert found["dir"] == str(root / LOCK)
    assert found["pid"] == found["self"]
    assert found["hook"] == []
    assert found["released"] == "yes"
    assert not (root / LOCK).exists()


def test_release_never_removes_a_lock_held_by_another(root, call_fn, probe, tingle_env):
    """``tingle_lock_release`` removes the lock only while its pid file holds ``$$``."""
    script = tingle_env.tmp / "steal.sh"
    script.write_text(
        probe.read_text()
        + 'swap() { tingle_lock_take "$1"; echo 999999 > "$TINGLE_LOCK_DIR/pid"; '
        + "tingle_lock_release; }\n"
    )

    result = call_fn(script, "swap", root)

    assert result.code == 0
    assert (root / LOCK / "pid").read_text() == "999999\n"


@pytest.mark.parametrize("holder", ["test", "init"])
def test_live_holder_is_refused_at_once(root, call_fn, probe, holder):
    """A running holder (this test, or pid 1 of maybe another user): status 1, holder set."""
    pid = os.getpid() if holder == "test" else 1
    lock = write_lock(root, pid)

    result = call_fn(probe, "take", root, timeout=10)

    found = parse(result.stdout)
    assert result.stderr == ""
    assert found["status"] == "1"
    assert found["holder"] == str(pid)
    assert found["dir"] == ""
    assert found["hook"] == []
    assert (lock / "pid").read_text() == f"{pid}\n"
    assert stale_leftovers(root) == []


@pytest.mark.parametrize(
    "content",
    [None, "", "abc", "12a", "-1", " 1"],
    ids=["no-pid-file", "empty", "letters", "digits-then-letter", "negative", "space"],
)
def test_lock_without_a_valid_pid_is_stale(root, call_fn, probe, content):
    """No pid file, or a pid that is not all digits: stale, the hook is called, then taken."""
    write_lock(root, content)

    result = call_fn(probe, "take", root)

    found = parse(result.stdout)
    assert found["status"] == "0"
    assert found["hook"] == [f"{root / LOCK}|"]
    assert found["pid"] == found["self"]
    assert stale_leftovers(root) == []
    assert not (root / LOCK).exists()


def test_dead_pid_is_stale(root, call_fn, probe):
    """A pid whose process is gone: stale, the hook gets that pid, then taken."""
    pid = dead_pid()
    write_lock(root, pid)

    result = call_fn(probe, "take", root)

    found = parse(result.stdout)
    assert found["status"] == "0"
    assert found["hook"] == [f"{root / LOCK}|{pid}"]
    assert found["pid"] == found["self"]
    assert stale_leftovers(root) == []


def test_stale_lock_is_renamed_before_it_is_deleted(root, call_fn, probe, calls, tool_rules):
    """The stale lock is cleared by ``mv <lock> <lock>.stale.<pid>``, then ``rm -rf``."""
    tool_rules("mv")
    tool_rules("rm")
    write_lock(root, "abc")

    found = parse(call_fn(probe, "take", root).stdout)

    stale = f"{root / LOCK}.stale.{found['self']}"
    assert ["--", str(root / LOCK), stale] in calls("mv")
    rm_calls = calls("rm")
    assert ["-rf", "--", stale] in rm_calls
    assert ["-rf", "--", str(root / LOCK)] not in rm_calls[: rm_calls.index(["-rf", "--", stale])]


def test_stale_leftovers_are_removed(root, call_fn, probe):
    """Leftover ``<lock>.stale.*`` folders are removed once the lock is taken."""
    for name in ("123", "abc"):
        leftover = root / f"{LOCK}.stale.{name}"
        (leftover / "deep").mkdir(parents=True)
        (leftover / "pid").write_text(f"{name}\n")
    (root / f"{LOCK}.stalefoo").mkdir()

    found = parse(call_fn(probe, "take", root).stdout)

    assert found["status"] == "0"
    assert stale_leftovers(root) == []
    assert (root / f"{LOCK}.stalefoo").is_dir()


def test_unwritable_pid_file_is_status_2(root, call_fn, probe, tingle_env, non_root):
    """A lock that cannot be taken for another reason (root not writable): status 2, silent."""
    root.chmod(0o555)
    try:
        result = call_fn(probe, "take", root)
    finally:
        root.chmod(0o755)

    found = parse(result.stdout)
    assert result.stderr == ""
    assert found["status"] == "2"
    assert found["dir"] == ""
    assert not (root / LOCK).exists()


# --- two clearers ------------------------------------------------------------------


def start_take(layout, probe, root, hold, path=None):
    """Start ``take <root> <hold>`` in its own bash, in the background."""
    env = base_env(layout)
    if path:
        env["PATH"] = path
    return subprocess.Popen(
        ["bash", "-c", 'source "$1"; shift; take "$@"', "take", str(probe), str(root), str(hold)],
        env=env,
        cwd=str(layout.tmp),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
    )


def finish(process):
    stdout, stderr = process.communicate(timeout=30)
    return parse(stdout), stderr


def test_two_clearers_of_one_stale_lock(root, tingle_env, probe, tool_rules):
    """Two processes judge the same lock stale: one takes it, the other sees it held.

    ``rm`` of a ``.stale.*`` folder is slowed down, so both have judged the
    lock stale and both try the rename before either takes the lock again.
    """
    tool_rules("rm", fakes.Rule(f"-rf -- {root}/{LOCK}.stale.*", sleep=0.4))
    write_lock(root, dead_pid())

    first = start_take(tingle_env, probe, root, 0.9)
    second = start_take(tingle_env, probe, root, 0.9)
    results = [finish(first), finish(second)]

    statuses = sorted(found["status"] for found, _ in results)
    assert statuses == ["0", "1"], results
    winner = next(found for found, _ in results if found["status"] == "0")
    loser = next(found for found, _ in results if found["status"] == "1")
    assert winner["hold"] == "kept"
    assert loser["holder"] == winner["self"]
    for found, _ in results:
        assert len(found["hook"]) == 1
    assert not (root / LOCK).exists()
    assert stale_leftovers(root) == []


def shim_dir(layout, name, tool, *rules):
    """Write a private shim folder holding ``tool`` with ``rules``; return its ``PATH``."""
    folder = layout.tmp / name
    folder.mkdir()
    shim = folder / tool
    real = subprocess.run(
        ["sh", "-c", f"command -v {tool}"],
        env={"PATH": SYSTEM_PATH},
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    shim.write_text(fakes.render_shim(layout, tool, "rules", rules, real))
    shim.chmod(0o755)
    return f"{folder}:{layout.fakebin}:{SYSTEM_PATH}"


@pytest.mark.xfail(
    strict=True,
    reason="lock.sh tingle_lock_take: a clearer that judged a lock stale renames "
    "whatever is at <lock> later on, so it can clear another clearer's fresh lock",
)
def test_slow_clearer_never_clears_a_fresh_lock(root, tingle_env, probe):
    """A clearer slow to rename never takes away the lock another clearer just took.

    A judges the lock stale and takes it again at once; B judged the same lock
    stale and renames only afterwards. B must not rename A's fresh lock.
    """
    stale = f"-- {root}/{LOCK} {root}/{LOCK}.stale.*"
    fast = shim_dir(
        tingle_env, "bin_fast", "rm", fakes.Rule(f"-rf -- {root}/{LOCK}.stale.*", sleep=0.1)
    )
    slow = shim_dir(tingle_env, "bin_slow", "mv", fakes.Rule(stale, sleep=0.6))
    write_lock(root, dead_pid())

    first = start_take(tingle_env, probe, root, 0.9, path=fast)
    second = start_take(tingle_env, probe, root, 0.9, path=slow)
    a, b = finish(first)[0], finish(second)[0]

    assert a["status"] == "0"
    assert a["hold"] == "kept"
    assert b["status"] == "1"
    assert b["holder"] == a["self"]


# --- tingle update on the shared lock -------------------------------------------------


@pytest.fixture
def kit(installed_root, signing_kit):
    """A signed install of 1.0.0, with 1.1.0 published."""
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)
    return signing_kit


def test_update_refuses_a_live_lock(kit):
    """``tingle update`` refuses a live lock with the generalized busy text; nothing changed."""
    target = kit.install_dir
    lock = target / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")

    result = kit.update(TARGET)

    assert result.code == 1
    busy = (
        f"installer.sh: another tingle operation on '{target}' is in progress "
        f"(pid {os.getpid()} holds '{lock}'); nothing was changed"
    )
    assert result.stderr.splitlines()[-2:] == [
        busy,
        f"installer.sh: if no tingle operation is running, remove '{lock}' by hand",
    ]
    assert kit.tingle_json()["version"] == INSTALLED
    assert (lock / "pid").read_text() == f"{os.getpid()}\n"


def test_update_clears_a_stale_lock(kit):
    """``tingle update`` clears a stale lock with its warning, then updates."""
    pid = dead_pid()
    lock = kit.install_dir / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{pid}\n")
    (kit.install_dir / f"{LOCK}.stale.42").mkdir()

    result = kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert (
        f"installer.sh: warning: clearing stale lock '{lock}' (process {pid} is not running)"
        in result.stderr.splitlines()
    )
    assert kit.tingle_json()["version"] == TARGET
    assert not lock.exists()
    assert stale_leftovers(kit.install_dir) == []
