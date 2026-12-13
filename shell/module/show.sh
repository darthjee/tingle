#!/usr/bin/env bash
#
# show.sh - The read-only implementation of `tingle module show`
# (docs/agents/module.md#tingle-module-show): everything tingle
# knows about one module, installed or not, without hashing or network access.
#
# Usage (called only by executor.sh, never by the user):
#   show.sh <name>
#   show.sh <source>/<name>
#
# Inputs:
#   <arg> - The raw argument. A bare <name> or <source>/<name> (a source
#           narrows the catalog part). <name> and <source> must pass
#           module_name_is_valid before any path is built; anything else (an
#           empty argument, a/b/c) is "invalid module name" (status 1).
#
# What it reads (and nothing else):
#   - commands/vendor/<name>.json and vendor/<name> (tested with -L first):
#     an installed module has either half;
#   - "$TINGLE_ROOT/bin/tingle" commands --status, once, through report.sh;
#   - vendor/<name>/.tingle-integrity.json (origin, version, zip hash) and
#     vendor/<name>/module.json (known keys only), never through a symlink;
#   - the local catalog sources/cache/*.json, through catalog_read and
#     sources_resolve. catalog_read runs at most once, through report.sh's
#     report_catalog_read, shared by the findings and the catalog part. It
#     never calls catalog_lookup or catalog_refresh (the lookup refreshes when
#     there is no catalog), and never curl.
# It never hashes a file, takes no lock and writes nothing.
#
# Output (stdout), in this order, two-space indent, every untrusted string
# sanitized by module_sanitize:
#   <name>
#     origin: ...  version: ...  declared version: ...  zip sha256: ...
#     commands: ...  description: ...  min tingle version: ...  images ...
#     ! <finding, as in list>  /  → <remedy>
#     catalog (<source>): version, url, sha256
# A module that is not installed prints <name>, "  installed: no" and its
# catalog block.
#
# Exit status: 0 whenever a report is printed (findings included); 1 on a
# refusal (invalid name, neither installed nor in the catalog, ambiguous),
# message on stderr, nothing on stdout.
#
# Dependencies: <tingle root>/install/module.sh and install/sources.sh (and
# what they source), report.sh in the same directory, <tingle root>/bin/tingle,
# jq.
#
# No `set -euo pipefail` here, on purpose: install/module.sh is written to
# run with the caller's shell options unset, as for executor.sh and list.sh.
# Bash 3.2 compatible: parallel arrays only, every possibly empty array
# expansion guarded.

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

# The readers and the findings are shared with list.sh.
# shellcheck source=SCRIPTDIR/report.sh
. "$SCRIPT_DIR/report.sh"

PREFIX="tingle module show"
AUTHOR_NOTE="(module.json, set by the module author)"
NO_CATALOG_LINE="catalog: no local catalog; run tingle module refresh to fetch it"
NOT_IN_CATALOG_LINE="catalog: not in the local catalog"

# refuse <text>: the refusal on stderr, sanitized, and exit 1.
refuse() {
    module_sanitize "$PREFIX: $1" >&2
    exit 1
}

# refuse_not_found <arg>
refuse_not_found() {
    refuse "$1 is neither installed nor in the catalog; run tingle module refresh to update the catalog"
}

# --- Arguments ---------------------------------------------------------------------

if [ "$#" -ne 1 ]; then
    echo "tingle module: internal error" >&2
    exit 2
fi
ARG="$1"
WANT_SOURCE=""
NAME="$ARG"
case "$ARG" in
    */*/*) refuse "invalid module name '$ARG'" ;;
    */*)
        WANT_SOURCE="${ARG%%/*}"
        NAME="${ARG#*/}"
        module_name_is_valid "$WANT_SOURCE" || refuse "invalid module name '$ARG'"
        ;;
esac
module_name_is_valid "$NAME" || refuse "invalid module name '$ARG'"

# --- Catalog -----------------------------------------------------------------------

# print_entry <source> <label suffix> <name> <version> <url> <sha256>
# One catalog block; the suffix is "" or ", not the installed origin".
print_entry() {
    printf '  catalog (%s%s):\n' "$(module_sanitize "$1")" "$2"
    printf '    version: %s\n' "$(module_sanitize "$4")"
    printf '    url: %s\n' "$(module_sanitize "$5")"
    printf '    sha256: %s\n' "$(module_sanitize "$6")"
}

# print_resolved <source> <label suffix> <name> <resolve output>
# <resolve output> is "<source>\t<name>\t<version>\t<url>\t<sha256>".
print_resolved() {
    local src name version url sha
    IFS=$'\t' read -r src name version url sha <<< "$4"
    print_entry "$src" "$2" "$name" "$version" "$url" "$sha"
}

# print_catalog_part <origin>
# The catalog lines of an installed module, per the cases of the issue's
# table: the origin's entry, every source's entry for a `path` or `unknown`
# origin, or the source <source>/<name> names.
print_catalog_part() {
    local origin="$1" spec src out found="" suffix=", not the installed origin"
    if [ -z "$CATALOG_EXISTS" ]; then
        echo "  $NO_CATALOG_LINE"
        return 0
    fi
    if [ -n "$WANT_SOURCE" ]; then
        [ "$WANT_SOURCE" = "$origin" ] && suffix=""
        if out="$(sources_resolve "$WANT_SOURCE/$NAME" ${CATALOG_SPECS[@]+"${CATALOG_SPECS[@]}"})"; then
            print_resolved "$WANT_SOURCE" "$suffix" "$NAME" "$out"
            return 0
        fi
    else
        case "$origin" in
            path|unknown)
                for spec in ${CATALOG_SPECS[@]+"${CATALOG_SPECS[@]}"}; do
                    src="${spec%%=*}"
                    if out="$(sources_resolve "$src/$NAME" "$spec")"; then
                        print_resolved "$src" "$suffix" "$NAME" "$out"
                        found=1
                    fi
                done
                if [ -n "$found" ]; then
                    return 0
                fi
                ;;
            *)
                if out="$(sources_resolve "$origin/$NAME" ${CATALOG_SPECS[@]+"${CATALOG_SPECS[@]}"})"; then
                    print_resolved "$origin" "" "$NAME" "$out"
                    return 0
                fi
                ;;
        esac
    fi
    echo "  $NOT_IN_CATALOG_LINE"
}

# --- Report of an installed module -----------------------------------------------------

# truncate_findings <count>
# Drops the block findings added after the first <count> (the ones of a
# check_module_json run made only to read the metadata).
truncate_findings() {
    local limit="$1"
    if [ "$limit" -eq 0 ]; then
        bf_mods=()
        bf_texts=()
        bf_remedies=()
    else
        bf_mods=("${bf_mods[@]:0:$limit}")
        bf_texts=("${bf_texts[@]:0:$limit}")
        bf_remedies=("${bf_remedies[@]:0:$limit}")
    fi
}

# print_commands_line
# The commands the loader registered for NAME, LC_ALL=C sorted, ", " joined.
print_commands_line() {
    local i joined="" cmd
    while IFS= read -r cmd; do
        [ -n "$cmd" ] || continue
        [ -n "$joined" ] && joined="$joined, "
        joined="$joined$(module_sanitize "$cmd")"
    done < <(
        for i in ${cmd_mods[@]+"${!cmd_mods[@]}"}; do
            [ "${cmd_mods[$i]}" = "$NAME" ] && printf '%s\n' "${cmd_names[$i]}"
        done | sort
    )
    echo "  commands: ${joined:--}"
}

# print_findings
# The findings of NAME: those of its block in the order they were added,
# then the others (an orphan half, a skipped map, a staging leftover), sorted
# by path as list sorts them.
print_findings() {
    local i
    for i in ${bf_mods[@]+"${!bf_mods[@]}"}; do
        [ "${bf_mods[$i]}" = "$NAME" ] || continue
        print_finding "  " "${bf_texts[$i]}" "${bf_remedies[$i]}"
    done
    for i in ${of_keys[@]+"${!of_keys[@]}"}; do
        printf '%s\t%s\n' "$(module_sanitize "${of_keys[$i]}")" "$i"
    done | sort -t "$(printf '\t')" -k1,1 -k2,2n | while IFS=$'\t' read -r _ i; do
        print_finding "  " "${of_texts[$i]}" "${of_remedies[$i]}"
    done
}

# show_installed
show_installed() {
    local origin=unknown version="" zip="" kept image

    read_status show
    add_block "$NAME"
    module_block_findings "$NAME"
    read_record "$VENDOR/$NAME"
    if [ "$REC_STATE" = "ok" ]; then
        origin="$REC_SOURCE"
        version="$REC_VERSION"
        zip="$REC_ZIP_SHA256"
    fi
    # The metadata is read even when the module has no block (a skipped
    # map): its findings, if any, are not added a second time.
    if ! has_block "$NAME" && [ -d "$VENDOR/$NAME" ] && [ ! -L "$VENDOR/$NAME" ]; then
        kept=${#bf_mods[@]}
        check_module_json "$NAME" "$origin"
        truncate_findings "$kept"
    fi
    # Already read when a finding needed it (a source origin).
    report_catalog_read

    module_sanitize "$NAME"
    echo "  origin: $(module_sanitize "$origin")"
    echo "  version: $(module_sanitize "${version:--}")"
    if [ "$JSON_VERSION_TYPE" = "string" ]; then
        echo "  declared version: $(module_sanitize "$JSON_VERSION") $AUTHOR_NOTE"
    fi
    echo "  zip sha256: $(module_sanitize "${zip:--}")"
    print_commands_line
    if [ -n "$JSON_DESCRIPTION" ]; then
        echo "  description: $(module_sanitize "$JSON_DESCRIPTION") $AUTHOR_NOTE"
    fi
    if [ "$JSON_MIN_STATE" = "valid" ]; then
        echo "  min tingle version: $(module_sanitize "$JSON_MIN_VALUE") $AUTHOR_NOTE"
    fi
    if [ ${#JSON_IMAGES[@]} -gt 0 ]; then
        echo "  images $AUTHOR_NOTE:"
        for image in "${JSON_IMAGES[@]}"; do
            echo "    $(module_sanitize "$image")"
        done
    fi
    print_findings
    print_catalog_part "$origin"
}

# --- Report of a module that is only in the catalog --------------------------------------

# show_catalog_only
# One entry, or a refusal: not found (no catalog, no entry) or ambiguous.
show_catalog_only() {
    local out status=0 src line candidate
    report_catalog_read
    if [ -z "$CATALOG_EXISTS" ]; then
        refuse_not_found "$ARG"
    fi
    out="$(sources_resolve "$ARG" ${CATALOG_SPECS[@]+"${CATALOG_SPECS[@]}"})" || status=$?
    case "$status" in
        0) ;;
        3)
            module_sanitize "$PREFIX: $NAME is offered by several sources; use <source>/<name>:" >&2
            while IFS=$'\t' read -r candidate line; do
                [ -n "$candidate" ] || continue
                module_sanitize "  $candidate $line" >&2
            done <<< "$out"
            exit 1
            ;;
        *) refuse_not_found "$ARG" ;;
    esac
    module_sanitize "$NAME"
    echo "  installed: no"
    IFS=$'\t' read -r src _ _ _ _ <<< "$out"
    print_resolved "$src" "" "$NAME" "$out"
}

# --- Main --------------------------------------------------------------------------

if present "$MAPS/$NAME.json" || has_folder "$NAME"; then
    show_installed
else
    show_catalog_only
fi
exit 0
