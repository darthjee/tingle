"""Unit-level access to ``bin/tingle``'s functions, and locale probes.

``bin/tingle`` runs the whole hub when sourced, so its functions cannot be
called through ``call_fn`` directly. ``extract_functions`` copies the function
definitions (and the ``JQ_MAP_PROGRAM`` assignment) out of a hub into a small
script that ``call_fn`` can source.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from tests.shell.support.env import SYSTEM_PATH

# The reader and the checks, self-contained by contract (module.md "Map reading contract").
READER_AND_CHECKS = (
    "JQ_MAP_PROGRAM",
    "module_name_is_valid",
    "command_name_is_valid",
    "command_path_is_safe",
    "read_command_map",
)

# The installed-version reader behind ``tingle --version``, copied from
# install/module.sh.
VERSION_READER = ("module_installed_version", "module_version_is_plain")


def _function(text: str, name: str) -> str:
    """Return the definition of the top-level function ``name`` in ``text``."""
    match = re.search(rf"^{re.escape(name)}\(\) \{{\n.*?^\}}\n", text, re.MULTILINE | re.DOTALL)
    if not match:
        raise LookupError(f"function {name}() not found")
    return match.group(0)


def _assignment(text: str, name: str) -> str:
    """Return the single-quoted assignment ``name='...'`` in ``text``."""
    match = re.search(rf"^{re.escape(name)}='[^']*'\n", text, re.MULTILINE)
    if not match:
        raise LookupError(f"assignment {name}= not found")
    return match.group(0)


def definition(text: str, name: str) -> str:
    """Return the definition of ``name`` (an upper-case name is a variable)."""
    return _assignment(text, name) if name.isupper() else _function(text, name)


def extract_functions(hub: Path, destination: Path, names=READER_AND_CHECKS) -> Path:
    """Write the definitions ``names`` of ``hub`` into ``destination`` and return it."""
    text = Path(hub).read_text()
    body = "".join(definition(text, name) for name in names)
    destination.write_text("#!/usr/bin/env bash\n" + body)
    return destination


def glibc_collation_available(locale: str = "en_US.UTF-8") -> bool:
    """Tell whether ``sort`` collates under ``locale`` (glibc with the locale generated).

    Under such a locale ``B`` sorts after ``a``; in ``C``, with a missing
    locale, or with musl/busybox, it sorts before.
    """
    result = subprocess.run(
        ["sort"],
        input="B\na\n",
        env={"PATH": SYSTEM_PATH, "LC_ALL": locale},
        capture_output=True,
        text=True,
        timeout=10,
        check=False,
    )
    return result.returncode == 0 and result.stdout == "a\nB\n"


NO_GLIBC_LOCALE = (
    "needs glibc en_US.UTF-8 collation: the locale is not generated in this image "
    "(or the libc is musl)"
)
