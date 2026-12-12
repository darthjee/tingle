#!/usr/bin/env bash
#
# completion.sh - Bash completion handler for the `module` command (flow
# verb protocol; docs/agents/specs/module/README.md, "Completion").
#
# Receives the raw argv from the subcommand onward, with the word currently
# being typed last (possibly empty). Only the committed words (all but the
# last) are inspected, and no strict parsing is applied. Prints:
#   - the subcommand list, when no word has been committed yet;
#   - the `__tingle_files__` sentinel after `install ... --path`, so the
#     completion hub falls back to native file/folder completion;
#   - after `install` otherwise: `--check`, `--replace`, `--path`, and
#     `--force` and `--prune-images` only once `--replace` is committed; a flag already committed
#     is not offered again, and nothing is offered after `--`. The
#     <name> or <source>/<name> positional is never completed: catalog
#     names are deferred, since completion never reads sources/ or the
#     cache;
#   - after `check`: the module names of `remove` (see below), minus the ones
#     already committed; no flag. Nothing after `--`;
#   - after `remove`: `--check`, `--force` and `--prune-images`, each not repeated, then the
#     module names: the file names of <root>/commands/vendor/*.json (without
#     `.json`) and the folder names of <root>/vendor/*/, orphan halves
#     included, kept only when they pass module_name_is_valid (so `.tingle-*`
#     staging entries and invalid names are hidden), deduplicated, in
#     LC_ALL=C order. Nothing once the name is committed, and nothing after
#     `--`;
#   - after `show`: every installed module name (the same list as `remove`),
#     whatever is committed; nothing once a name is committed, and nothing
#     after `--`;
#   - after `source`: its verbs `list add remove`, then nothing once a verb
#     is committed. Source names are never offered: sources/ and the cache
#     are never read;
#   - nothing otherwise: `list` takes no flag and no argument, and the
#     <source> of `refresh` is not completed (source names are deferred).
# `--help` is never offered. Always exits 0. Listing the names of
# commands/vendor/ and vendor/ is its only file access: no jq, no hashing,
# no lock, no network, no module code.
#
# Usage:
#   main.sh complete [<words...>] <current-word>
#
# Dependencies: none (the root is two levels above this file).
#
set -euo pipefail

# Must match the subcommands main.sh knows (its run_module case statement).
SUBCOMMANDS="check install list refresh remove show source"
# Must match the verbs main.sh knows (its run_source case statement).
SOURCE_VERBS="list add remove"
FILES_SENTINEL="__tingle_files__"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# A copy of module_name_is_valid from bin/tingle and install/module.sh, which
# this file must not source: the three copies must stay byte-identical (a
# test compares the text).
module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

committed=()
if [ "$#" -gt 1 ]; then
    committed=("${@:1:$(($# - 1))}")
fi

if [ "${#committed[@]}" -eq 0 ]; then
    echo "$SUBCOMMANDS"
    exit 0
fi

# complete_install <committed words after `install`...>
complete_install() {
    local word last="" check="" replace="" path="" force="" prune="" offer=""
    for word in "$@"; do
        [ "$word" = "--" ] && return 0
        case "$word" in
            --check) check=1 ;;
            --replace) replace=1 ;;
            --path) path=1 ;;
            --force) force=1 ;;
            --prune-images) prune=1 ;;
        esac
        last="$word"
    done
    if [ "$last" = "--path" ]; then
        echo "$FILES_SENTINEL"
        return 0
    fi
    [ -n "$check" ] || offer="$offer --check"
    [ -n "$replace" ] || offer="$offer --replace"
    [ -n "$path" ] || offer="$offer --path"
    if [ -n "$replace" ] && [ -z "$force" ]; then
        offer="$offer --force"
    fi
    if [ -n "$replace" ] && [ -z "$prune" ]; then
        offer="$offer --prune-images"
    fi
    [ -z "$offer" ] || echo "${offer# }"
    return 0
}

# module_names
# Prints the valid module names of the install root, one per line, sorted
# and deduplicated: from commands/vendor/*.json and vendor/*/ (a symlink
# counts as that half). A missing folder gives no names.
module_names() {
    local root entry name
    root="$(cd "$SCRIPT_DIR/../.." && pwd -P)" || return 0
    {
        for entry in "$root"/commands/vendor/*.json; do
            [ -e "$entry" ] || [ -L "$entry" ] || continue
            name="${entry##*/}"
            name="${name%.json}"
            if module_name_is_valid "$name"; then
                printf '%s\n' "$name"
            fi
        done
        for entry in "$root"/vendor/*; do
            [ -d "$entry" ] || [ -L "$entry" ] || continue
            name="${entry##*/}"
            if module_name_is_valid "$name"; then
                printf '%s\n' "$name"
            fi
        done
    } | LC_ALL=C sort -u
}

# complete_remove <committed words after `remove`...>
complete_remove() {
    local word check="" force="" prune="" offer="" name
    for word in "$@"; do
        case "$word" in
            --) return 0 ;;
            --check) check=1 ;;
            --force) force=1 ;;
            --prune-images) prune=1 ;;
            -*) ;;
            *) return 0 ;;
        esac
    done
    [ -n "$check" ] || offer="$offer --check"
    [ -n "$force" ] || offer="$offer --force"
    [ -n "$prune" ] || offer="$offer --prune-images"
    while IFS= read -r name; do
        offer="$offer $name"
    done < <(module_names)
    [ -z "$offer" ] || echo "${offer# }"
    return 0
}

# complete_check <committed words after `check`...>
# The installed module names that are not already committed. Nothing after
# `--`; any other committed word starting with "-" is ignored.
complete_check() {
    local word name offer="" seen
    for word in "$@"; do
        [ "$word" = "--" ] && return 0
    done
    while IFS= read -r name; do
        seen=""
        for word in "$@"; do
            [ "$word" = "$name" ] && seen=1
        done
        [ -n "$seen" ] || offer="$offer $name"
    done < <(module_names)
    [ -z "$offer" ] || echo "${offer# }"
    return 0
}

# complete_show <committed words after `show`...>
# The installed module names, until a name or `--` is committed (`show` takes
# one name). Words starting with "-" are ignored.
complete_show() {
    local word name offer=""
    for word in "$@"; do
        case "$word" in
            -*) [ "$word" = "--" ] && return 0 ;;
            *) return 0 ;;
        esac
    done
    while IFS= read -r name; do
        offer="$offer $name"
    done < <(module_names)
    [ -z "$offer" ] || echo "${offer# }"
    return 0
}

case "${committed[0]}" in
    check)
        complete_check "${committed[@]:1}"
        ;;
    install)
        complete_install "${committed[@]:1}"
        ;;
    remove)
        complete_remove "${committed[@]:1}"
        ;;
    show)
        complete_show "${committed[@]:1}"
        ;;
    source)
        [ "${#committed[@]}" -gt 1 ] || echo "$SOURCE_VERBS"
        ;;
    *)
        ;;
esac

exit 0
