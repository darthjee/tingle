"""The command line and completion of ``tingle module check`` (module.md "tingle module check").

- ``check`` takes names and ``--help``/``-h`` only: any other option is a
  usage error (2) found before ``install/module.sh`` is sourced, with the
  message and the usage line on stderr and nothing on stdout.
- ``--help`` wins before ``--`` and is a name after it (an invalid one: a
  refusal, status 1, not a usage error).
- Completion offers the installed module names that are not yet committed,
  nothing after ``--``.
"""

import shutil

import pytest

from tests.shell.support import run
from tests.shell.support.install import LOCK
from tests.shell.support.modules import tree_state

PREFIX = "tingle module check: "
USAGE = ["usage: tingle module check [<name>...]"]
HELP = [
    *USAGE,
    "",
    "Arguments:",
    "    <name>  A module to check; with none, every installed module and the source folders",
    "",
    "Options:",
    "    --help  Print this help and exit",
]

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
    """Return ``usage_error(args, message)``: assert a usage error of ``tingle module check``.

    Status 2, empty stdout, stderr exactly the message and the usage line,
    nothing written, no lock and ``install/module.sh`` never sourced.
    """

    def _usage_error(args, message):
        before = tree_state(tingle_env.root)

        result = run_tingle(["module", "check", *args])

        assert result.code == 2, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == [PREFIX + message, *USAGE]
        assert tree_state(tingle_env.root) == before
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not marker.exists()

    return _usage_error


# --- Usage errors ---------------------------------------------------------------------------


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


# --- Help ---------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "args",
    [
        pytest.param(["--help"], id="alone"),
        pytest.param(["-h"], id="short"),
        pytest.param(["--bogus", "--help"], id="after-an-unknown-option"),
        pytest.param(["--help", "--bogus"], id="before-an-unknown-option"),
        pytest.param(["alpha", "Bad Name", "--help"], id="after-names"),
        pytest.param(["alpha", "--help", "--", "x"], id="before-double-dash"),
    ],
)
def test_help_wins(tingle_env, run_tingle, marker, args):
    before = tree_state(tingle_env.root)

    result = run_tingle(["module", "check", *args])

    assert (result.code, result.stdout.splitlines(), result.stderr) == (0, HELP, "")
    assert tree_state(tingle_env.root) == before
    assert not marker.exists()


@pytest.mark.parametrize("word", ["--help", "-h"])
def test_help_after_double_dash_is_a_name(run_tingle, word):
    """After ``--`` the word is an (invalid) module name: a refusal, not help."""
    result = run_tingle(["module", "check", "--", word])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"{PREFIX}invalid module name '{word}'"]


def test_module_help_lists_check(run_tingle):
    result = run_tingle(["module", "--help"])

    assert result.code == 0
    assert (
        "    check      Check installed modules against their integrity record"
        in result.stdout.splitlines()
    )


def test_check_reaches_the_library(run_tingle, marker):
    """A well-formed ``check`` runs check.sh, which sources install/module.sh."""
    result = run_tingle(["module", "check"])

    assert result.code == 1
    assert marker.exists()


def test_a_dash_name_after_double_dash_is_refused(run_tingle):
    result = run_tingle(["module", "check", "--", "-x"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [f"{PREFIX}invalid module name '-x'"]


# --- Completion -------------------------------------------------------------------------------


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


def test_completion_offers_the_check_subcommand(module_complete):
    assert "check" in module_complete("")


def test_completion_offers_nothing_without_modules(module_complete):
    assert module_complete("check", "") == []


def test_completion_offers_the_installed_names(module_complete, make_module):
    make_module("zed")
    make_module("alpha")

    assert module_complete("check", "") == ["alpha", "zed"]


def test_completion_never_offers_flags(module_complete, make_module):
    make_module("alpha")

    assert module_complete("check", "--") == ["alpha"]


def test_completion_leaves_out_the_committed_names(module_complete, make_module):
    for name in ("alpha", "beta", "gamma"):
        make_module(name)

    assert module_complete("check", "beta", "") == ["alpha", "gamma"]
    assert module_complete("check", "gamma", "alpha", "") == ["beta"]
    assert module_complete("check", "alpha", "beta", "gamma", "") == []


def test_completion_offers_nothing_after_double_dash(module_complete, make_module):
    make_module("alpha")

    assert module_complete("check", "--", "") == []
    assert module_complete("check", "alpha", "--", "") == []


def test_completion_includes_orphan_halves(module_complete, make_module, tingle_env):
    shutil.rmtree(make_module("lonemap").folder)
    (tingle_env.root / "vendor" / "lonefolder").mkdir(parents=True)

    assert module_complete("check", "") == ["lonefolder", "lonemap"]


def test_completion_hides_invalid_and_staging_names(module_complete, make_module, tingle_env):
    make_module("alpha")
    vendor = tingle_env.root / "vendor"
    for hidden in (".alpha.tingle-new", ".alpha.tingle-old", "Bad", "x_y", "9lives"):
        (vendor / hidden).mkdir()

    assert module_complete("check", "") == ["alpha"]


def test_hub_completes_the_check_names(complete, make_module):
    make_module("hello")
    make_module("other")

    result = complete("module", "check", "h")

    assert (result.code, result.words, result.stderr) == (0, ("hello",), "")
