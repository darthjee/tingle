#!/usr/bin/env bash
#
# list.sh - The read-only implementation of `tingle module list`
# (docs/agents/specs/module/module-list.md): the installed modules, their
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
#   - vendor/<name>/.tingle-integrity.json (origin, version, record shape),
#     one jq per record, never through a symlink.
#
# Output: one block per module on stdout, sorted by name with LC_ALL=C, then
# an "Other findings:" section when there is any; "no modules installed"
# first when no block is printed. Every untrusted string goes through
# module_sanitize. It takes no lock, recovers nothing and writes nothing.
#
# Exit status: 0 for every listing, with or without findings; 1 when
# `commands --status` fails ("tingle module list: cannot read the loader
# status" on stderr, nothing on stdout).
#
# Dependencies: <tingle root>/install/module.sh (and what it sources),
# <tingle root>/bin/tingle, jq.
#
# No `set -euo pipefail` here, on purpose: install/module.sh is written to
# run with the caller's shell options unset, as for executor.sh. Bash 3.2
# compatible: parallel arrays only, every possibly empty array expansion
# guarded.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TINGLE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

# shellcheck source=SCRIPTDIR/../../install/module.sh disable=SC1091
. "$TINGLE_ROOT/install/module.sh"

LC_ALL=C
export LC_ALL

VENDOR="$TINGLE_ROOT/vendor"
MAPS="$TINGLE_ROOT/commands/vendor"

# --- Loader status -------------------------------------------------------------

# `command` records: parallel arrays.
cmd_mods=()
cmd_names=()
cmd_helps=()
# `skipped` records: parallel arrays.
skip_mods=()
skip_reasons=()

# read_status
# Runs `commands --status` once and fills the record arrays. An unknown
# record kind is ignored. Exits 1 when the loader fails.
read_status() {
    local status kind a b c
    if ! status="$("$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null)"; then
        echo "tingle module list: cannot read the loader status" >&2
        exit 1
    fi
    while IFS=$'\t' read -r kind a b c; do
        case "$kind" in
            command)
                cmd_mods+=("$a")
                cmd_names+=("$b")
                cmd_helps+=("$c")
                ;;
            skipped)
                skip_mods+=("$a")
                skip_reasons+=("$b")
                ;;
        esac
    done <<< "$status"
}

# is_registered <name>
# Succeeds when the loader registered at least one command of <name>.
is_registered() {
    local i
    for i in ${cmd_mods[@]+"${!cmd_mods[@]}"}; do
        [ "${cmd_mods[$i]}" = "$1" ] && return 0
    done
    return 1
}

# --- Filesystem scan -------------------------------------------------------------

# present <path>: <path> exists, a dangling symlink included.
present() {
    [ -L "$1" ] || [ -e "$1" ]
}

# has_folder <name>: vendor/<name> is a real folder or a symlink (the link
# is flagged, never followed).
has_folder() {
    [ -L "$VENDOR/$1" ] || [ -d "$VENDOR/$1" ]
}

# --- Integrity record ------------------------------------------------------------

# The record shape of MODULE_RECORD_PROGRAM, preceded by "rec", the source
# and the version ("" for null), which must be a string and a string or null.
# NUL-terminated fields; nothing at all for a record of the wrong shape.
LIST_RECORD_PROGRAM='
  def plain: explode | map(if . == 0 then 63 else . end) | implode;
  (if length == 1 and (.[0] | type) == "object"
      and (.[0].source | type) == "string"
      and ((.[0].version | type) == "string" or .[0].version == null)
   then "rec", (.[0].source | plain), (.[0].version // "" | plain)
   else error("not an integrity record") end
   | tostring + "\u0000"),
  ('"$MODULE_RECORD_PROGRAM"')'

# Set by read_record.
REC_STATE=""
REC_SOURCE=""
REC_VERSION=""

# read_record <name>
# Reads vendor/<name>/.tingle-integrity.json (never through a symlink) and
# sets REC_STATE to "ok", "missing", "corrupt" or "link" (vendor/<name> is a
# symlink: nothing is read), with REC_SOURCE and REC_VERSION when "ok".
read_record() {
    local dir="$VENDOR/$1" record="$VENDOR/$1/.tingle-integrity.json"
    local tag source version header path sha _nul
    local -a paths=()
    REC_STATE=""
    REC_SOURCE=""
    REC_VERSION=""
    if [ -L "$dir" ]; then
        REC_STATE=link
        return 0
    fi
    if ! present "$record"; then
        REC_STATE=missing
        return 0
    fi
    REC_STATE=corrupt
    if [ -L "$record" ] || [ ! -f "$record" ] || [ ! -r "$record" ]; then
        return 0
    fi
    # A raw NUL byte: corrupt whatever the jq version.
    if IFS= read -r -d '' _nul < "$record"; then
        return 0
    fi
    {
        IFS= read -r -d '' tag \
            && IFS= read -r -d '' source \
            && IFS= read -r -d '' version \
            && IFS= read -r -d '' header \
            && while IFS= read -r -d '' path && IFS= read -r -d '' sha; do
                paths+=("$path")
            done
    } < <(jq -s -j "$LIST_RECORD_PROGRAM" "$record" 2>/dev/null)
    if [ "${tag:-}" != "rec" ] || [ "${header:-}" != "ok" ]; then
        return 0
    fi
    for path in ${paths[@]+"${paths[@]}"}; do
        module_record_path_is_safe "$dir" "$path" || return 0
    done
    REC_STATE=ok
    REC_SOURCE="$source"
    REC_VERSION="$version"
    return 0
}

# --- Findings --------------------------------------------------------------------

# Findings of a module block: parallel arrays, in the order they are added.
bf_mods=()
bf_texts=()
bf_remedies=()

# add_block_finding <name> <finding> <remedy>
add_block_finding() {
    bf_mods+=("$1")
    bf_texts+=("$2")
    bf_remedies+=("$3")
}

# Other findings: parallel arrays. of_keys is the path they are sorted by;
# of_cmds holds the module whose commands are listed under the finding (an
# orphan map), or "".
of_keys=()
of_texts=()
of_remedies=()
of_cmds=()

# add_other_finding <path> <finding> <remedy> [<module whose commands to list>]
add_other_finding() {
    of_keys+=("$1")
    of_texts+=("$2")
    of_remedies+=("$3")
    of_cmds+=("${4:-}")
}

# --- Rendering ---------------------------------------------------------------------

CMD_WIDTH=0

# print_finding <indent> <finding> <remedy>
print_finding() {
    printf '%s! %s\n' "$1" "$(module_sanitize "$2")"
    printf '%s  → %s\n' "$1" "$(module_sanitize "$3")"
}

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
            print_commands "      " "${of_cmds[$i]}"
        fi
        printf '    → %s\n' "$(module_sanitize "${of_remedies[$i]}")"
    done
}

# --- Main --------------------------------------------------------------------------

read_status

# The registered modules, sorted.
registered=()
while IFS= read -r name; do
    [ -n "$name" ] && registered+=("$name")
done < <(printf '%s\n' ${cmd_mods[@]+"${cmd_mods[@]}"} | sort -u)

# Modules with a block: registered, with a folder (or a symlink there).
block_names=()
block_origins=()
block_versions=()
for name in ${registered[@]+"${registered[@]}"}; do
    has_folder "$name" || continue
    read_record "$name"
    origin=unknown
    version=""
    if [ "$REC_STATE" = "ok" ]; then
        origin="$REC_SOURCE"
        version="$REC_VERSION"
    fi
    block_names+=("$name")
    block_origins+=("$origin")
    block_versions+=("$version")
done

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
