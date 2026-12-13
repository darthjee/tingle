"""``tingle module show`` (module.md "tingle module show"; ``shell/module/show.sh``).

- The report of an installed module: origin, recorded and declared versions,
  zip hash, commands, the known ``module.json`` keys, the same ``!``/``→``
  findings as ``list``, then the catalog block(s).
- One test per ``list`` finding kind, asserting the lines equal ``list``'s.
- Every case of the catalog part, and a module that is only in the catalog.
- ``show`` is read-only, never fetches (``curl`` is never called, with or
  without a local catalog), never re-hashes (``sha256sum`` and ``shasum`` are
  never called) and never reads through a symlink.
- Every untrusted string is sanitized.

Refusals, usage errors and ``--help`` are in ``test_module_show_cli.py``.
"""

import json
import shutil

import pytest

from tests.shell.support.catalog import entry, write_catalog, write_source
from tests.shell.support.install import CONTROL_RE, LOCK
from tests.shell.support.modules import RECORD_NAME, set_version, tree_state, write_record

NOTE = "(module.json, set by the module author)"
REPLACE = "tingle module install --replace --force"
REPLACE_PATH = REPLACE + " --path <dir>"
NO_CATALOG = "  catalog: no local catalog; run tingle module refresh to fetch it"
NOT_IN_CATALOG = "  catalog: not in the local catalog"
ZIP = "ab" * 32
SHA = "cd" * 32
OTHER_SHA = "ef" * 32


def url_of(name, source="default"):
    """Return the zip URL the tests give ``name`` in ``source``."""
    return f"https://{source}.test/{name}.zip"


def catalog_entry(name, source="default", version="1.2.0", sha=SHA):
    """Return the index entry of ``name`` as the tests write it in ``source``."""
    return entry(name, url_of(name, source), sha, version)


def block(source, name, version="1.2.0", sha=SHA, label=""):
    """Return the lines ``show`` prints for the catalog entry of ``name``."""
    return [
        f"  catalog ({source}{label}):",
        f"    version: {version}",
        f"    url: {url_of(name, source)}",
        f"    sha256: {sha}",
    ]


def foreign(source, name, version="1.2.0", sha=SHA):
    """Return a catalog block labelled as not the installed origin."""
    return block(source, name, version, sha, ", not the installed origin")


def index_changed(sha=SHA, source="default", version="1.2.0", name="foo"):
    """Return the finding lines of a ``version`` that ``source`` now lists with ``sha``."""
    return [
        f"  ! index changed for installed version {version}: {source} lists sha256 {sha}",
        f"    → check with the source, then {REPLACE} {name}",
    ]


def finding_lines(lines):
    """Return the ``!`` and ``→`` lines of a ``list`` or ``show`` output."""
    return [line for line in lines if line.startswith(("  ! ", "    → "))]


@pytest.fixture
def show(tingle_env, run_tingle, fake_command, calls):
    """Return ``show(*args, env=None) -> Result``: run ``tingle module show`` read-only.

    Asserts that nothing was written under the root or outside it, that no
    lock or temporary file is left, that stdout has no control character, and
    that neither ``curl`` nor a hash tool was called. The status is left to
    the test.
    """
    fake_command("sha256sum", "replace")
    fake_command("shasum", "replace")

    def _show(*args, env=None):
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)

        result = run_tingle(["module", "show", *args], env=env)

        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not CONTROL_RE.search(result.stdout)
        for tool in ("curl", "sha256sum", "shasum"):
            assert calls(tool) == [], tool
        return result

    return _show


@pytest.fixture
def report(show):
    """Return ``report(*args, stderr="") -> list[str]``: ``show`` that must exit 0.

    Stderr must be ``stderr`` exactly (``None``: not checked, for the loader's own
    warnings about a skipped map).
    """

    def _report(*args, stderr=""):
        result = show(*args)
        assert result.code == 0, result.stderr
        if stderr is not None:
            assert result.stderr == stderr
        return result.stdout.splitlines()

    return _report


@pytest.fixture
def listed(tingle_env, run_tingle):
    """Return ``listed() -> list[str]``: the ``!``/``→`` lines of ``tingle module list``."""

    def _listed():
        result = run_tingle(["module", "list"])
        assert result.code == 0, result.stderr
        return finding_lines(result.stdout.splitlines())

    return _listed


@pytest.fixture
def default_source(tingle_env):
    """Write ``sources/default.json`` (no cache), so sources are read without a warning."""
    write_source(tingle_env.root, "default", "https://default.test/index.json")


@pytest.fixture
def module(make_module):
    """Return ``module(name, source="path", version=None, zip_sha256=None, **options)``.

    A module with a matching integrity record (origin ``path`` by default).
    """

    def _module(name, source="path", version=None, zip_sha256=None, **options):
        made = make_module(name, **options)
        write_record(made.folder, source=source, version=version, zip_sha256=zip_sha256)
        return made

    return _module


# --- An installed module ---------------------------------------------------------------------------


def test_installed_by_name_from_a_source(report, module, tingle_env):
    module("foo", source="default", version="1.2.0", zip_sha256=SHA, commands=["foo-b", "foo-a"])
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))

    assert report("foo") == [
        "foo",
        "  origin: default",
        "  version: 1.2.0",
        f"  zip sha256: {SHA}",
        "  commands: foo-a, foo-b",
        *block("default", "foo"),
    ]


def test_the_catalog_may_offer_another_version(report, module, tingle_env):
    """No comparison with the catalog: its entry is printed as it is, no finding."""
    module("foo", source="default", version="1.0.0", zip_sha256=ZIP)
    write_catalog(tingle_env.root, "default", catalog_entry("foo", version="2.0.0", sha=OTHER_SHA))

    lines = report("foo")

    assert lines[2] == "  version: 1.0.0"
    assert lines[-4:] == block("default", "foo", version="2.0.0", sha=OTHER_SHA)
    assert finding_lines(lines) == []


def test_another_hash_for_the_installed_version_is_a_finding(report, module, tingle_env):
    """The finding, then the catalog part: both hashes are shown."""
    module("foo", source="default", version="1.2.0", zip_sha256=ZIP)
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))

    assert report("foo") == [
        "foo",
        "  origin: default",
        "  version: 1.2.0",
        f"  zip sha256: {ZIP}",
        "  commands: foo",
        *index_changed(),
        *block("default", "foo"),
    ]


def test_narrowed_to_another_source_keeps_the_origin_finding(report, module, tingle_env):
    module("foo", source="default", version="1.2.0", zip_sha256=ZIP)
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", sha=OTHER_SHA))

    lines = report("team/foo")

    assert finding_lines(lines) == index_changed()
    assert lines[-4:] == foreign("team", "foo", sha=OTHER_SHA)


def test_a_path_install_has_no_version_and_no_hash(report, module, tingle_env):
    module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("other"))

    assert report("foo") == [
        "foo",
        "  origin: path",
        "  version: -",
        "  zip sha256: -",
        "  commands: foo",
        NOT_IN_CATALOG,
    ]


def test_a_path_install_shows_every_source_and_is_never_refused(report, module, tingle_env):
    """Several sources offer the name: each entry is printed, none is chosen."""
    module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "3.0.0", OTHER_SHA))
    write_catalog(tingle_env.root, "empty", catalog_entry("bar", "empty"))

    lines = report("foo")

    assert lines[:5] == [
        "foo",
        "  origin: path",
        "  version: -",
        "  zip sha256: -",
        "  commands: foo",
    ]
    assert lines[5:] == [
        *foreign("default", "foo"),
        *foreign("team", "foo", "3.0.0", OTHER_SHA),
    ]


def test_no_commands_is_a_dash(report, module):
    """A module whose map registers nothing shows ``commands: -`` (and its findings)."""
    made = module("foo")
    made.map.write_text("{}\n")

    lines = report("foo", stderr=None)

    assert "  commands: -" in lines


# --- Origin: a record that says nothing -------------------------------------------------------------


@pytest.mark.parametrize(
    "integrity",
    [
        pytest.param(None, id="missing-record"),
        pytest.param("not json\n", id="corrupt-record"),
        pytest.param('{"format": 2, "source": "x", "files": []}\n', id="unknown-format"),
    ],
)
def test_a_missing_or_corrupt_record_is_origin_unknown(
    report, make_module, listed, default_source, integrity
):
    make_module("foo", integrity=integrity)
    findings = listed()

    lines = report("foo")

    assert lines[:5] == [
        "foo",
        "  origin: unknown",
        "  version: -",
        "  zip sha256: -",
        "  commands: foo",
    ]
    assert findings
    assert finding_lines(lines) == findings
    assert lines[-1] == "  catalog: no local catalog; run tingle module refresh to fetch it"
    assert findings[1] == f"    → {REPLACE_PATH}"


def test_a_symlinked_folder_is_origin_unknown(
    report, make_module, listed, tingle_env, default_source
):
    """``vendor/<name>`` is a symlink: flagged, never followed (not even for the record)."""
    made = make_module("foo")
    shutil.rmtree(made.folder)
    target = tingle_env.outside / "target"
    target.mkdir()
    write_record(target, source="default", version="1.0.0", zip_sha256=ZIP)
    made.folder.symlink_to(target)
    findings = listed()

    lines = report("foo")

    assert lines[:5] == [
        "foo",
        "  origin: unknown",
        "  version: -",
        "  zip sha256: -",
        "  commands: foo",
    ]
    assert findings == [
        "  ! symlink: vendor/foo (not followed)",
        "    → tingle module remove foo unlinks it; the target is not touched",
    ]
    assert finding_lines(lines) == findings


def test_a_symlinked_record_is_corrupt(report, module, tingle_env, listed, default_source):
    made = module("foo", source="default", version="1.0.0")
    record = made.folder / RECORD_NAME
    elsewhere = tingle_env.outside / "record.json"
    shutil.move(record, elsewhere)
    record.symlink_to(elsewhere)
    findings = listed()

    lines = report("foo")

    assert "  origin: unknown" in lines
    assert findings[0] == f"  ! corrupt integrity record: vendor/foo/{RECORD_NAME}"
    assert finding_lines(lines) == findings


# --- Orphan halves: installed means either half ------------------------------------------------------


def test_an_orphan_map_is_installed(report, module, listed, default_source):
    shutil.rmtree(module("orph").folder)
    findings = listed()

    lines = report("orph")

    assert lines == [
        "orph",
        "  origin: unknown",
        "  version: -",
        "  zip sha256: -",
        "  commands: orph",
        *findings,
        NO_CATALOG,
    ]
    assert findings[0] == "  ! orphan map: commands/vendor/orph.json"


def test_an_orphan_folder_is_installed(report, make_module, listed, default_source):
    made = make_module("orph")
    made.map.unlink()
    findings = listed()

    lines = report("orph")

    assert lines == [
        "orph",
        "  origin: unknown",
        "  version: -",
        "  zip sha256: -",
        "  commands: -",
        *findings,
        NO_CATALOG,
    ]
    assert findings[0] == "  ! orphan folder: vendor/orph/"


def test_an_orphan_folder_shows_its_record_and_metadata(report, module, listed, default_source):
    made = module(
        "orph", source="default", version="1.0.0", zip_sha256=ZIP, module_json={"description": "d"}
    )
    made.map.unlink()
    write_record(made.folder, source="default", version="1.0.0", zip_sha256=ZIP)

    lines = report("orph")

    assert lines[:4] == ["orph", "  origin: default", "  version: 1.0.0", f"  zip sha256: {ZIP}"]
    assert f"  description: d {NOTE}" in lines
    assert finding_lines(lines) == listed()


# --- The findings of list, with the same texts ----------------------------------------------------------


def _skipped_map(tingle_env, make_module):
    made = make_module("foo")
    made.map.write_text("not json\n")


def _missing_file(tingle_env, module):
    module("foo", missing=("foo",))


def _json(text):
    def setup(tingle_env, module):
        made = module("foo")
        (made.folder / "module.json").write_text(text)
        write_record(made.folder)

    return setup


def _newer_tingle(tingle_env, module):
    set_version(tingle_env.root, "1.0.0")
    module("foo", module_json={"name": "foo", "min_tingle_version": "9.0.0"})


def _invalid_min(tingle_env, module):
    module("foo", module_json={"name": "foo", "min_tingle_version": "1.x"})


def _interrupted_install(tingle_env, module):
    module("foo")
    (tingle_env.root / "vendor" / ".foo.tingle-new").mkdir()


def _index_changed(tingle_env, module):
    module("foo", source="default", version="1.2.0", zip_sha256=ZIP)
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))


FINDING_CASES = [
    pytest.param(_missing_file, "missing file: vendor/foo/foo/main.sh", id="missing-file"),
    pytest.param(_json("{"), "invalid module.json: not valid JSON", id="json-not-valid"),
    pytest.param(_json("[1]"), "invalid module.json: not an object", id="json-not-object"),
    pytest.param(
        _json('{"name": "foo", "version": 1}'),
        "invalid module.json: version is not a string",
        id="json-version",
    ),
    pytest.param(
        _json('{"name": "foo", "description": []}'),
        "invalid module.json: description is not a string",
        id="json-description",
    ),
    pytest.param(
        _newer_tingle,
        "requires newer tingle: 9.0.0 (installed: 1.0.0)",
        id="requires-newer-tingle",
    ),
    pytest.param(_invalid_min, 'invalid min_tingle_version: "1.x"', id="invalid-min"),
    pytest.param(
        _interrupted_install, "interrupted install: vendor/.foo.tingle-new/", id="staging"
    ),
    pytest.param(
        _index_changed,
        f"index changed for installed version 1.2.0: default lists sha256 {SHA}",
        id="index-changed",
    ),
]


@pytest.mark.parametrize(("setup", "text"), FINDING_CASES)
def test_the_findings_are_the_ones_of_list(
    report, tingle_env, module, listed, default_source, setup, text
):
    setup(tingle_env, module)
    findings = listed()

    lines = report("foo")

    assert findings[0] == f"  ! {text}"
    assert finding_lines(lines) == findings


def test_a_skipped_map_is_the_finding_of_list(
    report, tingle_env, make_module, listed, default_source
):
    """A skipped map registers nothing, so ``list`` has no block: still shown, as installed."""
    _skipped_map(tingle_env, make_module)
    findings = listed()

    lines = report("foo", stderr=None)

    assert findings[0] == "  ! skipped map: commands/vendor/foo.json: not a valid command map"
    assert finding_lines(lines) == findings
    assert "  commands: -" in lines


def test_a_skipped_map_still_shows_the_module_json(report, tingle_env, make_module, default_source):
    made = make_module("foo", module_json={"name": "foo", "description": "hello"})
    made.map.write_text("not json\n")

    lines = report("foo", stderr=None)

    assert f"  description: hello {NOTE}" in lines
    assert len(finding_lines(lines)) == 2


def test_findings_do_not_change_the_status(show, tingle_env, module, default_source):
    _missing_file(tingle_env, module)

    result = show("foo")

    assert result.code == 0
    assert result.stderr == ""


def test_the_findings_of_other_modules_are_not_shown(
    report, tingle_env, module, make_module, default_source
):
    module("good")
    module("bad", missing=("bad",))
    make_module("worse", integrity=None)

    assert finding_lines(report("good")) == []
    assert len(finding_lines(report("bad"))) == 2


def test_drift_is_not_a_finding_and_nothing_is_hashed(report, module, default_source):
    """An installed file edited after install: ``show`` says nothing (that is ``check``)."""
    made = module("foo", source="default", version="1.0.0")
    made.entrypoint("foo").write_text("#!/bin/sh\necho edited\n")

    lines = report("foo")

    assert finding_lines(lines) == []
    assert not any("drift" in line or "changed" in line for line in lines)


# --- Versions and metadata ---------------------------------------------------------------------------


def test_recorded_and_declared_versions_are_both_shown(report, module, default_source):
    module(
        "foo", source="default", version="1.2.0", module_json={"name": "foo", "version": "1.3.0"}
    )

    lines = report("foo")

    assert lines[2:4] == ["  version: 1.2.0", f"  declared version: 1.3.0 {NOTE}"]
    assert finding_lines(lines) == []


def test_a_path_install_shows_its_declared_version(report, module, default_source):
    module("foo", module_json={"name": "foo", "version": "0.1.0"})

    lines = report("foo")

    assert lines[2:4] == ["  version: -", f"  declared version: 0.1.0 {NOTE}"]


def test_a_declared_version_that_is_not_a_string_is_not_shown(report, module, default_source):
    module("foo", module_json={"name": "foo", "version": 1})

    lines = report("foo")

    assert not any("declared version" in line for line in lines)
    assert finding_lines(lines)[0] == "  ! invalid module.json: version is not a string"


def test_the_metadata_of_module_json(report, module, default_source):
    module(
        "foo",
        source="default",
        version="1.2.0",
        zip_sha256=ZIP,
        module_json={
            "name": "foo",
            "version": "1.3.0",
            "description": "Does foo things",
            "min_tingle_version": "0.9.0",
            "images": ["repo/img:1.0", "darthjee/tingle_x@sha256:abc"],
            "source": "evil",
            "homepage": "https://example.test",
        },
    )

    assert report("foo") == [
        "foo",
        "  origin: default",
        "  version: 1.2.0",
        f"  declared version: 1.3.0 {NOTE}",
        f"  zip sha256: {ZIP}",
        "  commands: foo",
        f"  description: Does foo things {NOTE}",
        f"  min tingle version: 0.9.0 {NOTE}",
        f"  images {NOTE}:",
        "    repo/img:1.0",
        "    darthjee/tingle_x@sha256:abc",
        NO_CATALOG,
    ]


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param({}, id="absent"),
        pytest.param({"description": ""}, id="empty-description"),
        pytest.param({"description": 3}, id="description-not-a-string"),
        pytest.param({"min_tingle_version": "1.2"}, id="min-too-short"),
        pytest.param({"min_tingle_version": "v1.2.3"}, id="min-with-a-prefix"),
        pytest.param({"min_tingle_version": 1}, id="min-not-a-string"),
        pytest.param({"images": "repo/img"}, id="images-not-an-array"),
        pytest.param({"images": ["ok", 1]}, id="images-with-a-number"),
        pytest.param({"images": ["ok", ""]}, id="images-with-an-empty-entry"),
        pytest.param({"images": []}, id="images-empty"),
        pytest.param({"images": None}, id="images-null"),
    ],
)
def test_absent_empty_or_malformed_metadata_prints_nothing(report, module, default_source, extra):
    module("foo", module_json={"name": "foo", **extra})

    lines = report("foo")

    for label in ("description", "min tingle version", "images"):
        assert not any(line.lstrip().startswith(label) for line in lines)
    assert "  commands: foo" in lines


def test_a_valid_min_tingle_version_above_the_installed_one_is_a_finding_too(
    report, tingle_env, module, default_source
):
    set_version(tingle_env.root, "1.0.0")
    module("foo", module_json={"name": "foo", "min_tingle_version": "2.0.0"})

    lines = report("foo")

    assert f"  min tingle version: 2.0.0 {NOTE}" in lines
    assert finding_lines(lines)[0] == "  ! requires newer tingle: 2.0.0 (installed: 1.0.0)"


def test_an_invalid_module_json_shows_no_metadata(report, module, default_source):
    made = module("bar", module_json={"name": "bar", "description": "d"})
    (made.folder / "module.json").write_text("[1]")
    write_record(made.folder)

    lines = report("bar")

    assert not any(line.lstrip().startswith("description") for line in lines)
    assert finding_lines(lines)[0] == "  ! invalid module.json: not an object"


def test_a_symlinked_module_json_is_never_read(report, module, tingle_env, default_source):
    made = module("foo")
    secret = tingle_env.outside / "module.json"
    secret.write_text(json.dumps({"name": "foo", "description": "leaked", "version": "9"}))
    (made.folder / "module.json").symlink_to(secret)

    lines = report("foo")

    assert not any("leaked" in line or "declared version" in line for line in lines)


# --- Untrusted text ---------------------------------------------------------------------------------


@pytest.mark.parametrize("char", ["\x1b", "\x07", "\x7f", "\u0085", "\u009b", "\n"])
def test_control_characters_in_module_json_print_as_question_marks(
    report, module, default_source, char
):
    module(
        "foo",
        module_json={
            "name": "foo",
            "version": f"1{char}0",
            "description": f"a{char}b",
            "images": [f"img{char}:1"],
        },
    )

    lines = report("foo")

    assert f"  declared version: 1?0 {NOTE}" in lines
    assert f"  description: a?b {NOTE}" in lines
    assert "    img?:1" in lines


def test_control_characters_in_the_record_print_as_question_marks(report, module, default_source):
    module("foo", source="te\x1bam", version="1.\x07", zip_sha256="ab\x7fcd")

    lines = report("foo")

    assert lines[1:4] == ["  origin: te?am", "  version: 1.?", "  zip sha256: ab?cd"]


def test_control_characters_in_a_finding_print_as_question_marks(report, module, default_source):
    module("foo", module_json={"name": "foo", "min_tingle_version": "1.\x1b"})

    lines = report("foo")

    assert finding_lines(lines)[0] == '  ! invalid min_tingle_version: "1.\\u001b"'


def test_a_null_byte_in_a_module_json_string_prints_as_a_question_mark(
    report, module, default_source
):
    made = module("foo")
    (made.folder / "module.json").write_text('{"name": "foo", "description": "a\\u0000b"}')
    write_record(made.folder)

    assert f"  description: a?b {NOTE}" in report("foo")


# --- The catalog part of an installed module ----------------------------------------------------------


def test_origin_not_in_its_source_is_not_in_the_catalog(report, module, tingle_env):
    module("foo", source="default", version="1.0.0")
    write_catalog(tingle_env.root, "default", catalog_entry("bar"))

    assert report("foo")[-1] == NOT_IN_CATALOG


def test_origin_source_that_was_removed_is_not_in_the_catalog(report, module, tingle_env):
    """The source ``team`` is gone from the list (its cache stays, unused)."""
    module("foo", source="team", version="1.0.0")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team"))
    (tingle_env.root / "sources" / "vendor" / "team.json").unlink()

    lines = report("foo")

    assert lines[-1] == NOT_IN_CATALOG
    assert not any("catalog (" in line for line in lines)


def test_only_the_origin_entry_is_shown_for_a_source_install(report, module, tingle_env):
    module("foo", source="team", version="1.0.0")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "1.0.0", OTHER_SHA))

    assert report("foo")[-4:] == block("team", "foo", "1.0.0", OTHER_SHA)


def test_a_source_install_narrowed_to_its_origin(report, module, tingle_env):
    module("foo", source="team", version="1.0.0")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "1.0.0"))

    assert report("team/foo")[-4:] == block("team", "foo", "1.0.0")


def test_narrowed_to_another_source_is_labelled(report, module, tingle_env):
    module("foo", source="team", version="1.0.0")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "1.0.0"))

    lines = report("default/foo")

    assert lines[-4:] == foreign("default", "foo")
    assert not any("catalog (team" in line for line in lines)


def test_narrowed_to_a_source_without_an_entry(report, module, tingle_env):
    module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("bar", "team"))

    assert report("team/foo")[-1] == NOT_IN_CATALOG


def test_narrowed_to_an_unknown_source(report, module, tingle_env):
    module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))

    assert report("nowhere/foo")[-1] == NOT_IN_CATALOG


def test_narrowed_origin_path_is_labelled(report, module, tingle_env):
    module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))

    assert report("default/foo")[-4:] == foreign("default", "foo")


def test_no_local_catalog(report, module, default_source):
    """Sources, but no cache at all: the refresh hint, and ``curl`` is never called."""
    module("foo", source="default", version="1.0.0")

    assert report("foo")[-1] == NO_CATALOG


def test_no_sources_at_all(report, module, tingle_env):
    """No ``sources/default.json`` either: the warning of the sources reader, and the hint."""
    module("foo")

    result_lines = report(
        "foo",
        stderr="tingle module: warning: the default source is missing or invalid; "
        "run 'tingle update' to restore it\n",
    )

    assert result_lines[-1] == NO_CATALOG


def test_a_corrupt_cache_is_ignored_with_a_warning(show, module, tingle_env):
    module("foo")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team"))
    (tingle_env.root / "sources" / "cache" / "team.json").write_text("{not json")

    result = show("foo")

    assert result.code == 0
    assert result.stderr.splitlines() == [
        (
            "tingle module: warning: ignoring the cached index of source 'team' "
            "(not valid JSON); run 'tingle module refresh team'"
        )
    ]
    assert result.stdout.splitlines()[-4:] == foreign("default", "foo")
    assert "team" not in result.stdout


def test_a_corrupt_cache_warns_once_when_a_finding_reads_the_catalog(show, module, tingle_env):
    """The findings and the catalog part share one read of the catalog."""
    module("foo", source="default", version="1.2.0", zip_sha256=ZIP)
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team"))
    (tingle_env.root / "sources" / "cache" / "team.json").write_text("{not json")

    result = show("foo")

    assert result.code == 0
    assert result.stderr.splitlines() == [
        (
            "tingle module: warning: ignoring the cached index of source 'team' "
            "(not valid JSON); run 'tingle module refresh team'"
        )
    ]
    assert finding_lines(result.stdout.splitlines()) == index_changed()


def test_only_corrupt_caches_still_count_as_a_catalog(show, module, tingle_env):
    """Not "no local catalog": the cache exists, it is just unusable."""
    module("foo", source="default", version="1.0.0")
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    (tingle_env.root / "sources" / "cache" / "default.json").write_text("[]")

    result = show("foo")

    assert result.code == 0
    assert result.stdout.splitlines()[-1] == NOT_IN_CATALOG
    assert "ignoring the cached index of source 'default'" in result.stderr


# --- A module that is only in the catalog -------------------------------------------------------------


def test_a_catalog_only_module(report, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("bar", "team"))

    assert report("foo") == ["foo", "  installed: no", *block("default", "foo")]


def test_a_catalog_only_module_in_a_second_source(report, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("bar"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "2.0.0", OTHER_SHA))

    assert report("foo") == ["foo", "  installed: no", *block("team", "foo", "2.0.0", OTHER_SHA)]


def test_a_catalog_only_module_narrowed_to_its_source(report, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team", "2.0.0"))

    assert report("team/foo") == ["foo", "  installed: no", *block("team", "foo", "2.0.0")]


def test_a_catalog_only_module_prints_no_installed_lines(report, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))

    lines = report("foo")

    assert not any(
        line.lstrip().startswith(label)
        for line in lines
        for label in ("origin", "version: 1.2.0 (", "zip", "commands", "!", "→")
    )


def test_a_corrupt_cache_of_a_catalog_only_module(show, tingle_env):
    write_catalog(tingle_env.root, "default", catalog_entry("foo"))
    write_catalog(tingle_env.root, "team", catalog_entry("foo", "team"))
    (tingle_env.root / "sources" / "cache" / "team.json").write_text("garbage")

    result = show("foo")

    assert result.code == 0
    assert result.stdout.splitlines() == ["foo", "  installed: no", *block("default", "foo")]
    assert "ignoring the cached index of source 'team'" in result.stderr


# --- Read-only, no network, no hashing -------------------------------------------------------------------


def test_show_never_calls_curl_even_with_no_catalog(show, calls, default_source):
    """The no-catalog refusal asks for a ``refresh``: it never fetches by itself."""
    result = show("foo")

    assert result.code == 1
    assert calls("curl") == []
