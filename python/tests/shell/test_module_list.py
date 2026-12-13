"""``tingle module list`` (module.md "tingle module list"; ``shell/module/list.sh``).

- One block per module (header, aligned commands, then its ``!``/``→``
  findings), sorted with ``LC_ALL=C``; ``no modules installed`` first when no
  block is printed; ``Other findings:`` only when it has entries.
- Every finding of the module.md table, each with its remedy, including a
  version republished in the origin source's cached index with another zip hash.
- Skipped maps reuse the loader's reason byte for byte; the remedy table is
  keyed by every reason prefix the loader emits.
- ``list`` reads the local catalog only for a module with a source origin and a
  recorded zip hash. It never fetches, refreshes, locks or writes.
"""

import json
import os
import re
import shutil

import pytest

from tests.shell.support.catalog import entry, write_catalog, write_source
from tests.shell.support.install import CONTROL_RE, LOCK
from tests.shell.support.modules import (
    RECORD_NAME,
    integrity_record,
    set_version,
    tree_state,
    write_record,
)

EMPTY = "no modules installed"
UNMANAGED = "tingle cannot manage this name; remove it by hand"
REPLACE_PATH = "tingle module install --replace --force --path <dir>"
ZIP = "ab" * 32
OTHER_SHA = "ef" * 32


def finding(text, remedy, indent="  "):
    """Return the two lines of a finding: ``! <text>`` and its ``→ <remedy>``."""
    return [f"{indent}! {text}", f"{indent}  → {remedy}"]


def other(*lines):
    """Return the ``Other findings:`` section, preceded by its blank line."""
    return ["", "Other findings:", *lines]


def index_changed(sha=OTHER_SHA, name="foo", version="1.0.0", source="default"):
    """Return the finding of a ``version`` that ``source`` now lists with ``sha``."""
    return finding(
        f"index changed for installed version {version}: {source} lists sha256 {sha}",
        f"check with the source, then tingle module install --replace --force {name}",
    )


def catalog_entry(name="foo", sha=OTHER_SHA, version="1.0.0"):
    """Return the index entry of ``name``."""
    return entry(name, f"https://catalog.test/{name}.zip", sha, version)


def cache_warning(reason, source="default"):
    """Return the stderr line of an ignored cached index."""
    return (
        f"tingle module: warning: ignoring the cached index of source '{source}' "
        f"({reason}); run 'tingle module refresh {source}'\n"
    )


@pytest.fixture
def listing(tingle_env, run_tingle, calls):
    """Return ``listing(env=None) -> list[str]``: run ``tingle module list`` and check it.

    Exit 0, nothing written under the root or outside it, no lock, nothing
    left in ``TMPDIR``, no ``curl`` call, and no control character on stdout. Returns the stdout
    lines; the ``Result`` is kept as ``listing.result``.
    """

    def _listing(env=None):
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)

        result = run_tingle(["module", "list"], env=env)

        assert result.code == 0, result.stderr
        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert not (tingle_env.root / LOCK).exists() or (tingle_env.root / LOCK) in held
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not CONTROL_RE.search(result.stdout)
        assert calls("curl") == []
        _listing.result = result
        return result.stdout.splitlines()

    held = []
    _listing.held = held
    return _listing


@pytest.fixture
def module(make_module):
    """Return ``module(name, commands=None, source="path", version=None, ...)``.

    A module with a matching integrity record (origin ``path`` by default,
    ``zip_sha256`` null unless given). Other options go to ``make_module``.
    """

    def _module(name, commands=None, source="path", version=None, zip_sha256=None, **options):
        made = make_module(name, commands, **options)
        write_record(made.folder, source=source, version=version, zip_sha256=zip_sha256)
        return made

    return _module


def vendor(tingle_env, *parts):
    return tingle_env.root.joinpath("vendor", *parts)


def maps(tingle_env, *parts):
    return tingle_env.root.joinpath("commands", "vendor", *parts)


# --- Empty registry -----------------------------------------------------------------


def test_empty_registry(listing, tingle_env):
    """No ``commands/vendor/`` and no ``vendor/``: the message alone, exit 0."""
    assert listing() == [EMPTY]
    assert listing.result.stderr == ""


def test_empty_folders_are_the_same_as_absent(listing, tingle_env):
    maps(tingle_env).mkdir(parents=True)
    vendor(tingle_env).mkdir()

    assert listing() == [EMPTY]


def test_empty_registry_with_findings(listing, tingle_env, make_module):
    """No block: the message, a blank line, then ``Other findings:`` by path."""
    vendor(tingle_env, "lone").mkdir(parents=True)
    shutil.rmtree(make_module("orph", ["orph-a", "orph-b"]).folder)
    vendor(tingle_env, ".zed.tingle-new").mkdir()

    assert listing() == [
        EMPTY,
        *other(
            "  ! orphan map: commands/vendor/orph.json",
            "    orph-a  orph-a from orph",
            "    orph-b  orph-b from orph",
            "    → tingle module remove orph, or tingle module install --replace --path <dir>",
            *finding(
                "interrupted install: vendor/.zed.tingle-new/",
                "tingle module remove zed cleans it up",
            ),
            *finding(
                "orphan folder: vendor/lone/", "tingle module remove lone, or " + REPLACE_PATH
            ),
        ),
    ]


# --- Module blocks ---------------------------------------------------------------------


def test_one_module_with_two_commands(listing, module):
    """The header, then the commands sorted by name with aligned help."""
    module("foo", {"foo-run": {"short_help": "Run."}, "foo-l": {"short_help": "Lint."}})

    assert listing() == ["foo  (path)", "  foo-l    Lint.", "  foo-run  Run."]
    assert listing.result.stderr == ""


def test_modules_are_sorted_and_separated_by_a_blank_line(listing, module):
    for name in ("zeta", "alpha", "mid-1", "mid"):
        module(name)

    assert listing() == [
        "alpha  (path)",
        "  alpha  alpha from alpha",
        "",
        "mid  (path)",
        "  mid    mid from mid",
        "",
        "mid-1  (path)",
        "  mid-1  mid-1 from mid-1",
        "",
        "zeta  (path)",
        "  zeta   zeta from zeta",
    ]


def test_commands_sort_in_byte_order(listing, module):
    module("m", ["m-b", "m_a", "m-a", "m1"])

    lines = listing()

    assert [line.split()[0] for line in lines[1:]] == ["m-a", "m-b", "m1", "m_a"]


def test_an_installed_module_shows_its_path_origin(listing, make_source, installed):
    installed(make_source("hello", module_json={"name": "hello", "version": "3.0.0"}))

    assert listing() == ["hello  (path)", "  hello  hello from hello"]


@pytest.mark.parametrize("source", ["default", "main", "my-source"])
def test_recorded_source_and_version_are_shown(listing, module, source):
    module("foo", source=source, version="1.2.0")

    assert listing()[0] == f"foo  1.2.0  ({source})"


def test_module_json_metadata_is_never_shown(listing, module):
    """No ``description``, no declared ``version``, no self-declared ``source``."""
    module(
        "foo",
        source="main",
        version="1.0.0",
        module_json={
            "name": "other",
            "version": "9.9.9",
            "description": "Secret \x1b[31mtext",
            "source": "default",
            "extra": [1, 2],
        },
    )

    lines = listing()

    assert lines == ["foo  1.0.0  (main)", "  foo  foo from foo"]
    assert "Secret" not in listing.result.stdout


def test_path_install_shows_no_version_even_with_a_declared_one(listing, module):
    module("foo", module_json={"name": "foo", "version": "2.0.0"})

    assert listing()[0] == "foo  (path)"


def test_list_never_rehashes(listing, module):
    made = module("foo")
    before = listing()
    made.entrypoint("foo").write_text("#!/bin/sh\necho changed\n")

    assert listing() == before


def test_findings_go_to_stdout_and_stderr_has_only_loader_warnings(
    listing, tingle_env, module, write_map
):
    module("foo", missing=("foo",))
    write_map("broken", "{")

    lines = listing()

    assert "  ! missing file: vendor/foo/foo/main.sh" in lines
    assert listing.result.stderr == (
        f"Warning: skipping command map '{maps(tingle_env, 'broken.json')}': "
        "not a valid command map.\n"
    )


# --- Orphans and missing files -------------------------------------------------------------


def test_orphan_folder(listing, tingle_env, module):
    made = module("foo", source="default", version="1.0.0")
    made.map.unlink()

    assert listing() == [
        EMPTY,
        *other(
            *finding(
                "orphan folder: vendor/foo/",
                "tingle module remove foo, or tingle module install --replace foo",
            )
        ),
    ]


def test_orphan_folder_without_a_record_needs_force(listing, tingle_env):
    vendor(tingle_env, "foo").mkdir(parents=True)

    assert listing()[3:] == finding(
        "orphan folder: vendor/foo/", "tingle module remove foo, or " + REPLACE_PATH
    )


def test_orphan_map_lists_its_commands(listing, tingle_env, module):
    shutil.rmtree(module("foo", ["foo-a", "foo-bb"]).folder)

    assert listing() == [
        EMPTY,
        *other(
            "  ! orphan map: commands/vendor/foo.json",
            "    foo-a   foo-a from foo",
            "    foo-bb  foo-bb from foo",
            "    → tingle module remove foo, or tingle module install --replace --path <dir>",
        ),
    ]


@pytest.mark.parametrize("state", ["missing", "not-executable", "folder"])
def test_missing_file(listing, module, state):
    made = module("foo", ["foo", "foo-ok"], source="main", version="1.0.0")
    entry = made.entrypoint("foo")
    if state == "missing":
        entry.unlink()
    elif state == "not-executable":
        entry.chmod(0o644)
    else:
        entry.unlink()
        entry.mkdir()

    assert listing() == [
        "foo  1.0.0  (main)",
        "  foo     foo from foo",
        "  foo-ok  foo-ok from foo",
        *finding(
            "missing file: vendor/foo/foo/main.sh", "tingle module install --replace --force foo"
        ),
    ]


def test_missing_file_of_a_path_module_names_the_path_form(listing, module):
    module("bar", missing=("bar",))

    assert listing()[2:] == finding("missing file: vendor/bar/bar/main.sh", REPLACE_PATH)


# --- Interrupted installs and replacements ------------------------------------------------------


def test_interrupted_replacement_with_the_old_map(listing, tingle_env, module):
    made = module("foo")
    made.folder.rename(vendor(tingle_env, ".foo.tingle-old"))

    assert listing() == [
        EMPTY,
        *other(
            *finding(
                "interrupted replacement: vendor/.foo.tingle-old/",
                "tingle module install --replace --path <dir>, or tingle module remove foo",
            )
        ),
    ]


def test_interrupted_replacement_of_a_source_module(listing, tingle_env, module):
    made = module("foo", source="main", version="1.0.0")
    made.folder.rename(vendor(tingle_env, ".foo.tingle-old"))

    assert listing()[3:] == finding(
        "interrupted replacement: vendor/.foo.tingle-old/",
        "tingle module install --replace foo, or tingle module remove foo",
    )


def test_interrupted_replacement_with_neither_map_nor_folder(listing, tingle_env):
    vendor(tingle_env, ".foo.tingle-old").mkdir(parents=True)

    assert listing() == [
        EMPTY,
        *other(
            *finding(
                "interrupted replacement: vendor/.foo.tingle-old/",
                "tingle module install --replace --path <dir>, or tingle module remove foo",
            )
        ),
    ]


LEFTOVERS = [
    pytest.param(("vendor", ".foo.tingle-new"), "vendor/.foo.tingle-new/", id="new"),
    pytest.param(("vendor", ".foo.tingle-trash"), "vendor/.foo.tingle-trash/", id="trash"),
    pytest.param(
        ("commands", "vendor", ".foo.json.tingle-new"),
        "commands/vendor/.foo.json.tingle-new",
        id="staged-map",
    ),
]


def _leftover(root, parts):
    path = root.joinpath(*parts)
    path.parent.mkdir(parents=True, exist_ok=True)
    if parts[0] == "vendor":
        path.mkdir()
    else:
        path.write_text("{}\n")
    return path


@pytest.mark.parametrize(("parts", "shown"), LEFTOVERS)
def test_lone_leftover_is_an_interrupted_install(listing, tingle_env, parts, shown):
    _leftover(tingle_env.root, parts)

    assert listing() == [
        EMPTY,
        *other(*finding(f"interrupted install: {shown}", "tingle module remove foo cleans it up")),
    ]


@pytest.mark.parametrize(
    ("parts", "shown"),
    [*LEFTOVERS, pytest.param(("vendor", ".foo.tingle-old"), "vendor/.foo.tingle-old/", id="old")],
)
def test_leftover_next_to_an_installed_module_is_in_its_block(
    listing, tingle_env, module, parts, shown
):
    module("foo")
    _leftover(tingle_env.root, parts)

    assert listing() == [
        "foo  (path)",
        "  foo  foo from foo",
        *finding(f"interrupted install: {shown}", "tingle module remove foo cleans it up"),
    ]


def test_list_runs_while_a_live_lock_is_held(listing, tingle_env, module):
    module("foo")
    lock = tingle_env.root / LOCK
    lock.mkdir()
    (lock / "pid").write_text(f"{os.getpid()}\n")
    listing.held.append(lock)

    assert listing() == ["foo  (path)", "  foo  foo from foo"]


def test_list_never_creates_the_lock(listing, tingle_env, module):
    module("foo")
    listing()

    assert not (tingle_env.root / LOCK).exists()


# --- Unmanaged entries ------------------------------------------------------------------------


def test_unmanaged_map_and_folder(listing, tingle_env, write_map, module):
    module("foo")
    write_map("My_Mod", {"x": {"path": "vendor/My_Mod/x"}})
    vendor(tingle_env, "Bad_Dir").mkdir()
    vendor(tingle_env, ".Bad.tingle-new").mkdir()
    vendor(tingle_env, ".foo.tingle-gone").mkdir()

    assert listing() == [
        "foo  (path)",
        "  foo  foo from foo",
        *other(
            *finding("unmanaged entry: commands/vendor/My_Mod.json", UNMANAGED),
            *finding("unmanaged entry: vendor/.Bad.tingle-new/", UNMANAGED),
            *finding("unmanaged entry: vendor/.foo.tingle-gone/", UNMANAGED),
            *finding("unmanaged entry: vendor/Bad_Dir/", UNMANAGED),
        ),
    ]


def test_unmanaged_names_are_sanitized(listing, tingle_env, write_map):
    write_map("a\x1bb", {"x": {"path": "vendor/x/x"}})
    vendor(tingle_env, "c\x85d").mkdir(parents=True)

    assert listing() == [
        EMPTY,
        *other(
            *finding("unmanaged entry: commands/vendor/a?b.json", UNMANAGED),
            *finding("unmanaged entry: vendor/c?d/", UNMANAGED),
        ),
    ]


def test_ds_store_and_other_files_are_ignored(listing, tingle_env, module):
    module("foo")
    for path in (
        vendor(tingle_env, ".DS_Store"),
        vendor(tingle_env, "Notes.txt"),
        vendor(tingle_env, "bar"),
        vendor(tingle_env, ".foo.tingle-new"),
        maps(tingle_env, ".DS_Store"),
        maps(tingle_env, "README"),
        maps(tingle_env, ".Bad.json.tingle-new"),
    ):
        path.write_text("x\n")

    assert listing() == ["foo  (path)", "  foo  foo from foo"]


# --- Symlinks ---------------------------------------------------------------------------------------


def test_symlinked_folder_is_flagged_and_not_followed(listing, tingle_env, module):
    target = tingle_env.outside / "work"
    made = module("foo", source="default", version="1.0.0")
    made.folder.rename(target)
    made.folder.symlink_to(target)
    sentinel = target / "sentinel"
    sentinel.write_text("keep\n")

    assert listing() == [
        "foo  (unknown)",
        "  foo  foo from foo",
        *finding(
            "symlink: vendor/foo (not followed)",
            "tingle module remove foo unlinks it; the target is not touched",
        ),
    ]
    assert sentinel.read_text() == "keep\n"


def test_link_to_another_module_leaves_that_module_alone(listing, tingle_env, module):
    module("a", source="main", version="1.0.0")
    made = module("b")
    shutil.rmtree(made.folder)
    made.folder.symlink_to("a")

    assert listing() == [
        "a  1.0.0  (main)",
        "  a  a from a",
        "",
        "b  (unknown)",
        "  b  b from b",
        *finding(
            "symlink: vendor/b (not followed)",
            "tingle module remove b unlinks it; the target is not touched",
        ),
    ]


def test_dangling_folder_link_without_a_map(listing, tingle_env):
    vendor(tingle_env).mkdir()
    vendor(tingle_env, "foo").symlink_to("/nonexistent/foo")

    assert listing() == [
        EMPTY,
        *other(
            *finding(
                "symlink: vendor/foo (not followed)",
                "tingle module remove foo unlinks it; the target is not touched",
            )
        ),
    ]


def test_symlinked_map_in_the_block(listing, tingle_env, module):
    made = module("foo")
    real = tingle_env.outside / "foo.json"
    made.map.rename(real)
    made.map.symlink_to(real)

    assert listing() == [
        "foo  (path)",
        "  foo  foo from foo",
        *finding(
            "symlink: commands/vendor/foo.json (not followed)",
            "tingle module remove foo unlinks it; the target is not touched",
        ),
    ]


def test_dangling_map_link(listing, tingle_env):
    maps(tingle_env).mkdir(parents=True)
    maps(tingle_env, "foo.json").symlink_to("/nonexistent.json")

    assert listing() == [
        EMPTY,
        *other(
            *finding(
                "symlink: commands/vendor/foo.json (not followed)",
                "tingle module remove foo unlinks it; the target is not touched",
            )
        ),
    ]


def test_map_link_without_a_folder_is_no_orphan_map(listing, tingle_env, module):
    made = module("foo")
    real = tingle_env.outside / "foo.json"
    made.map.rename(real)
    made.map.symlink_to(real)
    shutil.rmtree(made.folder)

    lines = listing()

    assert "orphan map" not in "\n".join(lines)
    assert lines[3:] == finding(
        "symlink: commands/vendor/foo.json (not followed)",
        "tingle module remove foo unlinks it; the target is not touched",
    )


# --- Integrity record ---------------------------------------------------------------------------------


def test_missing_integrity_record(listing, make_module):
    make_module("foo")

    assert listing() == [
        "foo  (unknown)",
        "  foo  foo from foo",
        *finding(f"missing integrity record: vendor/foo/{RECORD_NAME}", REPLACE_PATH),
    ]


def _record(folder, **changes):
    data = integrity_record(folder, source="main", version="1.0.0")
    data.update(changes)
    return data


CORRUPT = [
    pytest.param(lambda folder: "{", id="not-json"),
    pytest.param(lambda folder: "", id="empty"),
    pytest.param(lambda folder: "[]", id="array"),
    pytest.param(lambda folder: _record(folder, format=2), id="unknown-format"),
    pytest.param(lambda folder: _record(folder, format="1"), id="string-format"),
    pytest.param(lambda folder: _record(folder, files={}), id="files-not-a-list"),
    pytest.param(lambda folder: _record(folder, files=[{"path": "x"}]), id="no-sha"),
    pytest.param(
        lambda folder: _record(folder, files=[{"path": "../x", "sha256": "0"}]), id="dot-dot"
    ),
    pytest.param(
        lambda folder: _record(folder, files=[{"path": "/etc/passwd", "sha256": "0"}]),
        id="absolute",
    ),
    pytest.param(lambda folder: _record(folder, source=None), id="no-source"),
    pytest.param(lambda folder: _record(folder, version=1), id="number-version"),
]


@pytest.mark.parametrize("content", CORRUPT)
def test_corrupt_integrity_record(listing, make_module, content):
    made = make_module("foo")
    data = content(made.folder)
    text = data if isinstance(data, str) else json.dumps(data)
    (made.folder / RECORD_NAME).write_text(text)

    assert listing() == [
        "foo  (unknown)",
        "  foo  foo from foo",
        *finding(f"corrupt integrity record: vendor/foo/{RECORD_NAME}", REPLACE_PATH),
    ]


def test_record_through_a_symlinked_folder_is_corrupt(listing, tingle_env, make_module):
    made = make_module("foo")
    write_record(made.folder, source="main", version="1.0.0")
    real = made.folder / "real"
    real.mkdir()
    (real / "x").write_text("x\n")
    (made.folder / "lnk").symlink_to("real")
    data = integrity_record(made.folder, source="main", version="1.0.0")
    data["files"].append({"path": "lnk/x", "sha256": "0" * 64})
    (made.folder / RECORD_NAME).write_text(json.dumps(data))

    assert listing()[0] == "foo  (unknown)"


def test_symlinked_record_is_corrupt(listing, tingle_env, make_module):
    made = make_module("foo")
    real = tingle_env.outside / "record.json"
    real.write_text(json.dumps(integrity_record(made.folder, source="main", version="1.0.0")))
    (made.folder / RECORD_NAME).symlink_to(real)

    assert listing()[0] == "foo  (unknown)"
    assert f"corrupt integrity record: vendor/foo/{RECORD_NAME}" in listing.result.stdout


# --- The cached index of the origin source ------------------------------------------------------------

FOO_BLOCK = ["foo  1.0.0  (default)", "  foo  foo from foo"]


@pytest.fixture
def from_source(module):
    """Return ``from_source(name="foo", **options)``: version 1.0.0 installed from ``default``."""

    def _from_source(name="foo", **options):
        request = {"source": "default", "version": "1.0.0", "zip_sha256": ZIP, **options}
        return module(name, **request)

    return _from_source


def test_the_same_hash_in_the_index_is_no_finding(listing, tingle_env, from_source):
    from_source()
    write_catalog(tingle_env.root, "default", catalog_entry(sha=ZIP))

    assert listing() == FOO_BLOCK
    assert listing.result.stderr == ""


def test_another_hash_for_the_installed_version_is_a_finding(listing, tingle_env, from_source):
    from_source()
    write_catalog(tingle_env.root, "default", catalog_entry())

    assert listing() == [*FOO_BLOCK, *index_changed()]
    assert listing.result.stderr == ""


def test_the_hashes_are_compared_byte_for_byte(listing, tingle_env, from_source):
    from_source(zip_sha256=ZIP.upper())
    write_catalog(tingle_env.root, "default", catalog_entry(sha=ZIP))

    assert listing() == [*FOO_BLOCK, *index_changed(ZIP)]


def test_a_vendor_source_is_named_in_the_finding(listing, tingle_env, from_source):
    from_source(source="team")
    write_source(tingle_env.root, "default", "https://default.test/index.json")
    write_catalog(tingle_env.root, "team", catalog_entry())

    assert listing() == ["foo  1.0.0  (team)", FOO_BLOCK[1], *index_changed(source="team")]
    assert listing.result.stderr == ""


def test_the_finding_is_before_the_compatibility_findings(listing, tingle_env, from_source):
    set_version(tingle_env.root, "1.0.0")
    from_source(module_json={"name": "foo", "min_tingle_version": "9.0.0"})
    write_catalog(tingle_env.root, "default", catalog_entry())

    assert listing() == [
        *FOO_BLOCK,
        *index_changed(),
        *finding(
            "requires newer tingle: 9.0.0 (installed: 1.0.0)",
            "tingle update, or install an older version of the module",
        ),
    ]


@pytest.mark.parametrize("version", ["1.0.1", "2.0.0", "0.9.0", "1.0.0+1"])
def test_another_version_in_the_index_is_no_finding(listing, tingle_env, from_source, version):
    from_source()
    write_catalog(tingle_env.root, "default", catalog_entry(version=version))

    assert listing() == FOO_BLOCK


def test_no_cached_index_is_no_finding(listing, tingle_env, from_source):
    from_source()
    write_source(tingle_env.root, "default", "https://default.test/index.json")

    assert listing() == FOO_BLOCK
    assert listing.result.stderr == ""


@pytest.mark.parametrize(
    ("data", "reason"),
    [
        pytest.param("{not json", "not valid JSON", id="not-json"),
        pytest.param(
            json.dumps({"format": 1, "modules": [catalog_entry(sha="ef\x1b" * 16)]}),
            "invalid entry 1: sha256",
            id="control-character-in-sha256",
        ),
        pytest.param(
            json.dumps({"format": 1, "modules": [catalog_entry(version="1.0.0\x07")]}),
            "invalid entry 1: version",
            id="control-character-in-version",
        ),
    ],
)
def test_a_corrupt_cached_index_warns_once_and_is_no_finding(
    listing, tingle_env, from_source, data, reason
):
    """Read once for the whole listing: one warning with two source modules."""
    from_source()
    from_source("bar")
    write_catalog(tingle_env.root, "default", catalog_entry())
    (tingle_env.root / "sources" / "cache" / "default.json").write_text(data)

    assert listing() == ["bar  1.0.0  (default)", "  bar  bar from bar", "", *FOO_BLOCK]
    assert listing.result.stderr == cache_warning(reason)


def test_a_removed_origin_source_is_no_finding(listing, tingle_env, from_source):
    """The cache of ``main`` stays, but ``sources/vendor/main.json`` is gone."""
    from_source(source="main")
    write_source(tingle_env.root, "default", "https://default.test/index.json")
    write_catalog(tingle_env.root, "main", catalog_entry())
    (tingle_env.root / "sources" / "vendor" / "main.json").unlink()

    assert listing() == ["foo  1.0.0  (main)", FOO_BLOCK[1]]
    assert listing.result.stderr == ""


@pytest.mark.parametrize("origin", ["path", "unknown"])
def test_a_module_without_a_source_origin_is_no_finding(listing, tingle_env, from_source, origin):
    from_source(source=origin)
    write_catalog(tingle_env.root, "default", catalog_entry())

    assert listing() == [f"foo  1.0.0  ({origin})", FOO_BLOCK[1]]


def test_another_source_with_another_hash_is_no_finding(listing, tingle_env, from_source):
    from_source()
    write_catalog(tingle_env.root, "default", catalog_entry(sha=ZIP))
    write_catalog(tingle_env.root, "team", catalog_entry())

    assert listing() == FOO_BLOCK


def test_only_the_origin_index_is_compared(listing, tingle_env, from_source):
    """The origin does not list the name; another source does, with another hash."""
    from_source()
    write_catalog(tingle_env.root, "default", catalog_entry("bar"))
    write_catalog(tingle_env.root, "team", catalog_entry())

    assert listing() == FOO_BLOCK


@pytest.mark.parametrize(
    "request_options",
    [
        pytest.param({"source": "path"}, id="path"),
        pytest.param({"source": "unknown"}, id="unknown"),
        pytest.param({"zip_sha256": None}, id="null-hash"),
    ],
)
def test_the_sources_are_not_read_without_a_source_origin_and_a_hash(
    listing, tingle_env, from_source, counting_jq, request_options
):
    """No warning without ``sources/default.json``, and no source or cache file is read."""
    from_source(**request_options)
    write_catalog(tingle_env.root, "team", catalog_entry())

    assert len(listing()) == 2
    assert listing.result.stderr == ""
    sources = str(tingle_env.root / "sources")
    assert not any(sources in " ".join(call) for call in counting_jq.calls())


def test_a_source_module_reads_the_cached_index(listing, tingle_env, from_source, counting_jq):
    """The counterpart of the test above: the reads it rules out are logged."""
    from_source()
    write_catalog(tingle_env.root, "default", catalog_entry())

    listing()

    cache = str(tingle_env.root / "sources" / "cache" / "default.json")
    assert any(cache in " ".join(call) for call in counting_jq.calls())


def test_one_jq_per_module_json_and_per_record(listing, module, counting_jq):
    module("foo", module_json={"name": "foo"})
    module("bar", module_json={"name": "bar"})

    listing()

    calls = [" ".join(call) for call in counting_jq.calls()]
    for name in ("foo", "bar"):
        assert sum(call.endswith(f"vendor/{name}/module.json") for call in calls) == 1
        assert sum(call.endswith(f"vendor/{name}/{RECORD_NAME}") for call in calls) == 1


# --- Invalid module.json --------------------------------------------------------------------------------


def _with_json(module, text, **options):
    made = module("foo", **options)
    (made.folder / "module.json").write_text(text)
    return made


@pytest.mark.parametrize(
    ("text", "reason"),
    [
        pytest.param("{", "not valid JSON", id="not-json"),
        pytest.param("", "not valid JSON", id="empty"),
        pytest.param("{} {}", "not valid JSON", id="two-values"),
        pytest.param("[1]", "not an object", id="array"),
        pytest.param('"text"', "not an object", id="string"),
        pytest.param("null", "not an object", id="null"),
        pytest.param('{"version": 1}', "version is not a string", id="version"),
        pytest.param('{"version": null}', "version is not a string", id="null-version"),
        pytest.param('{"description": ["x"]}', "description is not a string", id="description"),
    ],
)
def test_invalid_module_json(listing, module, text, reason):
    _with_json(module, text)

    assert listing() == [
        "foo  (path)",
        "  foo  foo from foo",
        *finding(f"invalid module.json: {reason}", REPLACE_PATH),
    ]


def test_invalid_module_json_value_is_never_echoed(listing, module):
    _with_json(
        module, '{"version": {"x": "SECRET"}, "description": 12345}', source="main", version="1.0.0"
    )

    assert listing()[2:] == [
        *finding(
            "invalid module.json: version is not a string",
            "tingle module install --replace --force foo",
        ),
        *finding(
            "invalid module.json: description is not a string",
            "tingle module install --replace --force foo",
        ),
    ]
    assert "SECRET" not in listing.result.stdout
    assert "12345" not in listing.result.stdout


def test_not_json_gives_no_compatibility_finding(listing, tingle_env, module):
    set_version(tingle_env.root, "1.0.0")
    _with_json(module, '{"min_tingle_version": "9.0.0", ')

    assert listing()[2:] == finding("invalid module.json: not valid JSON", REPLACE_PATH)


def test_wrong_version_type_keeps_the_minimum(listing, tingle_env, module):
    set_version(tingle_env.root, "1.0.0")
    _with_json(module, '{"version": 2, "min_tingle_version": "9.0.0"}')

    assert listing()[2:] == [
        *finding("invalid module.json: version is not a string", REPLACE_PATH),
        *finding(
            "requires newer tingle: 9.0.0 (installed: 1.0.0)",
            "tingle update, or install an older version of the module",
        ),
    ]


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(None, id="no-module-json"),
        pytest.param({"name": "other"}, id="other-name"),
        pytest.param({"name": "foo", "unknown": {"a": 1}, "homepage": 3}, id="unknown-keys"),
        pytest.param({"name": "foo", "version": "0.0.1"}, id="other-version"),
    ],
)
def test_valid_module_json_gives_no_finding(listing, module, data):
    module("foo", version="1.0.0", source="main", module_json=data)

    assert listing() == ["foo  1.0.0  (main)", "  foo  foo from foo"]


# --- Compatibility ---------------------------------------------------------------------------------------


def test_requires_newer_tingle(listing, tingle_env, module):
    set_version(tingle_env.root, "1.2.3")
    module("foo", module_json={"name": "foo", "min_tingle_version": "1.10.0"})

    assert listing() == [
        "foo  (path)",
        "  foo  foo from foo",
        *finding(
            "requires newer tingle: 1.10.0 (installed: 1.2.3)",
            "tingle update, or install an older version of the module",
        ),
    ]


@pytest.mark.parametrize(
    ("installed_version", "minimum"),
    [("1.2.3", "1.2.3"), ("1.2.3", "1.2.2"), ("0.10.0", "0.9.0"), ("10.0.0", "9.99.99")],
    ids=["equal", "lower", "0.10.0-vs-0.9.0", "two-digits"],
)
def test_compatible_minimum_gives_no_finding(
    listing, tingle_env, module, installed_version, minimum
):
    set_version(tingle_env.root, installed_version)
    module("foo", module_json={"name": "foo", "min_tingle_version": minimum})

    assert listing() == ["foo  (path)", "  foo  foo from foo"]


@pytest.mark.parametrize(
    ("value", "shown"),
    [
        (1, "1"),
        (["1.0.0"], '["1.0.0"]'),
        ("v1.0.0", '"v1.0.0"'),
        ("1.0", '"1.0"'),
        (">=1.0.0", '">=1.0.0"'),
        ("1.0.0\x1b[31m", '"1.0.0\\u001b[31m"'),
        ("1\x85.0", '"1?.0"'),
    ],
    ids=["number", "array", "v-prefix", "two-parts", "range", "escape", "c1"],
)
def test_invalid_min_tingle_version(listing, tingle_env, module, value, shown):
    set_version(tingle_env.root, "1.2.3")
    module("foo", module_json={"name": "foo", "min_tingle_version": value})

    assert listing()[2:] == finding(
        f"invalid min_tingle_version: {shown}",
        f"replace the module with a fixed one ({REPLACE_PATH})",
    )


@pytest.mark.parametrize("state", ["unknown", "missing", "corrupt", "no-key"])
def test_no_compatibility_finding_without_a_known_version_or_key(
    listing, tingle_env, module, state
):
    data = {"name": "foo", "min_tingle_version": "9.9.9"}
    if state == "unknown":
        set_version(tingle_env.root, "unknown")
    elif state == "corrupt":
        (tingle_env.root / "tingle.json").write_text("{")
    elif state == "no-key":
        set_version(tingle_env.root, "1.0.0")
        del data["min_tingle_version"]
    module("foo", module_json=data)

    assert listing() == ["foo  (path)", "  foo  foo from foo"]


# --- Skipped maps ---------------------------------------------------------------------------------------


def _status_reasons(run_tingle):
    """Return the ``skipped`` records of ``commands --status`` as ``{module: reason}``."""
    result = run_tingle(["commands", "--status"])
    assert result.code == 0
    records = [line.split("\t") for line in result.stdout.splitlines()]
    return {fields[1]: fields[2] for fields in records if fields[0] == "skipped"}


SKIPPED = [
    pytest.param("{", None, "not a valid command map", id="not-a-map"),
    pytest.param({}, None, "declares no commands", id="no-commands"),
    pytest.param(
        {"Bad": {"path": "vendor/mod/x/main.sh"}},
        None,
        "invalid or reserved command name 'Bad'",
        id="invalid-command",
    ),
    pytest.param(
        {"module": {"path": "vendor/mod/x/main.sh"}},
        None,
        "redefines core command 'module'",
        id="core",
    ),
    pytest.param(
        {"aaa": {"path": "vendor/mod/x/main.sh"}},
        "aaa",
        "redefines module command 'aaa'",
        id="module",
    ),
    pytest.param(
        {"x": {"path": "vendor/elsewhere/main.sh"}}, None, "unsafe path for 'x'", id="unsafe"
    ),
]

SKIP_REMEDIES = {
    "not a valid command map": "fixed",
    "declares no commands": "fixed",
    "invalid or reserved command name": "fixed",
    "unsafe path for": "fixed",
    "redefines core command": (
        "tingle module remove mod, or replace it with a version that renames the command"
    ),
    "redefines module command": (
        "tingle module remove mod or remove the module that owns the command, then reload"
    ),
}


def _skip_remedy(reason, install):
    prefix = next(key for key in SKIP_REMEDIES if reason.startswith(key))
    remedy = SKIP_REMEDIES[prefix]
    if remedy == "fixed":
        return f"{install} with a fixed module, or tingle module remove mod"
    return remedy


@pytest.mark.parametrize(("data", "other_module", "reason"), SKIPPED)
def test_skipped_map_reuses_the_loader_reason(
    listing, tingle_env, run_tingle, module, write_map, data, other_module, reason
):
    if other_module:
        module(other_module)
    write_map("mod", data)

    lines = listing()

    assert _status_reasons(run_tingle)["mod"] == reason
    start = lines.index("Other findings:")
    assert lines[start + 1 :] == finding(
        f"skipped map: commands/vendor/mod.json: {reason}", _skip_remedy(reason, REPLACE_PATH)
    )


def test_skipped_map_of_a_source_module_names_the_module(listing, tingle_env, write_map):
    folder = vendor(tingle_env, "mod")
    folder.mkdir(parents=True)
    write_record(folder, source="main", version="1.0.0")
    write_map("mod", "{")

    assert listing()[3:] == finding(
        "skipped map: commands/vendor/mod.json: not a valid command map",
        "tingle module install --replace --force mod with a fixed module, or tingle module remove mod",
    )


def test_prefix_table_covers_every_loader_reason(tingle_env):
    """Every reason prefix of the loader's ``register_vendor_map`` is a key of the table in report.sh."""
    hub = (tingle_env.root / "bin" / "tingle").read_text()
    body = hub[hub.index("register_vendor_map() {") :]
    body = body[: body.index("\n}\n")]
    loader = {re.split(r" '|\"", text)[0] for text in re.findall(r'reason="([^"]+)"', body)}

    script = (tingle_env.root / "shell" / "module" / "report.sh").read_text()
    table = script[script.index("SKIP_PREFIXES=(") :]
    table = table[: table.index(")")]
    prefixes = set(re.findall(r'"([^"]+)"', table))

    assert loader == set(SKIP_REMEDIES)
    assert prefixes == loader


def test_invalid_module_name_is_not_a_skipped_map(listing, write_map):
    write_map("My_Mod", {"x": {"path": "vendor/My_Mod/x"}})

    lines = listing()

    assert "skipped map" not in "\n".join(lines)
    assert lines == [
        EMPTY,
        *other(*finding("unmanaged entry: commands/vendor/My_Mod.json", UNMANAGED)),
    ]


# --- Remedies, order and sanitizing ---------------------------------------------------------------------------


def test_every_remedy_names_a_valid_module(
    listing, tingle_env, module, make_module, write_map, call_fn, module_lib
):
    """Every remedy except "remove it by hand" names a name ``module_name_is_valid`` accepts."""
    module("blk", missing=("blk",))
    _with_json(module, "[1]")
    make_module("norec")
    vendor(tingle_env, "lone").mkdir()
    shutil.rmtree(module("orph").folder)
    vendor(tingle_env, ".gone.tingle-old").mkdir()
    vendor(tingle_env, ".new-one.tingle-new").mkdir()
    write_map("skip", "{")
    write_map("Bad", {"x": {"path": "vendor/Bad/x"}})
    vendor(tingle_env, "lnk").symlink_to("/nonexistent")

    remedies = [line.strip()[2:] for line in listing() if line.strip().startswith("→")]

    names = set()
    for remedy in remedies:
        if remedy == UNMANAGED:
            continue
        found = re.findall(
            r"tingle module (?:remove|install --replace(?: --force)?) ([^ ,;)]+)", remedy
        )
        assert found, remedy
        names.update(name for name in found if name != "--path")
    assert names >= {"lone", "orph", "gone", "new-one", "skip", "lnk"}
    for name in names:
        assert call_fn(module_lib, "module_name_is_valid", name).code == 0, name


def test_other_findings_are_sorted_by_path(listing, tingle_env, write_map):
    vendor(tingle_env, "zz").mkdir(parents=True)
    vendor(tingle_env, "aa").mkdir()
    vendor(tingle_env, ".mm.tingle-new").mkdir()
    write_map("Bad", {"x": {"path": "vendor/Bad/x"}})
    write_map("b-skip", "{")

    lines = listing()

    shown = [line.split(": ", 1)[1].split(":")[0] for line in lines if line.startswith("  !")]
    assert shown == [
        "commands/vendor/Bad.json",
        "commands/vendor/b-skip.json",
        "vendor/.mm.tingle-new/",
        "vendor/aa/",
        "vendor/zz/",
    ]


def test_other_findings_section_only_with_entries(listing, module):
    module("foo", missing=("foo",))

    assert "Other findings:" not in listing()


def test_short_help_control_characters_are_replaced(listing, module):
    module("foo", {"foo": {"short_help": "a\x1b[31mb\x85c\td"}})

    assert listing()[1] == "  foo  a?[31mb?c?d"


def test_loader_status_failure(tingle_env, run_tingle):
    """``commands --status`` fails: one line on stderr, nothing on stdout, exit 1."""
    hub = tingle_env.root / "bin" / "tingle"
    real = hub.with_name("tingle-real")
    hub.rename(real)
    hub.write_text(
        "#!/usr/bin/env bash\n"
        'if [ "$1" = commands ] && [ "${2:-}" = --status ]; then echo boom >&2; exit 3; fi\n'
        f'exec "{real}" "$@"\n'
    )
    hub.chmod(0o755)

    result = run_tingle(["module", "list"])

    assert result.code == 1
    assert result.stdout == ""
    assert result.stderr == "tingle module list: cannot read the loader status\n"


def test_unknown_status_record_is_ignored(tingle_env, run_tingle, module):
    module("foo")
    hub = tingle_env.root / "bin" / "tingle"
    real = hub.with_name("tingle-real")
    hub.rename(real)
    hub.write_text(
        "#!/usr/bin/env bash\n"
        'if [ "$1" = commands ] && [ "${2:-}" = --status ]; then\n'
        '    "' + str(real) + '" "$@" || exit\n'
        "    printf 'future\\tfoo\\tsomething\\n'\n"
        "    exit 0\n"
        "fi\n"
        f'exec "{real}" "$@"\n'
    )
    hub.chmod(0o755)

    result = run_tingle(["module", "list"])

    assert result.code == 0, result.stderr
    assert result.stdout.splitlines() == ["foo  (path)", "  foo  foo from foo"]
