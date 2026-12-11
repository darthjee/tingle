"""``tingle module check`` (README "tingle module check"; ``shell/module/check.sh``).

- ``ok``, ``drifted`` (changed, missing; extras as information only), no record
  and corrupt record, each with its exact output and exit status.
- Names: none (every module with a map and a folder, in ``LC_ALL=C`` order),
  named (argument order, duplicates once), unknown and invalid.
- ``check`` is read-only: the install root, the area outside it and
  ``TMPDIR`` are byte-identical afterwards, and no lock is left.
"""

import json

import pytest

from tests.shell.support.install import CONTROL_RE, LOCK
from tests.shell.support.modules import RECORD_NAME, tree_state, write_record

EMPTY = "no modules installed"
REPLACE = "tingle module install --replace --force"


def remedy(target):
    """Return the remedy line of a missing or corrupt record."""
    return f"  → {REPLACE} {target}"


@pytest.fixture
def check(tingle_env, run_tingle):
    """Return ``check(*names, env=None) -> Result``: run ``tingle module check`` read-only.

    Asserts that nothing was written under the root or outside it, that no
    lock or temporary file is left, and that stdout has no control character.
    The exit status is left to the test.
    """

    def _check(*names, env=None):
        before = tree_state(tingle_env.root)
        outside = tree_state(tingle_env.outside)

        result = run_tingle(["module", "check", *names], env=env)

        assert tree_state(tingle_env.root) == before
        assert tree_state(tingle_env.outside) == outside
        assert not (tingle_env.root / LOCK).exists()
        assert list(tingle_env.tmpdir.iterdir()) == []
        assert not CONTROL_RE.search(result.stdout)
        return result

    return _check


@pytest.fixture
def module(make_module):
    """Return ``module(name, files=None, **origin)``: a module whose record matches its tree."""

    def _module(name, files=None, **origin):
        made = make_module(name)
        for path, text in (files or {}).items():
            target = made.folder / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text)
        write_record(made.folder, **origin)
        return made

    return _module


def lines(result):
    return result.stdout.splitlines()


# --- Nothing installed ----------------------------------------------------------------


def test_nothing_installed(check):
    result = check()

    assert (result.code, lines(result), result.stderr) == (0, [EMPTY], "")


def test_empty_folders_are_nothing_installed(check, tingle_env):
    (tingle_env.root / "vendor").mkdir()
    (tingle_env.root / "commands" / "vendor").mkdir(parents=True)

    assert lines(check()) == [EMPTY]


def test_orphans_are_not_checked_without_a_name(check, module, tingle_env, make_module):
    """Orphans stay ``list`` findings: a lone map or a lone folder is not a module here."""
    lone_map = make_module("lonemap")
    lone_map.folder.rename(tingle_env.tmp / "gone")
    lone_folder = module("lonefolder")
    lone_folder.map.unlink()

    result = check()

    assert (result.code, lines(result)) == (0, [EMPTY])


# --- Matching ---------------------------------------------------------------------------


def test_ok(check, module):
    module("hello")

    result = check()

    assert (result.code, lines(result), result.stderr) == (0, ["hello: ok"], "")


def test_ok_in_c_order_without_names(check, module):
    for name in ("zed", "alpha", "mid-1", "mid"):
        module(name)

    result = check()

    assert result.code == 0
    assert lines(result) == ["alpha: ok", "mid: ok", "mid-1: ok", "zed: ok"]


def test_extra_files_are_information_only(check, module):
    made = module("hello")
    (made.folder / "cache.db").write_text("run-time")
    (made.folder / "sub").mkdir()
    (made.folder / "sub" / "log").write_text("run-time")

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        0,
        ["hello: ok", "  extra (info): cache.db", "  extra (info): sub/log"],
        "",
    )


# --- Drift --------------------------------------------------------------------------------


def test_changed_file(check, module):
    made = module("hello", {"lib.sh": "one\n"})
    (made.folder / "lib.sh").write_text("two\n")

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        ["hello: drifted", "  changed: lib.sh"],
        "",
    )


def test_missing_file(check, module):
    made = module("hello", {"lib.sh": "one\n"})
    (made.folder / "lib.sh").unlink()

    result = check()

    assert (result.code, lines(result)) == (1, ["hello: drifted", "  missing: lib.sh"])


def test_changed_missing_and_extra_in_one_report(check, module):
    made = module("hello", {"a.sh": "a\n", "b.sh": "b\n", "c.sh": "c\n"})
    (made.folder / "a.sh").write_text("changed\n")
    (made.folder / "c.sh").unlink()
    (made.folder / "cache.db").write_text("run-time")

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        [
            "hello: drifted",
            "  changed: a.sh",
            "  missing: c.sh",
            "  extra (info): cache.db",
        ],
        "",
    )


def test_drift_of_one_module_does_not_stop_the_others(check, module):
    module("alpha")
    made = module("beta", {"x": "1"})
    module("gamma")
    (made.folder / "x").write_text("2")

    result = check()

    assert (result.code, lines(result)) == (
        1,
        ["alpha: ok", "beta: drifted", "  changed: x", "gamma: ok"],
    )


def test_control_characters_in_file_names_are_replaced(check, module):
    made = module("hello", {"bad\x1bname": "1", "bad\x85two": "1"})
    (made.folder / "bad\x1bname").write_text("2")
    (made.folder / "bad\x85two").unlink()
    (made.folder / "extra\x1bfile").write_text("x")

    result = check()

    assert result.code == 1
    assert lines(result) == [
        "hello: drifted",
        "  changed: bad?name",
        "  missing: bad?two",
        "  extra (info): extra?file",
    ]


# --- Missing and corrupt records ----------------------------------------------------------


def test_no_record(check, module):
    made = module("hello")
    (made.folder / RECORD_NAME).unlink()

    result = check()

    assert (result.code, lines(result), result.stderr) == (
        1,
        ["hello: no integrity record", remedy("hello")],
        "",
    )


@pytest.mark.parametrize(
    "text",
    [
        pytest.param("not json", id="not-json"),
        pytest.param("", id="empty"),
        pytest.param("[]", id="not-an-object"),
        pytest.param('{"format": 1, "files": {}}', id="files-not-a-list"),
        pytest.param('{"format": 1, "files": [{"path": 1, "sha256": "x"}]}', id="bad-entry"),
        pytest.param('{"format": 2, "source": "default", "files": []}', id="unknown-format"),
        pytest.param('{"format": 1, "files": []}{"format": 1}', id="two-documents"),
    ],
)
def test_corrupt_record(check, module, text):
    made = module("hello")
    (made.folder / RECORD_NAME).write_text(text)

    result = check()

    assert (result.code, lines(result)) == (
        1,
        ["hello: corrupt integrity record", remedy("hello")],
    )


def test_a_record_with_a_nul_byte_is_corrupt(check, module):
    made = module("hello")
    (made.folder / RECORD_NAME).write_bytes(b'{"format": 1,\x00 "files": []}')

    assert lines(check()) == ["hello: corrupt integrity record", remedy("hello")]


def test_a_record_that_is_a_folder_is_corrupt(check, module):
    made = module("hello")
    (made.folder / RECORD_NAME).unlink()
    (made.folder / RECORD_NAME).mkdir()

    assert lines(check()) == ["hello: corrupt integrity record", remedy("hello")]


def test_a_record_that_is_a_symlink_is_corrupt(check, module, tingle_env):
    made = module("hello")
    real = tingle_env.outside / "record.json"
    real.write_text((made.folder / RECORD_NAME).read_text())
    (made.folder / RECORD_NAME).unlink()
    (made.folder / RECORD_NAME).symlink_to(real)

    assert lines(check()) == ["hello: corrupt integrity record", remedy("hello")]


def test_remedy_of_a_path_origin_names_the_dir(check, module):
    made = module("hello", source="path")
    (made.folder / RECORD_NAME).write_text(
        json.dumps({"format": 2, "source": "path", "files": []})
    )

    assert lines(check()) == [
        "hello: corrupt integrity record",
        f"  → {REPLACE} --path <dir>",
    ]


def test_remedy_of_another_origin_names_the_module(check, module):
    made = module("hello", source="default")
    (made.folder / RECORD_NAME).write_text(
        json.dumps({"format": 2, "source": "default", "files": []})
    )

    assert lines(check()) == ["hello: corrupt integrity record", remedy("hello")]


def test_mixed_report(check, module):
    module("a-ok")
    drifted = module("b-drift", {"main.sh": "1"})
    (drifted.folder / "main.sh").write_text("2")
    (drifted.folder / "cache.db").write_text("x")
    norecord = module("c-norecord")
    (norecord.folder / RECORD_NAME).unlink()
    corrupt = module("d-corrupt")
    (corrupt.folder / RECORD_NAME).write_text("{")

    result = check()

    assert (result.code, lines(result)) == (
        1,
        [
            "a-ok: ok",
            "b-drift: drifted",
            "  changed: main.sh",
            "  extra (info): cache.db",
            "c-norecord: no integrity record",
            remedy("c-norecord"),
            "d-corrupt: corrupt integrity record",
            remedy("d-corrupt"),
        ],
    )
    assert result.stderr == ""


# --- Names ----------------------------------------------------------------------------------


def test_named_modules_are_checked_in_argument_order(check, module):
    for name in ("alpha", "beta", "gamma"):
        module(name)

    result = check("gamma", "alpha")

    assert (result.code, lines(result)) == (0, ["gamma: ok", "alpha: ok"])


def test_duplicate_names_are_checked_once(check, module):
    module("alpha")

    result = check("alpha", "alpha", "alpha")

    assert (result.code, lines(result)) == (0, ["alpha: ok"])


def test_a_name_checks_only_that_module(check, module):
    module("alpha")
    drifted = module("beta", {"x": "1"})
    (drifted.folder / "x").write_text("2")

    result = check("alpha")

    assert (result.code, lines(result)) == (0, ["alpha: ok"])


def test_unknown_name(check, module):
    module("alpha")

    result = check("ghost")

    assert (result.code, lines(result), result.stderr) == (1, ["ghost: not installed"], "")


def test_unknown_and_known_names(check, module):
    module("alpha")

    result = check("ghost", "alpha")

    assert (result.code, lines(result)) == (1, ["ghost: not installed", "alpha: ok"])


@pytest.mark.parametrize(
    "name",
    ["Hello", "1abc", "a_b", "a.b", "a/b", "-x", "a b", "", "../x", "é"],
)
def test_invalid_name(check, module, name):
    module("alpha")

    result = check("--", name)

    assert result.code == 1
    assert lines(result) == []
    assert result.stderr.splitlines() == [
        f"tingle module check: invalid module name '{name}'"
    ]


def test_invalid_name_does_not_stop_the_others(check, module):
    module("alpha")
    module("beta")

    result = check("alpha", "Bad", "beta")

    assert (result.code, lines(result)) == (1, ["alpha: ok", "beta: ok"])
    assert result.stderr.splitlines() == ["tingle module check: invalid module name 'Bad'"]


def test_control_characters_in_an_invalid_name_are_replaced(check):
    result = check("x\x1by")

    assert result.code == 1
    assert result.stderr.splitlines() == ["tingle module check: invalid module name 'x?y'"]


def test_a_named_orphan_folder_with_a_record_is_checked(check, module):
    made = module("lone")
    made.map.unlink()

    result = check("lone")

    assert (result.code, lines(result)) == (0, ["lone: ok"])


def test_a_named_orphan_folder_without_a_record_is_reported(check, module):
    made = module("lone")
    made.map.unlink()
    (made.folder / RECORD_NAME).unlink()

    result = check("lone")

    assert (result.code, lines(result)) == (
        1,
        ["lone: no integrity record", remedy("lone")],
    )


def test_a_named_orphan_map_is_not_installed(check, tingle_env, make_module):
    made = make_module("lone")
    made.folder.rename(tingle_env.tmp / "gone")

    result = check("lone")

    assert (result.code, lines(result)) == (1, ["lone: not installed"])


def test_the_exit_status_is_zero_only_when_everything_matches(check, module):
    module("alpha")
    module("beta")

    assert check("alpha", "beta").code == 0
    assert check("alpha", "ghost", "beta").code == 1
