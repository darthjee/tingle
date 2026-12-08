"""Session template of the tingle tree and the per-test isolated layout."""

import shutil
import stat
from dataclasses import dataclass
from pathlib import Path

from tests.shell.support.repo import repo_root

# The release allowlist: what scripts/release_cli.sh ships.
RELEASE_ALLOWLIST = ("bin", "commands", "completions", "install", "shell", "sources")

# Untracked files of a checkout that a release never ships (git-ignored):
# hand-placed vendor maps, added sources, the catalog cache, and the default
# source, which only the release build generates.
_CHECKOUT_ONLY = {
    "commands": ("vendor",),
    "sources": ("vendor", "cache", "default.json"),
}


@dataclass(frozen=True)
class ShellEnv:
    """The directories of one test: a copied tingle root and its sandbox."""

    tmp: Path
    root: Path
    home: Path
    tmpdir: Path
    fakebin: Path
    outside: Path

    @property
    def calls_dir(self) -> Path:
        """Folder of the call logs written by the fake commands."""
        return self.fakebin / ".calls"

    @property
    def sysbin(self) -> Path:
        """Folder of symlinks built by ``path_without`` (created on demand)."""
        return self.tmp / "sysbin"


def build_template(destination: Path) -> Path:
    """Copy the release allowlist from the repository into ``destination``.

    ``commands/vendor/`` and the untracked parts of ``sources/`` are not
    copied (see ``_ignore_vendor_maps``).
    """
    source = repo_root()
    destination.mkdir(parents=True, exist_ok=True)
    for name in RELEASE_ALLOWLIST:
        shutil.copytree(
            source / name, destination / name, symlinks=True, ignore=_ignore_vendor_maps
        )
    return destination


def _ignore_vendor_maps(directory, names):
    """Leave out ``commands/vendor/`` and ``sources/{vendor,cache,default.json}``.

    A developer checkout may hold git-ignored vendor maps, added sources, a
    catalog cache or a generated default source; the template must hold only
    what the tracked tree ships, so tests start without any module or source
    (a dev checkout has no ``sources/default.json``).
    """
    directory = Path(directory)
    if directory.parent == repo_root() and directory.name in _CHECKOUT_ONLY:
        return [name for name in names if name in _CHECKOUT_ONLY[directory.name]]
    return []


def make_writable(path: Path) -> None:
    """Add ``u+rwx`` on directories and ``u+w`` on files, recursively under ``path``.

    A directory is opened up before it is listed, so a tree whose permissions a
    test removed can still be walked and deleted. Symlinks are never followed.
    """
    path = Path(path)
    if path.is_symlink():
        return
    mode = path.stat().st_mode
    if stat.S_ISDIR(mode):
        path.chmod(mode | stat.S_IRWXU)
        for child in path.iterdir():
            make_writable(child)
    else:
        path.chmod(mode | stat.S_IWUSR)


def make_layout(tmp: Path, template: Path) -> ShellEnv:
    """Create the sandbox of one test, with its own writable copy of the template."""
    root = tmp / "root"
    shutil.copytree(template, root, symlinks=True)
    make_writable(root)
    layout = ShellEnv(
        tmp=tmp,
        root=root,
        home=tmp / "home",
        tmpdir=tmp / "tmp",
        fakebin=tmp / "fakebin",
        outside=tmp / "outside",
    )
    for folder in (layout.home, layout.tmpdir, layout.fakebin, layout.calls_dir, layout.outside):
        folder.mkdir()
    return layout
