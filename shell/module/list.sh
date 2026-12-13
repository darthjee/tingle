#!/usr/bin/env bash
#
# list.sh - The read-only implementation of `tingle module list`
# (docs/agents/module.md#tingle-module-list): the installed modules, their
# commands, origin and recorded version, and the inconsistencies found.
#
# Usage (called only by executor.sh, never by the user):
#   list.sh
#
# What it reads (and nothing else):
#   - "$TINGLE_ROOT/bin/tingle" commands --status: the registered vendor
#     commands and the skipped maps, with the loader's own reasons. It is the
#     only source of both: list.sh never parses a command map.
#   - the names of the entries of commands/vendor/ and vendor/ (dot-entries
#     included), each tested with -L before -d or -f;
#   - vendor/<name>/.tingle-integrity.json (origin, version, zip hash, record
#     shape), one jq per record, never through a symlink;
#   - only when a module has a source origin and a recorded zip hash, the
#     sources files (sources/default.json, sources/vendor/*.json) and the
#     local catalog sources/cache/*.json, through catalog_read and
#     sources_resolve. It never calls catalog_lookup or catalog_refresh (the
#     lookup refreshes when there is no catalog), and never curl.
#
# Output: one block per module on stdout, sorted by name with LC_ALL=C, then
# an "Other findings:" section when there is any; "no modules installed"
# first when no block is printed. Every untrusted string goes through
# module_sanitize. It takes no lock, recovers nothing and writes nothing.
# stderr may carry catalog_read's warnings (a corrupt cached index, a missing
# or invalid default source, an ignored vendor source).
#
# Exit status: 0 for every listing, with or without findings; 1 when
# `commands --status` fails ("tingle module list: cannot read the loader
# status" on stderr, nothing on stdout).
#
# Dependencies: <tingle root>/install/module.sh and install/sources.sh (and
# what they source), report.sh in the same directory (the readers and the
# findings, shared with show.sh), <tingle root>/bin/tingle, jq.
#
# No `set -euo pipefail` here, on purpose: install/module.sh is written to
# run with the caller's shell options unset, as for executor.sh. Bash 3.2
# compatible: parallel arrays only, every possibly empty array expansion
# guarded.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TINGLE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

# shellcheck source=SCRIPTDIR/../../install/module.sh disable=SC1091
. "$TINGLE_ROOT/install/module.sh"
# shellcheck source=SCRIPTDIR/../../install/sources.sh disable=SC1091
. "$TINGLE_ROOT/install/sources.sh"

LC_ALL=C
export LC_ALL

VENDOR="$TINGLE_ROOT/vendor"
MAPS="$TINGLE_ROOT/commands/vendor"

# The readers and the findings are shared with show.sh.
# shellcheck source=SCRIPTDIR/report.sh
. "$SCRIPT_DIR/report.sh"

# --- Rendering ---------------------------------------------------------------------

CMD_WIDTH=0

# print_commands <indent> <name>
# One line per registered command of <name>, sorted by command name, with
# the short_help aligned on CMD_WIDTH.
print_commands() {
    local indent="$1" name="$2" i
    for i in ${cmd_mods[@]+"${!cmd_mods[@]}"}; do
        [ "${cmd_mods[$i]}" = "$name" ] || continue
        printf '%s\t%s\n' "${cmd_names[$i]}" "$i"
    done | sort -t "$(printf '\t')" -k1,1 | while IFS=$'\t' read -r _ i; do
        printf "%s%-${CMD_WIDTH}s  %s\n" "$indent" \
            "$(module_sanitize "${cmd_names[$i]}")" "$(module_sanitize "${cmd_helps[$i]}")"
    done
}

# print_block <name> <origin> <version>
print_block() {
    local name="$1" origin="$2" version="$3" i header
    header="$(module_sanitize "$name")"
    if [ -n "$version" ]; then
        header="$header  $(module_sanitize "$version")"
    fi
    printf '%s  (%s)\n' "$header" "$(module_sanitize "$origin")"
    print_commands "  " "$name"
    for i in ${bf_mods[@]+"${!bf_mods[@]}"}; do
        [ "${bf_mods[$i]}" = "$name" ] || continue
        print_finding "  " "${bf_texts[$i]}" "${bf_remedies[$i]}"
    done
}

# print_other_findings
# The findings that belong to no block, sorted by path (then in the order
# they were added).
print_other_findings() {
    local i
    for i in ${of_keys[@]+"${!of_keys[@]}"}; do
        printf '%s\t%s\n' "$(module_sanitize "${of_keys[$i]}")" "$i"
    done | sort -t "$(printf '\t')" -k1,1 -k2,2n | while IFS=$'\t' read -r _ i; do
        printf '  ! %s\n' "$(module_sanitize "${of_texts[$i]}")"
        if [ -n "${of_cmds[$i]}" ]; then
            print_commands "    " "${of_cmds[$i]}"
        fi
        printf '    → %s\n' "$(module_sanitize "${of_remedies[$i]}")"
    done
}

# --- Main --------------------------------------------------------------------------

read_status list

# The registered modules, sorted.
registered=()
while IFS= read -r name; do
    [ -n "$name" ] && registered+=("$name")
done < <(printf '%s\n' ${cmd_mods[@]+"${cmd_mods[@]}"} | sort -u)

for name in ${registered[@]+"${registered[@]}"}; do
    add_block "$name"
done

module_block_findings

# The width of the command column: the longest command name listed.
for i in ${cmd_names[@]+"${!cmd_names[@]}"}; do
    if [ "${#cmd_names[$i]}" -gt "$CMD_WIDTH" ]; then
        CMD_WIDTH=${#cmd_names[$i]}
    fi
done

if [ ${#block_names[@]} -eq 0 ]; then
    echo "no modules installed"
fi
for i in ${block_names[@]+"${!block_names[@]}"}; do
    [ "$i" -gt 0 ] && echo
    print_block "${block_names[$i]}" "${block_origins[$i]}" "${block_versions[$i]}"
done
if [ ${#of_keys[@]} -gt 0 ]; then
    echo
    echo "Other findings:"
    print_other_findings
fi
exit 0
