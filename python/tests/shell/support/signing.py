"""Release signing fixtures: throwaway keys, release zips, a ``file://`` server, runners.

Keys are generated per test with ``ssh-keygen`` in the test's temporary
directory and never committed. Zips are built in Python from the copied root
(the code under test), with a ``MANIFEST`` and a ``VERSION`` like
``scripts/release_cli.sh build``, and served through the test-only
``TINGLE_RELEASE_BASE_URL`` / ``TINGLE_RELEASE_API_URL`` hooks as ``file://``
URLs, so the real ``curl`` never touches the network.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import zipfile
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from tests.shell.support.env import SYSTEM_PATH, base_env
from tests.shell.support.run import Result

if TYPE_CHECKING:
    from tests.shell.support.root import ShellEnv

NAMESPACE = "tingle-release"
DEFAULT_TIMEOUT = 60


def run_tool(args, cwd=None) -> subprocess.CompletedProcess:
    """Run a system tool on behalf of the test (not the code under test); assert success."""
    result = subprocess.run(
        [str(arg) for arg in args],
        env={"PATH": SYSTEM_PATH},
        cwd=cwd,
        capture_output=True,
        text=True,
        timeout=30,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    return result


def run_detached(layout: ShellEnv, command, env=None, timeout=DEFAULT_TIMEOUT, cwd=None) -> Result:
    """Run ``command`` like ``run_tingle``, in a new session with stdin closed.

    Without a controlling terminal ``/dev/tty`` cannot be opened, so the
    installer's target prompt falls back to its default and nothing can block
    on a terminal, even when pytest itself runs on one.
    """
    full_env = {**base_env(layout), **(env or {})}
    completed = subprocess.run(
        [str(part) for part in command],
        env=full_env,
        cwd=str(cwd or layout.tmp),
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
        start_new_session=True,
    )
    return Result(completed.returncode, completed.stdout, completed.stderr)


@dataclass(frozen=True)
class Key:
    """A throwaway Ed25519 key pair."""

    private: Path
    line: str
    fingerprint: str

    @property
    def public(self) -> Path:
        return Path(f"{self.private}.pub")


def make_key(folder: Path, name: str) -> Key:
    """Generate the Ed25519 key pair ``<folder>/<name>`` and return it."""
    folder.mkdir(parents=True, exist_ok=True)
    private = folder / name
    run_tool(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-C", name, "-f", private])
    line = Path(f"{private}.pub").read_text().strip()
    fingerprint = run_tool(["ssh-keygen", "-lf", f"{private}.pub"]).stdout.split()[1]
    return Key(private, line, fingerprint)


def sign(path: Path, key: Key, namespace: str = NAMESPACE) -> Path:
    """Write ``<path>.sig`` with ``ssh-keygen -Y sign`` and return it."""
    sig = Path(f"{path}.sig")
    sig.unlink(missing_ok=True)
    run_tool(["ssh-keygen", "-Y", "sign", "-f", key.private, "-n", namespace, path])
    return sig


def default_source(version: str) -> bytes:
    """Return ``sources/default.json`` as ``release_cli.sh build`` generates it for ``version``."""
    url = f"https://raw.githubusercontent.com/darthjee/tingle/{version}/sources/index/default.json"
    return f'{{ "format": 1, "url": "{url}" }}\n'.encode()


def build_zip(tree: Path, dest: Path, version: str | None, key_line: str | None) -> None:
    """Build a release zip of ``tree`` at ``dest``.

    ``version`` is written to ``VERSION`` and pins the generated
    ``sources/default.json`` (None: neither file, like a pre-signing
    release); ``key_line`` replaces ``install/release_key.pub`` (None: the
    zip ships no key). File modes are kept, so scripts stay executable.
    """
    files: dict[str, tuple[bytes, zipfile.ZipInfo | None]] = {}
    for path in sorted(tree.rglob("*")):
        if path.is_file():
            name = path.relative_to(tree).as_posix()
            files[name] = (path.read_bytes(), zipfile.ZipInfo.from_file(path, name))
    files.pop("install/release_key.pub", None)
    if key_line is not None:
        files["install/release_key.pub"] = (f"{key_line}\n".encode(), None)
    if version is not None:
        files["VERSION"] = (f"{version}\n".encode(), None)
        files["sources/default.json"] = (default_source(version), None)
    manifest = "".join(
        f"{hashlib.sha256(data).hexdigest()}  {name}\n" for name, (data, _) in sorted(files.items())
    )
    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, (data, info) in sorted(files.items()):
            archive.writestr(info or name, data)
        archive.writestr("MANIFEST", manifest)


class ReleaseServer:
    """Release assets under ``<tmp>/serve/<version>/`` and a fake API under ``<tmp>/api``."""

    def __init__(self, folder: Path, tree: Path):
        self.folder = folder
        self.api = folder.parent / "api"
        self.tree = tree

    @property
    def base_url(self) -> str:
        return f"file://{self.folder}"

    @property
    def api_url(self) -> str:
        return f"file://{self.api}"

    def zip_path(self, version: str) -> Path:
        return self.folder / version / f"tingle-{version}.zip"

    def publish(
        self,
        version: str,
        *,
        ships: Key | None,
        signed_by: Key | None,
        namespace: str = NAMESPACE,
        zip_version: str | None = "",
        tamper: bool = False,
        checksum: str | None = "",
        truncate_after_checksum: bool = False,
    ) -> Path:
        """Build, sign and serve ``tingle-<version>.zip`` with its ``.sha256``.

        ``ships`` is the key in the zip's ``install/release_key.pub``,
        ``signed_by`` the key that signs it (None: no ``.sig``).
        ``zip_version`` is the ``VERSION`` content ("": ``version``, None: no
        file). ``tamper`` appends a byte after signing; the ``.sha256`` is
        computed after it, so only the signature can catch it.
        ``checksum`` is the ``.sha256`` content ("": the correct digest of the
        zip as served, None: no ``.sha256``, any other string: written
        verbatim, e.g. a wrong hash or a blank line with no hash).
        ``truncate_after_checksum`` cuts the zip to half its size after the
        ``.sha256`` is written, like a short download whose sidecar is correct.
        """
        zip_path = self.zip_path(version)
        build_zip(
            self.tree,
            zip_path,
            version if zip_version == "" else zip_version,
            ships.line if ships else None,
        )
        Path(f"{zip_path}.sig").unlink(missing_ok=True)
        if signed_by is not None:
            sign(zip_path, signed_by, namespace)
        if tamper:
            with zip_path.open("ab") as handle:
                handle.write(b"\0")
        sidecar = Path(f"{zip_path}.sha256")
        if checksum is None:
            sidecar.unlink(missing_ok=True)
        elif checksum == "":
            digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
            sidecar.write_text(f"{digest}  {zip_path.name}\n")
        else:
            sidecar.write_text(checksum)
        if truncate_after_checksum:
            data = zip_path.read_bytes()
            zip_path.write_bytes(data[: len(data) // 2])
        return zip_path

    def set_latest(self, version: str) -> None:
        """Make ``<api>/releases/latest`` report ``version``."""
        latest = self.api / "releases" / "latest"
        latest.parent.mkdir(parents=True, exist_ok=True)
        latest.write_text(json.dumps({"tag_name": version}))


class SigningKit:
    """Keys, a release server and runners for bootstrap and ``tingle update``."""

    def __init__(self, layout: ShellEnv):
        self.layout = layout
        self.server = ReleaseServer(layout.tmp / "serve", layout.root)
        self.key_a = make_key(layout.tmp / "keys", "key_a")
        self.key_b = make_key(layout.tmp / "keys", "key_b")

    @property
    def install_dir(self) -> Path:
        return self.layout.home / ".tingle"

    def tingle_json(self) -> dict:
        return json.loads((self.install_dir / "tingle.json").read_text())

    def embed_key(self, key: Key) -> None:
        """Rewrite the ``RELEASE_KEY=`` constant of the copied ``install/bootstrap.sh``."""
        script = self.layout.root / "install" / "bootstrap.sh"
        lines = [
            f'RELEASE_KEY="{key.line}"' if line.startswith("RELEASE_KEY=") else line
            for line in script.read_text().splitlines()
        ]
        script.write_text("\n".join(lines) + "\n")

    def bootstrap(self, version: str, env=None) -> Result:
        """Run the copied ``install/bootstrap.sh`` for ``version`` (assume yes)."""
        full_env = {
            "TINGLE_VERSION": version,
            "TINGLE_ASSUME_YES": "1",
            "TINGLE_RELEASE_BASE_URL": self.server.base_url,
            **(env or {}),
        }
        return run_detached(
            self.layout, ["bash", self.layout.root / "install" / "bootstrap.sh"], full_env
        )

    def install(self, version: str = "1.0.0", key: Key | None = None, env=None) -> Result:
        """Publish ``version`` signed by ``key`` (default A) and bootstrap it; assert success."""
        key = key or self.key_a
        self.embed_key(key)
        self.server.publish(version, ships=key, signed_by=key)
        result = self.bootstrap(version, env)
        assert result.code == 0, result.stderr
        return result

    def update(self, *args: str, env=None) -> Result:
        """Run the installed ``bin/tingle update`` (assume yes) against the server."""
        full_env = {
            "TINGLE_ASSUME_YES": "1",
            "TINGLE_RELEASE_BASE_URL": self.server.base_url,
            "TINGLE_RELEASE_API_URL": self.server.api_url,
            **(env or {}),
        }
        return run_detached(
            self.layout, [self.install_dir / "bin" / "tingle", "update", *args], full_env
        )
