"""The ``tingle module`` command line (README "Usage errors and help", module-install "Usage").

- Every usage error exits 2 with the message and the usage lines on stderr,
  prints nothing on stdout, writes nothing, takes no lock and never sources
  ``install/module.sh``.
- ``--help`` wins over every other check before ``--``, and prints on stdout.
- Echoed words have their control characters replaced with ``?``.
- A well-formed call reaches ``install/module.sh``.
"""

import json

import pytest

from tests.shell.support.install import (
    INSTALL_HELP,
    LIST_USAGE,
    LOCK,
    MODULE_USAGE,
    REMOVE_HELP,
    install_usage_error,
    list_usage_error,
    module_usage_error,
    msg,
    remove_msg,
    remove_usage_error,
)
from tests.shell.support.modules import tree_state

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
    """Return ``usage_error(args, lines)``: run ``tingle module <args>`` and assert a usage error.

    Status 2, empty stdout, stderr exactly ``lines``, nothing written under the
    root or outside it, no lock and ``install/module.sh`` never sourced.
    """

    def _usage_error(args, lines):
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)

        result = run_tingle(["module", *args])

        assert result.code == 2, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == lines
        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not marker.exists()
        return result

    return _usage_error


# --- Subcommand level --------------------------------------------------------------


def test_no_subcommand(usage_error):
    usage_error([], module_usage_error("missing subcommand"))


@pytest.mark.parametrize(
    "word", ["help", "check", "show", "refresh", "source", "-x", "--check", "LIST", "REMOVE"]
)
def test_unknown_subcommand(usage_error, word):
    """Only ``install``, ``list`` and ``remove`` exist; ``help`` is no alias of ``--help``."""
    usage_error([word], module_usage_error(f"unknown subcommand '{word}'"))


def test_flags_belong_to_the_subcommand(usage_error):
    """``tingle module --replace install`` is an unknown subcommand, not a flag."""
    usage_error(
        ["--replace", "install", "--path", "d"],
        module_usage_error("unknown subcommand '--replace'"),
    )


@pytest.mark.parametrize("word", ["x\x1by", "x\x7fy", "x\x85y", "x\ty", "x\ny"])
def test_control_characters_in_an_unknown_subcommand_are_replaced(usage_error, word):
    usage_error([word], module_usage_error("unknown subcommand 'x?y'"))


# --- install: usage errors ---------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param([], id="no-argument"),
        pytest.param(["--path"], id="path-without-value"),
        pytest.param(["--check", "--path"], id="path-last"),
        pytest.param(["--check", "--replace"], id="flags-only"),
    ],
)
def test_missing_dir(usage_error, args):
    usage_error(["install", *args], install_usage_error("missing <dir>"))


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["a", "b"], "b", id="two-names"),
        pytest.param(["a", "b", "c"], "b", id="three-names"),
        pytest.param(["--path", "d", "a"], "a", id="path-then-name"),
        pytest.param(["a", "--path", "d"], "a", id="name-then-path"),
        pytest.param(["--path", "d", "--", "a"], "a", id="name-after-double-dash"),
        pytest.param(["--path", "d", "--path", "e"], "e", id="two-paths"),
        pytest.param(["--path", "d", "a", "b"], "a", id="path-and-two-names"),
    ],
)
def test_unexpected_argument(usage_error, args, word):
    usage_error(["install", *args], install_usage_error(f"unexpected argument '{word}'"))


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--force", "--path", "d"], id="force"),
        pytest.param(["--check", "--force", "--path", "d"], id="check-force"),
        pytest.param(["--path", "d", "--force", "--force"], id="force-twice"),
    ],
)
def test_force_requires_replace(usage_error, args):
    usage_error(["install", *args], install_usage_error("--force requires --replace"))


@pytest.mark.parametrize("option", ["--bogus", "--paths", "--path=d", "--replace=1", "--HELP"])
def test_unknown_option(usage_error, option):
    """Any other ``--`` word before ``--`` is an unknown option; there are no ``=`` forms."""
    usage_error(
        ["install", "--path", "d", option], install_usage_error(f"unknown option '{option}'")
    )


def test_unknown_option_wins_over_a_later_error(usage_error):
    """Options are parsed left to right: the first bad word is reported."""
    usage_error(["install", "--zz", "a", "b"], install_usage_error("unknown option '--zz'"))


@pytest.mark.parametrize("word", ["--x\x1by", "--x\x7fy", "--x\x85y"])
def test_control_characters_in_an_unknown_option_are_replaced(usage_error, word):
    usage_error(["install", word], install_usage_error("unknown option '--x?y'"))


def test_control_characters_in_an_unexpected_argument_are_replaced(usage_error):
    usage_error(
        ["install", "--path", "d", "a\x1b[31m"], install_usage_error("unexpected argument 'a?[31m'")
    )


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["hello"], id="name"),
        pytest.param(["main/hello"], id="source-name"),
        pytest.param(["hello@1.0.0"], id="name-version"),
        pytest.param(["https://example.com/hello.zip"], id="url"),
        pytest.param(["-x"], id="short-flag"),
        pytest.param(["--replace", "hello"], id="with-a-flag"),
        pytest.param(["--", "--help"], id="help-after-double-dash"),
        pytest.param(["--force", "hello"], id="name-wins-over-force"),
    ],
)
def test_install_by_name_is_not_supported_yet(usage_error, args):
    usage_error(["install", *args], install_usage_error("install by name is not supported yet"))


# --- list: usage errors -----------------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["x"], "x", id="one"),
        pytest.param(["x", "y"], "x", id="two"),
        pytest.param(["--", "x"], "x", id="after-double-dash"),
        pytest.param(["--", "--help"], "--help", id="help-after-double-dash"),
        pytest.param(["--", "--bogus"], "--bogus", id="option-after-double-dash"),
        pytest.param(["a\x1b[31m"], "a?[31m", id="control-characters"),
        pytest.param(["a\x85b"], "a?b", id="c1"),
    ],
)
def test_list_unexpected_argument(usage_error, args, word):
    usage_error(["list", *args], list_usage_error(f"unexpected argument '{word}'"))


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["--foo"], "--foo", id="long"),
        pytest.param(["-x"], "-x", id="short"),
        pytest.param(["--json"], "--json", id="json"),
        pytest.param(["--foo", "x"], "--foo", id="before-a-positional"),
        pytest.param(["--x\x1by"], "--x?y", id="control-characters"),
    ],
)
def test_list_unknown_option(usage_error, args, word):
    usage_error(["list", *args], list_usage_error(f"unknown option '{word}'"))


# --- remove: usage errors ---------------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param([], id="no-argument"),
        pytest.param(["--check"], id="check-only"),
        pytest.param(["--force"], id="force-only"),
        pytest.param(["--check", "--force", "--"], id="flags-and-double-dash"),
    ],
)
def test_remove_missing_name(usage_error, args):
    usage_error(["remove", *args], remove_usage_error("missing <name>"))


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["a", "b"], "b", id="two-names"),
        pytest.param(["a", "b", "c"], "b", id="three-names"),
        pytest.param(["--check", "a", "--force", "b"], "b", id="between-flags"),
        pytest.param(["a", "--", "b"], "b", id="after-double-dash"),
        pytest.param(["--", "a", "--force"], "--force", id="flag-after-double-dash"),
        pytest.param(["a", "b\x1b[31m"], "b?[31m", id="control-characters"),
    ],
)
def test_remove_unexpected_argument(usage_error, args, word):
    usage_error(["remove", *args], remove_usage_error(f"unexpected argument '{word}'"))


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["--bogus", "a"], "--bogus", id="long"),
        pytest.param(["-x", "a"], "-x", id="short"),
        pytest.param(["--replace", "a"], "--replace", id="replace"),
        pytest.param(["--check=1", "a"], "--check=1", id="equals-form"),
        pytest.param(["a", "--path"], "--path", id="after-the-name"),
        pytest.param(["--zz", "a", "b"], "--zz", id="wins-over-a-later-error"),
        pytest.param(["--x\x1by"], "--x?y", id="control-characters"),
    ],
)
def test_remove_unknown_option(usage_error, args, word):
    usage_error(["remove", *args], remove_usage_error(f"unknown option '{word}'"))


# --- --help ---------------------------------------------------------------------------


def _assert_help(result, lines):
    assert result.code == 0, result.stderr
    assert result.stderr == ""
    assert result.stdout.splitlines() == lines


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["--help", "install"], id="before-a-subcommand"),
        pytest.param(["--help", "--bogus"], id="with-an-unknown-word"),
    ],
)
def test_module_help(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    _assert_help(run_tingle(["module", *args]), MODULE_USAGE)
    assert tree_state(tingle_env.root) == before
    assert not marker.exists()


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["--bogus", "--help"], id="after-an-unknown-option"),
        pytest.param(["--help", "--bogus"], id="before-an-unknown-option"),
        pytest.param(["--path", "--help"], id="missing-dir"),
        pytest.param(["--check", "--replace", "--force", "--help"], id="after-flags"),
        pytest.param(["--force", "--help"], id="force-without-replace"),
        pytest.param(["a", "b", "--help"], id="extra-arguments"),
        pytest.param(["--path", "d", "--help", "--", "x"], id="before-double-dash"),
    ],
)
def test_install_help_wins(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    _assert_help(run_tingle(["module", "install", *args]), INSTALL_HELP)
    assert tree_state(tingle_env.root) == before
    assert not (tingle_env.root / LOCK).exists()
    assert not marker.exists()


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["--bogus", "--help"], id="after-an-unknown-option"),
        pytest.param(["--help", "--bogus"], id="before-an-unknown-option"),
        pytest.param(["x", "--help"], id="after-a-positional"),
    ],
)
def test_list_help_wins(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    _assert_help(run_tingle(["module", "list", *args]), LIST_USAGE)
    assert tree_state(tingle_env.root) == before
    assert not (tingle_env.root / LOCK).exists()
    assert not marker.exists()


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["--bogus", "--help"], id="after-an-unknown-option"),
        pytest.param(["--help", "--bogus"], id="before-an-unknown-option"),
        pytest.param(["a", "b", "--help"], id="extra-arguments"),
        pytest.param(["--check", "--force", "--help"], id="no-name"),
        pytest.param(["a", "--help", "--", "x"], id="before-double-dash"),
    ],
)
def test_remove_help_wins(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    _assert_help(run_tingle(["module", "remove", *args]), REMOVE_HELP)
    assert tree_state(tingle_env.root) == before
    assert not (tingle_env.root / LOCK).exists()
    assert not marker.exists()


def test_module_help_lists_remove(run_tingle):
    result = run_tingle(["module", "--help"])

    assert "    remove     Remove an installed module, or the leftovers of one" in (
        result.stdout.splitlines()
    )


def test_list_reaches_the_library(tingle_env, run_tingle, marker):
    """A well-formed ``list`` runs list.sh, which sources install/module.sh."""
    result = run_tingle(["module", "list"])

    assert result.code == 1
    assert marker.exists()


def test_remove_reaches_the_library(tingle_env, run_tingle, marker):
    """A well-formed ``remove`` sources install/module.sh."""
    result = run_tingle(["module", "remove", "hello"])

    assert result.code == 1
    assert marker.exists()


@pytest.mark.parametrize(
    ("args", "shown"),
    [
        pytest.param(["--", "--x"], "--x", id="dash-name"),
        pytest.param(["--", "--help"], "--help", id="help-after-double-dash"),
        pytest.param(["-"], "-", id="lone-dash"),
        pytest.param([""], "", id="empty"),
        pytest.param(["--check", "--", "-x"], "-x", id="under-check"),
    ],
)
def test_remove_dash_name_is_an_invalid_name(tingle_env, run_tingle, args, shown):
    """After ``--`` a dash-led word is the name: refused as invalid (1), not a usage error."""
    before = tree_state(tingle_env.root)

    result = run_tingle(["module", "remove", *args])

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [remove_msg(f"invalid module name '{shown}'")]
    assert tree_state(tingle_env.root) == before


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--check", "--check"], id="check-twice"),
        pytest.param(["--force", "--force"], id="force-twice"),
        pytest.param(["--force", "--check"], id="force-and-check"),
    ],
)
def test_remove_repeats_are_accepted(tingle_env, run_tingle, args):
    """Repeated flags parse cleanly: the call reaches module_remove_main (1, not 2)."""
    result = run_tingle(["module", "remove", *args, "hello"])

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [remove_msg("hello is not installed")]


def test_help_after_double_dash_is_a_positional(usage_error):
    usage_error(
        ["install", "--path", "d", "--", "--help"],
        install_usage_error("unexpected argument '--help'"),
    )


def test_hub_help_prints_the_long_help(tingle_env, run_tingle):
    """``tingle --help module`` is the hub's ``long_help``, unchanged hub behaviour."""
    entry = json.loads((tingle_env.root / "commands" / "shell.json").read_text())["module"]

    result = run_tingle(["--help", "module"])

    assert result.code == 0
    assert result.stdout == entry["long_help"] + "\n"


# --- Well-formed calls reach install/module.sh ---------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--replace", "--replace"], id="replace-twice"),
        pytest.param(["--check", "--check"], id="check-twice"),
        pytest.param(["--replace", "--force", "--force"], id="force-twice"),
        pytest.param(["--path", "@DIR@"], id="same-path-twice"),
    ],
)
def test_repeats_are_accepted(tingle_env, run_tingle, args):
    """Idempotent repeats parse cleanly: the call reaches check 0 (status 1, not 2)."""
    missing = tingle_env.tmp / "missing"
    argv = ["module", "install", "--path", str(missing)]
    argv += [str(missing) if arg == "@DIR@" else arg for arg in args]

    result = run_tingle(argv)

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [msg(f"{missing} is not a directory")]


@pytest.mark.parametrize("value", ["", "-x", "--check", "--"])
def test_path_takes_the_next_word_whatever_it_is(tingle_env, run_tingle, value):
    """``--path`` takes the next word as its value, even an empty or dash-led one."""
    result = run_tingle(["module", "install", "--path", value], cwd=tingle_env.outside)

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [msg(f"{value} is not a directory")]
