"""Updater and release tests (README "Updater and release tests"): modules stay outside.

- ``tingle update`` on a real install (``installed_root``) with a hand-placed
  module: the module survives, no local edit is reported, nothing under
  ``vendor/`` or ``commands/vendor/`` is hashed or pruned.
- ``tingle update --check`` with a module: no vendor path in the output.
- ``scripts/release_cli.sh build`` in a checkout copy holding modules: no
  vendor path in the zip or its ``MANIFEST``.
"""

import os
import shutil

import pytest

from tests.shell.support.repo import repo_root
from tests.shell.support.root import RELEASE_ALLOWLIST
from tests.shell.test_release_guard import ReleaseRepo

INSTALLED = "1.0.0"
TARGET = "1.1.0"
OBSOLETE = "shell/obsolete_for_test.txt"
VENDOR_ROOTS = ("vendor/", "commands/vendor/")


def tree(root, *folders):
    """Return every path under ``root``'s ``folders`` with its bytes (its mode for a non-file)."""
    found = {}
    for folder in folders:
        for path in sorted((root / folder).rglob("*")):
            relative = str(path.relative_to(root))
            if path.is_file() and not path.is_symlink():
                found[relative] = path.read_bytes()
            else:
                found[relative] = path.lstat().st_mode
    return found


def mentions_vendor(text):
    """Tell whether ``text`` names a path under one of the vendor roots."""
    return any(root in text for root in VENDOR_ROOTS)


@pytest.fixture
def installed(tingle_env, request):
    """A real install of 1.0.0 that ships ``OBSOLETE``, which 1.1.0 drops.

    The pruned file proves that the update did prune; the module next to it
    must survive.
    """
    (tingle_env.root / OBSOLETE).write_text("shipped by 1.0.0 only\n")
    root = request.getfixturevalue("installed_root")
    (tingle_env.root / OBSOLETE).unlink()
    assert (root / OBSOLETE).is_file()
    return root


@pytest.fixture
def module(installed, make_module):
    """A hand-placed module in the install: map, entry point, ``module.json`` and a FIFO.

    The FIFO would block any process that reads it, so a hash of the module
    tree would hang the update (and fail the test on its timeout).
    """
    placed = make_module(
        "hello",
        ["hello"],
        root=installed,
        module_json={"name": "hello", "version": "0.1.0"},
    )
    (placed.folder / "data.txt").write_text("module data\n")
    os.mkfifo(placed.folder / "pipe")
    return placed


def test_update_keeps_a_hand_placed_module(installed, module, signing_kit, run_tingle):
    """``tingle update``: the module survives, no edit is reported, nothing vendor is pruned."""
    before = tree(installed, "vendor", "commands/vendor")
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    result = signing_kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert signing_kit.tingle_json()["version"] == TARGET
    assert not (installed / OBSOLETE).exists()
    assert tree(installed, "vendor", "commands/vendor") == before
    assert "edited" not in (result.stdout + result.stderr).lower()
    assert not mentions_vendor(result.stdout + result.stderr)
    entries = [entry["path"] for entry in signing_kit.tingle_json()["manifest"]]
    assert not [path for path in entries if path.startswith(VENDOR_ROOTS)]
    manifest = (installed / "MANIFEST").read_text()
    assert not mentions_vendor(manifest)

    commands = run_tingle(["commands"], root=installed)
    assert commands.stdout.splitlines()[-1] == "hello"
    assert run_tingle(["hello", "x"], root=installed).stdout == "arg:run\narg:x\n"


def test_update_check_mentions_no_vendor_path(installed, module, signing_kit):
    """``tingle update --check`` with a module: the edited-file list holds no vendor path."""
    edited = installed / "shell" / "update" / "main.sh"
    edited.write_text(edited.read_text() + "# local edit\n")
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)
    signing_kit.server.set_latest(TARGET)
    before = tree(installed, "vendor", "commands/vendor")

    result = signing_kit.update("--check")

    assert result.code == 0, result.stderr
    assert f"{INSTALLED} → {TARGET}" in result.stdout
    assert "  shell/update/main.sh" in result.stdout
    assert not mentions_vendor(result.stdout + result.stderr)
    assert tree(installed, "vendor", "commands/vendor") == before


@pytest.fixture
def checkout(tingle_env, allow_command, make_module):
    """A git checkout copy (release allowlist, ``.gitignore``, release script), all tracked.

    Then a module is installed in it, untracked and git-ignored, like a
    developer checkout with modules.
    """
    allow_command("git")
    path = tingle_env.tmp / "checkout"
    for name in RELEASE_ALLOWLIST:
        shutil.copytree(tingle_env.root / name, path / name, symlinks=True)
    (path / "scripts").mkdir()
    shutil.copy(repo_root() / "scripts" / "release_cli.sh", path / "scripts" / "release_cli.sh")
    shutil.copy(repo_root() / ".gitignore", path / ".gitignore")
    repo = ReleaseRepo(tingle_env, path)
    repo._git("init", "-q")
    repo._git("add", "-A")
    make_module("hello", ["hello", "hi"], root=path)
    (path / "vendor" / "hello" / "README.md").write_text("module readme\n")
    repo._git("add", "-A")
    return repo


def test_release_build_leaves_modules_out(checkout):
    """``release_cli.sh build`` in a checkout with modules: no vendor path in zip or MANIFEST."""
    assert (checkout.path / "commands" / "vendor" / "hello.json").is_file()

    result = checkout.build()

    assert result.code == 0, result.stderr
    entries = checkout.zip_entries()
    manifest = checkout.manifest_paths()
    assert "bin/tingle" in entries
    assert "commands/shell.json" in manifest
    for listed in (entries, manifest):
        assert not [path for path in listed if path.startswith(VENDOR_ROOTS)]
        assert not [path for path in listed if "/vendor/" in path or path == "vendor"]


def test_release_zip_ships_the_module_libraries(checkout):
    """The release zip (and its MANIFEST) holds the libraries of ``tingle module``.

    ``shell/module/main.sh`` sources ``install/module.sh``, which sources
    ``install/lock.sh``, and ``install/sources.sh`` for ``source``; the
    installer's helper list names none of ``module.sh`` and ``sources.sh``.
    The default source (generated) and its index (tracked) ship too.
    """
    result = checkout.build()

    assert result.code == 0, result.stderr
    for listed in (checkout.zip_entries(), checkout.manifest_paths()):
        assert "install/module.sh" in listed
        assert "install/lock.sh" in listed
        assert "install/sources.sh" in listed
        assert "sources/default.json" in listed
        assert "sources/index/default.json" in listed
