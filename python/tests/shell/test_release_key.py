"""The release public key: the two tracked copies stay identical."""

import re

from tests.shell.support.repo import repo_root

COMMENT = "tingle-release"


def test_bootstrap_embeds_the_tracked_release_key():
    """``RELEASE_KEY`` of ``install/bootstrap.sh`` is the line of ``install/release_key.pub``."""
    bootstrap = (repo_root() / "install" / "bootstrap.sh").read_text()
    embedded = re.findall(r'^RELEASE_KEY="(.*)"$', bootstrap, re.MULTILINE)
    tracked = (repo_root() / "install" / "release_key.pub").read_text()

    assert embedded == [tracked.strip()]
    assert tracked == f"{tracked.strip()}\n"


def test_release_key_comment():
    """The key's comment is ``tingle-release``."""
    fields = (repo_root() / "install" / "release_key.pub").read_text().split()

    assert fields[0] == "ssh-ed25519"
    assert fields[2:] == [COMMENT]
