"""``scripts/release_cli.sh``: the ``VERSION`` file, ``sign`` and the three-asset ``publish``."""

import shutil
import subprocess
import zipfile

import pytest

from tests.shell.support.env import SYSTEM_PATH
from tests.shell.support.repo import repo_root
from tests.shell.support.run import _run
from tests.shell.support.signing import NAMESPACE, make_key
from tests.shell.test_release_guard import BASE_FILES, TAG, ZIP_NAME, ReleaseRepo

SIG_NAME = f"{ZIP_NAME}.sig"


class SigningRepo(ReleaseRepo):
    """A release repository whose ``install/release_key.pub`` holds key A."""

    def run(self, *args, env=None):
        """Run ``release_cli.sh <args>`` in the repository."""
        return _run(
            ["bash", "scripts/release_cli.sh", *args],
            self.layout,
            {"GIT_CONFIG_NOSYSTEM": "1", **(env or {})},
            60,
            self.path,
        )

    def sign(self, key, env=None):
        return self.run("sign", TAG, env={"TINGLE_SIGNING_KEY": str(key.private), **(env or {})})

    @property
    def zip_path(self):
        return self.dist / ZIP_NAME

    @property
    def sig_path(self):
        return self.dist / SIG_NAME


@pytest.fixture
def keys(tingle_env):
    """Two throwaway Ed25519 keys, A and B."""
    folder = tingle_env.tmp / "keys"
    return make_key(folder, "key_a"), make_key(folder, "key_b")


@pytest.fixture
def repo(tingle_env, allow_command, keys):
    """A built release repository (tag 1.2.3) whose release key is A."""
    allow_command("git")
    path = tingle_env.tmp / "release_repo"
    (path / "scripts").mkdir(parents=True)
    shutil.copy(repo_root() / "scripts" / "release_cli.sh", path / "scripts" / "release_cli.sh")
    repo = SigningRepo(tingle_env, path)
    repo._git("init", "-q")
    repo.track(*BASE_FILES)
    repo.write("install/release_key.pub", f"{keys[0].line}\n")
    repo._git("add", "-f", "--", "install/release_key.pub")
    result = repo.run("build", TAG)
    assert result.code == 0, result.stderr
    return repo


def assert_valid_signature(repo, key):
    """Check the ``.sig`` with ``ssh-keygen -Y verify`` directly, against ``key``."""
    allowed = repo.layout.tmp / "allowed_signers"
    allowed.write_text(f"{NAMESPACE} {key.line}\n")
    with repo.zip_path.open("rb") as data:
        result = subprocess.run(
            [
                "ssh-keygen",
                "-Y",
                "verify",
                "-f",
                str(allowed),
                "-I",
                NAMESPACE,
                "-n",
                NAMESPACE,
                "-s",
                str(repo.sig_path),
            ],
            env={"PATH": SYSTEM_PATH},
            stdin=data,
            capture_output=True,
            timeout=30,
            check=False,
        )
    assert result.returncode == 0, result.stderr


def test_build_ships_version_in_zip_and_manifest(repo):
    """``build`` adds ``VERSION`` (the tag) at the zip root, listed in ``MANIFEST``."""
    with zipfile.ZipFile(repo.zip_path) as archive:
        assert archive.read("VERSION").decode() == f"{TAG}\n"
        manifest = archive.read("MANIFEST").decode().splitlines()
    paths = [line.split("  ", 1)[1] for line in manifest]
    assert "VERSION" in paths
    assert paths == sorted(paths)
    assert not repo.sig_path.exists()


def test_sign_produces_a_verifiable_signature(repo, keys):
    """``sign`` writes a ``.sig`` that verifies against the release key in its namespace."""
    result = repo.sign(keys[0])

    assert result.code == 0, result.stderr
    assert f"Signed dist/{SIG_NAME}" in result.stdout
    assert_valid_signature(repo, keys[0])


def test_sign_with_the_wrong_key_leaves_no_signature(repo, keys):
    """Signing with a key other than ``install/release_key.pub`` fails and removes the ``.sig``."""
    result = repo.sign(keys[1])

    assert result.code == 1
    assert "does not verify against install/release_key.pub" in result.stderr
    assert not repo.sig_path.exists()


def test_sign_requires_the_signing_key(repo):
    """``sign`` refuses without ``TINGLE_SIGNING_KEY``."""
    result = repo.run("sign", TAG)

    assert result.code == 1
    assert "TINGLE_SIGNING_KEY is not set" in result.stderr
    assert not repo.sig_path.exists()


def test_rotation_release_is_signed_with_the_previous_key(repo, keys):
    """A release shipping key B is signed by A, checked against ``TINGLE_SIGNING_PUBLIC_KEY``."""
    repo.write("install/release_key.pub", f"{keys[1].line}\n")

    result = repo.sign(keys[0], env={"TINGLE_SIGNING_PUBLIC_KEY": str(keys[0].public)})

    assert result.code == 0, result.stderr
    assert_valid_signature(repo, keys[0])


def test_build_removes_a_stale_signature(repo, keys):
    """Rebuilding invalidates the signature, so ``build`` deletes the old ``.sig``."""
    assert repo.sign(keys[0]).code == 0

    result = repo.run("build", TAG)

    assert result.code == 0, result.stderr
    assert not repo.sig_path.exists()


def test_publish_dry_run_lists_three_assets(repo, keys):
    """``publish --dry-run`` plans the zip, ``.sha256`` and ``.sig`` uploads."""
    assert repo.sign(keys[0]).code == 0

    result = repo.run("publish", "--dry-run", TAG)

    assert result.code == 0, result.stderr
    for name in (ZIP_NAME, f"{ZIP_NAME}.sha256", SIG_NAME):
        assert f"/assets?name={name}\n" in result.stdout
    assert f"<binary: dist/{SIG_NAME}>" in result.stdout


def test_publish_dry_run_refuses_without_signature(repo):
    """``publish`` refuses (even as a dry run) when the ``.sig`` is missing."""
    result = repo.run("publish", "--dry-run", TAG)

    assert result.code == 1
    assert f"refusing to publish without dist/{SIG_NAME}" in result.stderr
    assert result.stdout == ""


def test_publish_dry_run_refuses_a_signature_that_does_not_match(repo, keys):
    """``publish`` refuses a ``.sig`` that does not verify the zip it would upload."""
    assert repo.sign(keys[0]).code == 0
    with repo.zip_path.open("ab") as handle:
        handle.write(b"\0")

    result = repo.run("publish", "--dry-run", TAG)

    assert result.code == 1
    assert "refusing to publish" in result.stderr
    assert result.stdout == ""
