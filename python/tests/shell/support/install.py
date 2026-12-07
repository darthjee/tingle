"""Texts of ``tingle module install`` (module-install "Messages") for the install tests."""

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


# Usage texts of ``tingle module`` (README "Usage errors and help"), as main.sh prints them.
MODULE_PREFIX = "tingle module: "
INSTALL_USAGE = ["usage: tingle module install [--check] [--replace [--force]] --path <dir>"]
INSTALL_HELP = [
    *INSTALL_USAGE,
    "",
    "Options:",
    "    --path <dir>  Install the module from the local directory <dir>",
    "    --check       Dry run: print what would happen, write nothing",
    "    --replace     Replace an installed module of the same name",
    "    --force       With --replace: go ahead over local edits to the module",
    "    --help        Print this help and exit",
]
MODULE_USAGE = [
    "usage: tingle module <subcommand> [<args>]",
    "",
    "Subcommands:",
    "    install    Install a module (extra commands) from a local directory",
    "    list       List installed modules and report inconsistencies",
    "",
    "Run tingle module <subcommand> --help for its options.",
]


LIST_USAGE = ["usage: tingle module list"]


def install_usage_error(text: str) -> list[str]:
    """Return the stderr lines of an ``install`` usage error: the message, then the usage."""
    return [msg(text), *INSTALL_USAGE]


def list_usage_error(text: str) -> list[str]:
    """Return the stderr lines of a ``list`` usage error: the message, then the usage."""
    return [f"tingle module list: {text}", *LIST_USAGE]


def module_usage_error(text: str) -> list[str]:
    """Return the stderr lines of a subcommand-level usage error: the message, then the usage."""
    return [MODULE_PREFIX + text, *MODULE_USAGE]
