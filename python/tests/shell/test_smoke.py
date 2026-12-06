"""Smoke tests of today's ``bin/tingle``: they prove the harness in both lanes."""

import json

from tests.shell.support.env import path_without


def test_help_lists_the_commands(run_tingle, tingle_env):
    """`--help` exits 0 and lists every command of the copy's ``commands/*.json``."""
    names = []
    for mapping in sorted((tingle_env.root / "commands").glob("*.json")):
        names.extend(json.loads(mapping.read_text()).keys())
    assert names

    result = run_tingle(["--help"])

    assert result.code == 0
    for name in names:
        assert name in result.stdout


def test_unknown_command(run_tingle):
    """An unknown command gives the hub's error and exit code 1."""
    result = run_tingle(["no-such-command"])

    assert result.code == 1
    assert result.stderr.startswith("Error: command 'no-such-command' not found.")


def test_no_mapping_files(run_tingle, tingle_env):
    """Without ``commands/*.json`` the hub exits 1 and says so."""
    for mapping in (tingle_env.root / "commands").glob("*.json"):
        mapping.unlink()

    result = run_tingle(["--help"])

    assert result.code == 1
    assert result.stderr.startswith("Error: no command mapping files found in")


def test_jq_missing_from_path(run_tingle, tingle_env):
    """With ``jq`` off ``PATH`` the hub fails with its own error (the environment is empty)."""
    result = run_tingle(["--help"], env={"PATH": path_without(tingle_env, "jq")})

    assert result.code == 1
    assert result.stderr.strip() == (
        "Error: jq is required to run tingle but was not found on PATH."
    )
