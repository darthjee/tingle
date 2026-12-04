"""CLI helpers shared by the code_check executor tests."""

from __future__ import annotations


def run_exit_code(args: list[str], executor=None) -> int:
    """Run `executor().run(args)` and return its exit code (0 when it does not exit)."""
    if executor is None:
        raise TypeError("run_exit_code needs an executor class")
    try:
        executor().run(args)
    except SystemExit as exc:
        return exc.code
    return 0


def cli_options(**overrides) -> dict:
    """Return the full CLI options dict (all unset) with `overrides` applied."""
    cli = {"path": "x", "warn": None, "error": None, "critical": None, "top": None,
           "min_level": None, "fail_on": None, "image": None, "details": None,
           "exclude": None, "no_default_excludes": False, "no_gitignore": False,
           "ignore": None, "include": None, "no_config": False}
    cli.update(overrides)
    return cli
