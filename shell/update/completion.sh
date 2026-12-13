#!/usr/bin/env bash
#
# completion.sh - Bash completion handler for the `update` command (flow verb
# protocol).
#
# Receives the raw argv after `update`, with the word currently being typed
# last (possibly empty). Only the committed words (all but the last) are
# inspected, and no strict parsing is applied. Prints `--check`, `--force` and
# `--prune-images`, each only when it is not committed yet. The <version>
# positional is never completed (completion never touches the network), and
# `--help` is never offered. Always exits 0.
#
# Usage:
#   main.sh complete [<words...>] <current-word>
#
# Dependencies: none.
#
set -euo pipefail

check=""
force=""
prune=""
while [ "$#" -gt 1 ]; do
    case "$1" in
        --check) check=1 ;;
        --force) force=1 ;;
        --prune-images) prune=1 ;;
    esac
    shift
done

offer=""
[ -n "$check" ] || offer="$offer --check"
[ -n "$force" ] || offer="$offer --force"
[ -n "$prune" ] || offer="$offer --prune-images"
[ -z "$offer" ] || echo "${offer# }"
exit 0
