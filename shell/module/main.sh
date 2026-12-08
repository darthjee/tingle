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
#   tingle module source list
#   tingle module source add <name> <url>
#   tingle module source remove <name>
#   tingle module source [<verb>] --help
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
#   source    Manage the sources modules are installed from
#             (docs/agents/specs/module/sources.md). <verb> is list (no
#             argument), add <name> <url> or remove <name>; `--` ends the
#             options and no verb takes one. On a valid call, runs
#             `executor.sh source <verb> [<name> [<url>]]` with the raw
#             positional arguments (validated by install/sources.sh, so
#             `source add -- --x <url>` exits 1).
#
# Exit status: 2 on a usage error (message and usage lines on stderr), 0 on
# --help (help on stdout); otherwise the executor's status. A usage error is
# found before install/module.sh or install/sources.sh is sourced: this file
# never sources either.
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
    echo "    source     Manage the sources modules are installed from"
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

# The usage of `source`: one line per verb.
source_usage() {
    echo "usage: tingle module source list"
    echo "       tingle module source add <name> <url>"
    echo "       tingle module source remove <name>"
}

# source_verb_usage <verb>
# The usage line of one `source` verb.
source_verb_usage() {
    case "$1" in
        list) echo "usage: tingle module source list" ;;
        add) echo "usage: tingle module source add <name> <url>" ;;
        remove) echo "usage: tingle module source remove <name>" ;;
    esac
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

# source_error <message> [<verb>]
# Prints "tingle module source[ <verb>]: <message>" on stderr, then the
# usage of <verb> (or of `source` without one), then exits 2.
source_error() {
    if [ -n "${2:-}" ]; then
        sanitize "tingle module source $2: $1" >&2
        source_verb_usage "$2" >&2
    else
        sanitize "tingle module source: $1" >&2
        source_usage >&2
    fi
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

# --- source --------------------------------------------------------------------

# run_source [<verb> [args...]]
# --help anywhere before `--` wins: the verb's usage when the first word is
# a verb, otherwise the three usage lines. Then the first word must be a
# verb (list, add, remove). Its arguments: `--` ends the options, any other
# word starting with "-" before `--` is an unknown option (no verb takes
# one), and the positionals are counted: list takes none, add <name> <url>
# and remove <name>.
run_source() {
    local arg verb options=1 expected
    local -a positionals=()

    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ]; then
            case "${1:-}" in
                list|add|remove) source_verb_usage "$1" ;;
                *) source_usage ;;
            esac
            exit 0
        fi
    done

    # A leading `--` ends the options before the verb: the words after it
    # are all positionals.
    if [ "${1:-}" = "--" ]; then
        options=0
        shift
    fi
    [ "$#" -gt 0 ] || source_error "missing verb"
    verb="$1"
    shift
    case "$verb" in
        list) expected=0 ;;
        add) expected=2 ;;
        remove) expected=1 ;;
        -?*)
            [ "$options" -eq 0 ] || source_error "unknown option '$verb'"
            source_error "unknown verb '$verb'"
            ;;
        *) source_error "unknown verb '$verb'" ;;
    esac

    for arg in "$@"; do
        if [ "$options" -eq 1 ]; then
            case "$arg" in
                --)
                    options=0
                    continue
                    ;;
                -?*)
                    source_error "unknown option '$arg'" "$verb"
                    ;;
            esac
        fi
        positionals+=("$arg")
    done

    if [ "${#positionals[@]}" -gt "$expected" ]; then
        source_error "unexpected argument '${positionals[$expected]}'" "$verb"
    fi
    if [ "${#positionals[@]}" -lt "$expected" ]; then
        if [ "${#positionals[@]}" -eq 0 ]; then
            source_error "missing <name>" "$verb"
        fi
        source_error "missing <url>" "$verb"
    fi

    exec "$SCRIPT_DIR/executor.sh" source "$verb" ${positionals[@]+"${positionals[@]}"}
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
        source)
            run_source "$@"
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
