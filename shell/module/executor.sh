#!/usr/bin/env bash
#
# executor.sh - Runs a `tingle module` subcommand whose command line
# main.sh has already parsed and validated. It is a thin layer over
# install/module.sh, which holds the only implementation of the guard chain
# and the write procedure, and over list.sh for the read-only listing: the
# executor adds no check, no write and no message of its own.
#
# Usage (called only by main.sh, never by the user):
#   executor.sh install <check> <replace> <force> <dir>
#   executor.sh list
#
# Inputs:
#   <check>    - "1" for --check (dry run), "0" otherwise.
#   <replace>  - "1" for --replace, "0" otherwise.
#   <force>    - "1" for --force, "0" otherwise (main.sh only passes "1"
#                together with <replace> "1").
#   <dir>      - The raw --path value. It may be empty or start with "-":
#                module_resolve and check 0 handle both.
#
# The module is installed into the folder of the running tingle (two levels
# above this file). module_install_main prints the --path trust notice, the
# success line or the refusal, owns the trap and the write lock, and exits 0
# or 1.
#
# `list` takes no further argument and runs list.sh (same directory), which
# prints the report on stdout.
#
# Exit status: module_install_main's (0 or 1) for install; list.sh's (0, or
# 1 when the loader status cannot be read) for list; 2 on any other shape of
# arguments, which is a programming error that cannot come from the CLI.
#
# Dependencies: <tingle root>/install/module.sh (and what it sources);
# list.sh in the same directory.
#
# No `set -euo pipefail` here, on purpose: install/module.sh is written to
# run with the caller's shell options unset (it checks every status itself,
# and its own tests source it from a script that sets none), so `set -e` or
# `set -u` could change how its guards and its EXIT trap behave.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

if [ "$#" -eq 1 ] && [ "$1" = "list" ]; then
    exec "$SCRIPT_DIR/list.sh"
fi

if [ "$#" -ne 5 ] || [ "$1" != "install" ]; then
    echo "tingle module: internal error" >&2
    exit 2
fi

check="$2"
replace="$3"
force="$4"
dir="$5"

# shellcheck source=SCRIPTDIR/../../install/module.sh disable=SC1091
. "$INSTALL_ROOT/install/module.sh"

# The request globals, set only after sourcing, which declares them empty.
# They are read by module_install_main (hence the SC2034 directive).
# shellcheck disable=SC2034
{
    MODULE_ORIGIN=path
    MODULE_DRY_RUN=""
    MODULE_REPLACE=""
    MODULE_FORCE=""
    [ "$check" = "1" ] && MODULE_DRY_RUN=1
    [ "$replace" = "1" ] && MODULE_REPLACE=1
    [ "$force" = "1" ] && MODULE_FORCE=1
}

module_install_main "$INSTALL_ROOT" "$dir"
