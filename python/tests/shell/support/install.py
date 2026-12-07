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
