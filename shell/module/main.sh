#!/usr/bin/env bash
#
# main.sh - Entrypoint dispatcher for the `module` command (flow verb
# protocol). It owns all CLI parsing, usage text and usage errors of
# `tingle module` (docs/agents/specs/module/README.md, "Usage errors and
# help"); executor.sh only runs a call that already parsed cleanly.
#
# Usage:
#   main.sh run <subcommand> [args...]
#   main.sh complete [<words...>] <current-word>
#
#   tingle module --help
#   tingle module install [--check] [--replace [--force]] --path <dir>
#   tingle module list
#   tingle module remove [--check] [--force] <name>
#
# Subcommands:
#   install   Install a module from a local directory. On a valid call,
#             runs `executor.sh install <check> <replace> <force> <dir>`,
#             where <check>, <replace> and <force> are 0 or 1 and <dir> is
#             the raw --path value.
#   list      List the installed modules and report inconsistencies. Takes
#             no flag and no argument. On a valid call, runs
#             `executor.sh list`.
#   remove    Remove an installed module, an orphan half, or the leftovers
#             of one. On a valid call, runs
#             `executor.sh remove <check> <force> <name>`, where <check> and
#             <force> are 0 or 1 and <name> is the raw positional argument
#             (validated by module_remove_main, so `remove -- --x` exits 1).
#
# Exit status: 2 on a usage error (message and usage lines on stderr), 0 on
# --help (help on stdout); otherwise the executor's status. A usage error is
# found before install/module.sh is sourced: this file never sources it.
#
# Dependencies: executor.sh and completion.sh in the same directory.
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# sanitize <text>
# Prints <text> with every control character (C0, DEL, and C1 in its UTF-8
# encoding) replaced with "?", whatever the locale. A copy of
# module_sanitize in install/module.sh, which this file must not source:
# the two must stay equal.
sanitize() {
    local LC_ALL=C text="$1" c1=$'\xc2[\x80-\x9f]'
    text="${text//$c1/?}"
    text="${text//[[:cntrl:]]/?}"
    printf '%s\n' "$text"
}

# --- Usage texts ---------------------------------------------------------------

# The full usage block: one line per subcommand with a short description.
module_usage() {
    echo "usage: tingle module <subcommand> [<args>]"
    echo ""
    echo "Subcommands:"
    echo "    install    Install a module (extra commands) from a local directory"
    echo "    list       List installed modules and report inconsistencies"
    echo "    remove     Remove an installed module, or the leftovers of one"
    echo ""
    echo "Run tingle module <subcommand> --help for its options."
}

install_usage() {
    echo "usage: tingle module install [--check] [--replace [--force]] --path <dir>"
}

install_help() {
    install_usage
    echo ""
    echo "Options:"
    echo "    --path <dir>  Install the module from the local directory <dir>"
    echo "    --check       Dry run: print what would happen, write nothing"
    echo "    --replace     Replace an installed module of the same name"
    echo "    --force       With --replace: go ahead over local edits to the module"
    echo "    --help        Print this help and exit"
}

list_usage() {
    echo "usage: tingle module list"
}

remove_usage() {
    echo "usage: tingle module remove [--check] [--force] <name>"
}

remove_help() {
    remove_usage
    echo ""
    echo "Options:"
    echo "    --check       Dry run: print what would be removed, delete nothing"
    echo "    --force       Remove even when the module's files were edited locally"
    echo "    --help        Print this help and exit"
}

# module_error <message>
# Prints "tingle module: <message>" and the full usage block on stderr, then
# exits 2.
module_error() {
    sanitize "tingle module: $1" >&2
    module_usage >&2
    exit 2
}

# install_error <message>
# Prints "tingle module install: <message>" and the install usage lines on
# stderr, then exits 2.
install_error() {
    sanitize "tingle module install: $1" >&2
    install_usage >&2
    exit 2
}

# list_error <message>
# Prints "tingle module list: <message>" and the list usage line on stderr,
# then exits 2.
list_error() {
    sanitize "tingle module list: $1" >&2
    list_usage >&2
    exit 2
}

# remove_error <message>
# Prints "tingle module remove: <message>" and the remove usage line on
# stderr, then exits 2.
remove_error() {
    sanitize "tingle module remove: $1" >&2
    remove_usage >&2
    exit 2
}

# --- install -------------------------------------------------------------------

run_install() {
    local arg check=0 replace=0 force=0 have_path=0 dir="" options=1
    local -a positionals=()

    # First pass: --help anywhere before `--` wins over everything else.
    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ]; then
            install_help
            exit 0
        fi
    done

    # Second pass, left to right.
    while [ "$#" -gt 0 ]; do
        arg="$1"
        shift
        if [ "$options" -eq 1 ]; then
            case "$arg" in
                --)
                    options=0
                    continue
                    ;;
                --check)
                    check=1
                    continue
                    ;;
                --replace)
                    replace=1
                    continue
                    ;;
                --force)
                    force=1
                    continue
                    ;;
                --path)
                    [ "$#" -gt 0 ] || install_error "missing <dir>"
                    if [ "$have_path" -eq 1 ] && [ "$1" != "$dir" ]; then
                        install_error "unexpected argument '$1'"
                    fi
                    have_path=1
                    dir="$1"
                    shift
                    continue
                    ;;
                --*)
                    install_error "unknown option '$arg'"
                    ;;
            esac
        fi
        positionals+=("$arg")
    done

    if [ "${#positionals[@]}" -gt 0 ]; then
        if [ "$have_path" -eq 1 ]; then
            install_error "unexpected argument '${positionals[0]}'"
        fi
        if [ "${#positionals[@]}" -gt 1 ]; then
            install_error "unexpected argument '${positionals[1]}'"
        fi
        install_error "install by name is not supported yet"
    fi
    [ "$have_path" -eq 1 ] || install_error "missing <dir>"
    if [ "$force" -eq 1 ] && [ "$replace" -eq 0 ]; then
        install_error "--force requires --replace"
    fi

    exec "$SCRIPT_DIR/executor.sh" install "$check" "$replace" "$force" "$dir"
}

# --- list ----------------------------------------------------------------------

# run_list [args...]
# `list` takes no flag and no argument. As for install, --help anywhere
# before `--` wins; otherwise the first word that is not `--` is refused:
# a word starting with "-" before `--` is an unknown option, anything else
# an unexpected argument.
run_list() {
    local arg options=1

    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ]; then
            list_usage
            exit 0
        fi
    done

    for arg in "$@"; do
        if [ "$options" -eq 1 ]; then
            case "$arg" in
                --)
                    options=0
                    continue
                    ;;
                -?*)
                    list_error "unknown option '$arg'"
                    ;;
            esac
        fi
        list_error "unexpected argument '$arg'"
    done

    exec "$SCRIPT_DIR/executor.sh" list
}

# --- remove --------------------------------------------------------------------

# run_remove [args...]
# As for install, --help anywhere before `--` wins. Then --check and --force
# set their flags (a repeat is harmless), `--` ends the options, any other
# word starting with "-" before `--` is an unknown option, and exactly one
# positional <name> is required.
run_remove() {
    local arg check=0 force=0 options=1
    local -a positionals=()

    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ]; then
            remove_help
            exit 0
        fi
    done

    for arg in "$@"; do
        if [ "$options" -eq 1 ]; then
            case "$arg" in
                --)
                    options=0
                    continue
                    ;;
                --check)
                    check=1
                    continue
                    ;;
                --force)
                    force=1
                    continue
                    ;;
                -?*)
                    remove_error "unknown option '$arg'"
                    ;;
            esac
        fi
        positionals+=("$arg")
    done

    [ "${#positionals[@]}" -gt 0 ] || remove_error "missing <name>"
    if [ "${#positionals[@]}" -gt 1 ]; then
        remove_error "unexpected argument '${positionals[1]}'"
    fi

    exec "$SCRIPT_DIR/executor.sh" remove "$check" "$force" "${positionals[0]}"
}

# --- Subcommand level ----------------------------------------------------------

run_module() {
    [ "$#" -gt 0 ] || module_error "missing subcommand"
    local sub="$1"
    shift
    case "$sub" in
        --help)
            module_usage
            exit 0
            ;;
        install)
            run_install "$@"
            ;;
        list)
            run_list "$@"
            ;;
        remove)
            run_remove "$@"
            ;;
        *)
            module_error "unknown subcommand '$sub'"
            ;;
    esac
}

flow="${1:-}"
[ "$#" -gt 0 ] && shift

case "$flow" in
    run)
        run_module "$@"
        ;;
    complete)
        exec "$SCRIPT_DIR/completion.sh" "$@"
        ;;
esac
