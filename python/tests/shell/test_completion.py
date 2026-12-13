"""Bash completion (module.md "Completion asks the hub"): ``tingle.sh`` asks the hub for names."""

import pytest

from tests.shell.support.env import path_without
from tests.shell.support.modules import core_command_names, write_entrypoint


@pytest.fixture
def core(tingle_env):
    """The core command names of the copied root, in registration order."""
    names = core_command_names(tingle_env.root)
    assert names
    return names


def test_core_only_completes_exactly_the_core_commands(complete, tingle_env, core):
    """With ``commands/vendor/`` absent, level one lists exactly the core commands."""
    assert not (tingle_env.root / "commands" / "vendor").exists()

    result = complete("")

    assert result.code == 0
    assert result.stderr == ""
    assert result.words == tuple(core)


def test_vendor_names_are_completed(complete, make_module, core):
    """With a vendor map present, its names are completed after the core names."""
    make_module("hello", ["hello", "hi"])

    assert complete("").words == (*core, "hello", "hi")
    assert complete("h").words == ("hello", "hi")
    assert complete("hel").words == ("hello",)


def test_skipped_vendor_map_is_not_completed(complete, make_module, write_map, core):
    """A vendor map the hub skips is not completed, not even its valid commands."""
    make_module("hello")
    make_module("clash", ["clashing", core[0]])
    write_map("Bad", {"badcmd": {"path": "vendor/Bad/main.sh"}})
    write_map("broken", "{")

    result = complete("")

    assert result.words == (*core, "hello")
    assert complete("cla").words == ()
    assert complete("bad").words == ()


def test_no_loader_warning_reaches_the_terminal(complete, make_module, write_map):
    """Loader warnings of skipped maps are discarded during completion."""
    make_module("hello")
    write_map("Bad", "{}")
    write_map("x\nevil", "{}")
    write_map("broken", "{")
    write_map("empty", {})

    result = complete("")

    assert result.code == 0
    assert result.stderr == ""
    assert "hello" in result.words


def test_broken_core_map_suggests_nothing(complete, write_map):
    """When the hub exits non-zero (a broken core map), nothing is suggested or printed."""
    write_map("broken", "{", core=True)

    result = complete("")

    assert (result.code, result.words, result.stderr) == (0, (), "")


def test_missing_jq_suggests_nothing(complete, tingle_env):
    """Without ``jq`` the hub exits non-zero, and completion suggests nothing."""
    result = complete("", env={"PATH": path_without(tingle_env, "jq")})

    assert (result.code, result.words, result.stderr) == (0, (), "")


def test_vendor_command_level_two_uses_its_completion(complete, make_module, tingle_env):
    """``tingle <vendor cmd> <TAB>`` calls the ``completion.<ext>`` beside the entry point."""
    module = make_module("hello")
    main = module.entrypoint("hello")
    main.write_text('#!/bin/sh\n[ "$1" = complete ] && printf "alpha\\nbeta\\nother\\n"\nexit 0\n')
    write_entrypoint(tingle_env.root, "vendor/hello/hello/completion.sh")

    assert complete("hello", "").words == ("alpha", "beta", "other")
    assert complete("hello", "a").words == ("alpha",)


@pytest.mark.parametrize(
    ("words", "expected"),
    [
        pytest.param([""], ("--check", "--force", "--prune-images"), id="no-flag"),
        pytest.param(["--p"], ("--prune-images",), id="prefix"),
        pytest.param(["--prune-images", ""], ("--check", "--force"), id="after-prune"),
        pytest.param(["--check", "1.2.0", ""], ("--force", "--prune-images"), id="after-version"),
        pytest.param(["--prune-images", "--p"], (), id="offered-once"),
        pytest.param(["--check", "--force", "--prune-images", ""], (), id="all-given"),
    ],
)
def test_update_flags_are_completed_once(complete, words, expected):
    """``tingle update <TAB>`` offers each of its flags only while it is not on the line."""
    result = complete("update", *words)

    assert (result.code, result.words, result.stderr) == (0, expected, "")
