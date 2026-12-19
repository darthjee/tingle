#!/usr/bin/env bash
#
# main.sh - Entrypoint dispatcher for the `module` command (flow verb
# protocol). It owns all CLI parsing, usage text and usage errors of
# `tingle module` (docs/agents/module.md, "Usage errors and
# help"); executor.sh only runs a call that already parsed cleanly.
#
# Usage:
#   main.sh run <subcommand> [args...]
#   main.sh complete [<words...>] <current-word>
#
#   tingle module --help
#   tingle module check [<name>...]
#   tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>
#   tingle module install [--check] [--replace [--force] [--prune-images]] <name>
#   tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>
#   tingle module list
#   tingle module refresh [<source>]
#   tingle module remove [--check] [--force] [--prune-images] <name>
#   tingle module show <name>
#   tingle module show <source>/<name>
#   tingle module source list
#   tingle module source add <name> <url>
#   tingle module source remove <name>
#   tingle module source [<verb>] --help
#
# Subcommands:
#   check     Check installed modules against their integrity record. Takes
#             any number of module names (none: every installed module);
#             `--` ends the options and any other option is a usage error
#             (2). The names are not validated here: check.sh refuses an
#             invalid one (1). On a valid call, runs
#             `executor.sh check [<name>...]`.
#   install   Install a module from a local directory (--path) or by name
#             from the catalog (docs/agents/module.md, "Sources and catalog").
#             On a valid call, runs
#               `executor.sh install <check> <replace> <force> <prune> path <dir>` or
#               `executor.sh install <check> <replace> <force> <prune> name <source> <name>`,
#             where <check>, <replace>, <force> and <prune> are 0 or 1
#             (--prune-images without --replace is a usage error, 2), <dir> is the
#             raw --path value, <source> is the source part of
#             <source>/<name> (empty for a bare <name>) and <name> the module
#             name. A URL argument and a pinned <name>@<version> are usage
#             errors (2); a target that is neither <name> nor
#             <source>/<name> under the name pattern is refused (1) with
#             "invalid module name".
#   list      List the installed modules and report inconsistencies. Takes
#             no flag and no argument. On a valid call, runs
#             `executor.sh list`.
#   refresh   Fetch the index of every source, or of <source> only, into
#             the catalog cache. Takes an optional <source>; `--` ends the
#             options. A <source> failing the name pattern is refused (1)
#             as an unknown source. On a valid call, runs
#             `executor.sh refresh [<source>]`.
#   remove    Remove an installed module, an orphan half, or the leftovers
#             of one. On a valid call, runs
#             `executor.sh remove <check> <force> <prune> <name>`, where
#             <check>, <force> and <prune> are 0 or 1 and <name> is the raw
#             positional argument
#             (validated by module_remove_main, so `remove -- --x` exits 1).
#   show      Show everything tingle knows about one module, installed or
#             not. Takes exactly one argument, <name> or <source>/<name>;
#             `--` ends the options and any other option is a usage error
#             (2), as is a missing or a second argument. The argument is not
#             validated here: show.sh refuses an invalid name (1). On a valid
#             call, runs `executor.sh show <arg>`.
#   source    Manage the sources modules are installed from
#             (docs/agents/module.md, "Sources and catalog"). <verb> is list
#             (no argument), add <name> <url> or remove <name>; `--` ends the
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

# Name check (docs/agents/module.md, "Naming"). ASCII only,
# whatever the caller's locale. A byte-identical copy of bin/tingle's (a test
# compares the text): edit every copy together.
module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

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
    echo "    check      Check installed modules against their integrity record"
    echo "    install    Install a module (extra commands) by name or from a local directory"
    echo "    list       List installed modules and report inconsistencies"
    echo "    refresh    Fetch the module index of every source, or of one"
    echo "    remove     Remove an installed module, or the leftovers of one"
    echo "    show       Show what tingle knows about one module"
    echo "    source     Manage the sources modules are installed from"
    echo ""
    echo "Run tingle module <subcommand> --help for its options."
}

install_usage() {
    echo "usage: tingle module install [--check] [--replace [--force] [--prune-images]] <name>"
    echo "       tingle module install [--check] [--replace [--force] [--prune-images]] <source>/<name>"
    echo "       tingle module install [--check] [--replace [--force] [--prune-images]] --path <dir>"
}

install_help() {
    install_usage
    echo ""
    echo "Arguments:"
    echo "    <name>           Install the module <name> from the catalog"
    echo "    <source>/<name>  Install <name> from the catalog of <source> only"
    echo ""
    echo "Options:"
    echo "    --path <dir>    Install the module from the local directory <dir>"
    echo "    --check         Dry run: print what would happen, write nothing"
    echo "    --replace       Replace an installed module of the same name"
    echo "    --force         With --replace: go ahead over local edits to the module"
    echo "    --prune-images  With --replace: also remove the images the old version declared and the new one does not"
    echo "    --help          Print this help and exit"
    echo ""
    echo "Installing by name prints a warning on stderr when other users can write to the module"
    echo "sources (see tingle module check); it never blocks the install."
}

check_usage() {
    echo "usage: tingle module check [<name>...]"
}

check_help() {
    check_usage
    echo ""
    echo "Arguments:"
    echo "    <name>  A module to check; with none, every installed module and the source folders"
    echo ""
    echo "Options:"
    echo "    --help  Print this help and exit"
}

list_usage() {
    echo "usage: tingle module list"
}

show_usage() {
    echo "usage: tingle module show <name>"
    echo "       tingle module show <source>/<name>"
}

show_help() {
    show_usage
    echo ""
    echo "Shows the origin, versions, commands and findings of an installed module,"
    echo "and its entries in the local catalog; a module that is not installed shows"
    echo "its catalog entry only. It never hashes files, never uses the network and"
    echo "changes nothing."
    echo ""
    echo "Arguments:"
    echo "    <name>           The module to show"
    echo "    <source>/<name>  The module, with the catalog part narrowed to <source>"
    echo ""
    echo "Options:"
    echo "    --help  Print this help and exit"
}

refresh_usage() {
    echo "usage: tingle module refresh [<source>]"
}

refresh_help() {
    refresh_usage
    echo ""
    echo "Prints a warning on stderr when other users can write to the module sources"
    echo "(see tingle module check); it never blocks the refresh."
}

remove_usage() {
    echo "usage: tingle module remove [--check] [--force] [--prune-images] <name>"
}

remove_help() {
    remove_usage
    echo ""
    echo "Options:"
    echo "    --check         Dry run: print what would be removed, delete nothing"
    echo "    --force         Remove even when the module's files were edited locally"
    echo "    --prune-images  Also remove the Docker images the module declared (see tingle module docs)"
    echo "    --help          Print this help and exit"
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

# check_error <message>
# Prints "tingle module check: <message>" and the check usage line on stderr,
# then exits 2.
check_error() {
    sanitize "tingle module check: $1" >&2
    check_usage >&2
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

# show_error <message>
# Prints "tingle module show: <message>" and the show usage lines on stderr,
# then exits 2.
show_error() {
    sanitize "tingle module show: $1" >&2
    show_usage >&2
    exit 2
}

# refresh_error <message>
# Prints "tingle module refresh: <message>" and the refresh usage line on
# stderr, then exits 2.
refresh_error() {
    sanitize "tingle module refresh: $1" >&2
    refresh_usage >&2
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
    local arg check=0 replace=0 force=0 prune=0 have_path=0 dir="" options=1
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
                --prune-images)
                    prune=1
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
                -?*)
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
    fi
    if [ "${#positionals[@]}" -eq 0 ] && [ "$have_path" -eq 0 ]; then
        install_error "missing <name>"
    fi
    if [ "$force" -eq 1 ] && [ "$replace" -eq 0 ]; then
        install_error "--force requires --replace"
    fi
    if [ "$prune" -eq 1 ] && [ "$replace" -eq 0 ]; then
        install_error "--prune-images requires --replace"
    fi

    if [ "$have_path" -eq 1 ]; then
        exec "$SCRIPT_DIR/executor.sh" install "$check" "$replace" "$force" "$prune" path "$dir"
    fi
    install_by_name "$check" "$replace" "$force" "$prune" "${positionals[0]}"
}

# install_by_name <check> <replace> <force> <prune> <target>
# Checks the install target, in this order: a URL (https://, http://, git@,
# or any <scheme>://) and a pin (any "@") are usage errors; anything that is
# neither <name> nor <source>/<name> under the name pattern is refused
# (status 1, no usage lines). Then runs the executor in name mode.
install_by_name() {
    local target="$5" src="" name
    case "$target" in
        https://*|http://*|git@*|*://*)
            install_error "direct URLs are not supported; add a source with 'tingle module source add <name> <url>', then install by name"
            ;;
        *@*)
            install_error "pinning is not supported yet"
            ;;
    esac
    case "$target" in
        */*)
            src="${target%%/*}"
            name="${target#*/}"
            ;;
        *)
            name="$target"
            ;;
    esac
    case "$target" in
        */*)
            module_name_is_valid "$src" || install_invalid_name "$target"
            ;;
    esac
    module_name_is_valid "$name" || install_invalid_name "$target"

    exec "$SCRIPT_DIR/executor.sh" install "$1" "$2" "$3" "$4" name "$src" "$name"
}

# install_invalid_name <target>
# The invalid-name refusal (module.md, "Output and message conventions"): not a
# usage error, so status 1 and no usage lines.
install_invalid_name() {
    sanitize "tingle module install: invalid module name '$1'" >&2
    exit 1
}

# --- check ---------------------------------------------------------------------

# run_check [args...]
# As for install, --help (or -h) anywhere before `--` wins. Then `--` ends the
# options and any other word starting with "-" before `--` is an unknown
# option. The positional names go to check.sh raw: it refuses an invalid
# one (status 1), as an invalid name is not a usage error.
run_check() {
    local arg options=1
    local -a positionals=()

    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ] || [ "$arg" = "-h" ]; then
            check_help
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
                    check_error "unknown option '$arg'"
                    ;;
            esac
        fi
        positionals+=("$arg")
    done

    exec "$SCRIPT_DIR/executor.sh" check ${positionals[@]+"${positionals[@]}"}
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

# --- show ----------------------------------------------------------------------

# run_show [args...]
# As for check, --help (or -h) anywhere before `--` wins. Then `--` ends the
# options and any other word starting with "-" before `--` is an unknown
# option. Exactly one positional is required: none is a missing module name,
# a second is an unexpected argument. It goes to show.sh raw: an invalid name
# is refused there (status 1), not a usage error.
run_show() {
    local arg options=1
    local -a positionals=()

    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ] || [ "$arg" = "-h" ]; then
            show_help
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
                    show_error "unknown option '$arg'"
                    ;;
            esac
        fi
        positionals+=("$arg")
    done

    [ "${#positionals[@]}" -gt 0 ] || show_error "missing module name"
    if [ "${#positionals[@]}" -gt 1 ]; then
        show_error "unexpected argument '${positionals[1]}'"
    fi

    exec "$SCRIPT_DIR/executor.sh" show "${positionals[0]}"
}

# --- refresh -------------------------------------------------------------------

# run_refresh [args...]
# As for list, --help anywhere before `--` wins. Then `--` ends the options,
# any other word starting with "-" before `--` is an unknown option, and at
# most one positional <source> is accepted. A <source> failing the name
# pattern is refused (status 1) as an unknown source, before it is used in
# any path.
run_refresh() {
    local arg options=1
    local -a positionals=()

    for arg in "$@"; do
        [ "$arg" = "--" ] && break
        if [ "$arg" = "--help" ]; then
            refresh_help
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
                    refresh_error "unknown option '$arg'"
                    ;;
            esac
        fi
        positionals+=("$arg")
    done

    if [ "${#positionals[@]}" -gt 1 ]; then
        refresh_error "unexpected argument '${positionals[1]}'"
    fi
    if [ "${#positionals[@]}" -eq 1 ] && ! module_name_is_valid "${positionals[0]}"; then
        sanitize "tingle module refresh: unknown source '${positionals[0]}'" >&2
        exit 1
    fi

    exec "$SCRIPT_DIR/executor.sh" refresh ${positionals[@]+"${positionals[@]}"}
}

# --- remove --------------------------------------------------------------------

# run_remove [args...]
# As for install, --help anywhere before `--` wins. Then --check, --force
# and --prune-images set their flags (a repeat is harmless), `--` ends the options, any other
# word starting with "-" before `--` is an unknown option, and exactly one
# positional <name> is required.
run_remove() {
    local arg check=0 force=0 prune=0 options=1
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
                --prune-images)
                    prune=1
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

    exec "$SCRIPT_DIR/executor.sh" remove "$check" "$force" "$prune" "${positionals[0]}"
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
        check)
            run_check "$@"
            ;;
        install)
            run_install "$@"
            ;;
        list)
            run_list "$@"
            ;;
        refresh)
            run_refresh "$@"
            ;;
        remove)
            run_remove "$@"
            ;;
        show)
            run_show "$@"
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
