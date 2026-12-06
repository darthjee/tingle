"""``tingle update`` verifies every release against the pinned key (rotation, rollback, TOFU)."""

import shutil

import pytest

from tests.shell.support.env import path_without

INSTALLED = "1.0.0"
TARGET = "1.1.0"
NO_SSH_KEYGEN = "ssh-keygen (OpenSSH 8.0 or later) is required to verify the release"


def verify_failed(version):
    return f"signature verification failed for tingle-{version}.zip; nothing was changed"


def clear_tmpdir(kit):
    """Drop what the install left in ``TMPDIR``.

    bootstrap.sh execs the installer from its work dir, so that dir outlives
    the install; the update tests check ``TMPDIR`` for their own leftovers.
    """
    for child in kit.layout.tmpdir.iterdir():
        if child.is_dir() and not child.is_symlink():
            shutil.rmtree(child)
        else:
            child.unlink()


@pytest.fixture
def kit(signing_kit):
    """A signed install of 1.0.0 pinned to key A."""
    signing_kit.install(INSTALLED, signing_kit.key_a)
    clear_tmpdir(signing_kit)
    return signing_kit


@pytest.fixture
def unpinned_kit(signing_kit):
    """An install of 1.0.0 made from an unsigned release: no ``release_key`` pin."""
    signing_kit.server.publish(INSTALLED, ships=None, signed_by=None, zip_version=None)
    result = signing_kit.bootstrap(INSTALLED, env={"TINGLE_ALLOW_UNSIGNED": "1"})
    assert result.code == 0, result.stderr
    assert "release_key" not in signing_kit.tingle_json()
    clear_tmpdir(signing_kit)
    return signing_kit


def assert_unchanged(kit, key_line=None):
    """The install is still 1.0.0 with the given pin, and no download is left behind."""
    data = kit.tingle_json()
    assert data["version"] == INSTALLED
    assert data.get("release_key") == key_line
    assert list(kit.layout.tmpdir.iterdir()) == []


def test_valid_update_keeps_the_pin(kit):
    """An update signed by the pinned key installs and keeps the pin."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a)

    result = kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert kit.key_a.fingerprint in result.stdout
    data = kit.tingle_json()
    assert data["version"] == TARGET
    assert data["release_key"] == kit.key_a.line
    assert (kit.install_dir / "VERSION").read_text() == f"{TARGET}\n"


def test_tampered_zip_is_refused(kit):
    """A zip changed after signing (with a matching ``.sha256``) is refused."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a, tamper=True)

    result = kit.update(TARGET)

    assert result.code == 1
    assert verify_failed(TARGET) in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_missing_signature_is_refused(kit):
    """A release without ``.sig`` is refused on a pinned install."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=None)

    result = kit.update(TARGET)

    assert result.code == 1
    url = f"{kit.server.base_url}/{TARGET}/tingle-{TARGET}.zip.sig"
    assert f"could not download the signature {url} (HTTP 404); nothing was changed" in (
        result.stderr
    )
    assert_unchanged(kit, kit.key_a.line)


def test_wrong_key_is_refused(kit):
    """A release signed by another key is refused."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_b)

    result = kit.update(TARGET)

    assert result.code == 1
    assert verify_failed(TARGET) in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_wrong_namespace_is_refused(kit):
    """A signature by the pinned key in another namespace is refused."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a, namespace="other")

    result = kit.update(TARGET)

    assert result.code == 1
    assert verify_failed(TARGET) in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_pin_is_not_overwritten_by_a_self_signed_key(kit):
    """A zip that ships key B and is signed by B (not by the pin) is refused; A stays pinned."""
    kit.server.publish(TARGET, ships=kit.key_b, signed_by=kit.key_b)

    result = kit.update(TARGET)

    assert result.code == 1
    assert verify_failed(TARGET) in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_rotation_adopts_the_new_key(kit):
    """A zip signed by the pinned key A that ships B rotates the pin; B signs the next one."""
    kit.server.publish(TARGET, ships=kit.key_b, signed_by=kit.key_a)

    result = kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert kit.key_a.fingerprint in result.stdout
    assert kit.key_b.fingerprint in result.stdout
    assert kit.tingle_json()["release_key"] == kit.key_b.line

    kit.server.publish("1.2.0", ships=kit.key_b, signed_by=kit.key_b)
    result = kit.update("1.2.0")

    assert result.code == 0, result.stderr
    data = kit.tingle_json()
    assert data["version"] == "1.2.0"
    assert data["release_key"] == kit.key_b.line


def test_old_key_is_refused_after_rotation(kit):
    """After a rotation to B, a release signed by the old key A is refused."""
    kit.server.publish(TARGET, ships=kit.key_b, signed_by=kit.key_a)
    assert kit.update(TARGET).code == 0

    kit.server.publish("1.2.0", ships=kit.key_a, signed_by=kit.key_a)
    result = kit.update("1.2.0")

    assert result.code == 1
    assert verify_failed("1.2.0") in result.stderr
    data = kit.tingle_json()
    assert data["version"] == TARGET
    assert data["release_key"] == kit.key_b.line


def test_rotation_fingerprint_mismatch_aborts(kit):
    """A rotation to a key that does not match ``TINGLE_RELEASE_KEY_FINGERPRINT`` aborts."""
    kit.server.publish(TARGET, ships=kit.key_b, signed_by=kit.key_a)

    result = kit.update(TARGET, env={"TINGLE_RELEASE_KEY_FINGERPRINT": kit.key_a.fingerprint})

    assert result.code == 1
    assert "release key fingerprint mismatch" in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_unrequested_rollback_is_refused(kit):
    """A "latest" release older than the installed one is refused."""
    kit.server.publish("0.9.0", ships=kit.key_a, signed_by=kit.key_a)
    kit.server.set_latest("0.9.0")

    result = kit.update()

    assert result.code == 1
    assert "the target 0.9.0 is older than the installed 1.0.0" in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_explicit_downgrade_is_allowed(kit):
    """A version the user pins may be older than the installed one."""
    kit.server.publish("0.9.0", ships=kit.key_a, signed_by=kit.key_a)

    result = kit.update("0.9.0")

    assert result.code == 0, result.stderr
    assert kit.tingle_json()["version"] == "0.9.0"


def test_version_mismatch_is_refused(kit):
    """A signed zip of another version served under the target's URL is refused."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a, zip_version=INSTALLED)

    result = kit.update(TARGET)

    assert result.code == 1
    assert f"carries VERSION '{INSTALLED}', expected '{TARGET}'" in result.stderr
    assert_unchanged(kit, kit.key_a.line)


def test_unsigned_target_is_refused_then_allowed_with_opt_out(kit):
    """A pre-signing target is refused on a pinned install, allowed with the opt-out."""
    kit.server.publish("0.9.0", ships=None, signed_by=None, zip_version=None)

    refused = kit.update("0.9.0")

    assert refused.code == 1
    assert "could not download the signature" in refused.stderr
    assert_unchanged(kit, kit.key_a.line)

    allowed = kit.update("0.9.0", env={"TINGLE_ALLOW_UNSIGNED": "1"})

    assert allowed.code == 0, allowed.stderr
    assert "UNVERIFIED" in allowed.stdout
    data = kit.tingle_json()
    assert data["version"] == "0.9.0"
    assert data["release_key"] == kit.key_a.line


def test_first_signed_release_pins_an_unpinned_install(unpinned_kit):
    """An unpinned install pins the key of the first signed release, showing its fingerprint."""
    kit = unpinned_kit
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a)

    result = kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert kit.key_a.fingerprint in result.stdout
    data = kit.tingle_json()
    assert data["version"] == TARGET
    assert data["release_key"] == kit.key_a.line


def test_first_pin_fingerprint_mismatch_aborts_despite_assume_yes(unpinned_kit):
    """A fingerprint mismatch on the first pin aborts even with ``TINGLE_ASSUME_YES``."""
    kit = unpinned_kit
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a)

    result = kit.update(TARGET, env={"TINGLE_RELEASE_KEY_FINGERPRINT": kit.key_b.fingerprint})

    assert result.code == 1
    assert "release key fingerprint mismatch" in result.stderr
    assert_unchanged(kit)


def test_first_pin_requires_a_matching_signature(unpinned_kit):
    """On an unpinned install a zip whose signature does not match its own key is refused."""
    kit = unpinned_kit
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_b)

    result = kit.update(TARGET)

    assert result.code == 1
    assert verify_failed(TARGET) in result.stderr
    assert_unchanged(kit)


def test_unpinned_install_refuses_unsigned_target(unpinned_kit):
    """An unpinned install refuses an unsigned target unless ``TINGLE_ALLOW_UNSIGNED=1``."""
    kit = unpinned_kit
    kit.server.publish(TARGET, ships=None, signed_by=None, zip_version=None)

    refused = kit.update(TARGET)

    assert refused.code == 1
    assert "could not download the signature" in refused.stderr
    assert_unchanged(kit)

    allowed = kit.update(TARGET, env={"TINGLE_ALLOW_UNSIGNED": "1"})

    assert allowed.code == 0, allowed.stderr
    data = kit.tingle_json()
    assert data["version"] == TARGET
    assert "release_key" not in data


def test_missing_ssh_keygen_fails_closed(kit):
    """Without ``ssh-keygen`` the update refuses and changes nothing."""
    kit.server.publish(TARGET, ships=kit.key_a, signed_by=kit.key_a)

    result = kit.update(TARGET, env={"PATH": path_without(kit.layout, "ssh-keygen")})

    assert result.code == 1
    assert NO_SSH_KEYGEN in result.stderr
    assert_unchanged(kit, kit.key_a.line)
