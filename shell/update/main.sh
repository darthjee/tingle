#!/usr/bin/env bash
#
# main.sh - Entrypoint dispatcher for the `update` command (flow verb protocol).
#
# Usage:
#   main.sh run [args...]
#   main.sh complete [<words...>] <current-word>
#
# Dependencies: executor.sh and completion.sh in the same directory.
#
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
flow="$1"
shift

case "$flow" in
    run)
        exec "$SCRIPT_DIR/executor.sh" "$@"
        ;;
    complete)
        exec "$SCRIPT_DIR/completion.sh" "$@"
        ;;
esac
