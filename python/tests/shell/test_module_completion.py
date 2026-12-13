"""Completion of ``tingle module`` (module.md "Completion"; ``shell/module/completion.sh``).

Called as ``main.sh complete <words...> <cur>``: only the committed words
(all but the last) are inspected, and the exit status is always 0. ``check``,
``install``, ``list``, ``refresh``, ``remove``, ``show`` and ``source`` are offered: ``install`` with
its flags and the file fallback after ``--path`` (never a catalog name),
nothing after ``list`` or ``refresh`` (never a source name), after ``remove``
its flags and the valid module names of ``commands/vendor/*.json`` and
``vendor/*/`` (orphan halves included), after ``show`` those names alone until one is
committed, and after ``source`` its verbs, then
nothing (source names are never offered). ``--help`` is never offered.
"""

import os

import pytest

from tests.shell.support import hub, run

FILES = "__tingle_files__"


@pytest.fixture
def module_complete(tingle_env):
    """Return ``module_complete(*words) -> list[str]``: the words ``main.sh complete`` prints.

    Asserts exit 0 and an empty stderr.
    """
    main = tingle_env.root / "shell" / "module" / "main.sh"

    def _complete(*words):
        result = run.run_script(tingle_env, main, "complete", *words)
        assert result.code == 0, result.stderr
        assert result.stderr == ""
        return result.stdout.split()

    return _complete


@pytest.mark.parametrize("cur", ["", "i", "x"])
def test_no_committed_word_offers_the_subcommands(module_complete, cur):
    """The current word is never inspected: the subcommand list is offered as is."""
    assert module_complete(cur) == [
        "check",
        "install",
        "list",
        "refresh",
        "remove",
        "show",
        "source",
    ]


def test_no_word_at_all_offers_the_subcommands(module_complete):
    assert module_complete() == ["check", "install", "list", "refresh", "remove", "show", "source"]


@pytest.mark.parametrize(
    ("committed", "expected"),
    [
        pytest.param([], ["--check", "--replace", "--path"], id="install"),
        pytest.param(["--check"], ["--replace", "--path"], id="after-check"),
        pytest.param(
            ["--replace"], ["--check", "--path", "--force", "--prune-images"], id="after-replace"
        ),
        pytest.param(
            ["--replace", "--force"], ["--check", "--path", "--prune-images"], id="after-force"
        ),
        pytest.param(
            ["--replace", "--prune-images"], ["--check", "--path", "--force"], id="after-prune"
        ),
        pytest.param(["--force"], ["--check", "--replace", "--path"], id="force-without-replace"),
        pytest.param(
            ["--prune-images"], ["--check", "--replace", "--path"], id="prune-without-replace"
        ),
        pytest.param(["--path", "d"], ["--check", "--replace"], id="after-path-value"),
        pytest.param(["--check", "--check"], ["--replace", "--path"], id="repeated-flag"),
        pytest.param(["d"], ["--check", "--replace", "--path"], id="after-a-positional"),
        pytest.param(
            ["--check", "--replace", "--force", "--prune-images", "--path", "d"],
            [],
            id="everything-committed",
        ),
    ],
)
def test_install_offers_the_flags_not_yet_committed(module_complete, committed, expected):
    assert module_complete("install", *committed, "") == expected


@pytest.mark.parametrize(
    "committed",
    [
        pytest.param(["--path"], id="path"),
        pytest.param(["--check", "--path"], id="after-flags"),
        pytest.param(["--replace", "--force", "--prune-images", "--path"], id="after-force"),
    ],
)
@pytest.mark.parametrize("cur", ["", "./sr"])
def test_after_path_asks_for_files(module_complete, committed, cur):
    assert module_complete("install", *committed, cur) == [FILES]


@pytest.mark.parametrize(
    "words",
    [
        pytest.param(["install", "--", ""], id="after-double-dash"),
        pytest.param(["install", "--check", "--", "x", ""], id="after-double-dash-and-a-word"),
        pytest.param(["install", "--", "--path", ""], id="path-after-double-dash"),
        pytest.param(["list", ""], id="after-list"),
        pytest.param(["list", "--"], id="after-list-dash"),
        pytest.param(["list", "x", ""], id="after-list-and-a-word"),
        pytest.param(["refresh", ""], id="after-refresh"),
        pytest.param(["refresh", "t"], id="after-refresh-prefix"),
        pytest.param(["refresh", "team", ""], id="after-refresh-and-a-source"),
        pytest.param(["refresh", "--", ""], id="after-refresh-dash"),
        pytest.param(["bogus", ""], id="unknown-subcommand"),
        pytest.param(["--help", ""], id="help"),
        pytest.param(["bogus", "--path", ""], id="unknown-then-path"),
    ],
)
def test_nothing_elsewhere(module_complete, words):
    assert module_complete(*words) == []


def test_help_and_module_names_are_not_offered_outside_remove(module_complete, make_module):
    """An installed module's name is offered only after ``remove``; ``--help`` never."""
    make_module("hello")

    for words in ([""], ["install", ""], ["install", "--replace", ""]):
        offered = module_complete(*words)
        assert "hello" not in offered
        assert "--help" not in offered


# --- remove -------------------------------------------------------------------------


def test_remove_without_modules_offers_only_the_flags(module_complete):
    """No ``vendor/`` and no ``commands/vendor/``: no names, exit 0."""
    assert module_complete("remove", "") == ["--check", "--force", "--prune-images"]


@pytest.mark.parametrize(
    ("committed", "expected"),
    [
        pytest.param([], ["--check", "--force", "--prune-images"], id="remove"),
        pytest.param(["--check"], ["--force", "--prune-images"], id="after-check"),
        pytest.param(["--force"], ["--check", "--prune-images"], id="after-force"),
        pytest.param(["--prune-images"], ["--check", "--force"], id="after-prune"),
        pytest.param(["--check", "--force", "--prune-images"], [], id="all"),
        pytest.param(["--force", "--force"], ["--check", "--prune-images"], id="repeated-flag"),
        pytest.param(["--bogus"], ["--check", "--force", "--prune-images"], id="unknown-option"),
    ],
)
def test_remove_offers_the_flags_not_yet_committed(
    module_complete, make_module, committed, expected
):
    make_module("hello")

    assert module_complete("remove", *committed, "") == [*expected, "hello"]


def test_remove_offers_orphan_halves(tingle_env, module_complete, make_module, write_map):
    """Names come from the maps and the folders: an orphan map or folder is offered."""
    make_module("both")
    write_map("orphan-map", {"om": {"path": "vendor/orphan-map/om/main.sh"}})
    (tingle_env.root / "vendor" / "orphan-folder").mkdir()

    assert module_complete("remove", "") == [
        "--check",
        "--force",
        "--prune-images",
        "both",
        "orphan-folder",
        "orphan-map",
    ]


def test_remove_offers_symlinked_halves(tingle_env, module_complete):
    """A symlinked map or folder (dangling too) is a half that ``remove`` unlinks."""
    (tingle_env.root / "vendor").mkdir()
    (tingle_env.root / "commands" / "vendor").mkdir()
    (tingle_env.root / "vendor" / "linked").symlink_to(tingle_env.outside)
    (tingle_env.root / "vendor" / "dangling").symlink_to(tingle_env.outside / "absent")
    (tingle_env.root / "commands" / "vendor" / "maplink.json").symlink_to(
        tingle_env.outside / "absent.json"
    )

    assert module_complete("remove", "") == [
        "--check",
        "--force",
        "--prune-images",
        "dangling",
        "linked",
        "maplink",
    ]


def test_remove_hides_staging_entries_and_invalid_names(
    tingle_env, module_complete, make_module, write_map
):
    """``.tingle-*`` staging entries, invalid names and stray files are never offered."""
    make_module("hello")
    vendor = tingle_env.root / "vendor"
    maps = tingle_env.root / "commands" / "vendor"
    for folder in (".hello.tingle-new", ".hello.tingle-old", ".hello.tingle-trash", "Bad", "a_b"):
        (vendor / folder).mkdir()
    (vendor / "x\x1by").mkdir()
    (vendor / "file").write_text("not a folder\n")
    (maps / ".hello.json.tingle-new").write_text("{}\n")
    (maps / "My_Mod.json").write_text("{}\n")
    (maps / "notes.txt").write_text("x\n")

    assert module_complete("remove", "") == ["--check", "--force", "--prune-images", "hello"]


def test_remove_names_are_sorted_and_unique(tingle_env, module_complete, make_module):
    """Both halves of a module give one name; the names are in ``LC_ALL=C`` order."""
    for name in ("zed", "a-b", "a2", "mid"):
        make_module(name)

    assert module_complete("remove", "") == [
        "--check",
        "--force",
        "--prune-images",
        "a-b",
        "a2",
        "mid",
        "zed",
    ]


@pytest.mark.parametrize(
    "words",
    [
        pytest.param(["remove", "hello", ""], id="after-a-name"),
        pytest.param(["remove", "--check", "hello", ""], id="after-flag-and-name"),
        pytest.param(["remove", "--", ""], id="after-double-dash"),
        pytest.param(["remove", "--", "--check", ""], id="after-double-dash-and-a-word"),
    ],
)
def test_remove_offers_nothing_after_the_name_or_double_dash(module_complete, make_module, words):
    make_module("hello")

    assert module_complete(*words) == []


def test_remove_never_offers_help(module_complete, make_module):
    make_module("hello")

    assert "--help" not in module_complete("remove", "")


def test_completion_copy_of_the_name_check_is_byte_identical(tingle_env):
    """completion.sh's ``module_name_is_valid`` is the hub's, character for character."""
    hub_text = (tingle_env.root / "bin" / "tingle").read_text()
    completion_text = (tingle_env.root / "shell" / "module" / "completion.sh").read_text()

    assert hub.definition(completion_text, "module_name_is_valid") == hub.definition(
        hub_text, "module_name_is_valid"
    )


def test_unreadable_vendor_folder_offers_only_the_flags(tingle_env, module_complete, non_root):
    """A folder that cannot be listed gives no names, and still exit 0."""
    vendor = tingle_env.root / "vendor"
    vendor.mkdir()
    (vendor / "hello").mkdir()
    vendor.chmod(0o000)
    try:
        assert module_complete("remove", "") == ["--check", "--force", "--prune-images"]
    finally:
        os.chmod(vendor, 0o755)


# --- show --------------------------------------------------------------------------


def test_show_offers_the_installed_names(tingle_env, module_complete, make_module, write_map):
    """Every name, orphan halves included, sorted; no flag; ``.tingle-*`` and invalid names hidden."""
    make_module("zed")
    make_module("alpha")
    write_map("orphan-map", {"om": {"path": "vendor/orphan-map/om/main.sh"}})
    vendor = tingle_env.root / "vendor"
    (vendor / "orphan-folder").mkdir()
    for hidden in (".alpha.tingle-new", ".alpha.tingle-old", "Bad", "x_y", "9lives"):
        (vendor / hidden).mkdir()

    assert module_complete("show", "") == ["alpha", "orphan-folder", "orphan-map", "zed"]
    assert module_complete("show", "a") == ["alpha", "orphan-folder", "orphan-map", "zed"]
    assert module_complete("show", "--") == ["alpha", "orphan-folder", "orphan-map", "zed"]


def test_show_offers_nothing_without_modules(module_complete):
    assert module_complete("show", "") == []


@pytest.mark.parametrize(
    "words",
    [
        pytest.param(["show", "hello", ""], id="after-a-name"),
        pytest.param(["show", "--", ""], id="after-double-dash"),
        pytest.param(["show", "--", "hello", ""], id="after-double-dash-and-a-name"),
        pytest.param(["show", "--x", "hello", ""], id="after-a-flag-and-a-name"),
    ],
)
def test_show_offers_nothing_after_the_name_or_double_dash(module_complete, make_module, words):
    make_module("hello")

    assert module_complete(*words) == []


def test_hub_completes_the_show_names(complete, make_module):
    make_module("hello")
    make_module("other")

    result = complete("module", "show", "h")

    assert (result.code, result.words, result.stderr) == (0, ("hello",), "")


# --- source --------------------------------------------------------------------------


@pytest.fixture
def populated_sources(tingle_env):
    """Hand-place sources and a cache: completion must never offer their names."""
    sources = tingle_env.root / "sources"
    for folder, name in (("vendor", "team"), ("vendor", "list"), ("cache", "team")):
        (sources / folder).mkdir(parents=True, exist_ok=True)
        (sources / folder / f"{name}.json").write_text('{"format": 1, "url": "https://a"}')
    (sources / "default.json").write_text('{"format": 1, "url": "https://a"}')


@pytest.mark.parametrize("cur", ["", "a", "x"])
def test_source_offers_its_verbs(module_complete, populated_sources, cur):
    assert module_complete("source", cur) == ["list", "add", "remove"]


@pytest.mark.parametrize(
    "committed",
    [
        pytest.param(["list"], id="list"),
        pytest.param(["add"], id="add-name"),
        pytest.param(["add", "team"], id="add-url"),
        pytest.param(["remove"], id="remove-name"),
        pytest.param(["remove", "team"], id="remove-after-name"),
        pytest.param(["bogus"], id="unknown-verb"),
        pytest.param(["--"], id="double-dash"),
    ],
)
@pytest.mark.parametrize("cur", ["", "t"])
def test_source_offers_nothing_after_a_verb(module_complete, populated_sources, committed, cur):
    """No source names, even with ``sources/vendor/`` and ``sources/cache/`` populated."""
    assert module_complete("source", *committed, cur) == []


@pytest.mark.parametrize("cur", ["", "t"])
def test_refresh_offers_no_source_names(module_complete, populated_sources, cur):
    """Source names are deferred: nothing after ``refresh``, even with sources on disk."""
    assert module_complete("refresh", cur) == []


def test_source_completion_never_reads_sources(tingle_env, module_complete, non_root):
    """An unreadable ``sources/`` changes nothing: completion never opens it."""
    sources = tingle_env.root / "sources"
    (sources / "vendor").mkdir(parents=True)
    sources.chmod(0o000)
    try:
        assert module_complete("source", "") == ["list", "add", "remove"]
        assert module_complete("source", "remove", "") == []
    finally:
        os.chmod(sources, 0o755)


# --- through the hub -----------------------------------------------------------------


def test_hub_completes_the_subcommands(complete):
    """Through the hub's level-two completion, ``tingle module <TAB>`` offers the subcommands."""
    result = complete("module", "")

    assert (result.code, result.words, result.stderr) == (
        0,
        ("check", "install", "list", "refresh", "remove", "show", "source"),
        "",
    )


def test_hub_completes_the_remove_names(complete, make_module):
    make_module("hello")
    make_module("other")

    result = complete("module", "remove", "h")

    assert (result.code, result.words, result.stderr) == (0, ("hello",), "")


def test_hub_completes_a_subcommand_prefix(complete):
    result = complete("module", "l")

    assert (result.code, result.words, result.stderr) == (0, ("list",), "")


def test_hub_offers_nothing_after_list(complete):
    result = complete("module", "list", "")

    assert (result.code, result.words, result.stderr) == (0, (), "")


def test_hub_completes_the_install_flags(complete):
    result = complete("module", "install", "--r")

    assert (result.code, result.words, result.stderr) == (0, ("--replace",), "")


def test_hub_falls_back_to_files_after_path(complete, tingle_env):
    """After ``--path`` the hub completes file and folder names of the current folder."""
    (tingle_env.tmp / "srcdir").mkdir()

    result = complete("module", "install", "--path", "srcd")

    assert (result.code, result.words, result.stderr) == (0, ("srcdir",), "")


def test_hub_completes_the_source_verbs(complete, populated_sources):
    result = complete("module", "source", "")

    assert (result.code, result.words, result.stderr) == (0, ("list", "add", "remove"), "")


def test_hub_offers_no_source_names(complete, populated_sources):
    result = complete("module", "source", "remove", "t")

    assert (result.code, result.words, result.stderr) == (0, (), "")
