"""The command line of ``tingle module show`` (module.md "tingle module show").

- ``show`` takes exactly one name and ``--help``/``-h``: a missing name, a
  second one or any other option is a usage error (2) found before
  ``install/module.sh`` is sourced, with the message and the usage lines on
  stderr and nothing on stdout.
- ``--help`` wins before ``--`` and is a name after it (an invalid one: a
  refusal, status 1, not a usage error).
- An invalid ``<name>`` or ``<source>``, and ``a/b/c``, are refused (1) with
  ``invalid module name``; so are a name that is neither installed nor in the
  catalog, and a bare name offered by several sources.
- A report is status 0, findings included.
"""

import pytest

from tests.shell.support.catalog import entry, write_catalog
from tests.shell.support.install import LOCK
from tests.shell.support.modules import tree_state

PREFIX = "tingle module show: "
USAGE = [
    "usage: tingle module show <name>",
    "       tingle module show <source>/<name>",
]
HELP = [
    *USAGE,
    "",
    "Shows the origin, versions, commands and findings of an installed module,",
    "and its entries in the local catalog; a module that is not installed shows",
    "its catalog entry only. It never hashes files, never uses the network and",
    "changes nothing.",
    "",
    "Arguments:",
    "    <name>           The module to show",
    "    <source>/<name>  The module, with the catalog part narrowed to <source>",
    "",
    "Options:",
    "    --help  Print this help and exit",
]
NOT_FOUND = (
    "{arg} is neither installed nor in the catalog; run tingle module refresh to update the catalog"
)

# install/module.sh stand-in: proves the library was sourced, then fails.
POISONED_LIBRARY = """#!/usr/bin/env bash
: > {marker}
exit 1
"""


@pytest.fixture
def marker(tingle_env):
    """Replace the copied root's ``install/module.sh`` with one that writes this marker."""
    path = tingle_env.tmp / "module_sh_sourced"
    library = tingle_env.root / "install" / "module.sh"
    library.write_text(POISONED_LIBRARY.format(marker=path))
    return path


@pytest.fixture
def usage_error(tingle_env, run_tingle, marker):
    """Return ``usage_error(args, message)``: assert a usage error of ``tingle module show``.

    Status 2, empty stdout, stderr exactly the message and the usage lines,
    nothing written, no lock and ``install/module.sh`` never sourced.
    """

    def _usage_error(args, message):
        before = tree_state(tingle_env.root)

        result = run_tingle(["module", "show", *args])

        assert result.code == 2, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == [PREFIX + message, *USAGE]
        assert tree_state(tingle_env.root) == before
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not marker.exists()

    return _usage_error


@pytest.fixture
def refused(tingle_env, run_tingle, calls):
    """Return ``refused(args, *lines)``: assert a refusal of ``tingle module show``.

    Status 1, empty stdout, stderr exactly ``lines``, nothing written, no lock
    and no ``curl`` call.
    """

    def _refused(args, *lines):
        before = tree_state(tingle_env.root)

        result = run_tingle(["module", "show", *args])

        assert result.code == 1, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == list(lines)
        assert tree_state(tingle_env.root) == before
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert calls("curl") == []

    return _refused


def catalog_entry(name, source, version="1.0.0"):
    """Return the index entry of ``name`` in ``source``."""
    return entry(name, f"https://{source}.test/{name}.zip", "ab" * 32, version)


# --- Usage errors ---------------------------------------------------------------------------


def test_a_name_is_required(usage_error):
    usage_error([], "missing module name")


def test_only_double_dash_is_a_missing_name(usage_error):
    usage_error(["--"], "missing module name")


@pytest.mark.parametrize(
    ("args", "extra"),
    [
        pytest.param(["alpha", "beta"], "beta", id="two-names"),
        pytest.param(["alpha", "beta", "gamma"], "beta", id="three-names"),
        pytest.param(["--", "alpha", "beta"], "beta", id="after-double-dash"),
        pytest.param(["alpha", "--", "-x"], "-x", id="dash-name-after-double-dash"),
    ],
)
def test_a_second_name_is_unexpected(usage_error, args, extra):
    usage_error(args, f"unexpected argument '{extra}'")


@pytest.mark.parametrize(
    "args",
    [
        ["--bogus"],
        ["--check"],
        ["--force"],
        ["-x"],
        ["alpha", "--bogus"],
        ["--bogus", "alpha"],
    ],
)
def test_unknown_option(usage_error, args):
    word = next(arg for arg in args if arg.startswith("-"))

    usage_error(args, f"unknown option '{word}'")


def test_the_first_unknown_option_is_reported(usage_error):
    usage_error(["--one", "--two"], "unknown option '--one'")


@pytest.mark.parametrize("word", ["--x\x1by", "--x\x7fy", "--x\x85y", "--x\ty"])
def test_control_characters_in_an_unknown_option_are_replaced(usage_error, word):
    usage_error([word], "unknown option '--x?y'")


# --- Help -----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["-h"], id="short"),
        pytest.param(["--bogus", "--help"], id="after-an-unknown-option"),
        pytest.param(["--help", "--bogus"], id="before-an-unknown-option"),
        pytest.param(["alpha", "beta", "--help"], id="after-names"),
        pytest.param(["Bad Name", "-h"], id="after-an-invalid-name"),
        pytest.param(["alpha", "--help", "--", "x"], id="before-double-dash"),
    ],
)
def test_help_wins(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    result = run_tingle(["module", "show", *args])

    assert (result.code, result.stdout.splitlines(), result.stderr) == (0, HELP, "")
    assert tree_state(tingle_env.root) == before
    assert not marker.exists()


@pytest.mark.parametrize("word", ["--help", "-h"])
def test_help_after_double_dash_is_a_name(refused, word):
    """After ``--`` the word is an (invalid) module name: a refusal, not help."""
    refused(["--", word], f"{PREFIX}invalid module name '{word}'")


def test_module_help_lists_show(run_tingle):
    result = run_tingle(["module", "--help"])

    assert result.code == 0
    assert "    show       Show what tingle knows about one module" in result.stdout.splitlines()


def test_show_reaches_the_library(run_tingle, marker):
    """A well-formed ``show`` runs show.sh, which sources install/module.sh."""
    result = run_tingle(["module", "show", "alpha"])

    assert result.code == 1
    assert marker.exists()


# --- Invalid names -----------------------------------------------------------------------------


@pytest.mark.parametrize(
    "arg",
    [
        pytest.param("Bad", id="uppercase"),
        pytest.param("a_b", id="underscore"),
        pytest.param("9lives", id="leading-digit"),
        pytest.param("-x", id="dash"),
        pytest.param("a b", id="space"),
        pytest.param("", id="empty"),
        pytest.param("a/b/c", id="three-parts"),
        pytest.param("a//b", id="empty-middle"),
        pytest.param("Bad/foo", id="invalid-source"),
        pytest.param("foo/Bad", id="invalid-name"),
        pytest.param("/foo", id="empty-source"),
        pytest.param("foo/", id="empty-name"),
        pytest.param("../foo", id="parent-folder"),
        pytest.param("foo/../bar", id="parent-inside"),
    ],
)
def test_an_invalid_name_is_refused(refused, arg):
    after_dd = ["--", arg] if arg.startswith("-") else [arg]

    refused(after_dd, f"{PREFIX}invalid module name '{arg}'")


@pytest.mark.parametrize("word", ["x\x1by", "x\x7fy", "x\x85y", "x\ty"])
def test_control_characters_in_an_invalid_name_are_replaced(refused, word):
    refused([word], f"{PREFIX}invalid module name 'x?y'")


# --- Not found and ambiguous -------------------------------------------------------------------


def test_neither_installed_nor_in_the_catalog(refused, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("other", "default"))

    refused(["foo"], PREFIX + NOT_FOUND.format(arg="foo"))


def test_no_catalog_is_a_not_found(refused, tingle_env):
    write_catalog(tingle_env.root, "default")
    (tingle_env.root / "sources" / "cache" / "default.json").unlink()

    refused(["foo"], PREFIX + NOT_FOUND.format(arg="foo"))


def test_no_sources_is_a_not_found(refused):
    refused(
        ["foo"],
        "tingle module: warning: the default source is missing or invalid; "
        "run 'tingle update' to restore it",
        PREFIX + NOT_FOUND.format(arg="foo"),
    )


@pytest.mark.parametrize("arg", ["team/foo", "nowhere/foo"])
def test_a_source_name_without_an_entry_is_a_not_found(refused, tingle_env, arg):
    """``<source>/<name>`` not in that source, or an unknown source: not found."""
    write_catalog(tingle_env.root, "default", catalog_entry("foo", "default"))
    write_catalog(tingle_env.root, "team", catalog_entry("bar", "team"))

    refused([arg], PREFIX + NOT_FOUND.format(arg=arg))


def test_a_bare_name_in_several_sources_is_ambiguous(refused, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo", "default", "1.0.0"))
    write_catalog(tingle_env.root, "zed", catalog_entry("foo", "zed", "3.1.0"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "2.0.0"))

    refused(
        ["foo"],
        f"{PREFIX}foo is offered by several sources; use <source>/<name>:",
        "  default/foo 1.0.0",
        "  team/foo 2.0.0",
        "  zed/foo 3.1.0",
    )


def test_an_ambiguous_name_is_shown_when_narrowed(run_tingle, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo", "default", "1.0.0"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "2.0.0"))

    result = run_tingle(["module", "show", "team/foo"])

    assert (result.code, result.stderr) == (0, "")
    assert result.stdout.splitlines()[:2] == ["foo", "  installed: no"]


def test_an_installed_ambiguous_name_is_never_refused(run_tingle, tingle_env, make_module):
    """The ambiguity rule only refuses lookups that would choose a source."""
    make_module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("foo", "default"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team"))

    result = run_tingle(["module", "show", "foo"])

    assert (result.code, result.stderr) == (0, "")
    assert "  catalog (default, not the installed origin):" in result.stdout.splitlines()
    assert "  catalog (team, not the installed origin):" in result.stdout.splitlines()


# --- Exit status ------------------------------------------------------------------------------


def test_a_report_with_findings_is_status_0(run_tingle, tingle_env, make_module):
    make_module("foo", missing=("foo",))
    write_catalog(tingle_env.root, "default", catalog_entry("bar", "default"))

    result = run_tingle(["module", "show", "foo"])

    assert result.code == 0
    assert "  ! missing file: vendor/foo/foo/main.sh" in result.stdout.splitlines()


def test_a_catalog_only_report_is_status_0(run_tingle, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo", "default"))

    result = run_tingle(["module", "show", "foo"])

    assert (result.code, result.stderr) == (0, "")
