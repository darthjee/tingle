"""``tingle module check``: source folders that other users can write to (#500).

module.md "tingle module check" (``shell/module/check.sh``): run without a
name, ``check`` also reports ``sources/``, ``sources/default.json``,
``sources/vendor/``, ``sources/cache/`` and the ``*.json`` files of the last two
when other users can write to them, then one closing line. Information only:
the exit status stays.

Every mode is set with ``chmod`` so that the umask of the test run does not
matter. ``check`` and ``module`` come from ``conftest.py``.
"""

import subprocess

import pytest

from tests.shell.support import fakes, run
from tests.shell.support.root import make_layout

CLOSING = [
    "sources: other users could have changed what install by name downloads (info)",
    "  → review the output of tingle module source list, then run tingle module refresh",
]
FILES = {"lib/x.sh": "x\n"}


def lines(result):
    return result.stdout.splitlines()


def folder_lines(root, relative):
    return [
        f"{relative}/: writable by every user (info)",
        f'  → chmod o-w "{root / relative}"',
    ]


def file_lines(root, relative):
    return [
        f"{relative}: writable by other users (info)",
        f'  → chmod go-w "{root / relative}"',
    ]


@pytest.fixture
def root(tingle_env):
    """Return the resolved root, with its source folders at ``0755`` and no source file."""
    path = tingle_env.root.resolve()
    sources = path / "sources"
    sources.mkdir(exist_ok=True)
    for folder in (sources, sources / "vendor", sources / "cache"):
        folder.mkdir(exist_ok=True)
        folder.chmod(0o755)
    return path


@pytest.fixture
def files(root):
    """Create one safe file of each kind, at ``0644``; return them by their relative path."""
    made = {}
    for relative in (
        "sources/default.json",
        "sources/vendor/acme.json",
        "sources/cache/acme.json",
    ):
        path = root / relative
        path.write_text("{}")
        path.chmod(0o644)
        made[relative] = path
    return made


@pytest.fixture
def installed(module, root):
    """Install one module with safe modes, so that ``check`` has something to check."""
    for folder in (root / "vendor", root / "commands" / "vendor"):
        folder.mkdir(parents=True, exist_ok=True)
        folder.chmod(0o755)
    made = module("hello", FILES, source="default")
    for current in [made.folder, *made.folder.rglob("*")]:
        current.chmod(0o755 if current.is_dir() else 0o644)
    made.map.chmod(0o644)
    return made


# --- Nothing unsafe -------------------------------------------------------------------------


def test_safe_modes_add_nothing(check, installed, files):
    result = check()

    assert (result.code, lines(result), result.stderr) == (0, ["hello: ok"], "")


def test_missing_folders_add_nothing(check, installed, root):
    (root / "sources" / "vendor").rmdir()
    (root / "sources" / "cache").rmdir()

    assert lines(check()) == ["hello: ok"]


def test_missing_sources_folder_adds_nothing(check, installed, root):
    for child in (root / "sources" / "vendor", root / "sources" / "cache"):
        child.rmdir()
    (root / "sources" / "index" / "default.json").unlink()
    (root / "sources" / "index").rmdir()
    (root / "sources").rmdir()

    assert lines(check()) == ["hello: ok"]


# --- Folders ------------------------------------------------------------------------------------


@pytest.mark.parametrize("relative", ["sources", "sources/vendor", "sources/cache"])
def test_a_folder_writable_by_every_user_is_reported(check, installed, files, root, relative):
    (root / relative).chmod(0o757)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        0,
        ["hello: ok", *folder_lines(root, relative), *CLOSING],
        "",
    )


@pytest.mark.parametrize("relative", ["sources", "sources/vendor", "sources/cache"])
def test_a_folder_writable_by_its_group_is_not_reported(check, installed, files, root, relative):
    (root / relative).chmod(0o775)

    assert lines(check()) == ["hello: ok"]


# --- Files --------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "relative",
    ["sources/default.json", "sources/vendor/acme.json", "sources/cache/acme.json"],
)
def test_a_file_writable_by_other_users_is_reported(check, installed, files, root, relative):
    files[relative].chmod(0o646)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        0,
        ["hello: ok", *file_lines(root, relative), *CLOSING],
        "",
    )


@pytest.mark.parametrize(
    "relative, folder",
    [
        ("sources/default.json", "sources"),
        ("sources/vendor/acme.json", "sources/vendor"),
        ("sources/cache/acme.json", "sources/cache"),
    ],
)
@pytest.mark.parametrize("folder_mode, reported", [(0o755, True), (0o775, False)])
def test_group_write_of_a_file_depends_on_its_folder(
    check, installed, files, root, relative, folder, folder_mode, reported
):
    (root / folder).chmod(folder_mode)
    files[relative].chmod(0o664)

    expected = ["hello: ok"]
    if reported:
        expected += [*file_lines(root, relative), *CLOSING]

    assert lines(check()) == expected


def test_other_write_of_a_file_is_reported_whatever_its_folder(check, installed, files, root):
    (root / "sources" / "vendor").chmod(0o775)
    files["sources/vendor/acme.json"].chmod(0o666)

    assert lines(check()) == [
        "hello: ok",
        *file_lines(root, "sources/vendor/acme.json"),
        *CLOSING,
    ]


# --- Order and the closing line ---------------------------------------------------------------


def test_everything_unsafe_is_reported_in_order_with_one_closing_line(
    check, installed, files, root
):
    for relative in ("sources", "sources/vendor", "sources/cache"):
        (root / relative).chmod(0o777)
    for name in ("zed", "Beta", "acme", "mid-1", "mid"):
        for folder in ("vendor", "cache"):
            path = root / "sources" / folder / f"{name}.json"
            path.write_text("{}")
    for path in files.values():
        path.chmod(0o666)
    for folder in ("vendor", "cache"):
        for path in (root / "sources" / folder).iterdir():
            path.chmod(0o666)
    (root / "vendor").chmod(0o777)
    (root / "commands" / "vendor").chmod(0o777)

    result = check()

    expected = [
        "hello: ok",
        *folder_lines(root, "vendor"),
        *folder_lines(root, "commands/vendor"),
        *folder_lines(root, "sources"),
        *file_lines(root, "sources/default.json"),
        *folder_lines(root, "sources/vendor"),
    ]
    # The order is that of the file names: "mid-1.json" comes before "mid.json".
    names = ["Beta", "acme", "mid-1", "mid", "zed"]
    for folder in ("vendor", "cache"):
        if folder == "cache":
            expected += folder_lines(root, "sources/cache")
        for name in names:
            expected += file_lines(root, f"sources/{folder}/{name}.json")
    expected += CLOSING
    assert (result.code, lines(result), result.stderr) == (0, expected, "")
    assert result.stdout.count(CLOSING[0]) == 1


def test_several_files_of_a_folder_keep_only_the_unsafe_ones(check, installed, files, root):
    for name in ("a", "b", "c"):
        (root / "sources" / "vendor" / f"{name}.json").write_text("{}")
        (root / "sources" / "vendor" / f"{name}.json").chmod(0o644)
    (root / "sources" / "vendor" / "b.json").chmod(0o606)
    (root / "sources" / "vendor" / "c.json").chmod(0o606)

    assert lines(check()) == [
        "hello: ok",
        *file_lines(root, "sources/vendor/b.json"),
        *file_lines(root, "sources/vendor/c.json"),
        *CLOSING,
    ]


# --- Which runs report -----------------------------------------------------------------------


def test_a_named_check_prints_no_source_finding(check, installed, files, root):
    for relative in ("sources", "sources/vendor", "sources/cache"):
        (root / relative).chmod(0o777)
    for path in files.values():
        path.chmod(0o666)

    result = check("hello")

    assert (result.code, lines(result)) == (0, ["hello: ok"])


def test_a_run_with_only_invalid_names_prints_no_source_finding(check, root, files):
    (root / "sources" / "vendor").chmod(0o777)

    result = check("Bad Name")

    assert result.code == 1
    assert result.stdout == ""
    assert "invalid module name" in result.stderr


def test_an_unknown_name_prints_no_source_finding(check, root, files):
    (root / "sources" / "vendor").chmod(0o777)

    result = check("ghost")

    assert (result.code, lines(result)) == (1, ["ghost: not installed"])


def test_with_no_module_the_source_findings_follow_the_line(check, shared_open, files, root):
    (root / "sources" / "vendor").chmod(0o777)
    files["sources/default.json"].chmod(0o666)

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        0,
        [
            "no modules installed",
            *file_lines(root, "sources/default.json"),
            *folder_lines(root, "sources/vendor"),
            *CLOSING,
        ],
        "",
    )


@pytest.fixture
def shared_open(root):
    """Make ``vendor/`` and ``commands/vendor/`` writable by every user, with no module."""
    for folder in (root / "vendor", root / "commands" / "vendor"):
        folder.mkdir(parents=True, exist_ok=True)
        folder.chmod(0o777)


def test_with_no_module_and_safe_sources_only_the_line_is_printed(check, root, files):
    result = check()

    assert (result.code, lines(result)) == (0, ["no modules installed"])


def test_the_exit_status_of_a_drift_is_kept(check, installed, files, root):
    (installed.folder / "lib" / "x.sh").write_text("changed\n")
    (root / "sources" / "cache").chmod(0o777)

    result = check()

    assert result.code == 1
    assert lines(result)[-4:-2] == folder_lines(root, "sources/cache")
    assert lines(result)[-2:] == CLOSING


# --- What is judged by its target, what is not checked --------------------------------


def test_a_symlinked_folder_is_judged_by_its_target(check, installed, files, root, tingle_env):
    real = tingle_env.outside / "vendor-sources"
    (root / "sources" / "vendor" / "acme.json").rename(real.parent / "acme.json")
    (root / "sources" / "vendor").rmdir()
    real.mkdir()
    (real / "acme.json").write_text("{}")
    (real / "acme.json").chmod(0o644)
    (root / "sources" / "vendor").symlink_to(real)
    real.chmod(0o777)

    result = check()

    assert (result.code, lines(result)) == (
        0,
        ["hello: ok", *folder_lines(root, "sources/vendor"), *CLOSING],
    )

    real.chmod(0o755)
    (real / "acme.json").chmod(0o606)

    assert lines(check()) == [
        "hello: ok",
        *file_lines(root, "sources/vendor/acme.json"),
        *CLOSING,
    ]


def test_a_symlinked_default_json_is_judged_by_its_target(
    check, installed, files, root, tingle_env
):
    real = tingle_env.outside / "default.json"
    real.write_text("{}")
    real.chmod(0o666)
    (root / "sources" / "default.json").unlink()
    (root / "sources" / "default.json").symlink_to(real)

    assert lines(check()) == [
        "hello: ok",
        *file_lines(root, "sources/default.json"),
        *CLOSING,
    ]

    real.chmod(0o644)

    assert lines(check()) == ["hello: ok"]


def test_a_symlinked_source_file_is_not_checked(check, installed, files, root, tingle_env):
    real = tingle_env.outside / "acme.json"
    real.write_text("{}")
    real.chmod(0o666)
    (root / "sources" / "vendor" / "acme.json").unlink()
    (root / "sources" / "vendor" / "acme.json").symlink_to(real)
    (root / "sources" / "cache" / "acme.json").unlink()
    (root / "sources" / "cache" / "acme.json").symlink_to(real)

    assert lines(check()) == ["hello: ok"]


def test_a_leftover_temporary_file_is_not_checked(check, installed, files, root):
    for folder in ("vendor", "cache"):
        path = root / "sources" / folder / ".tingle-acme.json.123"
        path.write_text("{}")
        path.chmod(0o666)
        hidden = root / "sources" / folder / ".tingle-other.json"
        hidden.write_text("{}")
        hidden.chmod(0o666)

    assert lines(check()) == ["hello: ok"]


def test_a_file_that_is_not_json_is_not_checked(check, installed, files, root):
    path = root / "sources" / "vendor" / "notes.txt"
    path.write_text("x")
    path.chmod(0o666)
    subfolder = root / "sources" / "cache" / "dir.json"
    subfolder.mkdir()
    subfolder.chmod(0o777)

    assert lines(check()) == ["hello: ok"]


def test_the_index_folder_is_not_checked(check, installed, files, root):
    (root / "sources" / "index").chmod(0o777)
    (root / "sources" / "index" / "default.json").chmod(0o666)

    assert lines(check()) == ["hello: ok"]


def test_an_invalid_source_file_and_a_cache_without_source_are_still_checked(
    check, installed, files, root
):
    (root / "sources" / "vendor" / "broken.json").write_text("not json")
    (root / "sources" / "vendor" / "broken.json").chmod(0o666)
    (root / "sources" / "cache" / "orphan.json").write_text("{}")
    (root / "sources" / "cache" / "orphan.json").chmod(0o666)

    assert lines(check()) == [
        "hello: ok",
        *file_lines(root, "sources/vendor/broken.json"),
        *file_lines(root, "sources/cache/orphan.json"),
        *CLOSING,
    ]


# --- Text ----------------------------------------------------------------------------------


def test_control_characters_in_a_file_name_are_replaced(check, installed, files, root):
    for name, shown in (("bad\nname.json", "bad?name.json"), ("bad\x1bname.json", "bad?name.json")):
        path = root / "sources" / "vendor" / name
        path.write_text("{}")
        path.chmod(0o646)
        expected = [
            "hello: ok",
            f"sources/vendor/{shown}: writable by other users (info)",
            f'  → chmod go-w "{root / "sources" / "vendor" / shown}"',
            *CLOSING,
        ]

        result = check()

        assert (result.code, lines(result)) == (0, expected)
        path.unlink()


def test_a_newline_in_a_file_name_does_not_hide_the_next_file(check, installed, files, root):
    for name in ("a\nb.json", "c.json"):
        path = root / "sources" / "cache" / name
        path.write_text("{}")
        path.chmod(0o646)

    assert lines(check()) == [
        "hello: ok",
        "sources/cache/a?b.json: writable by other users (info)",
        f'  → chmod go-w "{root / "sources" / "cache" / "a?b.json"}"',
        *file_lines(root, "sources/cache/c.json"),
        *CLOSING,
    ]


def test_unusual_characters_in_the_file_name_and_the_root_are_escaped(
    check, installed, files, root
):
    path = root / "sources" / "vendor" / 'we ird"$`\\.json'
    path.write_text("{}")
    path.chmod(0o646)

    result = check()

    shown = f"{root}/sources/vendor/" + 'we ird\\"\\$\\`\\\\.json'
    assert lines(result)[1:3] == [
        'sources/vendor/we ird"$`\\.json: writable by other users (info)',
        f'  → chmod go-w "{shown}"',
    ]


def test_the_root_path_is_escaped_in_the_remedy(tmp_path, root_template):
    """A root with spaces, quotes and ``$``: the printed ``chmod`` still works."""
    layout = make_layout(tmp_path / 'we ird"$x', root_template)
    fakes.install_guards(layout)
    folder = layout.root / "sources" / "vendor"
    folder.mkdir(parents=True, exist_ok=True)
    folder.chmod(0o777)

    result = run.run_tingle(layout, ["module", "check"])

    shown = str(layout.root.resolve() / "sources" / "vendor").replace('"', '\\"').replace("$", "\\$")
    assert (result.code, lines(result)) == (
        0,
        [
            "no modules installed",
            "sources/vendor/: writable by every user (info)",
            f'  → chmod o-w "{shown}"',
            *CLOSING,
        ],
    )
    command = lines(result)[2].removeprefix("  → ")
    subprocess.run(["bash", "-c", command], check=True)
    assert folder.stat().st_mode & 0o002 == 0


# --- Cost and the remedy -------------------------------------------------------------------


def test_the_remedies_clear_the_findings(check, installed, files, root):
    for relative in ("sources", "sources/vendor", "sources/cache"):
        (root / relative).chmod(0o777)
    for path in files.values():
        path.chmod(0o666)

    first = check()
    commands = [line.removeprefix("  → ") for line in lines(first) if line.startswith("  → chmod")]
    assert len(commands) == 6

    for command in commands:
        subprocess.run(["bash", "-c", command], check=True)

    assert lines(check()) == ["hello: ok"]


def test_find_is_called_a_fixed_number_of_times(
    check, installed, files, root, fake_command, calls
):
    fake_command("find")
    for folder in ("vendor", "cache"):
        (root / "sources" / folder / "extra0.json").write_text("{}")
        (root / "sources" / folder / "extra0.json").chmod(0o646)
    check()
    few = len(calls("find"))

    for folder in ("vendor", "cache"):
        for n in range(1, 30):
            path = root / "sources" / folder / f"extra{n}.json"
            path.write_text("{}")
            path.chmod(0o646)
    check()
    many = len(calls("find")) - few

    assert few > 0
    assert many == few


