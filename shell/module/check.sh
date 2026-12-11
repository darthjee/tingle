#!/usr/bin/env bash
#
# check.sh - The read-only implementation of `tingle module check`
# (docs/agents/specs/module/README.md#tingle-module-check): re-hashes the
# files of installed modules and compares them with their integrity record.
#
# Usage (called only by executor.sh, never by the user):
#   check.sh [<name>...]
#
# Inputs:
#   <name> - A raw module name. With no name, every module that has both
#            commands/vendor/<name>.json and vendor/<name> is checked, in
#            LC_ALL=C order. With names, only those, in argument order and
#            once each. A name that fails the module name pattern is an error
#            on stderr (status 1 at the end, the others are still checked); a
#            name with no vendor/<name> prints "<name>: not installed".
#
# What it reads (and nothing else): vendor/<name>/ through module_rehash (one
# call per module), and vendor/<name>/.tingle-integrity.json (one jq, only to
# learn the origin for the remedy, never through a symlink). It takes no
# lock, recovers nothing, fetches nothing and writes nothing in the install
# root (two scratch files in a private temporary folder, removed on exit).
#
# Output (stdout), per module:
#   <name>: ok                          (then "  extra (info): <file>" lines)
#   <name>: drifted                     (then "  changed: <file>",
#                                        "  missing: <file>" and
#                                        "  extra (info): <file>" lines)
#   <name>: no integrity record         (then the remedy line)
#   <name>: corrupt integrity record    (then the remedy line)
#   <name>: not installed
# or "no modules installed" when there is no name and nothing to check. Every
# untrusted string goes through module_sanitize.
#
# Exit status: 0 when every checked module matches its record (or nothing is
# installed); 1 on drift, a missing or corrupt record, or an unknown or
# invalid name.
#
# Dependencies: <tingle root>/install/module.sh (and what it sources), jq.
#
# No `set -euo pipefail` here, on purpose: install/module.sh is written to
# run with the caller's shell options unset, as for executor.sh and list.sh.
# Bash 3.2 compatible: parallel arrays only, every possibly empty array
# expansion guarded.

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
TINGLE_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd -P)"

# shellcheck source=SCRIPTDIR/../../install/module.sh disable=SC1091
. "$TINGLE_ROOT/install/module.sh"

LC_ALL=C
export LC_ALL

VENDOR="$TINGLE_ROOT/vendor"
MAPS="$TINGLE_ROOT/commands/vendor"

# Scratch folder for the output and the stderr of one module_rehash call.
SCRATCH=""
# shellcheck disable=SC2329  # invoked by the EXIT trap
cleanup() {
    [ -n "$SCRATCH" ] && rm -rf -- "$SCRATCH"
    return 0
}
trap cleanup EXIT

# The origin of the record, for the remedy: one jq, regular file only.
ORIGIN_PROGRAM='
  if type == "object" and (.source | type) == "string" then .source else empty end'

# record_origin <module_dir>
# Prints the recorded source of <module_dir>, or nothing when the record is
# absent, a symlink, unreadable or not an object with a string source.
record_origin() {
    local record="$1/.tingle-integrity.json"
    [ -L "$1" ] && return 0
    if [ -L "$record" ] || [ ! -f "$record" ] || [ ! -r "$record" ]; then
        return 0
    fi
    jq -r "$ORIGIN_PROGRAM" "$record" 2>/dev/null | head -n 1
    return 0
}

# print_remedy <name> <dir>
print_remedy() {
    local name="$1" origin install
    origin="$(record_origin "$2")"
    install="tingle module install --replace --force"
    if [ "$origin" = "path" ]; then
        install="$install --path <dir>"
    else
        install="$install $name"
    fi
    printf '  → %s\n' "$(module_sanitize "$install")"
}

# print_records <file>
# The "extra (info)" lines, or all the drift lines, of a module_rehash output
# file: NUL-terminated "<kind>\t<path>" records. With <only_extra> set, only
# the extra ones.
print_records() {
    local record kind path
    while IFS= read -r -d '' record; do
        kind="${record%%$'\t'*}"
        path="${record#*$'\t'}"
        case "$kind" in
            changed|missing)
                [ -n "${2:-}" ] && continue
                printf '  %s: %s\n' "$kind" "$(module_sanitize "$path")"
                ;;
            extra)
                printf '  extra (info): %s\n' "$(module_sanitize "$path")"
                ;;
        esac
    done < "$1"
}

# check_module <name>
# Checks one valid name and prints its report. Returns 0 when it matches.
check_module() {
    local name="$1" dir="$VENDOR/$1" shown out err status=0
    shown="$(module_sanitize "$name")"
    if ! module_present "$dir"; then
        printf '%s: not installed\n' "$shown"
        return 1
    fi
    out="$SCRATCH/out"
    err="$SCRATCH/err"
    module_rehash "$dir" > "$out" 2> "$err" || status=$?
    case "$status" in
        0)
            printf '%s: ok\n' "$shown"
            print_records "$out" only_extra
            return 0
            ;;
        1)
            printf '%s: drifted\n' "$shown"
            print_records "$out"
            return 1
            ;;
        *)
            if grep -q -F 'the integrity record is missing' "$err"; then
                printf '%s: no integrity record\n' "$shown"
            else
                printf '%s: corrupt integrity record\n' "$shown"
            fi
            print_remedy "$name" "$dir"
            return 1
            ;;
    esac
}

# --- Main --------------------------------------------------------------------------

SCRATCH="$(mktemp -d "${TMPDIR:-/tmp}/tingle-check.XXXXXX")" || {
    echo "tingle module check: cannot create a temporary folder" >&2
    exit 1
}

names=()
if [ "$#" -gt 0 ]; then
    for arg in "$@"; do
        if ! module_name_is_valid "$arg"; then
            printf '%s\n' "tingle module check: invalid module name '$(module_sanitize "$arg")'" >&2
            failed=1
            continue
        fi
        seen=""
        for other in ${names[@]+"${names[@]}"}; do
            [ "$other" = "$arg" ] && seen=1
        done
        [ -n "$seen" ] || names+=("$arg")
    done
else
    shopt -s nullglob
    maps=("$MAPS"/*.json)
    shopt -u nullglob
    for file in ${maps[@]+"${maps[@]}"}; do
        name="${file##*/}"
        name="${name%.json}"
        module_name_is_valid "$name" || continue
        module_present "$VENDOR/$name" || continue
        names+=("$name")
    done
    if [ ${#names[@]} -eq 0 ]; then
        echo "no modules installed"
        exit 0
    fi
    # Sorted by name, not by file name: "mid" comes before "mid-1".
    sorted=()
    while IFS= read -r name; do
        sorted+=("$name")
    done < <(printf '%s\n' "${names[@]}" | sort)
    names=("${sorted[@]}")
fi

failed="${failed:-0}"
for name in ${names[@]+"${names[@]}"}; do
    check_module "$name" || failed=1
done
exit "$failed"
