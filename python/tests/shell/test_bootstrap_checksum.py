"""First install: ``install/bootstrap.sh`` checks the release zip against its ``.sha256``."""

import hashlib

from tests.shell.support.env import path_without

VERSION = "1.0.0"
ZIP_NAME = f"tingle-{VERSION}.zip"
WRONG_SUM = "0" * 64
WRONG_CHECKSUM = f"{WRONG_SUM}  {ZIP_NAME}\n"
VERIFY_FAILED = f"signature verification failed for {ZIP_NAME}; nothing was changed"
NO_HASH_TOOL = "bootstrap.sh: sha256sum or shasum is required to verify the release download"
UNSIGNED = {"TINGLE_ALLOW_UNSIGNED": "1"}


def assert_not_installed(kit):
    assert not (kit.install_dir / "tingle.json").exists()


def mismatch(expected: str) -> str:
    return f"bootstrap.sh: checksum mismatch for {ZIP_NAME} (expected '{expected}', got '"


def missing_checksum(kit) -> str:
    url = f"{kit.server.base_url}/{VERSION}/{ZIP_NAME}.sha256"
    return f"bootstrap.sh: could not download the checksum {url} (HTTP 404); nothing was changed"


def publish_signed(kit, **options):
    kit.embed_key(kit.key_a)
    return kit.server.publish(VERSION, ships=kit.key_a, signed_by=kit.key_a, **options)


def publish_unsigned(kit, **options):
    kit.embed_key(kit.key_a)
    return kit.server.publish(VERSION, ships=None, signed_by=None, zip_version=None, **options)


def test_valid_checksum_installs(signing_kit):
    """A signed zip whose ``.sha256`` matches installs."""
    result = signing_kit.install(VERSION)

    assert "Signature verified" in result.stdout
    assert signing_kit.tingle_json()["version"] == VERSION


def test_valid_checksum_unsigned_opt_out_installs(signing_kit):
    """``TINGLE_ALLOW_UNSIGNED=1`` still installs when the ``.sha256`` matches."""
    publish_unsigned(signing_kit)

    result = signing_kit.bootstrap(VERSION, env=UNSIGNED)

    assert result.code == 0, result.stderr
    assert signing_kit.tingle_json()["version"] == VERSION


def test_checksum_mismatch_is_refused_before_the_signature(signing_kit):
    """A wrong ``.sha256`` is refused before the signature is checked."""
    publish_signed(signing_kit, checksum=WRONG_CHECKSUM)

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert mismatch(WRONG_SUM) in result.stderr
    assert "'); nothing was changed" in result.stderr
    assert "Signature verified" not in result.stdout
    assert_not_installed(signing_kit)


def test_checksum_mismatch_reports_the_actual_hash(signing_kit):
    """The mismatch message names the hash of the zip as downloaded."""
    zip_path = publish_signed(signing_kit, checksum=WRONG_CHECKSUM)
    actual = hashlib.sha256(zip_path.read_bytes()).hexdigest()

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    expected_line = (
        f"bootstrap.sh: checksum mismatch for {ZIP_NAME} (expected '{WRONG_SUM}',"
        f" got '{actual}'); nothing was changed"
    )
    assert expected_line in result.stderr


def test_checksum_mismatch_is_refused_with_unsigned_opt_out(signing_kit):
    """``TINGLE_ALLOW_UNSIGNED=1`` does not skip the checksum."""
    publish_unsigned(signing_kit, checksum=WRONG_CHECKSUM)

    result = signing_kit.bootstrap(VERSION, env=UNSIGNED)

    assert result.code == 1
    assert mismatch(WRONG_SUM) in result.stderr
    assert "UNVERIFIED" not in result.stderr
    assert_not_installed(signing_kit)


def test_missing_checksum_is_refused(signing_kit):
    """A release without ``.sha256`` is refused, naming the checksum URL."""
    publish_signed(signing_kit, checksum=None)

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert missing_checksum(signing_kit) in result.stderr
    assert "Signature verified" not in result.stdout
    assert_not_installed(signing_kit)


def test_missing_checksum_is_refused_with_unsigned_opt_out(signing_kit):
    """``TINGLE_ALLOW_UNSIGNED=1`` does not cover a missing ``.sha256``."""
    publish_unsigned(signing_kit, checksum=None)

    result = signing_kit.bootstrap(VERSION, env=UNSIGNED)

    assert result.code == 1
    assert missing_checksum(signing_kit) in result.stderr
    assert_not_installed(signing_kit)


def test_empty_checksum_is_a_mismatch(signing_kit):
    """A ``.sha256`` with no hash is a mismatch against an empty expected value."""
    publish_signed(signing_kit, checksum="\n")

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert mismatch("") in result.stderr
    assert_not_installed(signing_kit)


def test_truncated_download_is_a_checksum_mismatch(signing_kit):
    """A short zip with a correct ``.sha256`` fails the checksum, not the signature."""
    zip_path = publish_signed(signing_kit, truncate_after_checksum=True)
    expected = zip_path.with_name(f"{ZIP_NAME}.sha256").read_text().split()[0]
    assert expected != hashlib.sha256(zip_path.read_bytes()).hexdigest()

    result = signing_kit.bootstrap(VERSION)

    assert result.code == 1
    assert mismatch(expected) in result.stderr
    assert VERIFY_FAILED not in result.stderr
    assert_not_installed(signing_kit)


def test_missing_hash_tool_fails_before_any_download(signing_kit):
    """Without ``sha256sum`` and ``shasum`` the bootstrap stops before downloading."""
    publish_signed(signing_kit)

    result = signing_kit.bootstrap(
        VERSION, env={"PATH": path_without(signing_kit.layout, "sha256sum", "shasum")}
    )

    assert result.code == 1
    assert NO_HASH_TOOL in result.stderr
    assert "This will download" not in result.stdout
    assert_not_installed(signing_kit)
