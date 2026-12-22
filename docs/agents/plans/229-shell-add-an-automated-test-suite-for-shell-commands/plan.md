# Plan: shell: add an automated test suite for shell/ commands

Issue: [229-shell-add-an-automated-test-suite-for-shell-commands.md](../issues/229-shell-add-an-automated-test-suite-for-shell-commands.md)

## Overview
Add the one remaining gap in the `python/tests/shell/` test suite: coverage for `tingle install`/`tingle uninstall`, the two commands that wire tingle onto `PATH` and bash completion by editing a marker block in `~/.bashrc`. No new runner, Docker lane, Makefile target or CI job is needed — both existing lanes already run `python/tests/shell/`.

See [shell.md](shell.md) for the full plan.
