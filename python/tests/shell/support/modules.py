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
"""

from __future__ import annotations

import json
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
