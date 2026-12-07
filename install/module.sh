#!/usr/bin/env bash
#
# module.sh - Sourced helper library holding the guard chain and the write
# procedure of `tingle module` (docs/agents/specs/module/install-guard.md).
# Every `tingle module` subcommand sources it; install/installer.sh does not.
#
# This file only defines functions and a few empty globals: it sets no shell
# options and runs nothing when sourced, apart from sourcing its own
# dependencies, install/manifest.sh (tingle_sha256) and install/lock.sh (the
# write lock shared with `tingle update`), from its own folder. Sourcing it
# twice is harmless. Bash 3.2 compatible: no associative arrays, no mapfile.
#
# JQ_MAP_PROGRAM, read_command_map, module_name_is_valid,
# command_name_is_valid and command_path_is_safe are byte-identical copies of
# bin/tingle's (a test compares the text): edit both copies together.
#
# Request globals, declared empty here; callers set them AFTER sourcing:
#   MODULE_REPLACE         "1" or empty: --replace
#   MODULE_FORCE           "1" or empty: --force (only with --replace)
#   MODULE_DRY_RUN         "1" or empty: --check (write nothing, take no lock)
#   MODULE_ORIGIN          "path", "default" or a source name
#   MODULE_ORIGIN_VERSION  the catalog entry's version (install by name)
#   MODULE_ORIGIN_SHA256   the catalog entry's sha256 (install by name)
#   MODULE_CLEANUP_PATHS   bash array of temporary paths the orchestrator's
#                          trap removes
#
# Functions (the whole interface; every other function is internal):
#
#   read_command_map <file>
#     The map reader (README "Map reading contract"): NUL-terminated fields,
#     "ok" then name, path, short_help, long_help per command; nothing at
#     all for a file that is not a valid command map.
#
#   module_name_is_valid <name>, command_name_is_valid <name>,
#   command_path_is_safe <module> <path>
#     The name and path checks (README "Naming", "The `path` rule").
#

# shellcheck source=SCRIPTDIR/manifest.sh
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/manifest.sh"
# shellcheck source=SCRIPTDIR/lock.sh
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lock.sh"

# The request (see the header). Plain shell globals, never exported.
MODULE_REPLACE=""
MODULE_FORCE=""
MODULE_DRY_RUN=""
MODULE_ORIGIN=""
MODULE_ORIGIN_VERSION=""
MODULE_ORIGIN_SHA256=""
MODULE_CLEANUP_PATHS=()

# The subcommand named in every message prefix ("install" or "remove").
MODULE_VERB="install"

# Name checks (docs/agents/specs/module/README.md, "Naming"). ASCII only,
# whatever the caller's locale. bin/tingle holds a byte-identical copy.
module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

command_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9_-]*) return 1 ;;
        help|resolve|commands) return 1 ;;
    esac
    return 0
}

# The `path` rule for vendor commands (README, "The `path` rule").
command_path_is_safe() {
    local module="$1" path="$2"

    case "$path" in
        "vendor/$module/"?*) ;;
        *) return 1 ;;
    esac

    case "/$path/" in
        */../*|*//*) return 1 ;;
    esac

    return 0
}

# Map reading contract (README, "Map reading contract"): one jq process per
# map, NUL-terminated fields: "ok", then name, path, short_help, long_help
# for each command. No output at all for a file that is not a valid map.
JQ_MAP_PROGRAM='
  def isctl: . < 32 or (. >= 127 and . < 160);
  def hasctl: explode | any(.[]; isctl);
  def field($k): if has($k) and .[$k] != null then .[$k] else "" end;
  def clean($keep): explode
    | map(. as $c | if ($c | isctl) and ($keep | index([$c]) | not) then 63 else $c end)
    | implode;
  if length == 1 and (.[0] | type) == "object"
     and all(.[0] | to_entries[];
           (.key | hasctl | not)
           and (.value | type) == "object"
           and all(("path", "short_help", "long_help") as $k | .value | field($k); type == "string")
           and (.value | field("path") | hasctl | not))
  then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | field("path"), (field("short_help") | clean([])), (field("long_help") | clean([9, 10]))))
  else error("not a command map") end
  | tostring + "\u0000"'

read_command_map() {
    local _nul
    # A raw NUL byte: refuse the file whatever the jq version (deviation 22).
    if IFS= read -r -d '' _nul < "$1"; then
        return 0
    fi
    jq -s -j "$JQ_MAP_PROGRAM" "$1" 2>/dev/null
}

# module_sanitize <text>
# Prints <text> with every control character (C0, DEL, and C1 in its UTF-8
# encoding) replaced with "?", whatever the locale (README "Untrusted text on
# the terminal").
module_sanitize() {
    local LC_ALL=C text="$1" c1=$'\xc2[\x80-\x9f]'
    text="${text//$c1/?}"
    text="${text//[[:cntrl:]]/?}"
    printf '%s\n' "$text"
}

# module_refuse <text...>
# Prints "tingle module <verb>: <text>" on stderr, sanitized. Callers pass
# untrusted values as they are: the whole line goes through module_sanitize,
# and tingle's own texts hold no control character.
module_refuse() {
    module_sanitize "tingle module $MODULE_VERB: $*" >&2
}

# module_core_names <install_root>
# Prints the command names the core maps (commands/*.json) register, one per
# line, read by the hub's rules (byte order of the file names, every map
# through read_command_map). Refuses (status 1, message on stderr) when there
# is no core map or one of them is not a valid command map.
module_core_names() {
    local root="$1" file header name path short_help long_help found=""
    local -a files=()
    while IFS= read -r file; do
        files+=("$file")
    done < <(
        for file in "$root"/commands/*.json; do
            if [ -e "$file" ] || [ -L "$file" ]; then
                printf '%s\n' "$file"
            fi
        done | LC_ALL=C sort
    )
    for file in ${files[@]+"${files[@]}"}; do
        found=1
        {
            if ! IFS= read -r -d '' header || [ "$header" != "ok" ]; then
                module_refuse "cannot read the core command map" \
                    "commands/${file##*/}; run tingle update to repair it"
                return 1
            fi
            while IFS= read -r -d '' name \
                && IFS= read -r -d '' path \
                && IFS= read -r -d '' short_help \
                && IFS= read -r -d '' long_help; do
                [ -n "$name" ] && printf '%s\n' "$name"
            done
        } < <(read_command_map "$file")
    done
    if [ -z "$found" ]; then
        module_refuse "no core command map found in commands/; run tingle" \
            "update to repair it"
        return 1
    fi
    return 0
}
