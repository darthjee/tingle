#!/usr/bin/env bash
#
# tingle.sh - Level-one bash completion for the `tingle` CLI hub.
#
# Completes `tingle <TAB>` with the command names the hub registers. It does
# not load any command map itself: it delegates to the hub's internal
# `commands` verb (`bin/tingle commands`), so it suggests exactly the core and
# module commands bin/tingle registers, and never a vendor map the hub
# skipped. Loader warnings are discarded; when the hub exits non-zero (for
# example a broken core map or no jq), nothing is suggested.
# Only top-level command names are completed here; argument/flag completion is
# delegated to completions/bash/commands.sh.
#
# Dependencies: bin/tingle (and therefore jq, which the hub requires).
#

_tingle_complete_command_names() {
    local tingle_folder names cur

    tingle_folder="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
    cur="${COMP_WORDS[COMP_CWORD]}"

    if ! names="$("$tingle_folder/bin/tingle" commands 2>/dev/null)"; then
        return 0
    fi

    # shellcheck disable=SC2207  # compgen emits one word per line; bash 3.2 has no mapfile
    COMPREPLY=($(compgen -W "$names" -- "$cur"))
}
