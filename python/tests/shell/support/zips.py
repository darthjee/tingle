"""Module zips built at run time with ``zipfile`` (module.md "Catalog tests", #401).

Nothing binary is committed: every zip a test serves is written here, and its
``sha256`` is computed when it is built.

- ``zip_tree(folder, destination, prefix="")`` zips a module source tree (as
  written by ``make_source``), every entry under ``prefix`` (``""``: the zip
  root, ``"hello-1.0.0/"``: a single top-level folder), file modes kept.
- ``zip_entries(destination, entries)`` writes hand-made entries, including
  the malicious ones: ``File`` (a path that may be absolute or hold ``..``)
  and ``Symlink`` (a Unix symlink entry). Escape targets must point into the
  test's ``outside/`` sentinel only.
- ``sha256_of(path)`` and ``wrong_hash(digest)`` (a valid 64-hex value that
  differs from ``digest``).
"""

from __future__ import annotations

import hashlib
import os
import stat
import zipfile
from dataclasses import dataclass
from pathlib import Path

# A fixed timestamp: the same tree always gives the same zip.
_DATE = (2026, 1, 1, 0, 0, 0)


@dataclass(frozen=True)
class File:
    """A regular file entry named ``name`` (written as is) holding ``data``."""

    name: str
    data: bytes = b""
    mode: int = 0o644


@dataclass(frozen=True)
class Symlink:
    """A Unix symlink entry ``name`` pointing at ``target``."""

    name: str
    target: str


@dataclass(frozen=True)
class Folder:
    """A folder entry ``name`` (a trailing ``/`` is added)."""

    name: str


def _info(name: str, mode: int) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=_DATE)
    info.create_system = 3  # Unix: unzip honours the mode bits
    info.external_attr = (mode & 0xFFFF) << 16
    info.compress_type = zipfile.ZIP_DEFLATED
    return info


def zip_entries(destination: Path, entries) -> Path:
    """Write ``entries`` (``File``, ``Symlink``, ``Folder``) to the zip ``destination``."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w") as archive:
        for entry in entries:
            if isinstance(entry, Symlink):
                archive.writestr(_info(entry.name, stat.S_IFLNK | 0o777), entry.target)
            elif isinstance(entry, Folder):
                info = _info(entry.name.rstrip("/") + "/", stat.S_IFDIR | 0o755)
                archive.writestr(info, b"")
            else:
                archive.writestr(_info(entry.name, stat.S_IFREG | entry.mode), entry.data)
    return destination


def tree_entries(folder: Path, prefix: str = "") -> list[File]:
    """Return the regular files under ``folder`` as ``File`` entries named ``prefix + path``."""
    folder = Path(folder)
    entries = []
    for current, folders, files in os.walk(folder):
        folders.sort()
        for name in sorted(files):
            full = Path(current) / name
            relative = full.relative_to(folder).as_posix()
            mode = stat.S_IMODE(full.lstat().st_mode)
            entries.append(File(prefix + relative, full.read_bytes(), mode))
    return entries


def zip_tree(folder: Path, destination: Path, prefix: str = "", extra=()) -> Path:
    """Zip the tree ``folder`` under ``prefix``, then the ``extra`` entries."""
    entries: list = []
    if prefix:
        entries.append(Folder(prefix))
    entries.extend(tree_entries(folder, prefix))
    entries.extend(extra)
    return zip_entries(destination, entries)


def sha256_of(path: Path) -> str:
    """Return the lowercase hex ``sha256`` of the file ``path``."""
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def wrong_hash(digest: str) -> str:
    """Return a valid 64-hex ``sha256`` that differs from ``digest`` (its first digit changed)."""
    first = "1" if digest[0] == "0" else "0"
    return first + digest[1:]
