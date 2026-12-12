"""``tingle --version``: the installed core version, read from ``<root>/tingle.json``.

The version is printed only when it is a plain ``X.Y.Z`` string, the same rule
``min_tingle_version`` is checked against. The verb runs before any command map
is loaded, so no broken map changes its output.
"""

import json

import pytest

from tests.shell.support.modules import set_version

REFUSAL = "Error: --version takes no arguments.\n"


def assert_version(result, version):
    """Assert that ``result`` reports ``version``: one line, no stderr, exit 0."""
    assert (result.code, result.stdout, result.stderr) == (0, f"tingle {version}\n", "")


@pytest.mark.parametrize("version", ["1.2.3", "0.0.0", "10.20.300"])
def test_plain_version(run_tingle, tingle_env, version):
    """A plain ``X.Y.Z`` version is printed."""
    set_version(tingle_env.root, version)

    assert_version(run_tingle(["--version"]), version)


def test_unknown_without_tingle_json(run_tingle, tingle_env):
    """A root with no ``tingle.json`` (a git checkout) has an unknown version."""
    assert not (tingle_env.root / "tingle.json").exists()

    assert_version(run_tingle(["--version"]), "unknown")


def test_unknown_with_symlinked_tingle_json(run_tingle, tingle_env):
    """A symlinked ``tingle.json`` is not followed, even to a valid file."""
    target = set_version(tingle_env.outside, "1.2.3")
    (tingle_env.root / "tingle.json").symlink_to(target)

    assert_version(run_tingle(["--version"]), "unknown")


@pytest.mark.parametrize(
    "content",
    [
        pytest.param('{"version": "1.2.3"', id="corrupt-json"),
        pytest.param("", id="empty-file"),
        pytest.param('["1.2.3"]', id="array"),
        pytest.param('"1.2.3"', id="string-root"),
        pytest.param(json.dumps({"repo": "x/y"}), id="version-missing"),
        pytest.param(json.dumps({"version": 123}), id="version-number"),
        pytest.param(json.dumps({"version": None}), id="version-null"),
        pytest.param(json.dumps({"version": "unknown"}), id="version-unknown"),
        pytest.param(json.dumps({"version": "1.2.3-rc1"}), id="version-pre-release"),
        pytest.param(json.dumps({"version": "v1.2.3"}), id="version-v-prefix"),
        pytest.param(json.dumps({"version": "1.2"}), id="version-two-parts"),
        pytest.param(json.dumps({"version": "1.2.3.4"}), id="version-four-parts"),
    ],
)
def test_unknown_with_unusable_tingle_json(run_tingle, tingle_env, content):
    """A ``tingle.json`` that holds no plain version gives ``unknown``, silently."""
    (tingle_env.root / "tingle.json").write_text(content)

    assert_version(run_tingle(["--version"]), "unknown")


@pytest.mark.parametrize(
    "extra",
    [
        pytest.param(["extra"], id="word"),
        pytest.param(["--help"], id="--help"),
        pytest.param([""], id="empty"),
        pytest.param(["a", "b"], id="two"),
    ],
)
def test_arguments_are_refused(run_tingle, tingle_env, extra):
    """``--version`` with any argument prints only the error and exits 1."""
    set_version(tingle_env.root, "1.2.3")

    result = run_tingle(["--version", *extra])

    assert (result.code, result.stdout, result.stderr) == (1, "", REFUSAL)


def test_broken_core_map_is_not_read(run_tingle, tingle_env, write_map):
    """A core map that is fatal to every other verb does not affect ``--version``."""
    set_version(tingle_env.root, "1.2.3")
    write_map("zz_broken", "{", core=True)
    assert run_tingle([]).code == 1

    assert_version(run_tingle(["--version"]), "1.2.3")


@pytest.mark.parametrize(
    "name",
    [pytest.param("broken", id="invalid-map"), pytest.param("Bad", id="invalid-name")],
)
def test_skipped_vendor_map_is_not_warned_about(run_tingle, tingle_env, write_map, name):
    """A vendor map the loader would skip with a warning leaves stderr empty."""
    set_version(tingle_env.root, "1.2.3")
    write_map(name, "{")
    assert run_tingle([]).stderr.startswith("Warning: skipping command map ")

    assert_version(run_tingle(["--version"]), "1.2.3")


def test_works_without_any_command_map(run_tingle, tingle_env):
    """No map is needed at all: ``--version`` answers on a root with none."""
    set_version(tingle_env.root, "1.2.3")
    for path in (tingle_env.root / "commands").glob("*.json"):
        path.unlink()
    assert run_tingle([]).code == 1

    assert_version(run_tingle(["--version"]), "1.2.3")
