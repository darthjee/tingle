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
#     `--force` only once `--replace` is committed; a flag already committed
#     is not offered again, and nothing is offered after `--`;
#   - nothing otherwise (`list` takes no flag and no argument).
# `--help` and module names are never offered. Always exits 0. Reads no
# file: no jq, no hashing, no lock, no network, no module code.
#
# Usage:
#   main.sh complete [<words...>] <current-word>
#
# Dependencies: none.
#
set -euo pipefail

# Must match the subcommands main.sh knows (its run_module case statement).
SUBCOMMANDS="install list"
FILES_SENTINEL="__tingle_files__"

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
    local word last="" check="" replace="" path="" force="" offer=""
    for word in "$@"; do
        [ "$word" = "--" ] && return 0
        case "$word" in
            --check) check=1 ;;
            --replace) replace=1 ;;
            --path) path=1 ;;
            --force) force=1 ;;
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
    [ -z "$offer" ] || echo "${offer# }"
    return 0
}

case "${committed[0]}" in
    install)
        complete_install "${committed[@]:1}"
        ;;
    *)
        ;;
esac

exit 0
