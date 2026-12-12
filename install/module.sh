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
#   MODULE_PRUNE_IMAGES    "1" or empty: --prune-images (remove, or install with
#                          --replace)
#   MODULE_DRY_RUN         "1" or empty: --check (write nothing, take no lock)
#   MODULE_ORIGIN          "path", "default" or a source name
#   MODULE_ORIGIN_VERSION  the catalog entry's version (install by name)
#   MODULE_ORIGIN_SHA256   the catalog entry's sha256 (install by name)
#   MODULE_EXPECTED_NAME   the catalog entry's name (install by name), or
#                          empty: when set, module.json's name must equal it
#   MODULE_CLEANUP_PATHS   bash array of temporary paths the orchestrator's
#                          trap removes
#
# Functions (the whole interface; every other function is internal):
#
#   module_install_main <install_root> <source_tree>
#     Orchestrates `tingle module install`: check 0, the snapshot and the
#     install root's writability (outside the lock), then the lock, checks 1
#     and 2 (which read the target name from the snapshot), the recovery
#     step, checks 2a to 11 and the write procedure (or, with MODULE_DRY_RUN,
#     no lock, a simulated recovery and the "Would ..." line). Prints the
#     --path trust notice on stderr when MODULE_ORIGIN is "path" (or empty).
#     Right after check 2, refuses a module.json name that differs from
#     MODULE_EXPECTED_NAME when that is set (install by name).
#     Owns the single trap (EXIT, and INT and TERM through exit): rollback,
#     then tingle_lock_release, then removal of the snapshot and of
#     MODULE_CLEANUP_PATHS. Exits 0 or 1, never 2.
#
#   module_remove_main <install_root> <name>
#     Orchestrates `tingle module remove` (module-remove.md): the name check,
#     the install root's writability (outside the lock), then the lock, the
#     recovery step, the writability of vendor/ and commands/vendor/, the
#     lookup of the two halves, the drift guard (a missing, corrupt or
#     unsafe record, or a symlinked folder, does not need MODULE_FORCE) and
#     the removal order: delete the map, rename vendor/<name> to
#     vendor/.<name>.tingle-trash, delete the trash (a failure there is a
#     warning). Prints "Removed leftovers of <name>" when only the recovery
#     step deleted something. With MODULE_DRY_RUN: no lock, a simulated
#     recovery and the "Would remove ..." line, writing nothing. Reads
#     MODULE_FORCE and MODULE_DRY_RUN. Owns the same single trap as
#     module_install_main. Exits 0 or 1, never 2.
#
#   module_snapshot <source_tree> <dest_dir>
#     The snapshot step: walks <source_tree> once, refusing a special file
#     (FIFO, socket, device) or an unreadable entry, then copies its contents
#     with cp -RP (symlinks kept, never followed, rwx bits kept) to
#     <dest_dir>, which must not exist yet and whose parent is a private
#     folder (mktemp -d, outside the install root): the snapshot tree is
#     <dest_dir> itself. Folders of the copy are made owner-writable so it
#     can always be deleted. Returns non-zero (message on stderr) on a
#     refusal or a failed copy; the caller removes the private folder, which
#     may then hold a partial copy.
#
#   module_recover <install_root> <name> [--dry-run]
#     The recovery step, for <name> only, run under the lock before checks 1
#     to 11: rolls a lone vendor/.<name>.tingle-old/ back to vendor/<name>/,
#     or deletes it when vendor/<name>/ exists, then deletes any
#     vendor/.<name>.tingle-new/, vendor/.<name>.tingle-trash/ and
#     commands/vendor/.<name>.json.tingle-new. A staging entry that is a
#     symlink or of the wrong type is refused and nothing is deleted. With
#     --dry-run it writes nothing; when it would roll back, it prints
#     "Would recover <name> from an interrupted replacement" on stdout and
#     lets the checks see the recovered state. Returns non-zero (message on
#     stderr) on a refusal. Sets MODULE_RECOVERED_LEFTOVERS to "1" when it
#     deleted (or, with --dry-run, would delete) a leftover of <name>.
#
#   module_rehash <module_dir>
#     Compares <module_dir> with its .tingle-integrity.json. Prints
#     NUL-terminated "<kind>\t<path>" records (kind changed, missing or
#     extra), in record order with the extra entries last. Status 0: match;
#     1: drift (a changed or missing record); 2: the record is missing,
#     corrupt, of an unknown format or holds an unsafe path (empty,
#     absolute, "..", or through a symlinked folder), or <module_dir> is not
#     a folder: nothing on stdout, a reason on stderr, and no file opened
#     outside <module_dir>. A recorded path that is a symlink, a folder or
#     unreadable is "changed"; symlinks are never followed. One hashing
#     process per batch of files.
#
#   read_command_map <file>
#     The map reader (README "Map reading contract"): NUL-terminated fields,
#     "ok" then name, path, short_help, long_help per command; nothing at
#     all for a file that is not a valid command map.
#
#   module_read_images <module_json>, module_plan_prune <install_root> <name>
#   <declared...> -- [<keep_refs...>], module_prune_images
#     The image pruning of --prune-images (module-remove.md): read the
#     "images" key of a module.json (status 0 absent or valid, 2 malformed, 1
#     unreadable), decide which declared images to remove (docker preflight,
#     then the keep rules: not present, core image, still declared by the new
#     version, used by another module, in use by a container; nothing is
#     deleted) into MODULE_PRUNE_REFS, and delete them with `docker image rm`.
#     They use the docker CLI, and only when there is a candidate image.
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
MODULE_PRUNE_IMAGES=""
MODULE_DRY_RUN=""
MODULE_ORIGIN=""
MODULE_ORIGIN_VERSION=""
MODULE_ORIGIN_SHA256=""
MODULE_EXPECTED_NAME=""
MODULE_CLEANUP_PATHS=()

# Seconds the `docker info` preflight of --prune-images may take.
MODULE_DOCKER_TIMEOUT=10
# The image references module_plan_prune chose to remove.
MODULE_PRUNE_REFS=()
# The images a module.json declares, read by module_load_images.
MODULE_DECLARED_IMAGES=()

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
# "1" when module_recover deleted (or, under --dry-run, would delete) a
# leftover of the name: a .tingle-new, a .tingle-trash, a staged map, or a
# .tingle-old beside vendor/<name>/. A lone .tingle-old that is rolled back
# is not a leftover. Read by module_remove_main ("Removed leftovers of
# <name>"); install ignores it.
MODULE_RECOVERED_LEFTOVERS=""
# The paths of the module being written (module_set_paths).
MODULE_P_FOLDER=""
MODULE_P_MAP=""
MODULE_P_NEW=""
MODULE_P_OLD=""
MODULE_P_TRASH=""
MODULE_P_SMAP=""
# The write procedure's progress, read by module_rollback: the step reached
# (stage, aside, swap, map, cleanup, done), what failed, whether the old
# folder was moved aside, whether step 6 left .tingle-old behind, and the
# folders the run created.
MODULE_PHASE=""
MODULE_FAILED=""
MODULE_MOVED_ASIDE=""
MODULE_OLD_LEFT=""
MODULE_CREATED_DIRS=()
# The orchestrator's private temporary folder (the snapshot is its "tree"),
# and the recorded version of the module being replaced.
MODULE_TMP=""
MODULE_OLD_VERSION=""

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
# shellcheck disable=SC2016  # jq program: $vars are jq's, not the shell's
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
    # shellcheck disable=SC2034  # internal state, for later steps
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

# module_copy_tree <from> <to>
# cp -RP <from> <to> under umask 0, so the rwx bits are kept as shipped.
# cp runs from this shell (no subshell), so a test's PATH shim of cp signals
# the caller itself.
module_copy_tree() {
    local mask status=0
    mask="$(umask)"
    umask 0
    cp -RP -- "$1" "$2" 2>/dev/null || status=$?
    umask "$mask"
    return "$status"
}

module_snapshot() {
    local source="$1" dest="$2" src entry
    if ! src="$(module_resolve "$source")" || [ -z "$src" ]; then
        module_refuse "$source is not readable; fix its permissions"
        return 1
    fi
    if [ -z "$dest" ] || module_present "$dest" || [ ! -d "${dest%/*}" ]; then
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
    # umask 0: the copy keeps the rwx bits as shipped (the folder is private).
    if ! module_copy_tree "$src" "$dest"; then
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
# shellcheck disable=SC2016  # jq program: $vars are jq's, not the shell's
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
# is a plain X.Y.Z string; prints nothing when it is unknown. bin/tingle holds
# a byte-identical copy.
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

# module_check_expected_name
# Install by name (catalog.md "Fetch step contract"): when
# MODULE_EXPECTED_NAME is set, module.json's name (MODULE_NAME, read by
# module_check_names) must equal it, so a source cannot install something
# under another name. Runs before the recovery step: nothing is written.
module_check_expected_name() {
    [ -n "$MODULE_EXPECTED_NAME" ] || return 0
    [ "$MODULE_NAME" = "$MODULE_EXPECTED_NAME" ] && return 0
    module_refuse "$MODULE_EXPECTED_NAME: the downloaded module is named '$MODULE_NAME' in its module.json; the source's entry is inconsistent, nothing was installed"
    return 1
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
                # shellcheck disable=SC2034  # the read consumes the unused fourth field to keep the NUL stream in step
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

# --- Recovery step and write procedure ---------------------------------------

# module_set_paths <install_root> <name>
# Sets the paths of the module <name>: its folder and map, and its four
# staging entries (README "Layout").
module_set_paths() {
    local root="$1" name="$2"
    MODULE_P_FOLDER="$root/vendor/$name"
    MODULE_P_MAP="$root/commands/vendor/$name.json"
    MODULE_P_NEW="$root/vendor/.$name.tingle-new"
    MODULE_P_OLD="$root/vendor/.$name.tingle-old"
    MODULE_P_TRASH="$root/vendor/.$name.tingle-trash"
    MODULE_P_SMAP="$root/commands/vendor/.$name.json.tingle-new"
}

# module_present <path>
# Succeeds when <path> exists, a dangling symlink included.
module_present() {
    [ -e "$1" ] || [ -L "$1" ]
}

module_recover() {
    local root="$1" name="$2" dry="" entry rel
    MODULE_RECOVERED_LEFTOVERS=""
    if [ "${3:-}" = "--dry-run" ]; then
        dry=1
    fi
    if ! module_name_is_valid "$name"; then
        module_refuse "invalid module name '$name'"
        return 1
    fi
    module_set_paths "$root" "$name"
    # Validate every staging entry first: a symlink, or an entry of the wrong
    # type, refuses the run and nothing is deleted.
    for entry in "$MODULE_P_OLD" "$MODULE_P_NEW" "$MODULE_P_TRASH" "$MODULE_P_SMAP"; do
        module_present "$entry" || continue
        rel="${entry#"$root"/}"
        if [ -L "$entry" ]; then
            module_refuse "$rel is a symlink or not a folder; remove it by hand and retry"
            return 1
        fi
        if [ "$entry" = "$MODULE_P_SMAP" ]; then
            if [ ! -f "$entry" ]; then
                module_refuse "$rel is a symlink or not a folder; remove it by hand and retry"
                return 1
            fi
        elif [ ! -d "$entry" ]; then
            module_refuse "$rel is a symlink or not a folder; remove it by hand and retry"
            return 1
        fi
    done
    if [ -n "$dry" ]; then
        # Simulate: report a roll-back, and let the checks see its result.
        if [ -d "$MODULE_P_OLD" ] && ! module_present "$MODULE_P_FOLDER"; then
            MODULE_SIM_RECOVER=1
            printf 'Would recover %s from an interrupted replacement\n' "$name"
        elif [ -d "$MODULE_P_OLD" ] && [ ! -L "$MODULE_P_FOLDER" ]; then
            MODULE_RECOVERED_LEFTOVERS=1
        fi
        for entry in "$MODULE_P_NEW" "$MODULE_P_TRASH" "$MODULE_P_SMAP"; do
            if module_present "$entry"; then
                MODULE_RECOVERED_LEFTOVERS=1
            fi
        done
        return 0
    fi
    if [ -d "$MODULE_P_OLD" ]; then
        if ! module_present "$MODULE_P_FOLDER"; then
            # The swap never happened: roll the old folder back.
            if ! mv -- "$MODULE_P_OLD" "$MODULE_P_FOLDER" 2>/dev/null; then
                module_refuse "could not restore vendor/.$name.tingle-old to vendor/$name; fix the permissions of vendor/ and retry"
                return 1
            fi
        elif [ ! -L "$MODULE_P_FOLDER" ]; then
            # The swap happened: the old copy is no longer needed. (Beside a
            # symlinked vendor/<name>, which check 4 refuses, it is kept.)
            if ! module_rm_tree "$MODULE_P_OLD"; then
                module_refuse "could not delete vendor/.$name.tingle-old; fix its permissions and retry"
                return 1
            fi
            MODULE_RECOVERED_LEFTOVERS=1
        fi
    fi
    for entry in "$MODULE_P_NEW" "$MODULE_P_TRASH" "$MODULE_P_SMAP"; do
        if module_present "$entry"; then
            MODULE_RECOVERED_LEFTOVERS=1
        fi
        if ! module_rm_tree "$entry"; then
            module_refuse "could not delete ${entry#"$root"/}; fix its permissions and retry"
            return 1
        fi
    done
    return 0
}

# module_sha256_batch <file>...
# Prints one SHA-256 (64 lowercase hex) per <file>, in order, with the
# semantics of tingle_sha256 and one hashing process per batch of up to 500
# files (not one per file). Non-zero when a file cannot be hashed.
module_sha256_batch() {
    local file
    local -a chunk=()
    for file in "$@"; do
        chunk+=("$file")
        if [ ${#chunk[@]} -ge 500 ]; then
            module_sha256_chunk "${chunk[@]}" || return 1
            chunk=()
        fi
    done
    if [ ${#chunk[@]} -gt 0 ]; then
        module_sha256_chunk "${chunk[@]}" || return 1
    fi
    return 0
}

# module_sha256_chunk <file>...
# One batch of module_sha256_batch, with the tool tingle_sha256 uses. Falls
# back to tingle_sha256 per file when the batch fails.
module_sha256_chunk() {
    local out line count=0 file
    [ $# -gt 0 ] || return 0
    if command -v sha256sum >/dev/null 2>&1; then
        out="$(sha256sum -- "$@" 2>/dev/null)" || out=""
    else
        out="$(shasum -a 256 -- "$@" 2>/dev/null)" || out=""
    fi
    if [ -n "$out" ]; then
        while IFS= read -r line; do
            count=$((count + 1))
        done <<< "$out"
    fi
    if [ "$count" -eq $# ]; then
        while IFS= read -r line; do
            line="${line#\\}"
            printf '%s\n' "${line:0:64}"
        done <<< "$out"
        return 0
    fi
    for file in "$@"; do
        tingle_sha256 "$file" || return 1
    done
}

# module_write_record <dir>
# Hashes every regular file under <dir> (the staged copy) and writes
# <dir>/.tingle-integrity.json: format 1, the origin from MODULE_ORIGIN*
# (source "path": version and zip_sha256 null), and one entry per file in
# LC_ALL=C order, without the record itself. Names hold no newline (check 9).
module_write_record() {
    local dir="$1" record="$1/.tingle-integrity.json" list rel i source version zip
    local -a rels=() files=() hashes=()
    list="$(cd -- "$dir" && find . -type f -print | LC_ALL=C sort)" || return 1
    while IFS= read -r rel; do
        [ -n "$rel" ] || continue
        rel="${rel#./}"
        [ "$rel" = ".tingle-integrity.json" ] && continue
        rels+=("$rel")
        files+=("$dir/$rel")
    done <<< "$list"
    if [ ${#files[@]} -gt 0 ]; then
        while IFS= read -r i; do
            hashes+=("$i")
        done < <(module_sha256_batch "${files[@]}")
        [ ${#hashes[@]} -eq ${#files[@]} ] || return 1
    fi
    source="${MODULE_ORIGIN:-path}"
    version="$MODULE_ORIGIN_VERSION"
    zip="$MODULE_ORIGIN_SHA256"
    if [ "$source" = "path" ]; then
        version=""
        zip=""
    fi
    for i in ${rels[@]+"${!rels[@]}"}; do
        printf '%s  %s\n' "${hashes[$i]}" "${rels[$i]}"
    done | jq -n -R \
        --arg source "$source" --arg version "$version" --arg zip "$zip" '
        def orNull: if . == "" then null else . end;
        {
          format: 1,
          source: $source,
          version: ($version | orNull),
          zip_sha256: ($zip | orNull | if . == null then null else ascii_downcase end),
          files: [inputs | {path: .[66:], sha256: .[0:64]}]
        }' > "$record"
}

# module_stage <tree>
# Step 2: copies <tree> into vendor/.<name>.tingle-new/ keeping only the rwx
# bits (setuid, setgid and sticky stripped), adds u+w to every staged folder,
# then writes the integrity record inside it.
module_stage() {
    local tree="$1"
    module_present "$MODULE_P_NEW" && return 1
    module_copy_tree "$tree" "$MODULE_P_NEW" || return 1
    chmod -R a-st "$MODULE_P_NEW" 2>/dev/null || return 1
    module_dirs_owner_writable "$MODULE_P_NEW" || return 1
    module_write_record "$MODULE_P_NEW"
}

# module_make_dir <dir>
# Creates <dir> when absent and records it in MODULE_CREATED_DIRS, so a
# rollback can remove it again.
module_make_dir() {
    module_present "$1" && return 0
    mkdir -- "$1" 2>/dev/null || return 1
    MODULE_CREATED_DIRS+=("$1")
}

# module_write <install_root> <tree>
# The write procedure (steps 2 to 6), for MODULE_NAME, after every check
# passed and under the lock. Returns non-zero on a failed step, leaving
# MODULE_PHASE and MODULE_FAILED for module_rollback, which the
# orchestrator's EXIT trap runs. INT and TERM are ignored from step 3 on.
# A failed step 6 is not a failure: MODULE_OLD_LEFT is set instead.
module_write() {
    local root="$1" tree="$2"
    module_set_paths "$root" "$MODULE_NAME"
    MODULE_PHASE="stage"
    MODULE_FAILED="could not create vendor/ or commands/vendor/"
    module_make_dir "$root/vendor" || return 1
    module_make_dir "$root/commands/vendor" || return 1

    MODULE_FAILED="could not stage $MODULE_NAME into vendor/.$MODULE_NAME.tingle-new/"
    module_stage "$tree" || return 1

    # Steps 3 to 5 are a few renames: they are not interrupted.
    trap '' INT TERM
    MODULE_PHASE="aside"
    if module_present "$MODULE_P_FOLDER"; then
        MODULE_FAILED="could not move vendor/$MODULE_NAME/ aside"
        mv -- "$MODULE_P_FOLDER" "$MODULE_P_OLD" 2>/dev/null || return 1
        MODULE_MOVED_ASIDE=1
    fi

    MODULE_PHASE="swap"
    MODULE_FAILED="could not move the new vendor/$MODULE_NAME/ into place"
    module_present "$MODULE_P_FOLDER" && return 1
    mv -- "$MODULE_P_NEW" "$MODULE_P_FOLDER" 2>/dev/null || return 1

    MODULE_PHASE="map"
    MODULE_FAILED="could not write commands/vendor/$MODULE_NAME.json"
    cp -- "$tree/commands.json" "$MODULE_P_SMAP" 2>/dev/null || return 1
    mv -f -- "$MODULE_P_SMAP" "$MODULE_P_MAP" 2>/dev/null || return 1

    MODULE_PHASE="cleanup"
    MODULE_FAILED=""
    if [ -n "$MODULE_MOVED_ASIDE" ] && ! module_rm_tree "$MODULE_P_OLD"; then
        MODULE_OLD_LEFT=1
    fi
    MODULE_PHASE="done"
    return 0
}

# module_rollback
# Undoes a failed or interrupted module_write, by MODULE_PHASE (install-guard
# "Failed write and rollback"), with INT and TERM ignored. Prints the
# refusal: "<what failed>; nothing was changed", or, when the rollback itself
# fails, what was left behind.
module_rollback() {
    local left="" rel
    trap '' INT TERM
    case "$MODULE_PHASE" in
        stage|aside)
            module_rm_tree "$MODULE_P_NEW" || left="$left $MODULE_P_NEW"
            ;;
        swap)
            if [ -n "$MODULE_MOVED_ASIDE" ] && ! module_present "$MODULE_P_FOLDER"; then
                mv -- "$MODULE_P_OLD" "$MODULE_P_FOLDER" 2>/dev/null \
                    || left="$left $MODULE_P_OLD"
            fi
            module_rm_tree "$MODULE_P_NEW" || left="$left $MODULE_P_NEW"
            ;;
        map)
            rm -f -- "$MODULE_P_SMAP" 2>/dev/null
            module_present "$MODULE_P_SMAP" && left="$left $MODULE_P_SMAP"
            if [ -n "$MODULE_MOVED_ASIDE" ]; then
                # Rename first: deleting in place could fail halfway and leave
                # half a folder where .tingle-old must go back.
                if mv -- "$MODULE_P_FOLDER" "$MODULE_P_TRASH" 2>/dev/null; then
                    mv -- "$MODULE_P_OLD" "$MODULE_P_FOLDER" 2>/dev/null \
                        || left="$left $MODULE_P_OLD"
                    module_rm_tree "$MODULE_P_TRASH" || left="$left $MODULE_P_TRASH"
                else
                    left="$left $MODULE_P_FOLDER $MODULE_P_OLD"
                fi
            else
                module_rm_tree "$MODULE_P_FOLDER" || left="$left $MODULE_P_FOLDER"
            fi
            ;;
        *)
            return 0
            ;;
    esac
    # Folders this run created, deepest first, only while empty.
    rel=${#MODULE_CREATED_DIRS[@]}
    while [ "$rel" -gt 0 ]; do
        rel=$((rel - 1))
        rmdir -- "${MODULE_CREATED_DIRS[$rel]}" 2>/dev/null || true
    done
    MODULE_CREATED_DIRS=()
    if [ -z "$left" ]; then
        module_refuse "$MODULE_FAILED; nothing was changed"
    else
        left="${left# }"
        module_refuse "$MODULE_FAILED; the rollback left${left:+ }$left behind; retry the install to clean it up"
    fi
    MODULE_PHASE=""
    return 0
}

# --- Re-hash, drift guard, dry run and the orchestrator ----------------------

# Reads an integrity record: "ok", then the path and the sha256 of every
# entry, NUL-terminated. Nothing at all when the record is not a single JSON
# object of format 1 whose files are objects with string fields, or when a
# path holds a NUL or a newline.
MODULE_RECORD_PROGRAM='
  if length == 1 and (.[0] | type) == "object"
     and (.[0].format | type) == "number" and .[0].format == 1
     and (.[0].files | type) == "array"
     and all(.[0].files[];
           type == "object"
           and (.path | type) == "string" and (.sha256 | type) == "string"
           and (.path | explode | any(.[]; . == 0 or . == 10) | not)
           and (.sha256 | explode | any(.[]; . == 0) | not))
  then "ok", (.[0].files[] | .path, .sha256)
  else error("not an integrity record") end
  | tostring + "\u0000"'

# module_record_path_is_safe <module_dir> <path>
# Succeeds when the recorded <path> is not empty, not absolute, holds no ".."
# component and goes through no symlinked folder under <module_dir>.
module_record_path_is_safe() {
    local dir="$1" path="$2" prefix=""
    case "$path" in
        ''|/*) return 1 ;;
    esac
    case "/$path/" in
        */../*) return 1 ;;
    esac
    while :; do
        case "$path" in
            */*) ;;
            *) return 0 ;;
        esac
        prefix="$prefix${path%%/*}"
        path="${path#*/}"
        if [ -L "$dir/$prefix" ]; then
            return 1
        fi
        prefix="$prefix/"
    done
}

module_rehash() {
    local dir="$1" record="$1/.tingle-integrity.json" header path sha i
    local status=0 line _nul
    local -a paths=() shas=() kinds=() files=() indexes=() hashes=()
    if [ -L "$dir" ] || [ ! -d "$dir" ]; then
        echo "module_rehash: $(module_sanitize "$dir") is not a folder" >&2
        return 2
    fi
    if [ -L "$record" ] || ! module_present "$record"; then
        if [ -L "$record" ]; then
            echo "module_rehash: the integrity record is a symlink" >&2
        else
            echo "module_rehash: the integrity record is missing" >&2
        fi
        return 2
    fi
    if [ ! -f "$record" ] || [ ! -r "$record" ] \
        || IFS= read -r -d '' _nul < "$record"; then
        echo "module_rehash: the integrity record is corrupt" >&2
        return 2
    fi
    {
        if IFS= read -r -d '' header && [ "$header" = "ok" ]; then
            while IFS= read -r -d '' path && IFS= read -r -d '' sha; do
                paths+=("$path")
                shas+=("$sha")
            done
        fi
    } < <(jq -s -j "$MODULE_RECORD_PROGRAM" "$record" 2>/dev/null)
    if [ "${header:-}" != "ok" ]; then
        echo "module_rehash: the integrity record is corrupt or of an unknown format" >&2
        return 2
    fi
    # Every path is validated before any file is opened.
    for i in ${paths[@]+"${!paths[@]}"}; do
        if ! module_record_path_is_safe "$dir" "${paths[$i]}"; then
            echo "module_rehash: the integrity record holds an unsafe path" >&2
            return 2
        fi
    done
    for i in ${paths[@]+"${!paths[@]}"}; do
        path="$dir/${paths[$i]}"
        if [ -L "$path" ]; then
            kinds[i]="changed"
        elif ! module_present "$path"; then
            kinds[i]="missing"
        elif [ ! -f "$path" ] || [ ! -r "$path" ]; then
            kinds[i]="changed"
        else
            kinds[i]=""
            files+=("$path")
            indexes+=("$i")
        fi
    done
    if [ ${#files[@]} -gt 0 ]; then
        while IFS= read -r line; do
            hashes+=("$line")
        done < <(module_sha256_batch "${files[@]}")
    fi
    for i in ${indexes[@]+"${!indexes[@]}"}; do
        if [ "${hashes[$i]:-}" != "${shas[${indexes[$i]}]}" ]; then
            kinds[${indexes[$i]}]="changed"
        fi
    done
    for i in ${paths[@]+"${!paths[@]}"}; do
        if [ -n "${kinds[$i]}" ]; then
            printf '%s\t%s\0' "${kinds[$i]}" "${paths[$i]}"
            status=1
        fi
    done
    # Extra (unrecorded) entries, last, in LC_ALL=C order: run-time files,
    # never drift. The record itself is never an extra.
    while IFS= read -r line; do
        [ -n "$line" ] && printf 'extra\t%s\0' "$line"
    done < <(
        LC_ALL=C comm -23 \
            <(cd -- "$dir" && find . ! -type d -print 2>/dev/null \
                | sed 's|^\./||' | grep -v -x -F '.tingle-integrity.json' \
                | LC_ALL=C sort) \
            <(printf '%s\n' ${paths[@]+"${paths[@]}"} | LC_ALL=C sort)
    )
    return "$status"
}

# module_folder_to_check <install_root>
# Prints the folder the drift guard and the success line read: vendor/<name>,
# or, under a simulated recovery, the .tingle-old it would be rolled back from.
module_folder_to_check() {
    if [ -n "$MODULE_SIM_RECOVER" ]; then
        printf '%s\n' "$1/vendor/.$MODULE_NAME.tingle-old"
    else
        printf '%s\n' "$1/vendor/$MODULE_NAME"
    fi
}

# module_print_drift <rehash_out>
# Prints, on stderr, one indented "changed: <file>" or "missing: <file>" line
# per drift record of a module_rehash output file (extra entries are not
# drift), sanitized. Shared by install's and remove's drift guards.
module_print_drift() {
    local record kind path
    while IFS= read -r -d '' record; do
        kind="${record%%$'\t'*}"
        path="${record#*$'\t'}"
        case "$kind" in
            changed|missing)
                module_sanitize "  $kind: $path" >&2
                ;;
        esac
    done < "$1"
}

# module_check_drift <install_root>
# Check 11. With MODULE_REPLACE and a folder of the name present, re-hashes
# it: drift (a changed or missing recorded file) or a missing, corrupt or
# unknown-format record refuses the replacement, listing the files on
# stderr, unless MODULE_FORCE. Over an orphan map there is nothing to hash.
module_check_drift() {
    local root="$1" folder out status=0
    [ -n "$MODULE_REPLACE" ] || return 0
    [ -n "$MODULE_HAS_FOLDER" ] || return 0
    folder="$(module_folder_to_check "$root")"
    out="${MODULE_TMP:-${TMPDIR:-/tmp}}/rehash.$$"
    module_rehash "$folder" > "$out" 2>/dev/null || status=$?
    if [ "$status" -eq 0 ] || [ -n "$MODULE_FORCE" ]; then
        rm -f -- "$out"
        return 0
    fi
    module_refuse "$MODULE_NAME has local changes:"
    if [ "$status" -eq 1 ]; then
        module_print_drift "$out"
    elif [ -L "$folder/.tingle-integrity.json" ] \
        || module_present "$folder/.tingle-integrity.json"; then
        echo "  corrupt: .tingle-integrity.json" >&2
    else
        echo "  missing: .tingle-integrity.json" >&2
    fi
    echo "use --force to replace it anyway" >&2
    rm -f -- "$out"
    return 1
}

# module_old_version <install_root>
# Prints the recorded version of the module being replaced, or "-".
module_old_version() {
    local record version=""
    record="$(module_folder_to_check "$1")/.tingle-integrity.json"
    if [ -f "$record" ] && [ ! -L "$record" ]; then
        version="$(jq -j 'if type == "object" and (.version | type) == "string"
            then .version else empty end' "$record" 2>/dev/null)" || version=""
    fi
    printf '%s\n' "${version:--}"
}

# module_success_line <installed|would>
# Prints the success line of module-install.md ("Installed ...",
# "Replaced ..."), or its "Would install ..."/"Would replace ..." form.
module_success_line() {
    local mode="$1" cmds="" name origin="${MODULE_ORIGIN:-path}" new
    local install="Installed" replace="Replaced"
    if [ "$mode" = "would" ]; then
        install="Would install"
        replace="Would replace"
    fi
    while IFS= read -r name; do
        cmds="${cmds:+$cmds, }$name"
    done < <(printf '%s\n' "${MODULE_CMDS[@]}" | LC_ALL=C sort)
    new="${MODULE_ORIGIN_VERSION:--}"
    [ "$origin" = "path" ] && new="-"
    if [ -n "$MODULE_REPLACE" ] && { [ -n "$MODULE_HAS_MAP" ] || [ -n "$MODULE_HAS_FOLDER" ]; }; then
        module_sanitize "$replace $MODULE_NAME $MODULE_OLD_VERSION → $new from $origin (commands: $cmds)"
    elif [ "$origin" = "path" ]; then
        module_sanitize "$install $MODULE_NAME from path (commands: $cmds)"
    else
        module_sanitize "$install $MODULE_NAME $new from $origin (commands: $cmds)"
    fi
}

# module_lock_busy <install_root>
# Under --check: succeeds (and sets TINGLE_LOCK_HOLDER) when a live process
# holds the lock, without taking it or clearing a stale one.
module_lock_busy() {
    local lock="$1/.tingle-update.lock" pid
    module_present "$lock" || return 1
    pid="$(tingle_lock_pid "$lock")"
    if [ -n "$pid" ] && tingle_lock_pid_alive "$pid"; then
        TINGLE_LOCK_HOLDER="$pid"
        return 0
    fi
    return 1
}

# module_take_lock <install_root>
# Takes the write lock (a stale one is cleared with a message), or prints
# the busy refusal. Under --check it takes nothing and only reports a live
# lock.
module_take_lock() {
    local root="$1" lock="$1/.tingle-update.lock" status=0
    if [ -n "$MODULE_DRY_RUN" ]; then
        module_lock_busy "$root" || return 0
        status=1
    else
        # shellcheck disable=SC2329  # the hook tingle_lock_take calls
        tingle_lock_on_stale() {
            module_warn "clearing stale lock $1 (process ${2:-unknown} is not running)"
        }
        tingle_lock_take "$root" || status=$?
    fi
    case "$status" in
        0) return 0 ;;
        1)
            module_refuse "another tingle operation is in progress (pid $TINGLE_LOCK_HOLDER holds $lock); nothing was changed"
            module_sanitize "if no tingle operation is running, remove $lock by hand" >&2
            ;;
        *)
            module_refuse "could not take the lock $lock; nothing was changed"
            ;;
    esac
    return 1
}

# --- Image pruning (--prune-images) ------------------------------------------
# Selection algorithm of docs/agents/specs/module/module-remove.md: these
# functions only read and decide; module_prune_images is the only one that
# deletes, and only what module_plan_prune left in MODULE_PRUNE_REFS.

# module_read_images <module_json>
# Prints the entries of the "images" key of <module_json>, NUL-terminated, from
# one jq call. Status 0: the key is absent (nothing printed) or a valid list
# of non-empty strings; 2: the key is malformed (not an array, or an entry
# that is not a non-empty string, or one that holds a NUL), nothing printed;
# 1: the file is not a regular file (a symlink is never read), cannot be read,
# is not valid JSON or is not an object: treat it as "no images".
module_read_images() {
    local file="$1" out status=0
    if [ -L "$file" ] || [ ! -f "$file" ] || [ ! -r "$file" ]; then
        return 1
    fi
    if ! out="$(mktemp "${TMPDIR:-/tmp}/tingle-images.XXXXXX")" || [ -z "$out" ]; then
        return 1
    fi
    # halt_error codes: 3 not an object, 4 malformed key. A jq failure (a
    # file that is not JSON, for one) exits with 2 or 5, so no clash.
    jq -j '
        if type != "object" then (null | halt_error(3))
        elif has("images") | not then empty
        elif (.images | type) != "array"
            or (any(.images[]; (type != "string") or (. == "")
                or (index("\u0000") != null)))
        then (null | halt_error(4))
        else .images[] + "\u0000" end' "$file" > "$out" 2>/dev/null || status=$?
    case "$status" in
        0) cat -- "$out" ;;
        4) status=2 ;;
        *) status=1 ;;
    esac
    rm -f -- "$out"
    return "$status"
}

# module_docker_preflight
# Succeeds when the docker CLI is installed and `docker info` answers within
# MODULE_DOCKER_TIMEOUT seconds (10). macOS has no timeout(1): `docker info`
# runs in the background under a watchdog that kills it. Otherwise refuses
# (the "not installed" or "not running" message) and returns 1; nothing has
# been deleted at that point.
module_docker_preflight() {
    local pid ticks=0 limit=$((MODULE_DOCKER_TIMEOUT * 10)) status=0
    if ! command -v docker >/dev/null 2>&1; then
        module_refuse "--prune-images needs Docker, which is not installed; retry without --prune-images"
        return 1
    fi
    docker info >/dev/null 2>&1 < /dev/null &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        if [ "$ticks" -ge "$limit" ]; then
            kill "$pid" 2>/dev/null
            wait "$pid" 2>/dev/null
            status=1
            break
        fi
        sleep 0.1
        ticks=$((ticks + 1))
    done
    if [ "$status" -eq 0 ]; then
        wait "$pid" 2>/dev/null || status=$?
    fi
    if [ "$status" -ne 0 ]; then
        module_refuse "--prune-images needs Docker, which is not running; start it or retry without --prune-images"
        return 1
    fi
    return 0
}

# module_image_id <ref>
# Prints the ID of the local image <ref> (the reference goes after `--`), or
# returns 1 when there is none.
module_image_id() {
    local id
    id="$(docker image inspect --format '{{.Id}}' -- "$1" 2>/dev/null < /dev/null)" || return 1
    id="${id%%$'\n'*}"
    [ -n "$id" ] || return 1
    printf '%s\n' "$id"
}

# module_core_image_ids
# Prints, one per line, the IDs of the local images of a core repository
# (darthjee/tingle or darthjee/tingle_*, with or without a docker.io/ prefix),
# from one `docker image ls`.
module_core_image_ids() {
    local repo id
    while IFS=$'\t' read -r repo id; do
        repo="${repo#docker.io/}"
        case "$repo" in
            darthjee/tingle|darthjee/tingle_*)
                [ -n "$id" ] && printf '%s\n' "$id"
                ;;
        esac
    done < <(docker image ls --no-trunc --format '{{.Repository}}\t{{.ID}}' 2>/dev/null < /dev/null)
    return 0
}

# module_other_image_ids <install_root> <name>
# For every vendor/<other>/ with a valid name other than <name> (a
# dot-prefixed folder, such as a staging one, and a symlink are never read),
# prints "<id>\t<other>" for each image its module.json declares that
# resolves to a local image. A module.json that cannot be read or is
# malformed declares nothing here; an entry starting with "-" is ignored.
module_other_image_ids() {
    local root="$1" name="$2" dir other ref id
    for dir in "$root"/vendor/*; do
        [ -d "$dir" ] && [ ! -L "$dir" ] || continue
        other="${dir##*/}"
        [ "$other" != "$name" ] || continue
        module_name_is_valid "$other" || continue
        while IFS= read -r -d '' ref; do
            case "$ref" in -*) continue ;; esac
            if id="$(module_image_id "$ref")"; then
                printf '%s\t%s\n' "$id" "$other"
            fi
        done < <(module_read_images "$dir/module.json" 2>/dev/null)
    done
    return 0
}

# module_container_uses <id>
# Succeeds when a container (running or not) was created from image <id>.
module_container_uses() {
    local out
    out="$(docker ps -a -q --filter "ancestor=$1" 2>/dev/null < /dev/null)" || return 1
    [ -n "$out" ]
}

# module_load_images <module_json>
# Reads the "images" key of <module_json> into MODULE_DECLARED_IMAGES (an
# array, reset here) with module_read_images, and returns its status: 0 (the
# list, possibly empty), 2 (malformed, nothing kept) or 1 (unreadable, nothing
# kept).
module_load_images() {
    local out status=0 ref
    MODULE_DECLARED_IMAGES=()
    if ! out="$(mktemp "${TMPDIR:-/tmp}/tingle-images.XXXXXX")" || [ -z "$out" ]; then
        return 1
    fi
    module_read_images "$1" > "$out" 2>/dev/null || status=$?
    if [ "$status" -eq 0 ]; then
        while IFS= read -r -d '' ref; do
            MODULE_DECLARED_IMAGES+=("$ref")
        done < "$out"
    fi
    rm -f -- "$out"
    return "$status"
}

# module_plan_images <install_root> <module_json> [<new_module_json>]
# The --prune-images planning of remove and install --replace: loads the
# images <module_json> declares (an empty path means no folder half), warns
# when there is none ("declares no images") or when the key is malformed, and
# otherwise fills MODULE_PRUNE_REFS with module_plan_prune, keeping what
# <new_module_json> declares (the new version, on an update; a missing or
# malformed key there keeps nothing). Returns 1 when Docker is unavailable;
# nothing has been deleted then.
module_plan_images() {
    local root="$1" status=0 ref
    local -a old=() keep=()
    MODULE_PRUNE_REFS=()
    module_load_images "$2" || status=$?
    case "$status" in
        2)
            module_warn "module.json: images is not a list of strings; no image was removed"
            return 0
            ;;
    esac
    if [ "$status" -ne 0 ] || [ "${#MODULE_DECLARED_IMAGES[@]}" -eq 0 ]; then
        module_warn "$MODULE_NAME declares no images; no image was removed"
        return 0
    fi
    old=("${MODULE_DECLARED_IMAGES[@]}")
    if [ -n "${3:-}" ]; then
        module_load_images "$3" || MODULE_DECLARED_IMAGES=()
    else
        MODULE_DECLARED_IMAGES=()
    fi
    # An entry starting with "-" is never passed to Docker; one that is
    # "--" would also break the separator below.
    for ref in ${MODULE_DECLARED_IMAGES[@]+"${MODULE_DECLARED_IMAGES[@]}"}; do
        case "$ref" in -*) ;; *) keep+=("$ref") ;; esac
    done
    module_plan_prune "$root" "$MODULE_NAME" "${old[@]}" -- \
        ${keep[@]+"${keep[@]}"}
}

# module_ids_have <newline-separated ids> <id>
# Succeeds when <id> is one of the lines.
module_ids_have() {
    case $'\n'"$1"$'\n' in
        *$'\n'"$2"$'\n'*) return 0 ;;
    esac
    return 1
}

# module_plan_prune <install_root> <name> <declared...> -- [<keep_refs...>]
# Decides which of the declared image references to remove, by steps 3a to 3e
# of the selection algorithm, and leaves them in MODULE_PRUNE_REFS (an array,
# reset here). An entry starting with "-" is skipped with a warning; the same
# reference twice counts once. The separator `--` is always required (the last
# one splits the words, so a declared "--" is just a skipped entry);
# <keep_refs> are the images the new version declares, on an update: an image
# whose ID is theirs is kept. With at least one candidate, runs
# module_docker_preflight first and returns 1 when it fails. Warns
# "kept image <ref> (<reason>)" for each image it keeps. Deletes nothing.
module_plan_prune() {
    local root="$1" name="$2" i sep=-1 ref id cid other kept
    local candidates=() keep_refs=() core="" keep_ids="" others="" line
    shift 2
    MODULE_PRUNE_REFS=()
    i=0
    for ref in "$@"; do
        i=$((i + 1))
        [ "$ref" = "--" ] && sep=$i
    done
    i=0
    for ref in "$@"; do
        i=$((i + 1))
        if [ "$sep" -lt 0 ] || [ "$i" -lt "$sep" ]; then
            case "$ref" in
                -*)
                    module_warn "skipped image entry '$ref': it starts with '-'"
                    continue
                    ;;
            esac
            kept=""
            for id in ${candidates[@]+"${candidates[@]}"}; do
                [ "$id" = "$ref" ] && kept=1
            done
            [ -n "$kept" ] || candidates+=("$ref")
        elif [ "$i" -gt "$sep" ]; then
            case "$ref" in -*) continue ;; esac
            keep_refs+=("$ref")
        fi
    done
    [ "${#candidates[@]}" -gt 0 ] || return 0

    module_docker_preflight || return 1
    core="$(module_core_image_ids)"
    for ref in ${keep_refs[@]+"${keep_refs[@]}"}; do
        if id="$(module_image_id "$ref")"; then
            keep_ids="$keep_ids$id"$'\n'
        fi
    done
    others="$(module_other_image_ids "$root" "$name")"

    for ref in "${candidates[@]}"; do
        if ! id="$(module_image_id "$ref")"; then
            module_warn "kept image $ref (not present)"
            continue
        fi
        if module_ids_have "$core" "$id"; then
            module_warn "kept image $ref (core image)"
            continue
        fi
        if module_ids_have "$keep_ids" "$id"; then
            module_warn "kept image $ref (still declared by the new version)"
            continue
        fi
        other=""
        while IFS=$'\t' read -r cid line; do
            if [ "$cid" = "$id" ]; then
                other="$line"
                break
            fi
        done < <(printf '%s\n' "$others")
        if [ -n "$other" ]; then
            module_warn "kept image $ref (used by module $other)"
            continue
        fi
        if module_container_uses "$id"; then
            module_warn "kept image $ref (in use by a container)"
            continue
        fi
        MODULE_PRUNE_REFS+=("$ref")
    done
    return 0
}

# module_prune_images
# Removes every image left in MODULE_PRUNE_REFS with `docker image rm -- <ref>`
# (never -f, never prune) and prints "Removed image <ref>"; with
# MODULE_DRY_RUN it deletes nothing and prints "Would remove image <ref>".
# A failed removal warns "could not remove image <ref>; ..." and the function
# returns 1 at the end, after trying the others.
module_prune_images() {
    local ref status=0
    for ref in ${MODULE_PRUNE_REFS[@]+"${MODULE_PRUNE_REFS[@]}"}; do
        if [ -n "$MODULE_DRY_RUN" ]; then
            module_sanitize "Would remove image $ref"
        elif docker image rm -- "$ref" >/dev/null 2>&1 < /dev/null; then
            module_sanitize "Removed image $ref"
        else
            module_warn "could not remove image $ref; remove it with 'docker image rm $ref'"
            status=1
        fi
    done
    return "$status"
}

# module_on_exit
# The orchestrator's single trap (EXIT, and INT and TERM through exit): any
# rollback, then the lock, then the snapshot and MODULE_CLEANUP_PATHS. Exits
# 0 or 1, never 2.
module_on_exit() {
    local status=$? path
    trap '' INT TERM
    if [ "$status" -gt 128 ] && [ -n "$MODULE_PHASE" ]; then
        MODULE_FAILED="interrupted"
    fi
    module_rollback
    tingle_lock_release
    if [ -n "$MODULE_TMP" ]; then
        module_rm_tree "$MODULE_TMP" || true
    fi
    for path in ${MODULE_CLEANUP_PATHS[@]+"${MODULE_CLEANUP_PATHS[@]}"}; do
        [ -n "$path" ] && { module_rm_tree "$path" || true; }
    done
    trap - EXIT
    if [ "$status" -ne 0 ]; then
        exit 1
    fi
    exit 0
}

module_install_main() {
    local root="$1" source="$2" tree dry="" old_json=""
    MODULE_VERB="install"
    MODULE_TMP=""
    MODULE_PHASE=""
    MODULE_SIM_RECOVER=""
    trap module_on_exit EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM

    # Fail closed against a caller bug: main.sh refuses this first.
    if [ -n "$MODULE_FORCE" ] && [ -z "$MODULE_REPLACE" ]; then
        module_refuse "--force requires --replace"
        exit 1
    fi
    if [ -n "$MODULE_PRUNE_IMAGES" ] && [ -z "$MODULE_REPLACE" ]; then
        module_refuse "--prune-images requires --replace"
        exit 1
    fi
    MODULE_PRUNE_REFS=()
    [ -n "$MODULE_DRY_RUN" ] && dry="--dry-run"

    # Outside the lock: check 0, the snapshot, the root's writability.
    module_check_source "$root" "$source" || exit 1
    if [ "${MODULE_ORIGIN:-path}" = "path" ]; then
        module_sanitize "$source is not maintained by tingle; installing from it means trusting it to run code as you." >&2
    fi
    if ! MODULE_TMP="$(mktemp -d "${TMPDIR:-/tmp}/tingle-module.XXXXXX")" \
        || [ -z "$MODULE_TMP" ]; then
        MODULE_TMP=""
        module_refuse "could not create a temporary folder; nothing was changed"
        exit 1
    fi
    tree="$MODULE_TMP/tree"
    module_snapshot "$MODULE_SOURCE_P" "$tree" || exit 1
    module_check_root_writable "$root" || exit 1

    # Under the lock (none under --check): checks 1 and 2 read the target
    # name from the snapshot, then the recovery step, then the rest.
    module_take_lock "$root" || exit 1
    module_check_map "$tree" || exit 1
    module_check_names "$root" "$tree" || exit 1
    module_check_expected_name || exit 1
    module_recover "$root" "$MODULE_NAME" ${dry:+"$dry"} || exit 1
    module_check_compat || exit 1
    module_check_metadata || exit 1
    module_check_reserved "$root" || exit 1
    module_check_installed "$root" || exit 1
    module_check_collisions "$root" || exit 1
    module_check_paths || exit 1
    module_check_files "$tree" || exit 1
    module_check_tree "$tree" || exit 1
    module_check_vendor_writable "$root" || exit 1
    module_check_drift "$root" || exit 1
    MODULE_OLD_VERSION="$(module_old_version "$root")"

    # --prune-images: decide what to remove before anything is written, so
    # that Docker being unavailable leaves the module untouched. A module not
    # installed yet has no old version, so no image to prune.
    if [ -n "$MODULE_PRUNE_IMAGES" ] \
        && { [ -n "$MODULE_HAS_MAP" ] || [ -n "$MODULE_HAS_FOLDER" ]; }; then
        old_json=""
        [ -n "$MODULE_HAS_FOLDER" ] && old_json="$(module_folder_to_check "$root")/module.json"
        module_plan_images "$root" "$old_json" "$tree/module.json" || exit 1
    fi

    if [ -n "$MODULE_DRY_RUN" ]; then
        module_success_line would
        module_prune_images
        exit 0
    fi
    module_write "$root" "$tree" || exit 1
    module_success_line installed
    if [ -n "$MODULE_OLD_LEFT" ]; then
        module_warn "vendor/.$MODULE_NAME.tingle-old/ was left behind; the next install or remove of $MODULE_NAME deletes it"
    fi
    module_prune_images || exit 1
    exit 0
}

# module_remove_check_drift <install_root>
# The drift guard of `remove`: re-hashes the folder half (or, under a
# simulated recovery, the .tingle-old it would be rolled back from) against
# its record. Only drift (a changed or missing recorded file) refuses, unless
# MODULE_FORCE; a missing, corrupt, unknown-format or unsafe record does not.
# A symlinked folder, or a folder half that is not a folder, is not read.
module_remove_check_drift() {
    local root="$1" folder out status=0
    [ -n "$MODULE_HAS_FOLDER" ] || return 0
    folder="$(module_folder_to_check "$root")"
    if [ -L "$folder" ] || [ ! -d "$folder" ]; then
        return 0
    fi
    if [ -z "$MODULE_TMP" ]; then
        if ! MODULE_TMP="$(mktemp -d "${TMPDIR:-/tmp}/tingle-module.XXXXXX")" \
            || [ -z "$MODULE_TMP" ]; then
            MODULE_TMP=""
            module_refuse "could not create a temporary folder; nothing was changed"
            return 1
        fi
    fi
    out="$MODULE_TMP/rehash"
    module_rehash "$folder" > "$out" 2>/dev/null || status=$?
    if [ "$status" -ne 1 ] || [ -n "$MODULE_FORCE" ]; then
        rm -f -- "$out"
        return 0
    fi
    module_refuse "$MODULE_NAME has local changes:"
    module_print_drift "$out"
    echo "use --force to remove it anyway" >&2
    rm -f -- "$out"
    return 1
}

# module_remove_commands
# Fills MODULE_CMDS with the command names of the map half, read only when
# it is a readable regular file (never through a symlink). A map that is not
# a valid command map leaves it empty.
module_remove_commands() {
    local header name _
    MODULE_CMDS=()
    [ -n "$MODULE_HAS_MAP" ] || return 0
    if [ -L "$MODULE_P_MAP" ] || [ ! -f "$MODULE_P_MAP" ] || [ ! -r "$MODULE_P_MAP" ]; then
        return 0
    fi
    {
        if IFS= read -r -d '' header && [ "$header" = "ok" ]; then
            # name, then path, short_help and long_help (not needed here).
            while IFS= read -r -d '' name \
                && IFS= read -r -d '' _ \
                && IFS= read -r -d '' _ \
                && IFS= read -r -d '' _; do
                [ -n "$name" ] && MODULE_CMDS+=("$name")
            done
        fi
    } < <(read_command_map "$MODULE_P_MAP")
    return 0
}

# module_remove_success_line <removed|would>
# Prints the success line of module-remove.md ("Removed <name> (commands:
# <cmds>)", "Removed orphan map for <name>", "Removed orphan folder
# vendor/<name>/"), or its "Would remove ..." form.
module_remove_success_line() {
    local verb="Removed" cmds="" name
    if [ "$1" = "would" ]; then
        verb="Would remove"
    fi
    if [ -n "$MODULE_HAS_MAP" ] && [ -n "$MODULE_HAS_FOLDER" ]; then
        while IFS= read -r name; do
            [ -n "$name" ] && cmds="${cmds:+$cmds, }$name"
        done < <(printf '%s\n' ${MODULE_CMDS[@]+"${MODULE_CMDS[@]}"} | LC_ALL=C sort)
        module_sanitize "$verb $MODULE_NAME (commands: $cmds)"
    elif [ -n "$MODULE_HAS_MAP" ]; then
        module_sanitize "$verb orphan map for $MODULE_NAME"
    else
        module_sanitize "$verb orphan folder vendor/$MODULE_NAME/"
    fi
}

module_remove_main() {
    local root="$1" name="$2" dry="" old_json=""
    MODULE_VERB="remove"
    MODULE_PRUNE_REFS=()
    MODULE_TMP=""
    MODULE_PHASE=""
    MODULE_SIM_RECOVER=""
    MODULE_RECOVERED_LEFTOVERS=""
    MODULE_HAS_MAP=""
    MODULE_HAS_FOLDER=""
    MODULE_CMDS=()
    trap module_on_exit EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM

    # The name is checked before it reaches any path.
    if ! module_name_is_valid "$name"; then
        module_refuse "invalid module name '$name'"
        exit 1
    fi
    MODULE_NAME="$name"
    [ -n "$MODULE_DRY_RUN" ] && dry="--dry-run"

    # The root outside the lock, then the lock (none under --check), the
    # recovery step and the folders the removal writes to.
    module_check_root_writable "$root" || exit 1
    module_take_lock "$root" || exit 1
    module_recover "$root" "$name" ${dry:+"$dry"} || exit 1
    module_check_vendor_writable "$root" || exit 1

    # The halves; a symlink at either path counts as that half.
    module_present "$MODULE_P_MAP" && MODULE_HAS_MAP=1
    if module_present "$MODULE_P_FOLDER" || [ -n "$MODULE_SIM_RECOVER" ]; then
        MODULE_HAS_FOLDER=1
    fi
    if [ -z "$MODULE_HAS_MAP" ] && [ -z "$MODULE_HAS_FOLDER" ]; then
        if [ -n "$MODULE_RECOVERED_LEFTOVERS" ]; then
            if [ -n "$MODULE_DRY_RUN" ]; then
                printf 'Would remove leftovers of %s\n' "$name"
            else
                printf 'Removed leftovers of %s\n' "$name"
            fi
            exit 0
        fi
        module_refuse "$name is not installed"
        exit 1
    fi

    module_remove_commands
    module_remove_check_drift "$root" || exit 1

    # --prune-images: decide what to remove before anything is deleted, so
    # that Docker being unavailable leaves the module installed.
    if [ -n "$MODULE_PRUNE_IMAGES" ]; then
        old_json=""
        [ -n "$MODULE_HAS_FOLDER" ] && old_json="$(module_folder_to_check "$root")/module.json"
        module_plan_images "$root" "$old_json" || exit 1
    fi

    if [ -n "$MODULE_DRY_RUN" ]; then
        module_remove_success_line would
        module_prune_images
        exit 0
    fi

    # Removal order: the map first, then the folder renamed aside, then the
    # trash deleted. Never a trailing slash: a symlink is unlinked, never
    # followed.
    if [ -n "$MODULE_HAS_MAP" ]; then
        rm -f -- "$MODULE_P_MAP" 2>/dev/null
        if module_present "$MODULE_P_MAP"; then
            module_refuse "could not delete commands/vendor/$name.json; fix its permissions and retry"
            exit 1
        fi
    fi
    if [ -n "$MODULE_HAS_FOLDER" ]; then
        if ! mv -- "$MODULE_P_FOLDER" "$MODULE_P_TRASH" 2>/dev/null \
            || module_present "$MODULE_P_FOLDER"; then
            module_refuse "could not move vendor/$name/ aside; fix the permissions of vendor/ and retry"
            exit 1
        fi
        if ! module_rm_tree "$MODULE_P_TRASH"; then
            module_remove_success_line removed
            module_warn "vendor/.$name.tingle-trash/ was left behind; the next install or remove of $name deletes it"
            module_prune_images || exit 1
            exit 0
        fi
    fi
    module_remove_success_line removed
    module_prune_images || exit 1
    exit 0
}
