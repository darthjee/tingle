"""Updater and release tests of the module sources (sources.md "Release mechanism", #467).

- ``scripts/release_cli.sh build <X.Y.Z>`` generates ``sources/default.json``
  pinned to the tag (never tracked) and ships the tracked
  ``sources/index/default.json``, both listed in ``MANIFEST`` with their
  hashes. Untracked ``sources/`` files never ship, and a tag that is not
  plain SemVer is refused before anything is written.
- ``tingle update`` installs and replaces ``sources/default.json`` (restoring
  a deleted one; a hand edit is an edited shipped file), and never touches
  ``sources/vendor/`` or a hand-placed ``sources/cache/``.
"""

import hashlib
import json
import shutil
import zipfile

import pytest

from tests.shell.support.repo import repo_root
from tests.shell.support.run import _run
from tests.shell.support.signing import default_source
from tests.shell.test_loader_updater_release import tree
from tests.shell.test_release_guard import ReleaseRepo

TAG = "1.2.3"
INSTALLED = "1.0.0"
TARGET = "1.1.0"
INDEX = "sources/index/default.json"
GENERATED = "sources/default.json"
TEAM_URL = "https://example.com/tingle/index.json"
FETCHED_AT = "2026-12-08T10:15:00Z"


def default_url(tag: str) -> str:
    return f"https://raw.githubusercontent.com/darthjee/tingle/{tag}/sources/index/default.json"


# --- release build -----------------------------------------------------------------


@pytest.fixture
def repo(tingle_env, allow_command):
    """A git repository with the release script, ``bin/tingle`` and the committed index."""
    allow_command("git")
    path = tingle_env.tmp / "release_repo"
    (path / "scripts").mkdir(parents=True)
    shutil.copy(repo_root() / "scripts" / "release_cli.sh", path / "scripts" / "release_cli.sh")
    release = ReleaseRepo(tingle_env, path)
    release._git("init", "-q")
    release.track("bin/tingle")
    release.write(INDEX, (repo_root() / INDEX).read_text())
    release._git("add", "-f", "--", INDEX)
    return release


def build(repo, tag):
    """Run ``release_cli.sh build <tag>`` in ``repo``."""
    return _run(
        ["bash", "scripts/release_cli.sh", "build", tag],
        repo.layout,
        {"GIT_CONFIG_NOSYSTEM": "1"},
        60,
        repo.path,
    )


def zip_read(repo, tag, name) -> bytes:
    with zipfile.ZipFile(repo.dist / f"tingle-{tag}.zip") as archive:
        return archive.read(name)


def manifest(repo, tag) -> dict[str, str]:
    """Return the MANIFEST of the built zip as ``{path: sha256}``."""
    lines = zip_read(repo, tag, "MANIFEST").decode().splitlines()
    return {path: digest for digest, path in (line.split("  ", 1) for line in lines)}


@pytest.mark.parametrize("tag", ["1.2.3", "0.1.0", "2.0.0-rc.1"])
def test_build_generates_the_default_source_pinned_to_the_tag(repo, tag):
    result = build(repo, tag)

    assert result.code == 0, result.stderr
    expected = f'{{ "format": 1, "url": "{default_url(tag)}" }}\n'.encode()
    assert zip_read(repo, tag, GENERATED) == expected
    assert zip_read(repo, tag, GENERATED) == default_source(tag)


def test_build_ships_the_committed_index(repo):
    result = build(repo, TAG)

    assert result.code == 0, result.stderr
    assert zip_read(repo, TAG, INDEX) == (repo_root() / INDEX).read_bytes()
    assert json.loads(zip_read(repo, TAG, INDEX)) == {"format": 1, "modules": []}


def test_manifest_lists_both_files_with_matching_hashes(repo):
    result = build(repo, TAG)

    assert result.code == 0, result.stderr
    listed = manifest(repo, TAG)
    for name in (GENERATED, INDEX, "VERSION", "bin/tingle"):
        assert listed[name] == hashlib.sha256(zip_read(repo, TAG, name)).hexdigest(), name
    assert list(listed) == sorted(listed)


def test_generated_files_pass_the_sources_validation(tingle_env, repo, call_fn):
    """The built ``sources/default.json`` is a valid source and its index a valid index."""
    assert build(repo, TAG).code == 0
    extracted = tingle_env.tmp / "extracted"
    with zipfile.ZipFile(repo.dist / f"tingle-{TAG}.zip") as archive:
        archive.extractall(extracted)
    library = tingle_env.root / "install" / "sources.sh"

    read = call_fn(library, "sources_read", extracted)
    index = call_fn(library, "sources_validate_index", extracted / INDEX)

    assert (read.code, read.stdout, read.stderr) == (0, f"default\t{default_url(TAG)}\n", "")
    assert (index.code, index.stderr) == (0, "")
    assert json.loads(index.stdout) == {"format": 1, "modules": []}


def test_untracked_sources_files_never_ship(repo):
    """A stale ``sources/default.json``, added sources and a cache on disk stay out."""
    repo.write(GENERATED, '{ "format": 1, "url": "https://stale.example.com" }\n')
    repo.write("sources/vendor/team.json")
    repo.write("sources/cache/team.json")

    result = build(repo, TAG)

    assert result.code == 0, result.stderr
    assert zip_read(repo, TAG, GENERATED) == default_source(TAG)
    with zipfile.ZipFile(repo.dist / f"tingle-{TAG}.zip") as archive:
        entries = archive.namelist()
    assert [name for name in entries if name.startswith("sources/")] == [INDEX, GENERATED]
    assert sorted(name for name in manifest(repo, TAG) if name.startswith("sources/")) == [
        GENERATED,
        INDEX,
    ]


@pytest.mark.parametrize(
    "tag",
    ["v1.2.3", "1.2", "1.2.3.4", "01.2.3x", "1.2.3/x", "../1.2.3", "1.2.3 x", "1.2.3\nx", '1.2.3"'],
    ids=repr,
)
def test_build_refuses_a_tag_that_is_not_plain_semver(repo, tag):
    result = build(repo, tag)

    assert result.code == 1
    assert "release_cli.sh: invalid tag" in result.stderr
    assert not repo.dist.exists()


# --- tingle update -----------------------------------------------------------------


@pytest.fixture
def sources(installed_root):
    return installed_root / "sources"


@pytest.fixture
def added_source(sources):
    """Hand-place an added source and its cache in the install, as ``source add`` and #401 would."""
    vendor = sources / "vendor" / "team.json"
    vendor.parent.mkdir()
    vendor.write_text(json.dumps({"format": 1, "url": TEAM_URL}))
    cache = sources / "cache" / "team.json"
    cache.parent.mkdir()
    cache.write_text(json.dumps({"format": 1, "url": TEAM_URL, "fetched_at": FETCHED_AT}))


def manifest_paths(signing_kit):
    return [entry["path"] for entry in signing_kit.tingle_json()["manifest"]]


def test_install_ships_the_default_source(installed_root, sources, signing_kit):
    assert (sources / "default.json").read_bytes() == default_source(INSTALLED)
    assert (sources / "index" / "default.json").is_file()
    assert GENERATED in manifest_paths(signing_kit)
    assert INDEX in manifest_paths(signing_kit)


def test_update_replaces_the_default_source_and_keeps_added_sources(
    installed_root, sources, added_source, signing_kit, run_tingle
):
    before = tree(installed_root, "sources/vendor", "sources/cache")
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    result = signing_kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert signing_kit.tingle_json()["version"] == TARGET
    assert (sources / "default.json").read_bytes() == default_source(TARGET)
    assert tree(installed_root, "sources/vendor", "sources/cache") == before
    assert not [
        path
        for path in manifest_paths(signing_kit)
        if path.startswith(("sources/vendor/", "sources/cache/"))
    ]
    listing = run_tingle(["module", "source", "list"], root=installed_root)
    assert (listing.code, listing.stderr) == (0, "")
    assert listing.stdout == (
        f"default\t{default_url(TARGET)}\tnever\nteam\t{TEAM_URL}\t{FETCHED_AT}\n"
    )


def test_update_restores_a_missing_default_source(installed_root, sources, signing_kit, run_tingle):
    """A broken install without ``sources/default.json`` gets it back from ``tingle update``."""
    (sources / "default.json").unlink()
    warned = run_tingle(["module", "source", "list"], root=installed_root)
    assert warned.stderr == (
        "tingle module: warning: the default source is missing or invalid; "
        "run 'tingle update' to restore it\n"
    )
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    result = signing_kit.update(TARGET)

    assert result.code == 0, result.stderr
    assert (sources / "default.json").read_bytes() == default_source(TARGET)


def test_hand_edited_default_source_is_an_edited_shipped_file(installed_root, sources, signing_kit):
    """A hand edit stops the update like any edited shipped file; ``--force`` replaces it."""
    edited = b'{ "format": 1, "url": "https://mine.example.com/index.json" }\n'
    (sources / "default.json").write_bytes(edited)
    signing_kit.server.publish(TARGET, ships=signing_kit.key_a, signed_by=signing_kit.key_a)

    refused = signing_kit.update(TARGET)

    assert refused.code != 0
    assert f"  {GENERATED}" in refused.stderr.splitlines()
    assert (sources / "default.json").read_bytes() == edited

    forced = signing_kit.update("--force", TARGET)

    assert forced.code == 0, forced.stderr
    assert (sources / "default.json").read_bytes() == default_source(TARGET)
