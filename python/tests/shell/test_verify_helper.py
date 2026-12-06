"""Unit tests of ``install/verify.sh``: key fingerprints and ``tingle_verify_zip``."""

import pytest

from tests.shell.support.env import path_without
from tests.shell.support.signing import make_key, sign


@pytest.fixture
def keys(tingle_env):
    folder = tingle_env.tmp / "keys"
    return make_key(folder, "key_a"), make_key(folder, "key_b")


@pytest.fixture
def helper(tingle_env):
    return tingle_env.root / "install" / "verify.sh"


@pytest.fixture
def payload(tingle_env):
    path = tingle_env.tmp / "tingle-1.0.0.zip"
    path.write_bytes(b"not really a zip, but signed all the same\n")
    return path


def test_fingerprint_matches_ssh_keygen(call_fn, helper, keys):
    """``tingle_key_fingerprint`` prints the ``SHA256:`` fingerprint of a key line."""
    result = call_fn(helper, "tingle_key_fingerprint", keys[0].line)

    assert result.code == 0, result.stderr
    assert result.stdout == f"{keys[0].fingerprint}\n"


@pytest.mark.parametrize(
    "line",
    [
        "",
        "garbage",
        "ssh-rsa AAAAB3NzaC1yc2E comment",
        "ssh-ed25519 not*base64",
        "ssh-ed25519 AAAAC3Nz\nssh-ed25519 AAAAC3Nz",
    ],
)
def test_invalid_key_lines_are_rejected(call_fn, helper, line):
    """Anything but one ``ssh-ed25519 <base64> [comment]`` line is rejected."""
    assert call_fn(helper, "tingle_key_is_valid", line).code != 0
    assert call_fn(helper, "tingle_key_fingerprint", line).code != 0


def test_verify_accepts_a_valid_signature(call_fn, helper, keys, payload):
    sig = sign(payload, keys[0])

    result = call_fn(helper, "tingle_verify_zip", payload, sig, keys[0].line)

    assert result.code == 0, result.stderr


def test_verify_rejects_the_wrong_key(call_fn, helper, keys, payload):
    sig = sign(payload, keys[1])

    assert call_fn(helper, "tingle_verify_zip", payload, sig, keys[0].line).code == 1


def test_verify_rejects_the_wrong_namespace(call_fn, helper, keys, payload):
    sig = sign(payload, keys[0], namespace="file")

    assert call_fn(helper, "tingle_verify_zip", payload, sig, keys[0].line).code == 1


def test_verify_rejects_a_tampered_file(call_fn, helper, keys, payload):
    sig = sign(payload, keys[0])
    with payload.open("ab") as handle:
        handle.write(b"x")

    assert call_fn(helper, "tingle_verify_zip", payload, sig, keys[0].line).code == 1


def test_verify_rejects_a_missing_signature(call_fn, helper, keys, payload, tingle_env):
    missing = tingle_env.tmp / "missing.sig"

    assert call_fn(helper, "tingle_verify_zip", payload, missing, keys[0].line).code == 1


def test_verify_cleans_its_temp_files(call_fn, helper, keys, payload, tingle_env):
    """The temp ``allowed_signers`` file is removed, on success and on failure."""
    sig = sign(payload, keys[0])

    call_fn(helper, "tingle_verify_zip", payload, sig, keys[0].line)
    call_fn(helper, "tingle_verify_zip", payload, sig, keys[1].line)

    assert list(tingle_env.tmpdir.iterdir()) == []


def test_verify_without_ssh_keygen_returns_2(call_fn, helper, keys, payload, tingle_env):
    """A missing ``ssh-keygen`` returns 2 with the fail-closed message."""
    sig = sign(payload, keys[0])

    result = call_fn(
        helper,
        "tingle_verify_zip",
        payload,
        sig,
        keys[0].line,
        env={"PATH": path_without(tingle_env, "ssh-keygen")},
    )

    assert result.code == 2
    assert "ssh-keygen (OpenSSH 8.0 or later) is required to verify the release" in (result.stderr)
