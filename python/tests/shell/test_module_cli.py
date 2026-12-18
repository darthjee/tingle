"""The ``tingle module`` command line (module.md "Flag syntax", "Usage errors and help").

- Every usage error exits 2 with the message and the usage lines on stderr,
  prints nothing on stdout, writes nothing, takes no lock and never sources
  ``install/module.sh``.
- ``--help`` wins over every other check before ``--``, and prints on stdout.
- Echoed words have their control characters replaced with ``?``.
- A well-formed call reaches ``install/module.sh`` (``install/sources.sh``
  for ``source`` and ``refresh``, whose usage errors never source either
  library).
- ``install`` takes ``<name>`` or ``<source>/<name>`` (module.md "Install
  argument"): a URL and a pinned ``<name>@<version>`` are usage errors, and a
  malformed name is refused (1) before any library is sourced.
"""

import json

import pytest

from tests.shell.support.install import (
    INSTALL_HELP,
    LIST_USAGE,
    LOCK,
    MODULE_USAGE,
    REFRESH_USAGE,
    REMOVE_HELP,
    SOURCE_USAGE,
    SOURCE_VERB_USAGE,
    install_usage_error,
    list_usage_error,
    module_usage_error,
    msg,
    refresh_usage_error,
    remove_msg,
    remove_usage_error,
    source_usage_error,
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
    "word", ["help", "shows", "refreshes", "sources", "-x", "--check", "LIST", "SHOW", "SOURCE"]
)
def test_unknown_subcommand(usage_error, word):
    """Only ``check``, ``install``, ``list``, ``refresh``, ``remove``, ``show`` and ``source`` exist; ``help`` is no alias."""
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
        pytest.param(["--path"], id="path-without-value"),
        pytest.param(["--check", "--path"], id="path-last"),
    ],
)
def test_missing_dir(usage_error, args):
    usage_error(["install", *args], install_usage_error("missing <dir>"))


@pytest.mark.parametrize(
    "args",
    [
        pytest.param([], id="no-argument"),
        pytest.param(["--check", "--replace"], id="flags-only"),
        pytest.param(["--"], id="double-dash-only"),
    ],
)
def test_missing_name(usage_error, args):
    """Neither ``--path`` nor a name: the name is what is missing."""
    usage_error(["install", *args], install_usage_error("missing <name>"))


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
        pytest.param(["--force", "hello"], id="by-name"),
        pytest.param(["--force", "team/hello"], id="by-source-and-name"),
    ],
)
def test_force_requires_replace(usage_error, args):
    usage_error(["install", *args], install_usage_error("--force requires --replace"))


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--prune-images", "--path", "d"], id="prune"),
        pytest.param(["--check", "--prune-images", "--path", "d"], id="check-prune"),
        pytest.param(["--path", "d", "--prune-images", "--prune-images"], id="prune-twice"),
        pytest.param(["--prune-images", "hello"], id="by-name"),
        pytest.param(["--prune-images", "team/hello"], id="by-source-and-name"),
        pytest.param(["--force", "--prune-images", "hello"], id="force-and-prune"),
    ],
)
def test_prune_images_requires_replace(usage_error, args):
    """``--prune-images`` without ``--replace`` is a usage error (the ``--force`` check wins)."""
    expected = (
        "--force requires --replace" if "--force" in args else "--prune-images requires --replace"
    )
    usage_error(["install", *args], install_usage_error(expected))


@pytest.mark.parametrize("option", ["--bogus", "--paths", "--path=d", "--replace=1", "--HELP"])
def test_unknown_option(usage_error, option):
    """Any other ``--`` word before ``--`` is an unknown option; there are no ``=`` forms."""
    usage_error(
        ["install", "--path", "d", option], install_usage_error(f"unknown option '{option}'")
    )


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["-x"], "-x", id="alone"),
        pytest.param(["-h"], "-h", id="no-short-help"),
        pytest.param(["-x", "hello"], "-x", id="before-a-name"),
        pytest.param(["hello", "-x"], "-x", id="after-a-name"),
        pytest.param(["--path", "d", "-x"], "-x", id="after-path"),
    ],
)
def test_unknown_short_option(usage_error, args, word):
    """A single-dash word before ``--`` is an unknown option, not a module name."""
    usage_error(["install", *args], install_usage_error(f"unknown option '{word}'"))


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


URL_REFUSAL = (
    "direct URLs are not supported; add a source with "
    "'tingle module source add <name> <url>', then install by name"
)


@pytest.mark.parametrize(
    "target",
    [
        "https://example.com/hello.zip",
        "http://example.com/hello.zip",
        "git@github.com:me/hello.git",
        "ftp://example.com/hello.zip",
        "file:///tmp/hello",
        "ssh://git@example.com/hello@1.0.0",
    ],
)
@pytest.mark.parametrize("flags", [[], ["--check"], ["--replace", "--force"]], ids=repr)
def test_urls_are_refused(usage_error, target, flags):
    """A URL (``<scheme>://`` or ``git@``) points to sources; checked before the pin."""
    usage_error(["install", *flags, target], install_usage_error(URL_REFUSAL))


@pytest.mark.parametrize(
    "target", ["hello@1.0.0", "team/hello@1.0.0", "hello@", "@1.0.0", "hello@latest"]
)
def test_pinning_is_not_supported_yet(usage_error, target):
    usage_error(["install", target], install_usage_error("pinning is not supported yet"))


@pytest.mark.parametrize(
    ("args", "shown"),
    [
        pytest.param(["Hello"], "Hello", id="uppercase"),
        pytest.param(["-"], "-", id="lone-dash"),
        pytest.param(["--", "-x"], "-x", id="short-flag-after-double-dash"),
        pytest.param(["--", "--help"], "--help", id="help-after-double-dash"),
        pytest.param(["--", "--x"], "--x", id="dash-after-double-dash"),
        pytest.param([""], "", id="empty"),
        pytest.param(["a/b/c"], "a/b/c", id="two-slashes"),
        pytest.param(["/hello"], "/hello", id="empty-source"),
        pytest.param(["team/"], "team/", id="empty-name"),
        pytest.param(["../hello"], "../hello", id="dot-dot-source"),
        pytest.param(["Team/hello"], "Team/hello", id="bad-source"),
        pytest.param(["./hello"], "./hello", id="relative-path"),
        pytest.param(["hel\x1blo"], "hel?lo", id="control-character"),
    ],
)
def test_malformed_names_are_refused(tingle_env, run_tingle, marker, args, shown):
    """Neither ``<name>`` nor ``<source>/<name>``: refused (1) before any library is sourced."""
    before = tree_state(tingle_env.root)

    result = run_tingle(["module", "install", *args])

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [msg(f"invalid module name '{shown}'")]
    assert tree_state(tingle_env.root) == before
    assert not marker.exists()


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["hello"], id="name"),
        pytest.param(["team/hello"], id="source-name"),
        pytest.param(["default/hello"], id="default-source"),
        pytest.param(["--replace", "--force", "hello"], id="with-flags"),
        pytest.param(["--replace", "--prune-images", "hello"], id="with-prune"),
        pytest.param(
            ["--check", "--replace", "--force", "--prune-images", "hello"], id="all-flags"
        ),
        pytest.param(["--", "hello"], id="after-double-dash"),
    ],
)
def test_names_reach_the_library(tingle_env, run_tingle, marker, args):
    """``<name>`` and ``<source>/<name>`` parse cleanly and reach install/module.sh."""
    result = run_tingle(["module", "install", *args])

    assert result.code == 1
    assert marker.exists()


# --- refresh: usage errors ---------------------------------------------------------


@pytest.mark.parametrize(
    ("args", "lines"),
    [
        pytest.param(["--bogus"], refresh_usage_error("unknown option '--bogus'"), id="option"),
        pytest.param(["-x"], refresh_usage_error("unknown option '-x'"), id="short-option"),
        pytest.param(["a", "b"], refresh_usage_error("unexpected argument 'b'"), id="two-sources"),
        pytest.param(
            ["--", "a", "b"], refresh_usage_error("unexpected argument 'b'"), id="after-dash"
        ),
        pytest.param(["--x\x1by"], refresh_usage_error("unknown option '--x?y'"), id="control"),
    ],
)
def test_refresh_usage_errors(usage_error, args, lines):
    usage_error(["refresh", *args], lines)


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["--bogus", "--help"], id="after-an-unknown-option"),
        pytest.param(["a", "b", "--help"], id="extra-arguments"),
    ],
)
def test_refresh_help_wins(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    _assert_help(run_tingle(["module", "refresh", *args]), REFRESH_USAGE)
    assert tree_state(tingle_env.root) == before
    assert not marker.exists()


@pytest.mark.parametrize(
    ("args", "shown"),
    [
        pytest.param(["Team"], "Team", id="uppercase"),
        pytest.param(["../x"], "../x", id="dot-dot"),
        pytest.param(["--", "--help"], "--help", id="help-after-double-dash"),
        pytest.param([""], "", id="empty"),
    ],
)
def test_refresh_invalid_source_is_unknown(tingle_env, run_tingle, args, shown):
    """A ``<source>`` failing the name pattern is refused (1) as unknown, before any path."""
    before = tree_state(tingle_env.root)

    result = run_tingle(["module", "refresh", *args])

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"tingle module refresh: unknown source '{shown}'"]
    assert tree_state(tingle_env.root) == before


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
        pytest.param(["--prune-images"], id="prune-only"),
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
        pytest.param(["-x", "--help"], id="after-an-unknown-short-option"),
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
        pytest.param(["--prune-images", "--prune-images"], id="prune-twice"),
        pytest.param(["--prune-images", "--force", "--check"], id="prune-force-and-check"),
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


def _block_after(text, header):
    """The lines after the line ``header``, up to the first empty line."""
    lines = text.splitlines()
    block = []
    for line in lines[lines.index(header) + 1 :]:
        if line == "":
            break
        block.append(line)
    return block


def test_hub_help_usage_matches_the_subcommands_usage(tingle_env, run_tingle):
    """The usage of ``tingle --help module`` lists the usage of every subcommand."""
    hub = run_tingle(["--help", "module"])
    assert hub.code == 0
    hub_usage = sorted(line.strip() for line in _block_after(hub.stdout, "Usage:"))

    sub_usage = []
    for sub in ["install", "list", "check", "show", "refresh", "remove", "source"]:
        result = run_tingle(["module", sub, "--help"])
        assert result.code == 0
        lines = result.stdout.splitlines()
        block = lines[: lines.index("")] if "" in lines else lines
        sub_usage.extend(line.removeprefix("usage:").strip() for line in block)

    assert hub_usage == sorted(sub_usage)


def test_hub_help_lists_the_prune_images_option(tingle_env, run_tingle):
    """The options of ``tingle --help module`` include ``--prune-images``."""
    result = run_tingle(["--help", "module"])

    assert result.code == 0
    assert "    --prune-images" in _block_after(result.stdout, "Options:")


# --- Well-formed calls reach install/module.sh ---------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--replace", "--replace"], id="replace-twice"),
        pytest.param(["--check", "--check"], id="check-twice"),
        pytest.param(["--replace", "--force", "--force"], id="force-twice"),
        pytest.param(["--replace", "--prune-images", "--prune-images"], id="prune-twice"),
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


# --- source ---------------------------------------------------------------------------


@pytest.fixture
def sources_marker(tingle_env):
    """Replace the copied root's ``install/sources.sh`` with one that writes this marker."""
    path = tingle_env.tmp / "sources_sh_sourced"
    library = tingle_env.root / "install" / "sources.sh"
    library.write_text(POISONED_LIBRARY.format(marker=path))
    return path


@pytest.fixture
def source_usage(usage_error, sources_marker):
    """Return ``source_usage(args, lines)``: a ``source`` usage error that never sources a library."""

    def _source_usage(args, lines):
        result = usage_error(["source", *args], lines)
        assert not sources_marker.exists()
        return result

    return _source_usage


@pytest.mark.parametrize("args", [[], ["--"]], ids=["nothing", "double-dash"])
def test_source_missing_verb(source_usage, args):
    source_usage(args, source_usage_error("missing verb"))


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["bogus"], "bogus", id="bogus"),
        pytest.param(["List"], "List", id="case"),
        pytest.param(["refresh"], "refresh", id="refresh"),
        pytest.param(["bogus", "x"], "bogus", id="with-arguments"),
        pytest.param(["--", "-x"], "-x", id="dash-after-double-dash"),
        pytest.param(["--", "--help"], "--help", id="help-after-double-dash"),
        pytest.param(["a\x1b[31m"], "a?[31m", id="control-characters"),
        pytest.param(["a\x85b"], "a?b", id="c1"),
    ],
)
def test_source_unknown_verb(source_usage, args, word):
    source_usage(args, source_usage_error(f"unknown verb '{word}'"))


@pytest.mark.parametrize(
    ("args", "word"),
    [
        pytest.param(["-x"], "-x", id="short"),
        pytest.param(["--bogus", "list"], "--bogus", id="before-a-verb"),
    ],
)
def test_source_unknown_option_before_the_verb(source_usage, args, word):
    source_usage(args, source_usage_error(f"unknown option '{word}'"))


@pytest.mark.parametrize(
    ("verb", "args", "error"),
    [
        pytest.param("list", ["x"], "unexpected argument 'x'", id="list-argument"),
        pytest.param("list", ["--", "x"], "unexpected argument 'x'", id="list-after-double-dash"),
        pytest.param("list", ["--json"], "unknown option '--json'", id="list-option"),
        pytest.param("add", [], "missing <name>", id="add-nothing"),
        pytest.param("add", ["--"], "missing <name>", id="add-double-dash"),
        pytest.param("add", ["team"], "missing <url>", id="add-no-url"),
        pytest.param("add", ["a", "b", "c"], "unexpected argument 'c'", id="add-extra"),
        pytest.param(
            "add", ["a", "b", "--", "c"], "unexpected argument 'c'", id="add-extra-after-dd"
        ),
        pytest.param("add", ["--force", "a", "b"], "unknown option '--force'", id="add-force"),
        pytest.param(
            "add", ["--replace", "a", "b"], "unknown option '--replace'", id="add-replace"
        ),
        pytest.param("add", ["a", "-x"], "unknown option '-x'", id="add-dash-url"),
        pytest.param("add", ["--zz", "a"], "unknown option '--zz'", id="option-wins"),
        pytest.param("add", ["a", "b", "c\x1b"], "unexpected argument 'c?'", id="add-control"),
        pytest.param("remove", [], "missing <name>", id="remove-nothing"),
        pytest.param("remove", ["a", "b"], "unexpected argument 'b'", id="remove-extra"),
        pytest.param("remove", ["--check", "a"], "unknown option '--check'", id="remove-check"),
        pytest.param("remove", ["--force", "a"], "unknown option '--force'", id="remove-force"),
    ],
)
def test_source_verb_usage_errors(source_usage, verb, args, error):
    source_usage([verb, *args], source_usage_error(error, verb))


@pytest.mark.parametrize(
    ("args", "lines"),
    [
        pytest.param(["--help"], SOURCE_USAGE, id="alone"),
        pytest.param(["--help", "add"], SOURCE_USAGE, id="before-a-verb"),
        pytest.param(["bogus", "--help"], SOURCE_USAGE, id="unknown-verb"),
        pytest.param(["-x", "--help"], SOURCE_USAGE, id="unknown-option"),
        pytest.param(["list", "--help"], SOURCE_VERB_USAGE["list"], id="list"),
        pytest.param(["list", "x", "--help"], SOURCE_VERB_USAGE["list"], id="list-extra"),
        pytest.param(["add", "--help"], SOURCE_VERB_USAGE["add"], id="add"),
        pytest.param(["add", "a", "b", "c", "--help"], SOURCE_VERB_USAGE["add"], id="add-extra"),
        pytest.param(["add", "--bogus", "--help"], SOURCE_VERB_USAGE["add"], id="add-option"),
        pytest.param(["remove", "--help"], SOURCE_VERB_USAGE["remove"], id="remove"),
        pytest.param(
            ["remove", "a", "--help", "--", "x"], SOURCE_VERB_USAGE["remove"], id="before-dd"
        ),
    ],
)
def test_source_help_wins(tingle_env, run_tingle, marker, sources_marker, args, lines):
    before = tree_state(tingle_env.root)

    _assert_help(run_tingle(["module", "source", *args]), lines)
    assert tree_state(tingle_env.root) == before
    assert not marker.exists()
    assert not sources_marker.exists()


def test_module_help_lists_source(run_tingle):
    result = run_tingle(["module", "--help"])

    assert "    source     Manage the sources modules are installed from" in (
        result.stdout.splitlines()
    )


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["list"], id="list"),
        pytest.param(["add", "team", "https://example.com/i.json"], id="add"),
        pytest.param(["remove", "team"], id="remove"),
        pytest.param(["--", "list"], id="double-dash-before-the-verb"),
    ],
)
def test_source_reaches_the_sources_library(run_tingle, marker, sources_marker, args):
    """A well-formed call sources install/sources.sh, never install/module.sh."""
    result = run_tingle(["module", "source", *args])

    assert result.code == 1
    assert sources_marker.exists()
    assert not marker.exists()


@pytest.mark.parametrize(
    ("args", "message"),
    [
        pytest.param(
            ["add", "--", "-x", "https://example.com"],
            "tingle module source add: invalid source name '-x'",
            id="add-dash-name",
        ),
        pytest.param(
            ["add", "--", "team", "-x"],
            "tingle module source add: invalid URL '-x': it must start with https:// and hold "
            "no credentials, spaces or control characters",
            id="add-dash-url",
        ),
        pytest.param(
            ["remove", "--", "--help"],
            "tingle module source remove: unknown source '--help'",
            id="remove-help-after-double-dash",
        ),
        pytest.param(
            ["remove", ""], "tingle module source remove: unknown source ''", id="remove-empty"
        ),
    ],
)
def test_source_dash_words_after_double_dash_are_refused_by_the_library(
    tingle_env, run_tingle, args, message
):
    """After ``--`` a dash-led word is a positional: refused (1), not a usage error."""
    before = tree_state(tingle_env.root)

    result = run_tingle(["module", "source", *args])

    assert result.code == 1, result.stderr
    assert result.stdout == ""
    assert result.stderr.splitlines() == [message]
    assert tree_state(tingle_env.root) == before
