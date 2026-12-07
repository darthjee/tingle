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
#   module_snapshot <source_tree> <dest_dir>
#     The snapshot step: walks <source_tree> once, refusing a special file
#     (FIFO, socket, device) or an unreadable entry, then copies its contents
#     with cp -RP (symlinks kept, never followed) into <dest_dir>, an existing
#     empty private folder (mktemp -d, outside the install root). Folders of
#     the copy are made owner-writable so it can always be deleted. Returns
#     non-zero (message on stderr) on a refusal or a failed copy; the caller
#     removes <dest_dir>, which may then hold a partial copy.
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

# Internal state of one run, filled by the checks (not part of the
# interface).
MODULE_ROOT_P=""
MODULE_SOURCE_P=""
MODULE_NAME=""
MODULE_CMDS=()
MODULE_PATHS=()
MODULE_CORE_NAMES=()
MODULE_JSON_MIN_STATE=""
MODULE_JSON_MIN_VALUE=""
MODULE_JSON_MIN_ABOVE=""
MODULE_JSON_VERSION_TYPE=""
MODULE_JSON_DESCRIPTION_TYPE=""
MODULE_INSTALLED_VERSION=""
MODULE_HAS_MAP=""
MODULE_HAS_FOLDER=""
# "1" under --check when the recovery step would roll a lone .tingle-old
# back: the checks then see the folder as present.
MODULE_SIM_RECOVER=""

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

# module_warn <text...>
# The same line as module_refuse, for a warning that does not stop the run.
module_warn() {
    module_refuse "$@"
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

# --- Check 0 and the snapshot ------------------------------------------------

# module_resolve <dir>
# Prints the physical path of folder <dir> (cd ... && pwd -P); non-zero when
# it cannot be entered.
module_resolve() {
    local dir="$1"
    case "$dir" in
        -*) dir="./$dir" ;;
    esac
    (CDPATH='' cd -- "$dir" 2>/dev/null && pwd -P)
}

# module_check_source <install_root> <source>
# Check 0. Refuses a source that is missing or is not a folder (a regular
# file gets the unzip hint), and a source whose physical path equals, is
# inside or contains the install root's. Reads nothing in the source. Sets
# MODULE_ROOT_P and MODULE_SOURCE_P to the two physical paths.
module_check_source() {
    local root="$1" source="$2" root_p source_p r s
    if [ -z "$source" ] || [ ! -d "$source" ]; then
        if [ -n "$source" ] && [ -f "$source" ]; then
            module_refuse "$source is not a directory; unzip it and pass the folder"
        else
            module_refuse "$source is not a directory"
        fi
        return 1
    fi
    if ! source_p="$(module_resolve "$source")" || [ -z "$source_p" ]; then
        module_refuse "$source is not readable; fix its permissions"
        return 1
    fi
    if [ -z "$root" ] || ! root_p="$(module_resolve "$root")" || [ -z "$root_p" ]; then
        module_refuse "the install root $root is not a directory; nothing was changed"
        return 1
    fi
    r="${root_p%/}/"
    s="${source_p%/}/"
    case "$r" in
        "$s"*)
            module_refuse "$source overlaps the install root $root; use a folder outside it"
            return 1
            ;;
    esac
    case "$s" in
        "$r"*)
            module_refuse "$source overlaps the install root $root; use a folder outside it"
            return 1
            ;;
    esac
    MODULE_ROOT_P="$root_p"
    MODULE_SOURCE_P="$source_p"
    return 0
}

# module_dirs_owner_writable <dir>
# Adds u+w to <dir> and every folder under it (never a file, never through a
# symlink), so the tree can always be deleted.
module_dirs_owner_writable() {
    find "$1" -type d -exec chmod u+w {} + 2>/dev/null
}

# module_rm_tree <path>
# Deletes <path> (a file, a symlink or a whole tree; a symlink is never
# followed), first making its folders owner-writable. Non-zero on failure.
module_rm_tree() {
    local path="$1"
    if [ ! -e "$path" ] && [ ! -L "$path" ]; then
        return 0
    fi
    if [ -d "$path" ] && [ ! -L "$path" ]; then
        module_dirs_owner_writable "$path"
    fi
    rm -rf -- "$path" 2>/dev/null || true
    [ ! -e "$path" ] && [ ! -L "$path" ]
}

module_snapshot() {
    local source="$1" dest="$2" src entry
    if ! src="$(module_resolve "$source")" || [ -z "$src" ]; then
        module_refuse "$source is not readable; fix its permissions"
        return 1
    fi
    if [ -z "$dest" ] || [ ! -d "$dest" ] || [ -L "$dest" ]; then
        module_refuse "could not use the temporary folder $dest; nothing was changed"
        return 1
    fi
    # One walk: special files and unreadable entries are refused before
    # anything is copied. Symlinks are kept as they are (check 8 refuses
    # them) and never followed.
    while IFS= read -r -d '' entry; do
        if [ -L "$entry" ]; then
            continue
        elif [ -d "$entry" ]; then
            if [ ! -r "$entry" ] || [ ! -x "$entry" ]; then
                module_refuse "$entry is not readable; fix its permissions"
                return 1
            fi
        elif [ -f "$entry" ]; then
            if [ ! -r "$entry" ]; then
                module_refuse "$entry is not readable; fix its permissions"
                return 1
            fi
        else
            module_refuse "$entry is not a regular file or folder"
            return 1
        fi
    done < <(find "$src" -print0 2>/dev/null)
    if ! cp -RP -- "$src/." "$dest/" 2>/dev/null; then
        module_refuse "could not copy $source into a temporary folder; nothing was changed"
        return 1
    fi
    # Folders the module ships read-only (0555) must not block the cleanup.
    module_dirs_owner_writable "$dest"
    return 0
}

# --- Checks 1 to 10, on the snapshot -----------------------------------------

# module_check_map <tree>
# Check 1. Reads <tree>/commands.json through read_command_map and refuses a
# missing map, one that is not a valid command map, one that declares no
# command, and a command with an empty path or short_help. Sets MODULE_CMDS
# and MODULE_PATHS (parallel arrays, in map order).
module_check_map() {
    local map="$1/commands.json" header name path short_help long_help
    MODULE_CMDS=()
    MODULE_PATHS=()
    if [ -L "$map" ]; then
        module_refuse "commands.json is a symlink; a module may not ship symlinks"
        return 1
    fi
    if [ ! -e "$map" ]; then
        module_refuse "commands.json not found at the root of the module; add the command map"
        return 1
    fi
    if [ ! -f "$map" ]; then
        module_refuse "commands.json: not a valid command map; fix commands.json in the module"
        return 1
    fi
    {
        if ! IFS= read -r -d '' header || [ "$header" != "ok" ]; then
            module_refuse "commands.json: not a valid command map; fix commands.json in the module"
            return 1
        fi
        while IFS= read -r -d '' name \
            && IFS= read -r -d '' path \
            && IFS= read -r -d '' short_help \
            && IFS= read -r -d '' long_help; do
            if [ -z "$path" ]; then
                module_refuse "commands.json: command '$name' has no path; fix commands.json in the module"
                return 1
            fi
            if [ -z "$short_help" ]; then
                module_refuse "commands.json: command '$name' has no short_help; fix commands.json in the module"
                return 1
            fi
            MODULE_CMDS+=("$name")
            MODULE_PATHS+=("$path")
        done
    } < <(read_command_map "$map")
    if [ ${#MODULE_CMDS[@]} -eq 0 ]; then
        module_refuse "commands.json: declares no commands; fix commands.json in the module"
        return 1
    fi
    return 0
}

# One jq process reads module.json for checks 2, 2a and 2b. NUL-terminated
# fields: "ok", the type of name, name (NUL replaced with ?), the state of
# min_tingle_version (absent, valid or invalid), its value (the string when
# valid, compact JSON when not), "above" or "" (the minimum against $inst,
# compared per component as integers), the type of version, the type of
# description. Nothing at all when the file is not a single JSON object.
MODULE_JSON_PROGRAM='
  def plain: explode | map(if . == 0 then 63 else . end) | implode;
  def digits: length > 0 and (explode | all(.[]; . >= 48 and . <= 57));
  def xyz: type == "string" and (split(".") | length == 3 and all(.[]; digits));
  def vtype($k): if has($k) then (.[$k] | type) else "absent" end;
  if length == 1 and (.[0] | type) == "object" then
    .[0] as $m
    | "ok",
      ($m | vtype("name")),
      (if ($m.name | type) == "string" then $m.name | plain else "" end),
      (if ($m | has("min_tingle_version")) | not then "absent", "", ""
       elif ($m.min_tingle_version | xyz) then
         "valid", $m.min_tingle_version,
         (if ($inst | xyz)
             and ($m.min_tingle_version | split(".") | map(tonumber))
                 > ($inst | split(".") | map(tonumber))
          then "above" else "" end)
       else "invalid", ($m.min_tingle_version | tojson), "" end),
      ($m | vtype("version")),
      ($m | vtype("description"))
  else error("not an object") end
  | tostring + "\u0000"'

# module_installed_version <install_root>
# Prints the installed tingle version (<root>/tingle.json "version") when it
# is a plain X.Y.Z string; prints nothing when it is unknown.
module_installed_version() {
    local json="$1/tingle.json" version
    if [ ! -f "$json" ] || [ -L "$json" ]; then
        return 0
    fi
    version="$(jq -j 'if type == "object" and (.version | type) == "string"
        then .version else empty end' "$json" 2>/dev/null)" || return 0
    if module_version_is_plain "$version"; then
        printf '%s' "$version"
    fi
    return 0
}

# module_version_is_plain <text>
# Succeeds when <text> matches ^[0-9]+\.[0-9]+\.[0-9]+$ (ASCII digits only).
module_version_is_plain() {
    local LC_ALL=C rest="$1" part i
    for i in 1 2 3; do
        if [ "$i" -lt 3 ]; then
            case "$rest" in
                *.*) part="${rest%%.*}"; rest="${rest#*.}" ;;
                *) return 1 ;;
            esac
        else
            part="$rest"
        fi
        case "$part" in
            ''|*[!0123456789]*) return 1 ;;
        esac
    done
    return 0
}

# module_check_names <install_root> <tree>
# Check 2. Reads <tree>/module.json (also for checks 2a and 2b) and refuses a
# missing one, one whose root is not a JSON object, one with no string name,
# a name failing module_name_is_valid, and a command name failing
# command_name_is_valid. Needs module_check_map first. Sets MODULE_NAME and
# the MODULE_JSON_* fields.
module_check_names() {
    local root="$1" json="$2/module.json" inst _nul i field
    local -a fields=()
    MODULE_NAME=""
    if [ -L "$json" ]; then
        module_refuse "module.json is a symlink; a module may not ship symlinks"
        return 1
    fi
    if [ ! -e "$json" ]; then
        module_refuse "module.json not found at the root of the module; add one with a string name"
        return 1
    fi
    inst="$(module_installed_version "$root")"
    if [ -f "$json" ] && ! IFS= read -r -d '' _nul < "$json"; then
        while IFS= read -r -d '' field; do
            fields+=("$field")
        done < <(jq -s -j --arg inst "$inst" "$MODULE_JSON_PROGRAM" "$json" 2>/dev/null)
    fi
    if [ ${#fields[@]} -ne 8 ] || [ "${fields[0]}" != "ok" ]; then
        module_refuse "module.json: not a JSON object; fix module.json in the module"
        return 1
    fi
    if [ "${fields[1]}" != "string" ]; then
        module_refuse "module.json: name is missing or not a string; fix module.json in the module"
        return 1
    fi
    if ! module_name_is_valid "${fields[2]}"; then
        module_refuse "invalid module name '${fields[2]}'"
        return 1
    fi
    MODULE_NAME="${fields[2]}"
    MODULE_JSON_MIN_STATE="${fields[3]}"
    MODULE_JSON_MIN_VALUE="${fields[4]}"
    MODULE_JSON_MIN_ABOVE="${fields[5]}"
    MODULE_JSON_VERSION_TYPE="${fields[6]}"
    MODULE_JSON_DESCRIPTION_TYPE="${fields[7]}"
    MODULE_INSTALLED_VERSION="$inst"
    for i in ${MODULE_CMDS[@]+"${!MODULE_CMDS[@]}"}; do
        if ! command_name_is_valid "${MODULE_CMDS[$i]}"; then
            module_refuse "commands.json: invalid or reserved command name '${MODULE_CMDS[$i]}'; fix commands.json in the module"
            return 1
        fi
    done
    return 0
}

# module_check_compat
# Check 2a, on the fields module_check_names read. No key passes; an invalid
# value or a minimum above the installed version is refused; an unknown
# installed version skips the check with a warning.
module_check_compat() {
    case "$MODULE_JSON_MIN_STATE" in
        absent) return 0 ;;
        invalid)
            module_refuse "$MODULE_NAME has an invalid min_tingle_version $MODULE_JSON_MIN_VALUE; use a plain X.Y.Z version"
            return 1
            ;;
    esac
    if [ -z "$MODULE_INSTALLED_VERSION" ]; then
        module_warn "cannot check min_tingle_version of $MODULE_NAME: tingle version unknown"
        return 0
    fi
    if [ "$MODULE_JSON_MIN_ABOVE" = "above" ]; then
        module_refuse "$MODULE_NAME requires tingle >= $MODULE_JSON_MIN_VALUE; this is tingle $MODULE_INSTALLED_VERSION. Run 'tingle update' first."
        return 1
    fi
    return 0
}

# module_check_metadata
# Check 2b: version, then description, must be strings when present. The
# value is never printed.
module_check_metadata() {
    case "$MODULE_JSON_VERSION_TYPE" in
        absent|string) ;;
        *)
            module_refuse "module.json: version is not a string; fix module.json in the module"
            return 1
            ;;
    esac
    case "$MODULE_JSON_DESCRIPTION_TYPE" in
        absent|string) ;;
        *)
            module_refuse "module.json: description is not a string; fix module.json in the module"
            return 1
            ;;
    esac
    return 0
}

# module_check_reserved <install_root>
# Check 3: the module name is a core command name (runtime-derived from
# commands/*.json) or a hub verb. Sets MODULE_CORE_NAMES.
module_check_reserved() {
    local root="$1" name core
    MODULE_CORE_NAMES=()
    if ! core="$(module_core_names "$root")"; then
        return 1
    fi
    while IFS= read -r name; do
        [ -n "$name" ] && MODULE_CORE_NAMES+=("$name")
    done <<< "$core"
    case "$MODULE_NAME" in
        help|resolve|commands)
            module_refuse "module name '$MODULE_NAME' is reserved"
            return 1
            ;;
    esac
    for name in ${MODULE_CORE_NAMES[@]+"${MODULE_CORE_NAMES[@]}"}; do
        if [ "$name" = "$MODULE_NAME" ]; then
            module_refuse "module name '$MODULE_NAME' is reserved"
            return 1
        fi
    done
    return 0
}

# module_check_installed <install_root>
# Check 4. A symlinked half (even dangling) is refused, even with --replace.
# Without MODULE_REPLACE, either half refuses: already installed, orphan map
# or orphan folder. Sets MODULE_HAS_MAP and MODULE_HAS_FOLDER. Under a
# simulated recovery (MODULE_SIM_RECOVER=1) the folder counts as present.
module_check_installed() {
    local root="$1" map folder
    map="$root/commands/vendor/$MODULE_NAME.json"
    folder="$root/vendor/$MODULE_NAME"
    MODULE_HAS_MAP=""
    MODULE_HAS_FOLDER=""
    if [ -L "$map" ]; then
        module_refuse "commands/vendor/$MODULE_NAME.json is a symlink; tingle does not replace through a symlink, use tingle module remove $MODULE_NAME to unlink it (the target is not touched)"
        return 1
    fi
    if [ -L "$folder" ]; then
        module_refuse "vendor/$MODULE_NAME is a symlink; tingle does not replace through a symlink, use tingle module remove $MODULE_NAME to unlink it (the target is not touched)"
        return 1
    fi
    if [ -e "$map" ]; then
        MODULE_HAS_MAP=1
    fi
    if [ -e "$folder" ] || [ -n "$MODULE_SIM_RECOVER" ]; then
        MODULE_HAS_FOLDER=1
    fi
    if [ -n "$MODULE_REPLACE" ]; then
        return 0
    fi
    if [ -n "$MODULE_HAS_MAP" ] && [ -n "$MODULE_HAS_FOLDER" ]; then
        module_refuse "$MODULE_NAME is already installed; use --replace to replace it"
        return 1
    fi
    if [ -n "$MODULE_HAS_MAP" ]; then
        module_refuse "$MODULE_NAME has an orphan map; use --replace to replace it, or tingle module remove $MODULE_NAME"
        return 1
    fi
    if [ -n "$MODULE_HAS_FOLDER" ]; then
        module_refuse "$MODULE_NAME has an orphan folder vendor/$MODULE_NAME/; use --replace to replace it, or tingle module remove $MODULE_NAME"
        return 1
    fi
    return 0
}

# module_check_collisions <install_root>
# Check 5. A command name is refused when a core map registers it, or when
# any other installed vendor map declares it (skipped by the loader or not,
# orphan or not). The map of the name being installed or replaced never
# counts. Names failing command_name_is_valid and unparsable maps claim
# nothing. Needs module_check_reserved first (MODULE_CORE_NAMES).
module_check_collisions() {
    local root="$1" file owner header name path short_help long_help i core
    local -a owners=() claimed=()
    for file in "$root"/commands/vendor/*.json; do
        # Never read through a symlink, and never open a FIFO.
        if [ -L "$file" ] || [ ! -f "$file" ]; then
            continue
        fi
        owner="${file##*/}"
        owner="${owner%.json}"
        if [ "$owner" = "$MODULE_NAME" ]; then
            continue
        fi
        {
            if IFS= read -r -d '' header && [ "$header" = "ok" ]; then
                while IFS= read -r -d '' name \
                    && IFS= read -r -d '' path \
                    && IFS= read -r -d '' short_help \
                    && IFS= read -r -d '' long_help; do
                    if command_name_is_valid "$name"; then
                        owners+=("$owner")
                        claimed+=("$name")
                    fi
                done
            fi
        } < <(read_command_map "$file")
    done
    for name in "${MODULE_CMDS[@]}"; do
        for core in ${MODULE_CORE_NAMES[@]+"${MODULE_CORE_NAMES[@]}"}; do
            if [ "$core" = "$name" ]; then
                module_refuse "command '$name' is already provided by core"
                return 1
            fi
        done
        for i in ${claimed[@]+"${!claimed[@]}"}; do
            if [ "${claimed[$i]}" = "$name" ]; then
                owner="${owners[$i]}"
                module_refuse "command '$name' is already provided by $owner; $owner may be skipped by the loader, see tingle module list; to free the name use tingle module remove $owner"
                return 1
            fi
        done
    done
    return 0
}

# module_check_paths
# Check 6: every path passes command_path_is_safe for MODULE_NAME.
module_check_paths() {
    local i
    for i in "${!MODULE_CMDS[@]}"; do
        if ! command_path_is_safe "$MODULE_NAME" "${MODULE_PATHS[$i]}"; then
            module_refuse "commands.json: unsafe path for '${MODULE_CMDS[$i]}'; every path must start with vendor/$MODULE_NAME/"
            return 1
        fi
    done
    return 0
}

# module_check_files <tree>
# Check 7: every referenced file exists in <tree>, is a regular file and is
# executable. Needs module_check_paths first.
module_check_files() {
    local tree="$1" i rel
    for i in "${!MODULE_CMDS[@]}"; do
        rel="${MODULE_PATHS[$i]#vendor/"$MODULE_NAME"/}"
        if [ ! -f "$tree/$rel" ]; then
            module_refuse "$rel (command '${MODULE_CMDS[$i]}') is missing or not a regular file; fix the module"
            return 1
        fi
        if [ ! -x "$tree/$rel" ]; then
            module_refuse "$rel (command '${MODULE_CMDS[$i]}') is not executable; set its execute bit in the module"
            return 1
        fi
    done
    return 0
}

# module_check_tree <tree>
# Checks 8 and 9 in one walk: no symlink anywhere (8); no top-level entry
# named .tingle-*, and no newline in any file or folder name (9). Entries are
# named relative to the module tree.
module_check_tree() {
    local tree="$1" entry rel symlink="" newline="" reserved=""
    while IFS= read -r -d '' entry; do
        [ "$entry" = "$tree" ] && continue
        rel="${entry#"$tree"/}"
        if [ -z "$symlink" ] && [ -L "$entry" ]; then
            symlink="$rel"
        fi
        case "$rel" in
            .tingle-*/*) ;;
            .tingle-*) [ -z "$reserved" ] && reserved="$rel" ;;
        esac
        case "$rel" in
            *$'\n'*) [ -z "$newline" ] && newline="$rel" ;;
        esac
    done < <(find "$tree" -print0 2>/dev/null)
    if [ -n "$symlink" ]; then
        module_refuse "$symlink is a symlink; a module may not ship symlinks"
        return 1
    fi
    if [ -n "$reserved" ]; then
        module_refuse "$reserved is a reserved name (.tingle-*); remove it from the module"
        return 1
    fi
    if [ -n "$newline" ]; then
        module_refuse "$newline holds a newline in its name; rename it"
        return 1
    fi
    return 0
}

# module_check_root_writable <install_root>
# The first part of check 10, run before the lock is taken.
module_check_root_writable() {
    if [ ! -w "$1" ]; then
        module_refuse "$1 is not writable; fix its permissions"
        return 1
    fi
    return 0
}

# module_check_vendor_writable <install_root>
# The rest of check 10, run after the lock and the recovery step: vendor/
# and commands/vendor/, or, when one is absent, the folder that would create
# it (the install root, or commands/).
module_check_vendor_writable() {
    local root="$1" dir
    for dir in "$root/vendor" "$root/commands/vendor"; do
        if [ ! -e "$dir" ] && [ ! -L "$dir" ]; then
            dir="${dir%/*}"
        fi
        if [ ! -w "$dir" ]; then
            module_refuse "$dir is not writable; fix its permissions"
            return 1
        fi
    done
    return 0
}
