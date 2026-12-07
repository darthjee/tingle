"""Completion of ``tingle module`` (README "Completion"; ``shell/module/completion.sh``).

Called as ``main.sh complete <words...> <cur>``: only the committed words
(all but the last) are inspected, and the exit status is always 0. In this
version ``install`` and ``list`` are offered: ``install`` with its flags and
the file fallback after ``--path``, and nothing after ``list``. ``--help`` and
module names are never offered.
"""

import pytest

from tests.shell.support import run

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
    assert module_complete(cur) == ["install", "list"]


def test_no_word_at_all_offers_the_subcommands(module_complete):
    assert module_complete() == ["install", "list"]


@pytest.mark.parametrize(
    ("committed", "expected"),
    [
        pytest.param([], ["--check", "--replace", "--path"], id="install"),
        pytest.param(["--check"], ["--replace", "--path"], id="after-check"),
        pytest.param(["--replace"], ["--check", "--path", "--force"], id="after-replace"),
        pytest.param(["--replace", "--force"], ["--check", "--path"], id="after-force"),
        pytest.param(["--force"], ["--check", "--replace", "--path"], id="force-without-replace"),
        pytest.param(["--path", "d"], ["--check", "--replace"], id="after-path-value"),
        pytest.param(["--check", "--check"], ["--replace", "--path"], id="repeated-flag"),
        pytest.param(["d"], ["--check", "--replace", "--path"], id="after-a-positional"),
        pytest.param(
            ["--check", "--replace", "--force", "--path", "d"], [], id="everything-committed"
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
        pytest.param(["--replace", "--force", "--path"], id="after-force"),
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
        pytest.param(["remove", ""], id="unknown-subcommand"),
        pytest.param(["--help", ""], id="help"),
        pytest.param(["bogus", "--path", ""], id="unknown-then-path"),
    ],
)
def test_nothing_elsewhere(module_complete, words):
    assert module_complete(*words) == []


def test_help_and_module_names_are_never_offered(module_complete, make_module):
    """An installed module's name is not offered, and neither is ``--help``."""
    make_module("hello")

    for words in ([""], ["install", ""], ["install", "--replace", ""]):
        offered = module_complete(*words)
        assert "hello" not in offered
        assert "--help" not in offered


def test_hub_completes_the_subcommands(complete):
    """Through the hub's level-two completion, ``tingle module <TAB>`` offers both subcommands."""
    result = complete("module", "")

    assert (result.code, result.words, result.stderr) == (0, ("install", "list"), "")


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
