"""First install: ``install/bootstrap.sh`` verifies the release signature and pins the key."""

import shlex
import shutil

from tests.shell.support import fakes
from tests.shell.support.env import SYSTEM_PATH, path_without

VERSION = "1.0.0"
ZIP_NAME = f"tingle-{VERSION}.zip"
VERIFY_FAILED = f"signature verification failed for {ZIP_NAME}; nothing was changed"
NO_SSH_KEYGEN = "ssh-keygen (OpenSSH 8.0 or later) is required to verify the release"


def assert_not_installed(kit):
    assert not (kit.install_dir / "tingle.json").exists()


def test_valid_signature_installs_and_pins(signing_kit):
    """A zip signed by the embedded key installs and pins that key in ``tingle.json``."""
    result = signing_kit.install(VERSION)

    assert signing_kit.key_a.fingerprint in result.stdout
    data = signing_kit.tingle_json()
    assert data["version"] == VERSION
    assert data["release_key"] == signing_kit.key_a.line
    assert (signing_kit.install_dir / "VERSION").read_text() == f"{VERSION}\n"


def test_tampered_zip_is_refused(signing_kit):
    """A zip changed after signing is refused before it is unpacked."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(
        VERSION, ships=signing_kit.key_a, signed_by=signing_kit.key_a, tamper=True
    )

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert VERIFY_FAILED in result.stderr
    assert_not_installed(signing_kit)


def test_wrong_key_is_refused(signing_kit):
    """A zip signed (and shipped) with another key than the embedded one is refused."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=signing_kit.key_b, signed_by=signing_kit.key_b)

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert VERIFY_FAILED in result.stderr
    assert_not_installed(signing_kit)


def test_wrong_namespace_is_refused(signing_kit):
    """A signature by the right key in another namespace is refused."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(
        VERSION, ships=signing_kit.key_a, signed_by=signing_kit.key_a, namespace="other"
    )

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert VERIFY_FAILED in result.stderr
    assert_not_installed(signing_kit)


def test_missing_signature_is_refused(signing_kit):
    """A release without ``.sig`` is refused, naming its URL and the unsigned opt-out."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=signing_kit.key_a, signed_by=None)

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    url = f"{signing_kit.server.base_url}/{VERSION}/{ZIP_NAME}.sig"
    assert (
        f"bootstrap.sh: could not download the signature {url} (HTTP 404); nothing was changed"
        " (releases made before signing have no .sig: set TINGLE_ALLOW_UNSIGNED=1 to install one"
        " unverified)"
    ) in result.stderr.splitlines()
    assert_not_installed(signing_kit)


def test_other_signature_error_has_no_hint(signing_kit):
    """A ``.sig`` download failing with another status does not suggest the opt-out."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=signing_kit.key_a, signed_by=signing_kit.key_a)
    # file:// cannot answer a status, so curl is faked for the .sig alone.
    real = shlex.quote(shutil.which("curl", path=SYSTEM_PATH))
    body = f'case "$*" in *.sig) printf 500; exit 0 ;; esac\nexec {real} "$@"'
    fakes.fake_command(signing_kit.layout, "curl", "replace", body=body)

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    url = f"{signing_kit.server.base_url}/{VERSION}/{ZIP_NAME}.sig"
    assert (
        f"bootstrap.sh: could not download the signature {url} (HTTP 500); nothing was changed"
    ) in result.stderr.splitlines()
    assert "TINGLE_ALLOW_UNSIGNED" not in result.stderr
    assert_not_installed(signing_kit)


def test_unsigned_opt_out_installs_without_pin(signing_kit):
    """``TINGLE_ALLOW_UNSIGNED=1`` installs an unsigned release unverified and pins nothing."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=None, signed_by=None, zip_version=None)

    result = signing_kit.bootstrap(VERSION, env={"TINGLE_ALLOW_UNSIGNED": "1"})

    assert result.code == 0, result.stderr
    assert "UNVERIFIED" in result.stderr
    data = signing_kit.tingle_json()
    assert data["version"] == VERSION
    assert "release_key" not in data


def test_opt_out_never_accepts_an_invalid_signature(signing_kit):
    """``TINGLE_ALLOW_UNSIGNED=1`` does not cover a signature that fails."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=signing_kit.key_b, signed_by=signing_kit.key_b)

    result = signing_kit.bootstrap(VERSION, env={"TINGLE_ALLOW_UNSIGNED": "1"})

    assert result.code == 1
    assert VERIFY_FAILED in result.stderr
    assert_not_installed(signing_kit)


def test_fingerprint_mismatch_aborts_despite_assume_yes(signing_kit):
    """A ``TINGLE_RELEASE_KEY_FINGERPRINT`` mismatch aborts even with ``TINGLE_ASSUME_YES``."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    result = signing_kit.bootstrap(
        VERSION, env={"TINGLE_RELEASE_KEY_FINGERPRINT": signing_kit.key_b.fingerprint}
    )

    assert result.code == 1
    assert "release key fingerprint mismatch" in result.stderr
    assert signing_kit.key_a.fingerprint in result.stderr
    assert_not_installed(signing_kit)


def test_matching_fingerprint_installs(signing_kit):
    """A matching ``TINGLE_RELEASE_KEY_FINGERPRINT`` lets the install go on."""
    signing_kit.install(
        VERSION, env={"TINGLE_RELEASE_KEY_FINGERPRINT": signing_kit.key_a.fingerprint}
    )

    assert signing_kit.tingle_json()["release_key"] == signing_kit.key_a.line


def test_version_mismatch_is_refused(signing_kit):
    """A signed zip whose ``VERSION`` is not the requested version is refused."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(
        VERSION, ships=signing_kit.key_a, signed_by=signing_kit.key_a, zip_version="0.9.0"
    )

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert "carries VERSION '0.9.0', expected '1.0.0'" in result.stderr
    assert_not_installed(signing_kit)


def test_missing_ssh_keygen_fails_closed(signing_kit):
    """Without ``ssh-keygen`` the bootstrap fails closed and installs nothing."""
    signing_kit.embed_key(signing_kit.key_a)
    signing_kit.server.publish(VERSION, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    result = signing_kit.bootstrap(
        VERSION, env={"PATH": path_without(signing_kit.layout, "ssh-keygen")}
    )

    assert result.code == 1
    assert NO_SSH_KEYGEN in result.stderr
    assert_not_installed(signing_kit)
