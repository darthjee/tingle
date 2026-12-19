#!/usr/bin/env bash
#
# executor.sh - Runs a `tingle module` subcommand whose command line
# main.sh has already parsed and validated. It is a thin layer over
# install/module.sh, which holds the only implementation of the guard chain
# and the write procedure (and of `remove`), over install/sources.sh for
# `source`, and over list.sh for the read-only listing: the executor adds no
# check and no write of its own. The only message it triggers is the warning
# about source folders that other users can write to, printed by
# sources_warn_unsafe (the text and the rule stay in the library).
#
# Usage (called only by main.sh, never by the user):
#   executor.sh check [<name>...]
#   executor.sh install <check> <replace> <force> <prune> path <dir>
#   executor.sh install <check> <replace> <force> <prune> name <source> <name>
#   executor.sh list
#   executor.sh refresh [<source>]
#   executor.sh remove <check> <force> <prune> <name>
#   executor.sh show <arg>
#   executor.sh source list
#   executor.sh source add <name> <url>
#   executor.sh source remove <name>
#
# Inputs:
#   <check>    - "1" for --check (dry run), "0" otherwise.
#   <replace>  - "1" for --replace, "0" otherwise.
#   <force>    - "1" for --force, "0" otherwise (for install, main.sh only
#                passes "1" together with <replace> "1").
#   <prune>    - "1" for --prune-images, "0" otherwise (for install, main.sh
#                only passes "1" together with <replace> "1").
#   <dir>      - The raw --path value. It may be empty or start with "-":
#                module_resolve and check 0 handle both.
#   <source>   - For install by name: the source part of <source>/<name>,
#                or empty for a bare <name>. For refresh: the one source to
#                refresh. main.sh has checked it against the name pattern.
#   <name>     - The raw <name> of `remove` or `source add|remove`. It may
#                be empty or start with "-": module_remove_main and
#                install/sources.sh refuse an invalid name (exit 1).
#   <url>      - The raw <url> of `source add`, checked by sources_add_main.
#
# The module is installed into the folder of the running tingle (two levels
# above this file). module_install_main prints the --path trust notice, the
# success line or the refusal, owns the trap and the write lock, and exits 0
# or 1.
#
# `remove` sources install/module.sh in the same way and calls
# module_remove_main, which prints the success line, the warning or the
# refusal, owns the trap and the write lock, and exits 0 or 1.
#
# Install by name sources install/module.sh and install/sources.sh and calls
# catalog_install, which looks the name up in the catalog (refreshing
# once when there is none), runs the fetch step outside the lock and hands
# the chosen tree to module_install_main with MODULE_ORIGIN set to the
# entry's source. It exits 0 or 1. Just before catalog_install, it calls
# sources_warn_unsafe (see refresh below). The warning is printed here, once per
# run, and not by catalog_refresh or catalog_install: an install with no catalog
# refreshes by itself and the line would repeat. `install --path` never warns.
#
# `refresh` sources install/sources.sh and calls catalog_refresh, which
# fetches every source's index (or <source>'s) into sources/cache/ and
# returns 0, or 1 when any source failed. It takes no lock. Just before it,
# `refresh` calls sources_warn_unsafe, which prints one warning line on stderr
# when a source folder or file can be written by other users; it never changes
# the status or what the command does.
#
# `check` runs check.sh (same directory) with the raw names, which validates
# them itself, re-hashes the modules and prints the report on stdout. It takes
# no lock and writes nothing.
#
# `show` runs show.sh (same directory) with the one raw argument, <name> or
# <source>/<name>, which show.sh validates itself. It takes no lock and
# writes nothing.
#
# `list` takes no further argument and runs list.sh (same directory), which
# prints the report on stdout.
#
# `source` sources install/sources.sh and calls sources_list_main,
# sources_add_main or sources_remove_main with the install root; they print
# their own output and messages, take no lock and return 0 or 1.
#
# Exit status: check.sh's (0 when every module matches, else 1) for check;
# module_install_main's (0 or 1) for install;
# catalog_refresh's (0 or 1) for refresh;
# module_remove_main's (0 or 1) for remove; the sources_*_main function's
# (0 or 1) for source; list.sh's (0, or
# 1 when the loader status cannot be read) for list; 2 on any other shape of
# arguments, which is a programming error that cannot come from the CLI.
#
# Dependencies: <tingle root>/install/module.sh (and what it sources);
# <tingle root>/install/sources.sh; list.sh, show.sh and check.sh in the same
# directory.
#
# No `set -euo pipefail` here, on purpose: install/module.sh is written to
# run with the caller's shell options unset (it checks every status itself,
# and its own tests source it from a script that sets none), so `set -e` or
# `set -u` could change how its guards and its EXIT trap behave.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
INSTALL_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

if [ "$1" = "check" ]; then
    shift
    exec "$SCRIPT_DIR/check.sh" "$@"
fi

if [ "$1" = "show" ]; then
    if [ "$#" -ne 2 ]; then
        echo "tingle module: internal error" >&2
        exit 2
    fi
    exec "$SCRIPT_DIR/show.sh" "$2"
fi

if [ "$#" -eq 1 ] && [ "$1" = "list" ]; then
    exec "$SCRIPT_DIR/list.sh"
fi

if [ "$1" = "source" ]; then
    case "${2:-}:$#" in
        list:2|add:4|remove:3)
            # shellcheck source=SCRIPTDIR/../../install/sources.sh disable=SC1091
            . "$INSTALL_ROOT/install/sources.sh"
            ;;
        *)
            echo "tingle module: internal error" >&2
            exit 2
            ;;
    esac
    case "$2" in
        list) sources_list_main "$INSTALL_ROOT" ;;
        add) sources_add_main "$INSTALL_ROOT" "$3" "$4" ;;
        remove) sources_remove_main "$INSTALL_ROOT" "$3" ;;
    esac
    exit $?
fi

if [ "$1" = "refresh" ]; then
    case "$#" in
        1|2) ;;
        *)
            echo "tingle module: internal error" >&2
            exit 2
            ;;
    esac
    # shellcheck source=SCRIPTDIR/../../install/sources.sh disable=SC1091
    . "$INSTALL_ROOT/install/sources.sh"
    sources_warn_unsafe "$INSTALL_ROOT"
    catalog_refresh "$INSTALL_ROOT" "${2:-}"
    exit $?
fi

if [ "$#" -eq 5 ] && [ "$1" = "remove" ]; then
    # shellcheck source=SCRIPTDIR/../../install/module.sh disable=SC1091
    . "$INSTALL_ROOT/install/module.sh"

    # The request globals, set only after sourcing, which declares them
    # empty. They are read by module_remove_main (hence the SC2034
    # directive). MODULE_REPLACE stays empty.
    # shellcheck disable=SC2034
    {
        MODULE_DRY_RUN=""
        MODULE_FORCE=""
        MODULE_PRUNE_IMAGES=""
        [ "$2" = "1" ] && MODULE_DRY_RUN=1
        [ "$3" = "1" ] && MODULE_FORCE=1
        [ "$4" = "1" ] && MODULE_PRUNE_IMAGES=1
    }

    module_remove_main "$INSTALL_ROOT" "$5"
fi

case "${1:-}:${6:-}:$#" in
    install:path:7|install:name:8) ;;
    *)
        echo "tingle module: internal error" >&2
        exit 2
        ;;
esac

check="$2"
replace="$3"
force="$4"
prune="$5"
mode="$6"

# shellcheck source=SCRIPTDIR/../../install/module.sh disable=SC1091
. "$INSTALL_ROOT/install/module.sh"
if [ "$mode" = "name" ]; then
    # shellcheck source=SCRIPTDIR/../../install/sources.sh disable=SC1091
    . "$INSTALL_ROOT/install/sources.sh"
fi

# The request globals, set only after sourcing, which declares them empty.
# They are read by module_install_main (hence the SC2034 directive).
# MODULE_ORIGIN is "path" here; in name mode catalog_install sets it
# (with the version and sha256) from the catalog entry.
# shellcheck disable=SC2034
{
    MODULE_ORIGIN=path
    MODULE_DRY_RUN=""
    MODULE_REPLACE=""
    MODULE_FORCE=""
    MODULE_PRUNE_IMAGES=""
    [ "$check" = "1" ] && MODULE_DRY_RUN=1
    [ "$replace" = "1" ] && MODULE_REPLACE=1
    [ "$force" = "1" ] && MODULE_FORCE=1
    [ "$prune" = "1" ] && MODULE_PRUNE_IMAGES=1
}

if [ "$mode" = "name" ]; then
    MODULE_ORIGIN=""
    sources_warn_unsafe "$INSTALL_ROOT"
    catalog_install "$INSTALL_ROOT" "$7" "$8"
    exit $?
fi

module_install_main "$INSTALL_ROOT" "$7"
