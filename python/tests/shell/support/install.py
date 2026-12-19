"""Texts of ``tingle module install`` and ``remove`` for the tests."""

from __future__ import annotations

import re

PREFIX = "tingle module install: "
LOCK = ".tingle-update.lock"
# Any control character but the newline (C0, DEL, C1 as code points).
CONTROL_RE = re.compile(r"[\x00-\x09\x0b-\x1f\x7f\x80-\x9f]")


def msg(text: str) -> str:
    """Return a refusal or warning line: the prefix, then ``text``."""
    return PREFIX + text


def notice(source) -> str:
    """Return the trust notice of a ``--path`` install from ``source``."""
    return (
        f"{source} is not maintained by tingle; installing from it means trusting it "
        "to run code as you."
    )


def installed_line(name: str = "hello", commands=None) -> str:
    """Return the success line of a ``--path`` install."""
    return f"Installed {name} from path (commands: {', '.join(commands or [name])})\n"


# Usage texts of ``tingle module`` (module.md "Usage errors and help"), as main.sh prints them.
MODULE_PREFIX = "tingle module: "
INSTALL_USAGE = [
    "usage: tingle module install [--check] [--replace [--force] [--prune-images]] <name>",
    "       tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>",
    "       tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>",
]
INSTALL_HELP = [
    *INSTALL_USAGE,
    "",
    "Arguments:",
    "    <name>           Install the module <name> from the catalog",
    "    <source>/<name>  Install <name> from the catalog of <source> only",
    "",
    "Options:",
    "    --path <dir>    Install the module from the local directory <dir>",
    "    --check         Dry run: print what would happen, write nothing",
    "    --replace       Replace an installed module of the same name",
    "    --force         With --replace: go ahead over local edits to the module",
    (
        "    --prune-images  With --replace: also remove the images the old version declared"
        " and the new one does not"
    ),
    "    --help          Print this help and exit",
    "",
    "Installing by name prints a warning on stderr when other users can write to the module",
    "sources (see tingle module check); it never blocks the install.",
]
MODULE_USAGE = [
    "usage: tingle module <subcommand> [<args>]",
    "",
    "Subcommands:",
    "    check      Check installed modules against their integrity record",
    "    install    Install a module (extra commands) by name or from a local directory",
    "    list       List installed modules and report inconsistencies",
    "    refresh    Fetch the module index of every source, or of one",
    "    remove     Remove an installed module, or the leftovers of one",
    "    show       Show what tingle knows about one module",
    "    source     Manage the sources modules are installed from",
    "",
    "Run tingle module <subcommand> --help for its options.",
]


LIST_USAGE = ["usage: tingle module list"]
REFRESH_USAGE = ["usage: tingle module refresh [<source>]"]
REFRESH_HELP = [
    *REFRESH_USAGE,
    "",
    "Prints a warning on stderr when other users can write to the module sources",
    "(see tingle module check); it never blocks the refresh.",
]

REMOVE_PREFIX = "tingle module remove: "
REMOVE_USAGE = ["usage: tingle module remove [--check] [--force] [--prune-images] <name>"]
REMOVE_HELP = [
    *REMOVE_USAGE,
    "",
    "Options:",
    "    --check         Dry run: print what would be removed, delete nothing",
    "    --force         Remove even when the module's files were edited locally",
    "    --prune-images  Also remove the Docker images the module declared (see tingle module docs)",
    "    --help          Print this help and exit",
]


def remove_msg(text: str) -> str:
    """Return a ``remove`` refusal or warning line: the prefix, then ``text``."""
    return REMOVE_PREFIX + text


def install_usage_error(text: str) -> list[str]:
    """Return the stderr lines of an ``install`` usage error: the message, then the usage."""
    return [msg(text), *INSTALL_USAGE]


def list_usage_error(text: str) -> list[str]:
    """Return the stderr lines of a ``list`` usage error: the message, then the usage."""
    return [f"tingle module list: {text}", *LIST_USAGE]


def refresh_usage_error(text: str) -> list[str]:
    """Return the stderr lines of a ``refresh`` usage error: the message, then the usage."""
    return [f"tingle module refresh: {text}", *REFRESH_USAGE]


def remove_usage_error(text: str) -> list[str]:
    """Return the stderr lines of a ``remove`` usage error: the message, then the usage."""
    return [remove_msg(text), *REMOVE_USAGE]


def module_usage_error(text: str) -> list[str]:
    """Return the stderr lines of a subcommand-level usage error: the message, then the usage."""
    return [MODULE_PREFIX + text, *MODULE_USAGE]


# Usage texts of ``tingle module source`` (module.md "Usage errors and help").
SOURCE_USAGE = [
    "usage: tingle module source list",
    "       tingle module source add <name> <url>",
    "       tingle module source remove <name>",
]
SOURCE_VERB_USAGE = {
    "list": ["usage: tingle module source list"],
    "add": ["usage: tingle module source add <name> <url>"],
    "remove": ["usage: tingle module source remove <name>"],
}


def source_usage_error(text: str, verb: str | None = None) -> list[str]:
    """Return the stderr lines of a ``source`` usage error: the message, then the usage.

    With ``verb``, the prefix and the usage line are that verb's.
    """
    if verb is None:
        return [f"tingle module source: {text}", *SOURCE_USAGE]
    return [f"tingle module source {verb}: {text}", *SOURCE_VERB_USAGE[verb]]
