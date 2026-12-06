"""The empty environment of the shell under test and the system path."""

from __future__ import annotations

import os
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from tests.shell.support.root import ShellEnv

SYSTEM_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"


def base_env(layout: ShellEnv) -> dict[str, str]:
    """Return the only variables the shell under test starts with."""
    return {
        "PATH": f"{layout.fakebin}:{SYSTEM_PATH}",
        "HOME": str(layout.home),
        "TMPDIR": str(layout.tmpdir),
        "LANG": "C.UTF-8",
    }


def path_without(layout: ShellEnv, *names: str) -> str:
    """Return a ``PATH`` that resolves every system executable except ``names``.

    Builds ``<tmp>/sysbin/`` with a symlink to the first match of each
    executable on ``SYSTEM_PATH`` that is not in ``names``. Tools such as ``jq``
    share ``/usr/bin`` with ``bash`` and the coreutils, so dropping a directory
    from the path is not enough.
    """
    sysbin = layout.sysbin
    sysbin.mkdir(exist_ok=True)
    for directory in SYSTEM_PATH.split(":"):
        if not os.path.isdir(directory):
            continue
        for name in sorted(os.listdir(directory)):
            full = os.path.join(directory, name)
            link = sysbin / name
            if name in names or link.is_symlink():
                continue
            if os.path.isfile(full) and os.access(full, os.X_OK):
                link.symlink_to(full)
    return f"{layout.fakebin}:{sysbin}"
