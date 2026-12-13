"""Module-tree fixtures: command maps, vendor entry points and ``module.json``.

Maps and module trees are generated from Python data inside a tingle root
(normally the test's copied root):

- ``write_map(root, name, data)`` writes ``commands/vendor/<name>.json``
  (``core=True``: ``commands/<name>.json``). ``data`` is a ``dict`` (written as
  JSON, key order kept), or ``str``/``bytes`` written as is, for broken maps.
- ``write_entrypoint(root, path, status=0)`` writes an executable ``sh`` entry
  point at ``<root>/<path>`` that prints one ``arg:<value>`` line per argument
  and exits with ``status``.
- ``make_module(root, name, ...)`` combines both: a vendor map, one entry point
  per command under ``vendor/<name>/``, and optionally ``module.json`` and an
  integrity record.
- ``make_source(path, name, ...)`` writes a module *source tree* for the install
  tests: ``commands.json`` and ``module.json`` at its root and the executable
  entry points, laid out as they will sit under ``vendor/<name>/``.
- ``module_driver(...)`` writes a script that sources ``install/module.sh`` and
  then sets the request globals, for ``call_fn``.
- ``set_version(root, version)`` writes ``<root>/tingle.json`` with ``version``.
- ``tree_state(path)`` lists a tree with the hash or target of every entry, to
  assert that a refusal wrote nothing.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import shlex
import stat
from dataclasses import dataclass, field
from pathlib import Path

ENTRYPOINT = """#!/bin/sh
# Test entry point of a vendor command: prints its arguments, one per line.
for arg in "$@"; do
    printf 'arg:%s\\n' "$arg"
done
exit {status}
"""


def map_path(root: Path, name: str, core: bool = False) -> Path:
    """Return the path of the map ``name`` (vendor by default) under ``root``."""
    folder = Path(root) / "commands"
    if not core:
        folder = folder / "vendor"
    return folder / f"{name}.json"


def write_map(root: Path, name: str, data, core: bool = False) -> Path:
    """Write the vendor (or core) map ``name`` and return its path.

    ``name`` is the file name without ``.json`` and may be any text, invalid
    module names included. A ``dict`` is dumped as JSON; ``str`` and ``bytes``
    are written unchanged.
    """
    path = map_path(root, name, core)
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, bytes):
        path.write_bytes(data)
    elif isinstance(data, str):
        path.write_text(data)
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")
    return path


def default_path(module: str, command: str) -> str:
    """Return the conventional ``path`` of ``command`` in ``module``."""
    return f"vendor/{module}/{command}/main.sh"


def write_entrypoint(root: Path, path: str, status: int = 0) -> Path:
    """Write the executable entry point ``<root>/<path>`` and return it.

    Refuses a ``path`` that is empty or leaves ``root``, so a malicious fixture
    never writes outside the test's tree (list it in ``missing`` instead).
    """
    target = Path(root) / path
    if not path or path.endswith("/") or not target.resolve().is_relative_to(Path(root).resolve()):
        raise ValueError(f"entry point {path!r} is not a file inside {root}")
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(ENTRYPOINT.format(status=int(status)))
    target.chmod(0o755)
    return target


@dataclass(frozen=True)
class Module:
    """A module written by ``make_module``: its map, folder and commands."""

    name: str
    root: Path
    map: Path
    folder: Path
    commands: dict = field(default_factory=dict)

    def entrypoint(self, command: str) -> Path:
        """Return the absolute entry point path of ``command``."""
        return self.root / self.commands[command]["path"]


def make_module(
    root: Path,
    name: str,
    commands=None,
    *,
    status: int = 0,
    missing=(),
    module_json: dict | None = None,
    integrity: dict | str | None = None,
) -> Module:
    """Write the module ``name``: its vendor map and its tree under ``vendor/<name>/``.

    ``commands`` maps each command name to its entry (``path``, ``short_help``,
    ``long_help``; a missing ``path`` gets ``vendor/<name>/<cmd>/main.sh``). A
    plain list of names is accepted, and the default is one command named
    after the module. Every entry point is written, except those of the
    commands in ``missing``; each exits with ``status``. ``module_json`` and
    ``integrity`` (``dict`` or raw text) write ``vendor/<name>/module.json`` and
    ``vendor/<name>/.tingle-integrity.json``.
    """
    root = Path(root)
    if commands is None:
        commands = [name]
    if not isinstance(commands, dict):
        commands = {command: {} for command in commands}
    entries = {}
    for command, entry in commands.items():
        entry = dict(entry)
        entry.setdefault("path", default_path(name, command))
        entry.setdefault("short_help", f"{command} from {name}")
        entries[command] = entry
    map_file = write_map(root, name, entries)
    folder = root / "vendor" / name
    folder.mkdir(parents=True, exist_ok=True)
    for command, entry in entries.items():
        if command not in missing:
            write_entrypoint(root, entry["path"], status)
    if module_json is not None:
        (folder / "module.json").write_text(json.dumps(module_json, indent=2) + "\n")
    if integrity is not None:
        text = integrity if isinstance(integrity, str) else json.dumps(integrity) + "\n"
        (folder / ".tingle-integrity.json").write_text(text)
    return Module(name=name, root=root, map=map_file, folder=folder, commands=entries)


def set_version(root: Path, version) -> Path:
    """Write ``<root>/tingle.json`` with the installed ``version`` and return its path."""
    path = Path(root) / "tingle.json"
    path.write_text(json.dumps({"version": version, "repo": "x/y", "manifest": []}))
    return path


def core_maps(root: Path) -> dict[str, dict]:
    """Return the core maps of ``root`` (file name -> parsed JSON), in byte order."""
    folder = Path(root) / "commands"
    return {
        path.name: json.loads(path.read_text())
        for path in sorted(folder.glob("*.json"), key=lambda p: p.name.encode())
    }


def core_command_names(root: Path) -> list[str]:
    """Return the core command names in registration order (first core map wins)."""
    names: list[str] = []
    for data in core_maps(root).values():
        for name in data:
            if name and name not in names:
                names.append(name)
    return names


# ``make_source``: the default ``module.json`` is ``{"name": <name>}``.
DEFAULT = object()


def _write_raw(path: Path, data) -> None:
    """Write ``data`` to ``path``: a ``dict``/``list``/scalar as JSON, ``str``/``bytes`` as is."""
    if isinstance(data, bytes):
        path.write_bytes(data)
    elif isinstance(data, str):
        path.write_text(data)
    else:
        path.write_text(json.dumps(data, indent=2) + "\n")


@dataclass(frozen=True)
class Source:
    """A module source tree written by ``make_source``."""

    name: str
    path: Path
    commands: dict = field(default_factory=dict)

    @property
    def map(self) -> Path:
        """Return the source's ``commands.json``."""
        return self.path / "commands.json"

    @property
    def module_json(self) -> Path:
        """Return the source's ``module.json``."""
        return self.path / "module.json"

    def entrypoint(self, command: str) -> Path:
        """Return the entry point of ``command`` inside the source tree."""
        prefix = f"vendor/{self.name}/"
        return self.path / self.commands[command]["path"][len(prefix) :]


def make_source(
    path: Path,
    name: str,
    commands=None,
    *,
    status: int = 0,
    missing=(),
    module_json=DEFAULT,
    map_data=None,
) -> Source:
    """Write a module source tree at ``path`` (created) and return it.

    ``commands`` is as in ``make_module``; each entry point whose ``path``
    starts with ``vendor/<name>/`` is written at the rest of that path inside
    the tree (except the commands in ``missing``). ``commands.json`` holds the
    entries, or ``map_data`` as is (``None``-free raw text, ``bytes`` or JSON
    data) when given. ``module_json`` defaults to ``{"name": <name>}``; ``None``
    writes no ``module.json``, and ``str``/``bytes`` are written as is.
    """
    path = Path(path)
    path.mkdir(parents=True, exist_ok=True)
    if commands is None:
        commands = [name]
    if not isinstance(commands, dict):
        commands = {command: {} for command in commands}
    entries = {}
    for command, entry in commands.items():
        entry = dict(entry)
        entry.setdefault("path", default_path(name, command))
        entry.setdefault("short_help", f"{command} from {name}")
        entries[command] = entry
    prefix = f"vendor/{name}/"
    for command, entry in entries.items():
        target = entry["path"]
        if command in missing or not isinstance(target, str) or not target.startswith(prefix):
            continue
        write_entrypoint(path, target[len(prefix) :], status)
    _write_raw(path / "commands.json", entries if map_data is None else map_data)
    if module_json is DEFAULT:
        module_json = {"name": name}
    if module_json is not None:
        _write_raw(path / "module.json", module_json)
    return Source(name=name, path=path, commands=entries)


def tree_state(path: Path) -> dict[str, tuple]:
    """Return every entry under ``path`` (itself excluded) with what it holds.

    A file maps to ``("file", mode, sha256)`` (``None`` for an unreadable
    one), a folder to ``("dir", mode)``, a symlink to ``("link", target)``
    (never followed) and anything else to ``("other", mode)``. Two equal
    states mean nothing was created, changed or removed, permission bits
    included.
    """
    path = Path(path)
    state: dict[str, tuple] = {}
    for current, folders, files in os.walk(path):
        for entry in sorted(folders + files):
            full = os.path.join(current, entry)
            relative = os.path.relpath(full, path)
            info = os.lstat(full)
            mode = stat.S_IMODE(info.st_mode)
            if stat.S_ISLNK(info.st_mode):
                state[relative] = ("link", os.readlink(full))
            elif stat.S_ISDIR(info.st_mode):
                state[relative] = ("dir", mode)
            elif stat.S_ISREG(info.st_mode):
                try:
                    digest = hashlib.sha256(Path(full).read_bytes()).hexdigest()
                except PermissionError:
                    digest = None
                state[relative] = ("file", mode, digest)
            else:
                state[relative] = ("other", mode)
    return state


_DRIVER_COUNT = itertools.count()

# The request globals of install/module.sh, by keyword of ``module_driver``.
REQUEST_GLOBALS = {
    "replace": "MODULE_REPLACE",
    "force": "MODULE_FORCE",
    "prune": "MODULE_PRUNE_IMAGES",
    "docker_timeout": "MODULE_DOCKER_TIMEOUT",
    "check": "MODULE_DRY_RUN",
    "origin": "MODULE_ORIGIN",
    "version": "MODULE_ORIGIN_VERSION",
    "sha256": "MODULE_ORIGIN_SHA256",
}


def module_driver(folder: Path, library: Path, cleanup=(), **request) -> Path:
    """Write a script that sources ``library`` (install/module.sh), then sets the request.

    The globals are set *after* sourcing, since sourcing declares them empty.
    ``replace``, ``force``, ``prune`` and ``check`` are booleans (``True`` sets ``1``);
    ``origin``, ``version``, ``sha256`` and ``docker_timeout`` are text; ``cleanup`` fills
    ``MODULE_CLEANUP_PATHS``. Returns the script, for ``call_fn``.
    """
    lines = ["#!/usr/bin/env bash", f". {shlex.quote(str(library))}"]
    for key, value in request.items():
        if key not in REQUEST_GLOBALS:
            raise TypeError(f"unknown request global {key!r}")
        if value is None or value is False:
            continue
        text = "1" if value is True else str(value)
        lines.append(f"{REQUEST_GLOBALS[key]}={shlex.quote(text)}")
    paths = " ".join(shlex.quote(str(path)) for path in cleanup)
    lines.append(f"MODULE_CLEANUP_PATHS=({paths})")
    driver = Path(folder) / f"module_driver_{next(_DRIVER_COUNT)}.sh"
    driver.write_text("\n".join(lines) + "\n")
    return driver


RECORD_NAME = ".tingle-integrity.json"


def integrity_record(folder: Path, source="path", version=None, zip_sha256=None) -> dict:
    """Return the integrity record (module.md "Integrity record") that matches ``folder``.

    ``format: 1``, the origin fields, then one entry per regular file (the
    record itself excluded, symlinks never followed) in ``LC_ALL=C`` order.
    """
    folder = Path(folder)
    files = []
    for current, _folders, names in os.walk(folder):
        for name in names:
            full = Path(current) / name
            relative = str(full.relative_to(folder))
            if relative == RECORD_NAME or full.is_symlink() or not full.is_file():
                continue
            digest = hashlib.sha256(full.read_bytes()).hexdigest()
            files.append({"path": relative, "sha256": digest})
    files.sort(key=lambda entry: entry["path"].encode())
    return {
        "format": 1,
        "source": source,
        "version": version,
        "zip_sha256": zip_sha256,
        "files": files,
    }


def write_record(folder: Path, **origin) -> Path:
    """Write the matching integrity record into ``folder`` and return its path."""
    path = Path(folder) / RECORD_NAME
    path.write_text(json.dumps(integrity_record(folder, **origin)) + "\n")
    return path
