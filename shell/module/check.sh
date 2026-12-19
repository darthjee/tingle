#!/usr/bin/env bash
#
# check.sh - The read-only implementation of `tingle module check`
# (docs/agents/module.md#tingle-module-check): re-hashes the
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
# learn the origin for the remedy, never through a symlink; for a module whose
# record is accepted, a second jq reads the recorded paths). It also reads the
# file modes of the recorded files, of the folders that hold them, of the
# record, of the module folder and of its command map, with one find per
# module and one for the map, plus one find per shared folder (vendor/ and
# commands/vendor/) for the whole run. Without a name it also reads the file
# modes of the source folders (sources/, sources/vendor/ and sources/cache/),
# of sources/default.json and of the *.json files of the two subfolders, with a
# fixed number of find calls whatever the number of sources. It takes no lock, recovers nothing,
# fetches nothing and writes nothing in the install root (scratch files in a
# private temporary folder, removed on exit).
#
# Output (stdout), per module:
#   <name>: ok                          (then "  extra (info): <file>" lines)
#   <name>: drifted                     (then "  changed: <file>",
#                                        "  missing: <file>" and
#                                        "  extra (info): <file>" lines)
#   <name>: no integrity record         (then the remedy line)
#   <name>: corrupt integrity record    (then the remedy line)
#   <name>: not installed
# For an "ok" or "drifted" module, after those lines, when something is
# writable by other users (the group counts too when the shared folder is not
# group-writable):
#     unsafe permissions (info): <n> files or folders writable by other users, e.g. <path>
#     (or "1 file or folder writable by other users: <path>"), then the remedy
#     line (one only, with --force for a drifted module).
# Once per run, after every module, when at least one installed module was
# checked and a shared folder is writable by others:
#   vendor/: writable by every user (info)           then "  → chmod o-w ..."
#   commands/vendor/: writable by every user (info)  then "  → chmod o-w ..."
# or "no modules installed" when there is no name and nothing to check. Every
# untrusted string goes through module_sanitize.
#
# Only without a name, after every line above (and after "no modules
# installed"; vendor/ and commands/vendor/ are not reported then), the source
# folders, each pair printed only for an unsafe path, in this order:
#   sources/: writable by every user (info)               then "  → chmod o-w ..."
#   sources/default.json: writable by other users (info)  then "  → chmod go-w ..."
#   sources/vendor/: writable by every user (info)        then "  → chmod o-w ..."
#   sources/vendor/<file>.json: writable by other users (info)   (LC_ALL=C order)
#   sources/cache/: writable by every user (info)
#   sources/cache/<file>.json: writable by other users (info)
#   sources: other users could have changed what install by name downloads (info)
#     then "  → review the output of tingle module source list, then run
#     tingle module refresh" (once, only when one of the lines above was printed).
# Folders are judged for o+w only; files for o+w, and for g+w when the folder
# that holds them is not group-writable. Symlinked folders and a symlinked
# sources/default.json are judged by their target; symlinks and dot-files in
# sources/vendor/ and sources/cache/ are not checked. `check <name>...` never
# prints these lines.
#
# Exit status: 0 when every checked module matches its record (or nothing is
# installed); 1 on drift, a missing or corrupt record, or an unknown or
# invalid name. The permission and source lines are information only: they
# never change a status.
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
SOURCES="$TINGLE_ROOT/sources"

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

# print_remedy <name> <dir> <force>
# <force> is 1 when the remedy needs --force (the module drifted or has no
# usable record), 0 otherwise.
print_remedy() {
    local name="$1" origin install
    origin="$(record_origin "$2")"
    install="tingle module install --replace"
    [ "$3" = 1 ] && install="$install --force"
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

# Whether the shared folders are group-writable: set once per run.
VENDOR_GROUP_WRITABLE=""
MAPS_GROUP_WRITABLE=""
# Number of installed modules checked, for the shared folder lines.
CHECKED=0

# folder_has_mode <folder> <octal>
# Succeeds when <folder> itself has every bit of <octal> set. `find -perm -<octal>`
# is the one syntax BSD, GNU and busybox find share (stat has none).
folder_has_mode() {
    [ -n "$(find "$1/." -prune -perm "-$2" -print 2>/dev/null)" ]
}

# print_candidates <record>
# The paths (find style, "./...") that the record vouches for: the module
# folder, the record, every recorded path and every folder above it. Extra
# (run-time) files and the folders that hold only them are not candidates.
# The record was just accepted by module_rehash: its paths hold no newline.
print_candidates() {
    local header path sha parent
    printf '%s\n' . ./.tingle-integrity.json
    {
        if IFS= read -r -d '' header && [ "$header" = "ok" ]; then
            while IFS= read -r -d '' path && IFS= read -r -d '' sha; do
                printf './%s\n' "$path"
                parent="$path"
                while [ "${parent%/*}" != "$parent" ]; do
                    parent="${parent%/*}"
                    printf './%s\n' "$parent"
                done
            done
        fi
    } < <(jq -s -j "$MODULE_RECORD_PROGRAM" "$1" 2>/dev/null)
}

# report_permissions <name> <dir> <force>
# Prints the "unsafe permissions (info)" line and its remedy, when the
# recorded content of <dir> or its command map can be written by others.
report_permissions() {
    local name="$1" dir="$2" force="$3" cand="$SCRATCH/cand" found="$SCRATCH/found"
    local map="$MAPS/$1.json" count=0 first="" line
    local -a dir_test=('(' -perm -0002 -o -perm -0020 ')')
    local -a map_test=('(' -perm -0002 -o -perm -0020 ')')
    [ -n "$VENDOR_GROUP_WRITABLE" ] && dir_test=(-perm -0002)
    [ -n "$MAPS_GROUP_WRITABLE" ] && map_test=(-perm -0002)
    print_candidates "$dir/.tingle-integrity.json" | sort -u > "$cand"
    (cd -- "$dir" && find . ! -type l "${dir_test[@]}" -print 2>/dev/null) \
        | sort > "$found"
    while IFS= read -r line; do
        count=$((count + 1))
        if [ -z "$first" ]; then
            if [ "$line" = "." ]; then
                first="vendor/$name/"
            else
                first="${line#./}"
            fi
        fi
    done < <(comm -12 "$cand" "$found")
    if [ ! -L "$map" ] && [ -e "$map" ] \
        && [ -n "$(find "$map" ! -type l "${map_test[@]}" -print 2>/dev/null)" ]; then
        count=$((count + 1))
        [ -n "$first" ] || first="commands/vendor/$name.json"
    fi
    [ "$count" -gt 0 ] || return 0
    if [ "$count" -eq 1 ]; then
        printf '  unsafe permissions (info): 1 file or folder writable by other users: %s\n' \
            "$(module_sanitize "$first")"
    else
        printf '  unsafe permissions (info): %s files or folders writable by other users, e.g. %s\n' \
            "$count" "$(module_sanitize "$first")"
    fi
    print_remedy "$name" "$dir" "$force"
}

# chmod_path <path>
# Prints <path> sanitized and escaped for the inside of double quotes.
chmod_path() {
    module_sanitize "$1" | sed 's/[\\"$`]/\\&/g'
}

# report_shared_folder <label> <folder>
# Prints the finding of a shared folder that every user can write to. Returns 0
# when it printed one, 1 when the folder is safe or missing.
report_shared_folder() {
    local shown
    folder_has_mode "$2" 0002 || return 1
    shown="$(chmod_path "$2")"
    printf '%s: writable by every user (info)\n' "$1"
    printf '  → chmod o-w "%s"\n' "$shown"
}

# report_source_file <label> <path>
# Prints the finding of a source file that other users can write to.
report_source_file() {
    local shown
    shown="$(chmod_path "$2")"
    printf '%s: writable by other users (info)\n' "$(module_sanitize "$1")"
    printf '  → chmod go-w "%s"\n' "$shown"
}

# source_file_test <folder>
# Sets SOURCE_TEST to the find expression for an unsafe file held by <folder>:
# o+w always, g+w when <folder> is not group-writable.
source_file_test() {
    SOURCE_TEST=('(' -perm -0002 -o -perm -0020 ')')
    if folder_has_mode "$1" 0020; then
        SOURCE_TEST=(-perm -0002)
    fi
}

# report_source_default
# The finding of sources/default.json, judged by its target when it is a
# symlink. Returns 0 when it printed one.
report_source_default() {
    local file="$SOURCES/default.json"
    source_file_test "$SOURCES"
    [ -n "$(find -H "$file" -type f "${SOURCE_TEST[@]}" -print 2>/dev/null)" ] || return 1
    report_source_file "sources/default.json" "$file"
}

# report_source_files <label> <folder>
# The findings of the regular *.json files (no dot-files, no symlinks) of
# <folder>, in LC_ALL=C order of their names, with one find for the folder.
# Returns 0 when it printed one.
report_source_files() {
    local dir="$2" path name file printed=1
    local -a unsafe_names=() listed=()
    shopt -s nullglob
    listed=("$dir"/*.json)
    shopt -u nullglob
    [ ${#listed[@]} -gt 0 ] || return 1
    source_file_test "$dir"
    while IFS= read -r -d '' path; do
        unsafe_names+=("${path##*/}")
    done < <(find "$dir/." -maxdepth 1 -type f -name '*.json' ! -name '.*' \
        "${SOURCE_TEST[@]}" -print0 2>/dev/null)
    [ ${#unsafe_names[@]} -gt 0 ] || return 1
    for file in "${listed[@]}"; do
        name="${file##*/}"
        for path in "${unsafe_names[@]}"; do
            if [ "$path" = "$name" ]; then
                report_source_file "$1/$name" "$dir/$name"
                printed=0
                break
            fi
        done
    done
    return "$printed"
}

# report_sources
# The source folder findings and, once, the closing line when there is one.
report_sources() {
    local found=1
    report_shared_folder "sources/" "$SOURCES" && found=0
    report_source_default && found=0
    report_shared_folder "sources/vendor/" "$SOURCES/vendor" && found=0
    report_source_files "sources/vendor" "$SOURCES/vendor" && found=0
    report_shared_folder "sources/cache/" "$SOURCES/cache" && found=0
    report_source_files "sources/cache" "$SOURCES/cache" && found=0
    [ "$found" -eq 0 ] || return 0
    echo "sources: other users could have changed what install by name downloads (info)"
    echo "  → review the output of tingle module source list, then run tingle module refresh"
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
    CHECKED=$((CHECKED + 1))
    out="$SCRATCH/out"
    err="$SCRATCH/err"
    module_rehash "$dir" > "$out" 2> "$err" || status=$?
    case "$status" in
        0)
            printf '%s: ok\n' "$shown"
            print_records "$out" only_extra
            report_permissions "$name" "$dir" 0
            return 0
            ;;
        1)
            printf '%s: drifted\n' "$shown"
            print_records "$out"
            report_permissions "$name" "$dir" 1
            return 1
            ;;
        *)
            if grep -q -F 'the integrity record is missing' "$err"; then
                printf '%s: no integrity record\n' "$shown"
            else
                printf '%s: corrupt integrity record\n' "$shown"
            fi
            print_remedy "$name" "$dir" 1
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
with_names=0
if [ "$#" -gt 0 ]; then
    with_names=1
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
        report_sources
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
folder_has_mode "$VENDOR" 0020 && VENDOR_GROUP_WRITABLE=1
folder_has_mode "$MAPS" 0020 && MAPS_GROUP_WRITABLE=1
for name in ${names[@]+"${names[@]}"}; do
    check_module "$name" || failed=1
done
if [ "$CHECKED" -gt 0 ]; then
    report_shared_folder "vendor/" "$VENDOR"
    report_shared_folder "commands/vendor/" "$MAPS"
fi
[ "$with_names" -eq 1 ] || report_sources
exit "$failed"
