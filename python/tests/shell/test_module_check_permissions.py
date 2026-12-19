"""``tingle module check``: files that other users can write to (#498).

module.md "tingle module check" (``shell/module/check.sh``): after the other
lines of a module, an "unsafe permissions (info)" line and its remedy; once per
run, a line for each shared folder (``vendor/``, ``commands/vendor/``) that
every user can write to. Information only: ``ok`` and the exit status stay.

Every mode is set with ``chmod`` so that the umask of the test run does not
matter. ``check`` and ``module`` come from ``conftest.py``.
"""

import contextlib
import json
import os
import stat

import pytest

from tests.shell.support.modules import RECORD_NAME, write_record

REPLACE = "tingle module install --replace"
FILES = {"lib/x.sh": "x\n", "lib/y.sh": "y\n"}


def lines(result):
    return result.stdout.splitlines()


def remedy(target, force=False):
    flag = " --force" if force else ""
    return f"  → {REPLACE}{flag} {target}"


def unsafe(count, first):
    if count == 1:
        return f"  unsafe permissions (info): 1 file or folder writable by other users: {first}"
    return (
        f"  unsafe permissions (info): {count} files or folders writable by other users, "
        f"e.g. {first}"
    )


def settle(made):
    """Give the module folder, its content and its map explicit, safe modes."""
    for current, folders, names in os.walk(made.folder):
        os.chmod(current, 0o755)
        for name in names:
            path = os.path.join(current, name)
            if not os.path.islink(path):
                os.chmod(path, 0o755 if os.stat(path).st_mode & 0o111 else 0o644)
    made.map.chmod(0o644)


@pytest.fixture
def shared(tingle_env):
    """Create ``vendor/`` and ``commands/vendor/`` at ``0755``; return both."""
    vendor = tingle_env.root / "vendor"
    maps = tingle_env.root / "commands" / "vendor"
    for folder in (vendor, maps):
        folder.mkdir(parents=True, exist_ok=True)
        folder.chmod(0o755)
    return vendor, maps


@pytest.fixture
def safe(module, shared):
    """Return ``safe(name, files=None, **origin)``: a module with every mode explicit and safe."""

    def _safe(name="hello", files=FILES, **origin):
        made = module(name, files, **{"source": "default", **origin})
        settle(made)
        return made

    return _safe


@contextlib.contextmanager
def umask(value):
    previous = os.umask(value)
    try:
        yield
    finally:
        os.umask(previous)


# --- Nothing unsafe -------------------------------------------------------------------------


def test_safe_modes_add_nothing(check, safe):
    safe()

    result = check()

    assert (result.code, lines(result), result.stderr) == (0, ["hello: ok"], "")


# --- Write access for other users ---------------------------------------------------------


@pytest.mark.parametrize(
    ("target", "shown"),
    [
        pytest.param("lib/x.sh", "lib/x.sh", id="recorded-file"),
        pytest.param("lib", "lib", id="folder-with-a-recorded-file"),
        pytest.param(".", "vendor/hello/", id="module-folder"),
        pytest.param(RECORD_NAME, RECORD_NAME, id="record"),
    ],
)
def test_other_users_can_write_inside_the_module(check, safe, target, shown):
    made = safe()
    (made.folder / target).chmod(0o757 if (made.folder / target).is_dir() else 0o646)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        0,
        ["hello: ok", unsafe(1, shown), remedy("hello")],
        "",
    )


def test_other_users_can_write_the_map(check, safe):
    made = safe()
    made.map.chmod(0o646)

    result = check()

    assert (result.code, lines(result)) == (
        0,
        ["hello: ok", unsafe(1, "commands/vendor/hello.json"), remedy("hello")],
    )


def test_the_count_and_the_first_path(check, safe):
    made = safe()
    for path in ("lib/x.sh", "lib/y.sh", "lib", ".tingle-integrity.json"):
        mode = 0o757 if (made.folder / path).is_dir() else 0o646
        (made.folder / path).chmod(mode)
    made.map.chmod(0o646)

    result = check()

    assert (result.code, lines(result)) == (
        0,
        ["hello: ok", unsafe(5, ".tingle-integrity.json"), remedy("hello")],
    )


def test_the_module_folder_comes_first_and_the_map_last(check, safe):
    made = safe()
    for current, folders, names in os.walk(made.folder):
        os.chmod(current, 0o757)
        for name in names:
            os.chmod(os.path.join(current, name), 0o646)
    made.map.chmod(0o646)

    first = lines(check())

    # folder, record, hello/, hello/main.sh, lib/, lib/x.sh, lib/y.sh and the map.
    assert first == ["hello: ok", unsafe(8, "vendor/hello/"), remedy("hello")]

    made.folder.chmod(0o755)
    (made.folder / RECORD_NAME).chmod(0o644)
    (made.folder / "hello").chmod(0o755)
    (made.folder / "hello" / "main.sh").chmod(0o755)
    (made.folder / "lib").chmod(0o755)
    (made.folder / "lib" / "x.sh").chmod(0o644)
    (made.folder / "lib" / "y.sh").chmod(0o644)

    assert lines(check()) == [
        "hello: ok",
        unsafe(1, "commands/vendor/hello.json"),
        remedy("hello"),
    ]


def test_the_map_is_last_among_several(check, safe):
    made = safe()
    (made.folder / "lib" / "y.sh").chmod(0o646)
    made.map.chmod(0o646)

    assert lines(check()) == ["hello: ok", unsafe(2, "lib/y.sh"), remedy("hello")]


# --- Write access for the group -----------------------------------------------------------


@pytest.mark.parametrize("vendor_mode, reported", [(0o755, True), (0o775, False)])
def test_group_write_in_the_module_depends_on_vendor(check, safe, shared, vendor_mode, reported):
    made = safe()
    shared[0].chmod(vendor_mode)
    (made.folder / "lib" / "x.sh").chmod(0o664)
    (made.folder / "lib").chmod(0o775)

    expected = ["hello: ok"]
    if reported:
        expected += [unsafe(2, "lib"), remedy("hello")]

    result = check()

    assert (result.code, lines(result)) == (0, expected)


@pytest.mark.parametrize("maps_mode, reported", [(0o755, True), (0o775, False)])
def test_group_write_of_the_map_depends_on_commands_vendor(
    check, safe, shared, maps_mode, reported
):
    made = safe()
    shared[1].chmod(maps_mode)
    made.map.chmod(0o664)

    expected = ["hello: ok"]
    if reported:
        expected += [unsafe(1, "commands/vendor/hello.json"), remedy("hello")]

    assert lines(check()) == expected


def test_the_two_shared_folders_are_judged_apart(check, safe, shared):
    made = safe()
    shared[0].chmod(0o775)
    (made.folder / "lib" / "x.sh").chmod(0o664)
    made.map.chmod(0o664)

    assert lines(check()) == [
        "hello: ok",
        unsafe(1, "commands/vendor/hello.json"),
        remedy("hello"),
    ]


def test_other_write_is_reported_whatever_the_shared_folder(check, safe, shared):
    made = safe()
    shared[0].chmod(0o775)
    (made.folder / "lib" / "x.sh").chmod(0o666)

    assert lines(check()) == ["hello: ok", unsafe(1, "lib/x.sh"), remedy("hello")]


# --- What is not checked ---------------------------------------------------------------------


def test_extra_files_and_the_folders_that_hold_only_them_are_not_checked(check, safe):
    made = safe()
    (made.folder / "cache.db").write_text("run-time")
    (made.folder / "cache.db").chmod(0o666)
    (made.folder / "sub").mkdir()
    (made.folder / "sub" / "log").write_text("run-time")
    (made.folder / "sub" / "log").chmod(0o666)
    (made.folder / "sub").chmod(0o777)

    result = check()

    assert (result.code, lines(result)) == (
        0,
        ["hello: ok", "  extra (info): cache.db", "  extra (info): sub/log"],
    )


def test_a_symlink_is_not_checked(check, safe, tingle_env):
    made = safe()
    target = tingle_env.outside / "target"
    target.write_text("x")
    target.chmod(0o666)
    (made.folder / "link").symlink_to(target)

    result = check()

    assert (result.code, lines(result)) == (0, ["hello: ok", "  extra (info): link"])


def test_a_symlinked_map_is_not_checked(check, safe, tingle_env):
    made = safe()
    real = tingle_env.outside / "map.json"
    real.write_text(made.map.read_text())
    real.chmod(0o666)
    made.map.unlink()
    made.map.symlink_to(real)

    assert lines(check()) == ["hello: ok"]


def test_a_named_orphan_folder_has_no_map_to_check(check, safe):
    made = safe()
    made.map.unlink()
    (made.folder / "lib" / "x.sh").chmod(0o646)

    assert lines(check("hello")) == ["hello: ok", unsafe(1, "lib/x.sh"), remedy("hello")]


# --- With drift and with the origin ---------------------------------------------------------


def test_drift_and_unsafe_permissions_share_one_remedy(check, safe):
    made = safe()
    (made.folder / "lib" / "x.sh").write_text("changed\n")
    (made.folder / "lib" / "x.sh").chmod(0o646)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        [
            "hello: drifted",
            "  changed: lib/x.sh",
            unsafe(1, "lib/x.sh"),
            remedy("hello", force=True),
        ],
        "",
    )


def test_a_path_origin_names_the_dir_in_the_remedy(check, safe):
    made = safe(source="path")
    (made.folder / "lib" / "x.sh").chmod(0o646)

    assert lines(check()) == [
        "hello: ok",
        unsafe(1, "lib/x.sh"),
        f"  → {REPLACE} --path <dir>",
    ]


def test_a_path_origin_with_drift_keeps_force(check, safe):
    made = safe(source="path")
    (made.folder / "lib" / "x.sh").write_text("changed\n")
    (made.folder / "lib" / "x.sh").chmod(0o646)

    assert lines(check())[-1] == f"  → {REPLACE} --force --path <dir>"


# --- Modules without a usable record ------------------------------------------------------


def test_no_record_has_no_permission_finding(check, safe):
    made = safe()
    (made.folder / RECORD_NAME).unlink()
    (made.folder / "lib" / "x.sh").chmod(0o646)
    made.map.chmod(0o646)

    result = check()

    assert (result.code, lines(result)) == (
        1,
        ["hello: no integrity record", remedy("hello", force=True)],
    )


def test_a_corrupt_record_has_no_permission_finding(check, safe):
    made = safe()
    (made.folder / RECORD_NAME).write_text("not json")
    (made.folder / "lib" / "x.sh").chmod(0o646)

    assert lines(check()) == ["hello: corrupt integrity record", remedy("hello", force=True)]


def test_a_symlinked_module_folder_has_no_permission_finding(check, safe, tingle_env):
    made = safe()
    (made.folder / "lib" / "x.sh").chmod(0o646)
    real = tingle_env.outside / "hello"
    made.folder.rename(real)
    made.folder.symlink_to(real)

    result = check()

    assert (result.code, lines(result)[1:]) == (1, [remedy("hello", force=True)])
    assert "unsafe permissions" not in result.stdout


def test_a_module_that_is_not_installed_has_no_finding(check, safe):
    safe()

    assert lines(check("ghost")) == ["ghost: not installed"]


# --- The shared folders ---------------------------------------------------------------------


def test_vendor_writable_by_every_user_is_reported_once_after_the_modules(
    check, safe, shared, tingle_env
):
    safe("alpha")
    safe("beta")
    shared[0].chmod(0o777)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        0,
        [
            "alpha: ok",
            "beta: ok",
            "vendor/: writable by every user (info)",
            f'  → chmod o-w "{tingle_env.root.resolve() / "vendor"}"',
        ],
        "",
    )


def test_commands_vendor_writable_by_every_user_is_reported_once(check, safe, shared, tingle_env):
    safe("alpha")
    safe("beta")
    shared[1].chmod(0o777)

    assert lines(check()) == [
        "alpha: ok",
        "beta: ok",
        "commands/vendor/: writable by every user (info)",
        f'  → chmod o-w "{tingle_env.root.resolve() / "commands" / "vendor"}"',
    ]


def test_both_shared_folders_come_vendor_first(check, safe, shared, tingle_env):
    safe()
    shared[0].chmod(0o777)
    shared[1].chmod(0o777)
    root = tingle_env.root.resolve()

    assert lines(check()) == [
        "hello: ok",
        "vendor/: writable by every user (info)",
        f'  → chmod o-w "{root / "vendor"}"',
        "commands/vendor/: writable by every user (info)",
        f'  → chmod o-w "{root / "commands" / "vendor"}"',
    ]


def test_group_write_of_a_shared_folder_is_not_reported(check, safe, shared):
    safe()
    shared[0].chmod(0o775)
    shared[1].chmod(0o775)

    assert lines(check()) == ["hello: ok"]


def test_the_shared_folder_lines_keep_the_exit_status_of_a_drift(check, safe, shared):
    made = safe()
    (made.folder / "lib" / "x.sh").write_text("changed\n")
    shared[0].chmod(0o777)

    result = check()

    assert result.code == 1
    assert lines(result)[-2].startswith("vendor/: writable")


def test_the_shared_folders_are_not_reported_with_nothing_installed(check, shared):
    shared[0].chmod(0o777)
    shared[1].chmod(0o777)

    result = check()

    assert (result.code, lines(result)) == (0, ["no modules installed"])


def test_the_shared_folders_are_not_reported_with_unknown_names_only(check, shared):
    shared[0].chmod(0o777)
    shared[1].chmod(0o777)

    result = check("ghost")

    assert (result.code, lines(result)) == (1, ["ghost: not installed"])


# --- Text and cost ------------------------------------------------------------------------------


def test_control_characters_in_an_unsafe_path_are_replaced(check, module, shared):
    made = module("hello", {"bad\x1bname": "1"}, source="default")
    settle(made)
    (made.folder / "bad\x1bname").chmod(0o646)

    assert lines(check()) == ["hello: ok", unsafe(1, "bad?name"), remedy("hello")]


def test_find_is_called_a_fixed_number_of_times(check, module, shared, fake_command, calls):
    fake_command("find")
    made = module("hello", {f"d/f{n}": "x" for n in range(3)}, source="default")
    settle(made)
    for path in made.folder.rglob("*"):
        path.chmod(0o757 if path.is_dir() else 0o646)
    check()
    few = len(calls("find"))

    for n in range(3, 40):
        (made.folder / "d" / f"f{n}").write_text("x")
    write_record(made.folder, source="default")
    for path in made.folder.rglob("*"):
        path.chmod(0o757 if path.is_dir() else 0o646)
    check()
    many = len(calls("find")) - few

    assert few > 0
    assert many == few


# --- The suggested remedy works -------------------------------------------------------------


def test_a_module_installed_under_a_loose_umask_is_fixed_by_the_suggested_reinstall(
    check, shared, make_source, run_tingle
):
    with umask(0o000):
        source = make_source("hello", ["hello"])
        install = run_tingle(["module", "install", "--path", str(source.path)])
    assert install.code == 0, install.stderr
    shared[0].chmod(0o755)
    shared[1].chmod(0o755)

    first = check()

    assert first.code == 0
    out = lines(first)
    assert out[0] == "hello: ok"
    assert out[1].startswith("  unsafe permissions (info): ")
    assert out[-1] == f"  → {REPLACE} --path <dir>"

    with umask(0o022):
        again = run_tingle(["module", "install", "--replace", "--path", str(source.path)])
    assert again.code == 0, again.stderr

    assert lines(check()) == ["hello: ok"]
    mode = stat.S_IMODE((shared[0] / "hello").stat().st_mode)
    assert mode & 0o022 == 0
    assert json.loads((shared[0] / "hello" / RECORD_NAME).read_text())["format"] == 1
