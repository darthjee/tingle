"""The catalog cache across releases (module.md "Version control", "Updater interaction", #401).

- ``.gitignore`` holds ``/sources/cache/``.
- A cache written by a real ``tingle module refresh`` survives ``tingle
  update``: it is never hashed, listed in the manifest or pruned.
- ``scripts/release_cli.sh build`` refusing ``sources/cache/`` is covered by
  ``test_release_guard.py`` and ``test_sources_updater_release.py``.
"""

import json

from tests.shell.support.catalog import FakeCurl, cache_path, entry, index
from tests.shell.support.repo import repo_root
from tests.shell.test_loader_updater_release import tree
from tests.shell.test_sources_updater_release import default_url

TARGET = "1.1.0"
ZIP_URL = "https://example.com/zips/hello-1.0.0.zip"


def test_gitignore_ignores_the_cache():
    lines = (repo_root() / ".gitignore").read_text().splitlines()

    assert "/sources/cache/" in lines


def test_a_refreshed_cache_survives_tingle_update(
    tingle_env, installed_root, signing_kit, allow_command, run_tingle
):
    curl = FakeCurl(tingle_env)
    curl.serve(default_url("1.0.0"), index(entry("hello", ZIP_URL, "ab" * 32)))
    refreshed = run_tingle(["module", "refresh"], root=installed_root)
    assert (refreshed.code, refreshed.stdout) == (0, "Refreshed default (1 module)\n")
    assert cache_path(installed_root, "default").is_file()
    before = tree(installed_root, "sources/cache")
    allow_command("curl")
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    result = signing_kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert tree(installed_root, "sources/cache") == before
    manifest = [item["path"] for item in signing_kit.tingle_json()["manifest"]]
    assert not [path for path in manifest if path.startswith("sources/cache/")]
    cached = json.loads(cache_path(installed_root, "default").read_text())
    assert cached["url"] == default_url("1.0.0")
