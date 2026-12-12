"""``scripts/release_cli.sh pin-bootstrap``: move the web installer's pin to a published release.

The release assets are served by ``ReleaseServer`` through ``TINGLE_RELEASE_BASE_URL``.
``scripts/bump-version.sh``, which must not move that pin, is checked statically:
its ``sed -i ''`` does not run under GNU sed.
"""

import re
import shutil
from pathlib import Path

import pytest

from tests.shell.support import fakes
from tests.shell.support.repo import repo_root
from tests.shell.support.run import _run

PINNED = "0.10.0"
VERSION = "0.11.0"
ZIP_NAME = f"tingle-{VERSION}.zip"
NOW_PINS = f"release_cli.sh: install/bootstrap.sh now pins {VERSION}\n"
UNCHANGED = "install/bootstrap.sh was not changed"


def pin_line(version):
    return f'VERSION="${{TINGLE_VERSION:-{version}}}"'


class PinRepo:
    """A folder with ``release_cli.sh``, a bootstrap pinned to 0.10.0 and key A."""

    def __init__(self, kit, path: Path):
        self.kit = kit
        self.path = path
        self.bootstrap = path / "install" / "bootstrap.sh"
        (path / "scripts").mkdir(parents=True)
        (path / "install").mkdir()
        shutil.copy(repo_root() / "scripts" / "release_cli.sh", path / "scripts")
        shutil.copy(repo_root() / "install" / "bootstrap.sh", self.bootstrap)
        self.bootstrap.chmod(0o755)
        # The tracked pin moves with every release; fix it for the tests.
        text, count = re.subn(
            r'^VERSION="\$\{TINGLE_VERSION:-[^}]*\}"$',
            lambda _: pin_line(PINNED),
            self.bootstrap.read_text(),
            flags=re.MULTILINE,
        )
        assert count == 1
        self.bootstrap.write_text(text)
        (path / "install" / "release_key.pub").write_text(f"{kit.key_a.line}\n")
        self.original = self.bootstrap.read_bytes()

    def publish(self, signed_by):
        return self.kit.server.publish(VERSION, ships=self.kit.key_a, signed_by=signed_by)

    def url(self, name):
        return f"{self.kit.server.base_url}/{VERSION}/{name}"

    def pin(self, tag=VERSION):
        """Run ``release_cli.sh pin-bootstrap <tag>`` in the folder."""
        return _run(
            ["bash", "scripts/release_cli.sh", "pin-bootstrap", tag],
            self.kit.layout,
            {"TINGLE_RELEASE_BASE_URL": self.kit.server.base_url},
            60,
            self.path,
        )

    def assert_no_leftovers(self):
        assert list(self.kit.layout.tmpdir.iterdir()) == []
        assert sorted(p.name for p in (self.path / "install").iterdir()) == [
            "bootstrap.sh",
            "release_key.pub",
        ]
        assert sorted(p.name for p in self.path.iterdir()) == ["install", "scripts"]

    def assert_refused(self, result, *lines):
        assert result.code == 1, result.stderr
        assert result.stdout == ""
        for line in lines:
            assert line in result.stderr.splitlines()
        assert self.bootstrap.read_bytes() == self.original
        self.assert_no_leftovers()


@pytest.fixture
def repo(signing_kit):
    return PinRepo(signing_kit, signing_kit.layout.tmp / "pin_repo")


def test_valid_signature_moves_only_the_pin(repo):
    """A release signed by the release key moves the pin and nothing else."""
    repo.publish(signed_by=repo.kit.key_a)

    result = repo.pin()

    assert result.code == 0, result.stderr
    assert result.stdout == NOW_PINS
    expected = repo.original.replace(pin_line(PINNED).encode(), pin_line(VERSION).encode())
    assert expected != repo.original
    assert repo.bootstrap.read_bytes() == expected
    assert repo.bootstrap.stat().st_mode & 0o777 == 0o755
    repo.assert_no_leftovers()


def test_pinning_again_leaves_the_file_as_it_is(repo):
    """An already pinned tag gives the same message and no change."""
    repo.publish(signed_by=repo.kit.key_a)
    assert repo.pin().code == 0
    pinned = repo.bootstrap.read_bytes()
    modified = repo.bootstrap.stat().st_mtime_ns

    result = repo.pin()

    assert result.code == 0, result.stderr
    assert result.stdout == NOW_PINS
    assert repo.bootstrap.read_bytes() == pinned
    assert repo.bootstrap.stat().st_mtime_ns == modified
    repo.assert_no_leftovers()


def test_missing_signature_is_refused(repo):
    """A release without ``.sig`` leaves the pin."""
    repo.publish(signed_by=None)

    result = repo.pin()

    url = repo.url(f"{ZIP_NAME}.sig")
    repo.assert_refused(
        result, f"release_cli.sh: could not download {url} (HTTP 404); {UNCHANGED}"
    )


def test_missing_zip_is_refused(repo):
    """A release without its zip leaves the pin."""
    repo.publish(signed_by=repo.kit.key_a).unlink()

    result = repo.pin()

    url = repo.url(ZIP_NAME)
    repo.assert_refused(
        result, f"release_cli.sh: could not download {url} (HTTP 404); {UNCHANGED}"
    )


def test_error_status_is_refused(repo):
    """An HTTP error answered by a successful ``curl`` leaves the pin."""
    repo.publish(signed_by=repo.kit.key_a)
    fakes.fake_command(repo.kit.layout, "curl", "replace", body="printf 500")

    result = repo.pin()

    url = repo.url(ZIP_NAME)
    repo.assert_refused(
        result, f"release_cli.sh: could not download {url} (HTTP 500); {UNCHANGED}"
    )


def test_wrong_key_is_refused(repo):
    """A release signed by another key leaves the pin."""
    repo.publish(signed_by=repo.kit.key_b)

    result = repo.pin()

    repo.assert_refused(
        result,
        f"release_cli.sh: the signature of {ZIP_NAME} does not verify against"
        f" install/release_key.pub; {UNCHANGED}",
    )


@pytest.mark.parametrize("tag", ["v1.0.0", "1.0", "1.0.0/../x"])
def test_invalid_tag_is_refused_before_any_download(repo, tag):
    """A tag that is not plain semver is refused and ``curl`` never runs."""
    fakes.fake_command(repo.kit.layout, "curl", "spy")

    result = repo.pin(tag)

    assert "release_cli.sh: invalid tag" in result.stderr
    repo.assert_refused(result)
    assert fakes.calls(repo.kit.layout, "curl") == []


def test_bump_version_does_not_pin_bootstrap():
    """``bump-version.sh`` leaves the web installer's pin to ``pin-bootstrap``."""
    script = (repo_root() / "scripts" / "bump-version.sh").read_text()

    assert "install/bootstrap.sh" not in script
    assert "TINGLE_VERSION" not in script
