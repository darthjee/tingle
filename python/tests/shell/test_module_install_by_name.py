"""``tingle module install <name>|<source>/<name>`` (module.md "Fetch step contract", #401).

The fake ``curl`` (``support/catalog.py``) serves the indexes and the zips,
which ``support/zips.py`` builds at run time; the call log shows what was
fetched. The fetch step runs outside the lock, then hands the chosen tree to
the guard chain exactly as ``--path`` does (its own matrices live in the
``--path`` tests). Every message is asserted exactly. A few real-TLS tests run
the real ``curl`` against a local HTTPS server. Every test runs on both lanes.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import stat

import pytest

from tests.shell.support import fakes
from tests.shell.support.catalog import (
    ZIP_OPTIONS,
    FakeCurl,
    cache_path,
    entry,
    index,
    write_cache,
    write_source,
)
from tests.shell.support.env import path_without
from tests.shell.support.install import LOCK, msg, notice
from tests.shell.support.modules import RECORD_NAME, make_source, tree_state
from tests.shell.support.tls import Redirect, TlsServer, make_certificate
from tests.shell.support.zips import (
    File,
    Folder,
    Symlink,
    sha256_of,
    tree_entries,
    wrong_hash,
    zip_entries,
    zip_tree,
)
from tests.shell.test_module_write import leftovers, make_old_state

NAME = "hello"
INDEX_URLS = {
    "default": "https://example.com/default/index.json",
    "team": "https://example.com/team/index.json",
}
NOT_FOUND = "is not in the catalog; run tingle module refresh to update the catalog"
STALE = (
    "the downloaded zip does not match the catalog's sha256; "
    "the catalog may be stale, run tingle module refresh"
)
UNSAFE = "the zip holds an absolute path, a '..' component or a symlink; the source's zip is unsafe"
ZIP_ROOT = (
    "no commands.json at the zip root or in its single top-level folder; "
    "the source's zip is malformed"
)
_COUNT = itertools.count()


def zip_url(source: str, name: str, version: str) -> str:
    return f"https://example.com/{source}/zips/{name}-{version}.zip"


def installed_line(name=NAME, version="1.0.0", origin="default", commands=None) -> str:
    return f"Installed {name} {version} from {origin} (commands: {', '.join(commands or [name])})\n"


class Catalog:
    """The sources of one test: their indexes, the zips they serve and the cache."""

    def __init__(self, layout, curl: FakeCurl):
        self.layout = layout
        self.root = layout.root
        self.curl = curl
        self.indexes: dict[str, list] = {}

    def source(self, name: str) -> None:
        """Declare a source (its file) with an empty index."""
        write_source(self.root, name, INDEX_URLS[name])
        self.indexes.setdefault(name, [])
        self.curl.serve(INDEX_URLS[name], index(*self.indexes[name]))

    def publish(
        self,
        name=NAME,
        source="default",
        version="1.0.0",
        prefix="",
        module_name=None,
        extra=(),
        entries=None,
        sha256=None,
    ):
        """Build a module zip, serve it, and list it in ``source``'s index.

        The zip holds the tree of ``make_source(module_name or name)`` under
        ``prefix``, then ``extra``; or exactly ``entries`` when given.
        ``sha256`` overrides the listed hash. Returns ``(url, sha256)``.
        """
        if source not in self.indexes:
            self.source(source)
        build = self.layout.tmp / "build" / str(next(_COUNT))
        destination = build / "module.zip"
        if entries is None:
            tree = make_source(build / "tree", module_name or name)
            zip_tree(tree.path, destination, prefix, extra)
        else:
            zip_entries(destination, entries)
        url = zip_url(source, name, version)
        digest = sha256_of(destination)
        self.curl.serve(url, destination)
        listed = [item for item in self.indexes[source] if item["name"] != name]
        listed.append(entry(name, url, sha256 or digest, version))
        self.indexes[source] = listed
        self.curl.serve(INDEX_URLS[source], index(*listed))
        return url, digest

    def cache(self) -> None:
        """Write every source's cache file, as a past ``refresh`` would have."""
        for source, listed in self.indexes.items():
            write_cache(self.root, source, index(*listed), INDEX_URLS[source])


@pytest.fixture
def root(tingle_env):
    return tingle_env.root


@pytest.fixture
def curl(tingle_env):
    return FakeCurl(tingle_env)


@pytest.fixture
def catalog(tingle_env, curl):
    """The default source, with no module and no cache yet."""
    result = Catalog(tingle_env, curl)
    result.source("default")
    return result


@pytest.fixture
def install(run_tingle):
    """Return ``install(*args, env=None) -> Result``: ``tingle module install <args>``."""
    return lambda *args, env=None: run_tingle(["module", "install", *args], env=env)


@pytest.fixture
def unzip_spy(tingle_env, fake_command, calls):
    """Log every ``unzip`` call (the real one runs); return ``() -> list``."""
    fake_command("unzip")
    return lambda: calls("unzip")


@pytest.fixture
def refused(tingle_env, install):
    """Return ``refused(*args, lines=..., env=None)``: run ``install`` and assert a refusal.

    Exit 1, empty stdout, stderr exactly ``lines``, nothing written under the
    root or ``outside/``, no work folder left in ``TMPDIR`` and no lock.
    """

    def _refused(*args, lines, env=None):
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)

        result = install(*args, env=env)

        assert result.code == 1, result.stderr
        assert result.stdout == ""
        assert result.stderr.splitlines() == lines
        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not (tingle_env.root / LOCK).exists()
        return result

    return _refused


@pytest.fixture
def installed(tingle_env, install):
    """Return ``installed(*args)``: run ``install``, assert success and no leftover."""

    def _installed(*args, env=None):
        result = install(*args, env=env)
        assert result.code == 0, result.stderr
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not (tingle_env.root / LOCK).exists()
        return result

    return _installed


def record(root, name=NAME) -> dict:
    return json.loads((root / "vendor" / name / RECORD_NAME).read_text())


def is_installed(root, name=NAME) -> bool:
    return (root / "vendor" / name).is_dir() and (
        root / "commands" / "vendor" / f"{name}.json"
    ).is_file()


# --- the catalog: automatic first refresh ------------------------------------------------


def test_no_catalog_refreshes_once_then_installs(root, catalog, curl, installed):
    url, _ = catalog.publish()

    result = installed(NAME)

    assert result.stdout == installed_line()
    assert result.stderr == "Refreshed default (1 module)\n"
    assert curl.urls() == [INDEX_URLS["default"], url]
    assert cache_path(root, "default").is_file()
    assert is_installed(root)


def test_an_existing_catalog_is_never_refreshed(catalog, curl, installed):
    """However old the cache, install only downloads the zip."""
    url, _ = catalog.publish()
    catalog.cache()

    result = installed(NAME)

    assert (result.stdout, result.stderr) == (installed_line(), "")
    assert curl.urls() == [url]


def test_the_zip_is_downloaded_with_the_fixed_options(tingle_env, catalog, curl, installed):
    """HTTPS only (redirects too), ``-q`` first, stall limits and no total limit."""
    url, _ = catalog.publish()
    catalog.cache()

    installed(NAME)

    (call,) = curl.calls()
    assert call[: len(ZIP_OPTIONS)] == ZIP_OPTIONS
    assert call[len(ZIP_OPTIONS)] == "-o"
    work = call[len(ZIP_OPTIONS) + 1]
    assert work.startswith(f"{tingle_env.tmpdir}/tingle-module.")
    assert work.endswith("/module.zip")
    assert call[len(ZIP_OPTIONS) + 2 :] == [url]


def test_no_sha256_sidecar_is_requested(catalog, curl, installed):
    url, digest = catalog.publish()
    curl.serve(url + ".sha256", f"{digest}  module.zip\n")
    catalog.cache()

    installed(NAME)

    assert curl.urls() == [url]


def test_offline_with_no_catalog_is_refused(root, catalog, curl, refused):
    """The automatic refresh fails: the network error, and no empty cache file."""
    catalog.publish()
    curl.fail(INDEX_URLS["default"])
    (root / "sources" / "cache").mkdir()

    refused(
        NAME,
        lines=[
            "curl: (22) fake failure for https://example.com/default/index.json",
            (
                "tingle module refresh: default: could not fetch "
                "https://example.com/default/index.json "
                "(the server returned an HTTP error); keeping the previous copy"
            ),
            msg(f"{NAME}: could not fetch the catalog; nothing was installed"),
        ],
    )
    assert list((root / "sources" / "cache").iterdir()) == []


def test_a_partly_failed_automatic_refresh_still_installs(root, catalog, curl, installed):
    catalog.source("team")
    url, _ = catalog.publish(source="team")
    curl.fail(INDEX_URLS["default"])

    result = installed(NAME)

    assert result.stdout == installed_line(origin="team")
    assert "Refreshed team (1 module)" in result.stderr.splitlines()
    assert curl.urls() == [INDEX_URLS["default"], INDEX_URLS["team"], url]


def test_a_corrupt_cache_file_is_ignored_with_a_warning(root, catalog, curl, installed):
    """It still counts as a catalog: no automatic refresh."""
    catalog.source("team")
    url, _ = catalog.publish(source="team")
    catalog.cache()
    write_cache(root, "default", "{")

    result = installed(NAME)

    assert result.stdout == installed_line(origin="team")
    assert result.stderr.splitlines() == [
        (
            "tingle module: warning: ignoring the cached index of source 'default' "
            "(not valid JSON); run 'tingle module refresh default'"
        )
    ]
    assert curl.urls() == [url]


def test_only_a_corrupt_cache_file_does_not_refresh(root, catalog, curl, refused):
    catalog.publish()
    write_cache(root, "default", '{"format": 9}')

    refused(
        NAME,
        lines=[
            (
                "tingle module: warning: ignoring the cached index of source 'default' "
                "(unknown format); run 'tingle module refresh default'"
            ),
            msg(f"{NAME} {NOT_FOUND}"),
        ],
    )
    assert curl.calls() == []


def test_a_cache_with_no_source_is_ignored(root, catalog, curl, refused):
    """A cache left by a source removed by hand is not read."""
    catalog.cache()
    write_cache(root, "gone", index(entry(NAME, zip_url("gone", NAME, "1.0.0"), "ab" * 32)))

    refused(NAME, lines=[msg(f"{NAME} {NOT_FOUND}")])
    assert curl.calls() == []


# --- lookup -----------------------------------------------------------------------------


@pytest.mark.parametrize("target", ["other", "team/hello", "default/other"])
def test_a_name_that_is_not_found_is_refused(catalog, curl, refused, target):
    catalog.publish()
    catalog.cache()

    refused(target, lines=[msg(f"{target} {NOT_FOUND}")])
    assert curl.calls() == []


def test_an_ambiguous_name_is_refused_with_its_candidates(catalog, curl, refused):
    catalog.source("team")
    catalog.publish(source="team", version="2.0.0")
    catalog.publish(source="default")
    catalog.cache()

    refused(
        NAME,
        lines=[
            msg(f"{NAME} is offered by several sources; use <source>/<name>:"),
            "  default/hello 1.0.0",
            "  team/hello 2.0.0",
        ],
    )
    assert curl.calls() == []


@pytest.mark.parametrize("source", ["default", "team"])
def test_source_and_name_narrows_the_lookup(root, catalog, curl, installed, source):
    catalog.source("team")
    catalog.publish(source="team", version="2.0.0")
    catalog.publish(source="default")
    catalog.cache()
    version = "2.0.0" if source == "team" else "1.0.0"

    result = installed(f"{source}/{NAME}")

    assert (result.stdout, result.stderr) == (installed_line(version=version, origin=source), "")
    assert curl.urls() == [zip_url(source, NAME, version)]
    assert record(root)["source"] == source


def test_replace_follows_the_ambiguity_rule(root, catalog, curl, installed, refused):
    """``install --replace <name>`` never falls back to the recorded origin."""
    catalog.publish()
    catalog.cache()
    installed(NAME)
    catalog.source("team")
    catalog.publish(source="team", version="2.0.0")
    catalog.cache()
    curl.reset()

    refused(
        "--replace",
        NAME,
        lines=[
            msg(f"{NAME} is offered by several sources; use <source>/<name>:"),
            "  default/hello 1.0.0",
            "  team/hello 2.0.0",
        ],
    )
    assert curl.calls() == []

    result = installed("--replace", f"team/{NAME}")

    assert result.stdout == f"Replaced {NAME} 1.0.0 → 2.0.0 from team (commands: {NAME})\n"
    assert record(root)["source"] == "team"


# --- already installed --------------------------------------------------------------------


def test_an_installed_name_fails_before_downloading(catalog, curl, installed, refused):
    catalog.publish()
    catalog.cache()
    installed(NAME)
    curl.reset()

    refused(NAME, lines=[msg(f"{NAME} is already installed; use --replace to replace it")])
    assert curl.calls() == []


def test_check_on_an_installed_name_is_refused_too(catalog, curl, installed, refused):
    catalog.publish()
    catalog.cache()
    installed(NAME)
    curl.reset()

    refused(
        "--check", NAME, lines=[msg(f"{NAME} is already installed; use --replace to replace it")]
    )
    assert curl.calls() == []


def test_an_orphan_map_fails_before_downloading(catalog, curl, write_map, refused):
    catalog.publish()
    catalog.cache()
    write_map(NAME, {NAME: {"path": f"vendor/{NAME}/x", "short_help": "x"}})

    refused(
        NAME,
        lines=[
            msg(
                f"{NAME} has an orphan map; use --replace to replace it, "
                f"or tingle module remove {NAME}"
            )
        ],
    )
    assert curl.calls() == []


# --- an interrupted replacement without --replace (#488) -------------------------------------

ALREADY_INSTALLED = msg(f"{NAME} is already installed; use --replace to replace it")
RECOVERED = f"Would recover {NAME} from an interrupted replacement\n"


@pytest.fixture
def published(catalog):
    """Publish the module and cache the catalog, so a download would be possible."""
    catalog.publish()
    catalog.cache()
    return catalog


def test_a_lone_old_folder_is_rolled_back_then_refused(
    tingle_env, root, published, curl, install, run_tingle, non_root
):
    """Map and ``.tingle-old``: rolled back, "already installed", nothing downloaded."""
    make_old_state(root, folder_exists=False)

    result = install(NAME)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [ALREADY_INSTALLED]
    assert curl.calls() == []
    assert (root / "vendor" / NAME).is_dir()
    assert leftovers(root) == []
    assert not (root / LOCK).exists()
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert run_tingle(["hello"]).stdout == "old\n"


def test_check_reports_the_roll_back_and_writes_nothing(
    tingle_env, root, published, curl, install, non_root
):
    make_old_state(root, folder_exists=False)
    before = tree_state(root)

    result = install("--check", NAME)

    assert result.code == 1
    assert result.stdout == RECOVERED
    assert result.stderr.splitlines() == [ALREADY_INSTALLED]
    assert curl.calls() == []
    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_a_lone_old_folder_without_a_map_is_rolled_back_then_refused(
    tingle_env, root, published, curl, install, non_root
):
    make_old_state(root, folder_exists=False, map_exists=False)

    result = install(NAME)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        msg(
            f"{NAME} has an orphan folder vendor/{NAME}/; use --replace to replace it, "
            f"or tingle module remove {NAME}"
        )
    ]
    assert curl.calls() == []
    assert (root / "vendor" / NAME).is_dir()
    assert leftovers(root) == []
    assert not (root / LOCK).exists()


def test_a_live_lock_refuses_the_recovery(tingle_env, root, published, curl, install, non_root):
    make_old_state(root, folder_exists=False)
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")
    before = tree_state(root)

    result = install(NAME)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        msg(
            f"another tingle operation is in progress (pid {os.getpid()} holds {lock}); "
            "nothing was changed"
        ),
        f"if no tingle operation is running, remove {lock} by hand",
    ]
    assert curl.calls() == []
    assert tree_state(root) == before


def test_a_symlinked_old_folder_is_refused(tingle_env, root, published, curl, install, non_root):
    old = make_old_state(root, folder_exists=False)
    target = tingle_env.outside / "target"
    old.rename(target)
    old.symlink_to(target)
    before = tree_state(root)
    outside = tree_state(tingle_env.outside)

    result = install(NAME)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        msg(f"vendor/.{NAME}.tingle-old is a symlink or not a folder; remove it by hand and retry")
    ]
    assert curl.calls() == []
    assert tree_state(root) == before
    assert tree_state(tingle_env.outside) == outside
    assert old.is_symlink()
    assert old.resolve() == target.resolve()
    assert not (root / LOCK).exists()


def test_a_failed_roll_back_keeps_the_old_folder(
    tingle_env, root, published, curl, install, tool_rules, non_root
):
    old = make_old_state(root, folder_exists=False)
    tool_rules("mv", fakes.fail_on(f"-- */vendor/.{NAME}.tingle-old */vendor/{NAME}"))

    result = install(NAME)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        msg(
            f"could not restore vendor/.{NAME}.tingle-old to vendor/{NAME}; "
            "fix the permissions of vendor/ and retry"
        )
    ]
    assert curl.calls() == []
    assert old.is_dir()
    assert not (root / "vendor" / NAME).exists()
    assert not (root / LOCK).exists()


def test_replace_recovers_then_replaces(tingle_env, root, published, curl, installed, non_root):
    make_old_state(root, folder_exists=False)

    result = installed("--replace", NAME)

    assert result.stdout == f"Replaced {NAME} - \u2192 1.0.0 from default (commands: {NAME})\n"
    assert leftovers(root) == []
    assert is_installed(root)


def test_replace_check_reports_the_recovery_once(tingle_env, root, published, curl, install, non_root):
    make_old_state(root, folder_exists=False)
    before = tree_state(root)

    result = install("--replace", "--check", NAME)

    assert result.code == 0, result.stderr
    assert result.stdout.splitlines().count(RECOVERED.rstrip("\n")) == 1
    assert tree_state(root) == before


# --- download and hash -----------------------------------------------------------------------


@pytest.mark.parametrize(("status", "shown"), [(22, 22), (28, 28), (6, 6)])
def test_a_failed_download_is_refused(catalog, curl, refused, status, shown):
    url, _ = catalog.publish()
    catalog.cache()
    curl.fail(url, status)

    refused(
        NAME,
        lines=[
            f"curl: ({status}) fake failure for {url}",
            msg(
                f"{NAME}: could not download {url} (curl exit {shown}); "
                "run tingle module refresh if the catalog is stale"
            ),
        ],
    )


def test_a_sha256_mismatch_is_refused(catalog, curl, refused):
    url, _ = catalog.publish(sha256=wrong_hash("0" * 64))
    catalog.cache()

    refused(NAME, lines=[msg(f"{NAME}: {STALE}")])
    assert curl.urls() == [url]


def test_a_mismatch_is_reported_before_the_entries_are_listed(
    tingle_env, catalog, unzip_spy, refused
):
    """A zip that would also fail the entry check gets the hash error; unzip never runs."""
    outside = tingle_env.outside / "pwned"
    catalog.publish(
        entries=[File("commands.json", b"{}"), File(str(outside), b"x")], sha256="ab" * 32
    )
    catalog.cache()

    refused(NAME, lines=[msg(f"{NAME}: {STALE}")])
    assert unzip_spy() == []


def test_the_hash_is_compared_whole(catalog, curl, refused):
    """A hash sharing a long prefix with the real one is still a mismatch."""
    _, digest = catalog.publish()
    near = digest[:63] + ("0" if digest[63] != "0" else "1")
    catalog.publish(sha256=near)
    catalog.cache()

    refused(NAME, lines=[msg(f"{NAME}: {STALE}")])


def test_installed_modes_drop_the_write_bits_of_the_umask(
    tingle_env, root, catalog, make_source, installed
):
    """A zip shipping ``0666`` and ``0777`` files installs as ``0644`` and ``0755`` under ``022``."""
    tree = make_source(NAME, location=tingle_env.tmp / "modes")
    entry_point = tree.entrypoint(NAME).relative_to(tree.path).as_posix()
    entries = [
        File(item.name, item.data, 0o777 if item.name == entry_point else item.mode)
        for item in tree_entries(tree.path)
    ]
    catalog.publish(entries=[*entries, File("data.txt", b"data\n", 0o666)])
    catalog.cache()

    previous = os.umask(0o022)
    try:
        installed(NAME)
    finally:
        os.umask(previous)

    folder = root / "vendor" / NAME
    assert stat.S_IMODE((folder / "data.txt").stat().st_mode) == 0o644
    assert stat.S_IMODE((folder / entry_point).stat().st_mode) == 0o755


def test_an_uppercase_catalog_hash_matches(root, catalog, installed):
    _, digest = catalog.publish()
    catalog.publish(sha256=digest.upper())
    catalog.cache()

    installed(NAME)

    assert record(root)["zip_sha256"] == digest


def test_a_download_that_is_not_a_zip_is_refused(catalog, curl, refused):
    url = zip_url("default", NAME, "1.0.0")
    data = b"not a zip"
    curl.serve(url, data)
    catalog.indexes["default"] = [entry(NAME, url, hashlib.sha256(data).hexdigest())]
    catalog.cache()

    refused(
        NAME, lines=[msg(f"{NAME}: the download is not a valid zip; the source's zip is malformed")]
    )


# --- zip entries ----------------------------------------------------------------------------


def escape_entries(outside):
    """The malicious entries: every escape target is inside ``outside/``."""
    relative = "../" * 40 + str(outside / "pwned").lstrip("/")
    return {
        "dot-dot": File(relative, b"x"),
        "dot-dot-inside": File(f"sub/../../{outside.name}/pwned", b"x"),
        "absolute": File(str(outside / "pwned"), b"x"),
        "symlink": Symlink("link", str(outside)),
        "symlink-in-folder": Symlink("bin/link", str(outside / "pwned")),
    }


@pytest.mark.parametrize(
    "kind", ["dot-dot", "dot-dot-inside", "absolute", "symlink", "symlink-in-folder"]
)
def test_an_unsafe_entry_is_refused_before_unpacking(
    tingle_env, catalog, unzip_spy, refused, make_source, kind
):
    malicious = escape_entries(tingle_env.outside)[kind]
    tree = make_source(NAME, location=tingle_env.tmp / "clean")
    catalog.publish(entries=[*tree_entries(tree.path), malicious])
    catalog.cache()

    refused(NAME, lines=[msg(f"{NAME}: {UNSAFE}")])
    assert list(tingle_env.outside.iterdir()) == []
    assert unzip_spy()
    assert all(call[0].startswith("-Z") for call in unzip_spy())


# --- the zip root rule ------------------------------------------------------------------------


def test_the_zip_root_is_the_tree(root, catalog, installed):
    catalog.publish()
    catalog.cache()

    installed(NAME)

    assert sorted(path.name for path in (root / "vendor" / NAME).iterdir()) == [
        RECORD_NAME,
        "commands.json",
        NAME,
        "module.json",
    ]


def test_a_single_top_level_folder_is_the_tree(root, catalog, installed):
    """A GitHub archive (``repo-<sha>/``): the folder's own name plays no part."""
    catalog.publish(prefix="tingle-hello-0123abc/")
    catalog.cache()

    installed(NAME)

    assert sorted(path.name for path in (root / "vendor" / NAME).iterdir()) == [
        RECORD_NAME,
        "commands.json",
        NAME,
        "module.json",
    ]


def test_the_root_wins_over_a_single_folder(tingle_env, root, catalog, make_source, installed):
    inner = make_source(NAME, location=tingle_env.tmp / "inner")
    catalog.publish(extra=tree_entries(inner.path, "inner/"))
    catalog.cache()

    installed(NAME)

    assert (root / "vendor" / NAME / "commands.json").is_file()
    assert (root / "vendor" / NAME / "inner" / "commands.json").is_file()


@pytest.mark.parametrize(
    ("prefix", "extra"),
    [
        pytest.param("hello/", [Folder("other/"), File("other/readme", b"x")], id="two-folders"),
        pytest.param("hello/", [File("__MACOSX/._commands.json", b"x")], id="macosx"),
        pytest.param("hello/", [File("README", b"x")], id="folder-and-a-file"),
        pytest.param("a/b/", [], id="nested-two-deep"),
    ],
)
def test_the_zip_root_rule_refuses(catalog, refused, prefix, extra):
    catalog.publish(prefix=prefix, extra=extra)
    catalog.cache()

    refused(NAME, lines=[msg(f"{NAME}: {ZIP_ROOT}")])


def test_a_single_file_at_the_top_is_refused(catalog, refused):
    catalog.publish(entries=[File("commands.json.txt", b"{}")])
    catalog.cache()

    refused(NAME, lines=[msg(f"{NAME}: {ZIP_ROOT}")])


def test_a_name_mismatch_is_refused(catalog, refused):
    """The catalog says ``hello``, ``module.json`` says ``other``: nothing is written."""
    catalog.publish(module_name="other")
    catalog.cache()

    refused(
        NAME,
        lines=[
            msg(
                f"{NAME}: the downloaded module is named 'other' in its module.json; "
                "the source's entry is inconsistent, nothing was installed"
            )
        ],
    )


def test_a_tree_with_no_valid_module_is_refused_by_the_guard_chain(catalog, refused):
    catalog.publish(
        entries=[File("commands.json", b"[]"), File("module.json", b'{"name": "hello"}')]
    )
    catalog.cache()

    refused(
        NAME,
        lines=[msg("commands.json: not a valid command map; fix commands.json in the module")],
    )


# --- the record, the origin and the notice ----------------------------------------------------


@pytest.mark.parametrize("source", ["default", "team"])
def test_the_record_holds_the_origin_version_and_zip_hash(root, catalog, installed, source):
    """No trust notice: the default source, or a source the user already added."""
    catalog.source("team")
    _, digest = catalog.publish(source=source, version="1.2.3-rc.1")
    catalog.cache()

    result = installed(NAME)

    assert result.stdout == installed_line(version="1.2.3-rc.1", origin=source)
    assert result.stderr == ""
    data = record(root)
    assert (data["source"], data["version"], data["zip_sha256"]) == (source, "1.2.3-rc.1", digest)
    assert {item["path"] for item in data["files"]} == {
        "commands.json",
        "module.json",
        f"{NAME}/main.sh",
    }


def test_later_installs_from_an_added_source_print_no_notice(root, catalog, installed):
    catalog.source("team")
    catalog.publish(source="team")
    catalog.publish(name="other", source="team")
    catalog.cache()

    first = installed(NAME)
    second = installed("team/other")

    assert (first.stderr, second.stderr) == ("", "")


def test_replace_over_a_path_install(tingle_env, root, catalog, installed, make_source, run_tingle):
    source = make_source(NAME)
    result = run_tingle(["module", "install", "--path", str(source.path)])
    assert result.code == 0, result.stderr
    assert record(root)["source"] == "path"
    _, digest = catalog.publish(version="2.0.0")
    catalog.cache()

    result = installed("--replace", NAME)

    assert result.stdout.startswith(f"Replaced {NAME} ")
    assert result.stdout.endswith(f" → 2.0.0 from default (commands: {NAME})\n")
    assert result.stderr == ""
    data = record(root)
    assert (data["source"], data["version"], data["zip_sha256"]) == ("default", "2.0.0", digest)


# --- --check ---------------------------------------------------------------------------------


def test_check_with_no_catalog_never_refreshes(catalog, curl, refused):
    catalog.publish()

    refused(
        "--check",
        NAME,
        lines=[
            msg(f"{NAME}: there is no local catalog yet; run tingle module refresh to fetch it")
        ],
    )
    assert curl.calls() == []


def test_check_with_a_catalog_writes_nothing(tingle_env, root, catalog, curl, install):
    url, _ = catalog.publish()
    catalog.cache()
    before = tree_state(root)

    result = install("--check", NAME)

    assert (result.code, result.stderr) == (0, "")
    assert result.stdout == f"Would install {NAME} 1.0.0 from default (commands: {NAME})\n"
    assert tree_state(root) == before
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert curl.urls() == [url]
    assert install(NAME).code == 0


def test_check_reports_the_real_runs_refusal(tingle_env, root, catalog, install):
    catalog.publish(sha256="ab" * 32)
    catalog.cache()

    dry = install("--check", NAME)
    real = install(NAME)

    assert (dry.code, dry.stderr) == (real.code, real.stderr) == (1, msg(f"{NAME}: {STALE}") + "\n")
    assert list(tingle_env.tmpdir.iterdir()) == []


# --- the work folder and the lock ---------------------------------------------------------------


@pytest.mark.parametrize("signal", ["INT", "TERM"])
def test_the_work_folder_is_removed_after_a_signal(tingle_env, root, catalog, run_tingle, signal):
    """A signal during the download: the fetch trap removes the work folder."""
    url, _ = catalog.publish()
    catalog.cache()
    FakeCurl(tingle_env, rules=[fakes.Rule(f"* {url}", kill_parent=True, signal=signal)])
    before = tree_state(root)

    result = run_tingle(["module", "install", NAME])

    assert result.code == 1
    assert result.stdout == ""
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert tree_state(root) == before


def test_the_lock_is_not_held_during_the_fetch(catalog, curl, installed):
    catalog.publish()
    catalog.cache()

    installed(NAME)

    assert curl.urls()
    assert curl.lock_seen == []


def test_a_held_lock_does_not_block_the_download(tingle_env, root, catalog, curl, install):
    """The install is refused as busy only once it tries to take the lock."""
    url, _ = catalog.publish()
    catalog.cache()
    lock = root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")

    result = install(NAME)

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr.splitlines() == [
        msg(
            f"another tingle operation is in progress (pid {os.getpid()} holds {lock}); "
            "nothing was changed"
        ),
        f"if no tingle operation is running, remove {lock} by hand",
    ]
    assert curl.urls() == [url]
    assert list(tingle_env.tmpdir.iterdir()) == []
    assert not (root / "vendor").exists()


def test_the_work_folder_is_outside_the_install_root(tingle_env, catalog, curl, installed):
    catalog.publish()
    catalog.cache()

    installed(NAME)

    (call,) = curl.calls()
    work = call[call.index("-o") + 1]
    assert not work.startswith(str(tingle_env.root))


def test_an_unwritable_tmpdir_is_refused(tingle_env, catalog, curl, refused, non_root):
    catalog.publish()
    catalog.cache()
    tingle_env.tmpdir.chmod(0o500)
    try:
        refused(NAME, lines=[msg("could not create a temporary folder; nothing was changed")])
    finally:
        tingle_env.tmpdir.chmod(0o755)
    assert curl.calls() == []


def test_a_missing_tool_is_refused(tingle_env, catalog, curl, refused):
    catalog.publish()
    catalog.cache()

    refused(
        NAME,
        lines=[msg("unzip is required; install it and retry")],
        env={"PATH": path_without(tingle_env, "unzip")},
    )
    assert curl.calls() == []


# --- real TLS ------------------------------------------------------------------------------------


@pytest.fixture(scope="session")
def certificate(tmp_path_factory):
    return make_certificate(tmp_path_factory.mktemp("tls"))


@pytest.fixture
def tls(tingle_env, allow_command, certificate):
    allow_command("curl")
    with TlsServer(certificate) as server:
        yield server


def tls_publish(layout, tls, zip_path="/zips/hello-1.0.0.zip", served=None):
    """Serve a module zip and an index listing it; write the ``team`` source."""
    build = layout.tmp / "tls-build"
    tree = make_source(build / "tree", NAME)
    destination = zip_tree(tree.path, build / "module.zip")
    tls.serve("/zips/hello-1.0.0.zip", destination.read_bytes())
    data = index(entry(NAME, tls.url(zip_path), sha256_of(destination)))
    tls.serve("/index.json", json.dumps(data).encode())
    write_source(layout.root, "team", tls.url("/index.json"))
    return sha256_of(destination)


def test_real_tls_install_by_name(tingle_env, root, tls, certificate, installed):
    digest = tls_publish(tingle_env, tls)

    result = installed(f"team/{NAME}", env={"CURL_CA_BUNDLE": str(certificate.cert)})

    assert result.stdout == installed_line(origin="team")
    assert tls.requests == ["/index.json", "/zips/hello-1.0.0.zip"]
    assert record(root)["zip_sha256"] == digest


def test_real_tls_refuses_a_zip_redirect_to_http(tingle_env, root, tls, certificate, install):
    tls_publish(tingle_env, tls, zip_path="/zips/moved.zip")
    tls.serve("/zips/moved.zip", Redirect(f"http://127.0.0.1:{tls.port}/zips/hello-1.0.0.zip"))
    env = {"CURL_CA_BUNDLE": str(certificate.cert)}

    result = install(f"team/{NAME}", env=env)

    assert result.code == 1
    assert result.stderr.splitlines()[-1].startswith(msg(f"{NAME}: could not download "))
    assert tls.requests == ["/index.json", "/zips/moved.zip"]
    assert not (root / "vendor").exists()
    assert list(tingle_env.tmpdir.iterdir()) == []


def test_real_tls_never_needs_the_notice(tingle_env, tls, certificate, installed):
    tls_publish(tingle_env, tls)

    result = installed(NAME, env={"CURL_CA_BUNDLE": str(certificate.cert)})

    assert notice("team") not in result.stderr
    assert "Refreshed team (1 module)" in result.stderr.splitlines()
