#!/usr/bin/env bash
#
# report.sh - The per-module report library shared by list.sh and show.sh
# (docs/agents/module.md, "tingle module list" and
# "tingle module show"): the loader status reader, the integrity record and
# module.json readers, and the findings of one module (or of every module).
# list.sh and show.sh print the same findings, with the same texts, because
# both get them from here.
#
# It is sourced, never run. The caller sources install/module.sh and
# install/sources.sh first, then sets TINGLE_ROOT, VENDOR (vendor/) and MAPS
# (commands/vendor/), sets LC_ALL=C, and only then sources this file:
#
#   read_status <subcommand>      - runs `commands --status` (exits 1 on failure);
#   add_block <name>              - gives <name> a block when it has one;
#   module_block_findings [<name>] - computes the findings (all modules when
#                                   <name> is empty, one module otherwise);
#   read_record <dir>             - sets REC_STATE/REC_SOURCE/REC_VERSION/
#                                   REC_ZIP_SHA256;
#   add_index_findings <name> <origin> <version> <zip>
#                                 - the "index changed for installed version"
#                                   finding (module_block_findings calls it);
#   report_catalog_read           - reads the local catalog once, lazily
#                                   (catalog_read), leaving CATALOG_SPECS and
#                                   CATALOG_EXISTS set for the sourcing script;
#   print_finding <indent> <finding> <remedy>.
#
# It reads files only, including the sources under sources/ and the cached
# indexes under sources/cache/: it takes no lock, never fetches (no
# catalog_lookup, catalog_refresh or curl) and writes nothing.
# Bash 3.2 compatible: parallel arrays only, every possibly empty array
# expansion guarded. No `set -euo pipefail`, as for list.sh.

# The REC_*, JSON_* and finding variables are read by the sourcing script.
# shellcheck disable=SC2034

# --- Remedies (module.md, "tingle module list") ----------------------------------
#
# In every template, <name> stands for the module name and <install> for the
# install command that replaces the module:
# `tingle module install --replace --force <name>`, or
# `tingle module install --replace --force --path <dir>` for a module whose
# origin is `path` or `unknown` (see remedy).

REMEDY_ORPHAN="tingle module remove <name>, or <install>"
REMEDY_REPLACE="<install>"
REMEDY_SYMLINK="tingle module remove <name> unlinks it; the target is not touched"
REMEDY_INTERRUPTED_INSTALL="tingle module remove <name> cleans it up"
REMEDY_INTERRUPTED_REPLACEMENT="<install>, or tingle module remove <name>"
REMEDY_UNMANAGED="tingle cannot manage this name; remove it by hand"
REMEDY_NEWER_TINGLE="tingle update, or install an older version of the module"
REMEDY_INVALID_MIN="replace the module with a fixed one (<install>)"
REMEDY_INDEX_CHANGED="check with the source, then <install>"

# Skipped maps (module.md, "tingle module list"): the remedy per fixed prefix
# of the loader's reason (the part before the quoted name). The reason itself
# always comes from `commands --status`. Parallel arrays.
SKIP_PREFIXES=(
    "not a valid command map"
    "invalid or reserved command name"
    "unsafe path for"
    "declares no commands"
    "redefines core command"
    "redefines module command"
)
SKIP_REMEDIES=(
    "<install> with a fixed module, or tingle module remove <name>"
    "<install> with a fixed module, or tingle module remove <name>"
    "<install> with a fixed module, or tingle module remove <name>"
    "<install> with a fixed module, or tingle module remove <name>"
    "tingle module remove <name>, or replace it with a version that renames the command"
    "tingle module remove <name> or remove the module that owns the command, then reload"
)
# The fallback for a reason no prefix matches (a test keeps the table whole).
SKIP_REMEDY_DEFAULT="tingle module remove <name>"

# The loader's reason for a map whose file name is not a valid module name,
# reported as an unmanaged entry instead of a skipped map.
SKIP_INVALID_NAME_PREFIX="module name '"

# --- Loader status -------------------------------------------------------------

# `command` records: parallel arrays.
cmd_mods=()
cmd_names=()
cmd_helps=()
# `skipped` records: parallel arrays.
skip_mods=()
skip_reasons=()

# read_status <subcommand>
# Runs `commands --status` once and fills the record arrays. An unknown
# record kind is ignored. Exits 1 when the loader fails, with <subcommand>
# (list or show) in the message.
read_status() {
    local status kind a b c
    if ! status="$("$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null)"; then
        echo "tingle module $1: cannot read the loader status" >&2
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

# Modules with a block: registered, with a folder (or a symlink there).
# Parallel arrays.
block_names=()
block_origins=()
block_versions=()
block_records=()
block_zips=() # the recorded zip_sha256, "" unless the record is "ok"

# has_block <name>
has_block() {
    local i
    for i in ${block_names[@]+"${!block_names[@]}"}; do
        [ "${block_names[$i]}" = "$1" ] && return 0
    done
    return 1
}

# --- Integrity record ------------------------------------------------------------

# The record shape of MODULE_RECORD_PROGRAM, preceded by "rec", the source,
# the version ("" for null), which must be a string and a string or null, and
# the zip_sha256 ("" for null or anything but a string: it is only displayed,
# so it never makes a record corrupt). NUL-terminated fields; nothing at all
# for a record of the wrong shape.
REPORT_RECORD_PROGRAM='
  def plain: explode | map(if . == 0 then 63 else . end) | implode;
  (if length == 1 and (.[0] | type) == "object"
      and (.[0].source | type) == "string"
      and ((.[0].version | type) == "string" or .[0].version == null)
   then "rec", (.[0].source | plain), (.[0].version // "" | plain),
        (.[0].zip_sha256 | if type == "string" then plain else "" end)
   else error("not an integrity record") end
   | tostring + "\u0000"),
  ('"$MODULE_RECORD_PROGRAM"')'

# Set by read_record.
REC_STATE=""
REC_SOURCE=""
REC_VERSION=""
REC_ZIP_SHA256=""

# read_record <dir>
# Reads <dir>/.tingle-integrity.json (never through a symlink) and sets
# REC_STATE to "ok", "missing", "corrupt" or "link" (<dir> is a symlink:
# nothing is read), with REC_SOURCE, REC_VERSION and REC_ZIP_SHA256 ("" for
# null) when "ok". The corrupt
# cases: not a regular file (a symlink included), not valid JSON, an unknown
# format, the wrong shape, or an unsafe path.
read_record() {
    local dir="$1" record="$1/.tingle-integrity.json"
    local tag source version zip header path sha _nul
    local -a paths=()
    REC_STATE=""
    REC_SOURCE=""
    REC_VERSION=""
    REC_ZIP_SHA256=""
    if [ -L "$dir" ]; then
        REC_STATE="link"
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
            && IFS= read -r -d '' zip \
            && IFS= read -r -d '' header \
            && while IFS= read -r -d '' path && IFS= read -r -d '' sha; do
                paths+=("$path")
            done
    } < <(jq -s -j "$REPORT_RECORD_PROGRAM" "$record" 2>/dev/null)
    if [ "${tag:-}" != "rec" ] || [ "${header:-}" != "ok" ]; then
        return 0
    fi
    for path in ${paths[@]+"${paths[@]}"}; do
        module_record_path_is_safe "$dir" "$path" || return 0
    done
    REC_STATE=ok
    REC_SOURCE="$source"
    REC_VERSION="$version"
    REC_ZIP_SHA256="$zip"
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

# remedy <template> <name> <origin> [<plain>]
# Prints <template> with the placeholders filled in: the module name, and
# the install command `--replace --force` (`--replace` alone when <plain> is
# set) followed by `--path <dir>` for a `path` or `unknown` origin, or by the
# name otherwise.
remedy() {
    local text="$1" name="$2" origin="$3" install="tingle module install --replace"
    [ -n "${4:-}" ] || install="$install --force"
    case "$origin" in
        path|unknown) install="$install --path <dir>" ;;
        *) install="$install $name" ;;
    esac
    text="${text//<install>/$install}"
    text="${text//<name>/$name}"
    printf '%s\n' "$text"
}

# skip_remedy <name> <reason> <origin>
# The remedy of a skipped map, from the prefix table.
skip_remedy() {
    local name="$1" reason="$2" origin="$3" i
    for i in "${!SKIP_PREFIXES[@]}"; do
        case "$reason" in
            "${SKIP_PREFIXES[$i]}"*)
                remedy "${SKIP_REMEDIES[$i]}" "$name" "$origin"
                return 0
                ;;
        esac
    done
    remedy "$SKIP_REMEDY_DEFAULT" "$name" "$origin"
}

# origin_of <dir>
# The recorded origin of the module folder <dir>: the record's source, or
# "unknown" (no folder, a symlink, a missing or corrupt record).
origin_of() {
    if [ -d "$1" ] && [ ! -L "$1" ]; then
        read_record "$1"
        if [ "$REC_STATE" = "ok" ]; then
            printf '%s\n' "$REC_SOURCE"
            return 0
        fi
    fi
    echo unknown
}

# add_finding <name> <path> <finding> <remedy>
# Adds a finding to the block of <name> when it has one, or to the other
# findings, sorted by <path>, otherwise.
add_finding() {
    if has_block "$1"; then
        add_block_finding "$1" "$3" "$4"
    else
        add_other_finding "$2" "$3" "$4"
    fi
}
# --- Rendering of one finding --------------------------------------------------------

# print_finding <indent> <finding> <remedy>
print_finding() {
    printf '%s! %s\n' "$1" "$(module_sanitize "$2")"
    printf '%s  → %s\n' "$1" "$(module_sanitize "$3")"
}

# --- Finding detection --------------------------------------------------------------

# check_files <name> <origin>
# Missing file: a path of the registered map vendor/<name>.json (read with
# the loader's map reader) that is not an executable regular file.
check_files() {
    local name="$1" origin="$2" header path _
    local -a paths=()
    {
        if IFS= read -r -d '' header && [ "$header" = "ok" ]; then
            # Fields: name, path, short_help, long_help; only the path is used.
            while IFS= read -r -d '' _ && IFS= read -r -d '' path \
                && IFS= read -r -d '' _ && IFS= read -r -d '' _; do
                paths+=("$path")
            done
        fi
    } < <(read_command_map "$MAPS/$name.json")
    for path in ${paths[@]+"${paths[@]}"}; do
        if [ ! -f "$TINGLE_ROOT/$path" ] || [ ! -x "$TINGLE_ROOT/$path" ]; then
            add_block_finding "$name" "missing file: $path" \
                "$(remedy "$REMEDY_REPLACE" "$name" "$origin")"
        fi
    done
}

# Set by check_module_json, for add_compat_findings and for show.sh.
JSON_MIN_STATE=""
JSON_MIN_VALUE=""
JSON_MIN_ABOVE=""
# The values show.sh displays (NUL replaced with ?, still untrusted): the
# string version and description ("" when absent or not a string), and the
# images, only when every entry of the array is a non-empty string.
JSON_VERSION_TYPE="" # the jq type of version, or "absent"
JSON_VERSION=""
JSON_DESCRIPTION=""
JSON_IMAGES=()

# MODULE_JSON_PROGRAM (its 8 fields) for an object, then the version, the
# description and the images; "not-object" for any other single JSON value;
# nothing at all for a file that is not one JSON value.
# shellcheck disable=SC2016  # $m is a jq variable
REPORT_JSON_PROGRAM='
  def plain: explode | map(if . == 0 then 63 else . end) | implode;
  if length != 1 then error("not valid JSON")
  elif (.[0] | type) != "object" then "not-object\u0000"
  else (('"$MODULE_JSON_PROGRAM"'),
        (.[0] as $m
         | (($m.version | if type == "string" then plain else "" end),
            ($m.description | if type == "string" then plain else "" end),
            (if ($m.images | type) == "array"
                and all($m.images[]; type == "string" and length > 0)
             then $m.images[] | plain else empty end))
         | tostring + "\u0000")) end'

# check_module_json <name> <origin>
# Invalid module.json, with one jq read of vendor/<name>/module.json (only a
# regular file, never through a symlink). A missing file is not a finding.
# Sets the JSON_MIN_* fields for the compatibility findings.
check_module_json() {
    local name="$1" origin="$2" json="$VENDOR/$1/module.json" field _nul fix
    local -a fields=()
    JSON_MIN_STATE=""
    JSON_MIN_VALUE=""
    JSON_MIN_ABOVE=""
    JSON_VERSION_TYPE=""
    JSON_VERSION=""
    JSON_DESCRIPTION=""
    JSON_IMAGES=()
    present "$json" || return 0
    if [ -L "$json" ] || [ ! -f "$json" ]; then
        return 0
    fi
    fix="$(remedy "$REMEDY_REPLACE" "$name" "$origin")"
    if [ ! -r "$json" ] || IFS= read -r -d '' _nul < "$json"; then
        add_block_finding "$name" "invalid module.json: not valid JSON" "$fix"
        return 0
    fi
    while IFS= read -r -d '' field; do
        fields+=("$field")
    done < <(jq -s -j --arg inst "$INSTALLED_VERSION" "$REPORT_JSON_PROGRAM" "$json" 2>/dev/null)
    if [ "${fields[0]:-}" = "not-object" ]; then
        add_block_finding "$name" "invalid module.json: not an object" "$fix"
        return 0
    fi
    if [ ${#fields[@]} -lt 10 ] || [ "${fields[0]}" != "ok" ]; then
        add_block_finding "$name" "invalid module.json: not valid JSON" "$fix"
        return 0
    fi
    case "${fields[6]}" in
        absent|string) ;;
        *) add_block_finding "$name" "invalid module.json: version is not a string" "$fix" ;;
    esac
    case "${fields[7]}" in
        absent|string) ;;
        *) add_block_finding "$name" "invalid module.json: description is not a string" "$fix" ;;
    esac
    JSON_MIN_STATE="${fields[3]}"
    JSON_MIN_VALUE="${fields[4]}"
    JSON_MIN_ABOVE="${fields[5]}"
    JSON_VERSION_TYPE="${fields[6]}"
    JSON_VERSION="${fields[8]}"
    JSON_DESCRIPTION="${fields[9]}"
    JSON_IMAGES=("${fields[@]:10}")
}

# add_compat_findings <name> <origin>
# Requires newer tingle and Invalid min_tingle_version, from the fields
# check_module_json read. Nothing when the key is absent, the file is
# invalid, or the installed version is unknown (no "above" then).
add_compat_findings() {
    local name="$1" origin="$2"
    case "$JSON_MIN_STATE" in
        valid)
            if [ "$JSON_MIN_ABOVE" = "above" ] && [ -n "$INSTALLED_VERSION" ]; then
                add_block_finding "$name" \
                    "requires newer tingle: $JSON_MIN_VALUE (installed: $INSTALLED_VERSION)" \
                    "$REMEDY_NEWER_TINGLE"
            fi
            ;;
        invalid)
            add_block_finding "$name" "invalid min_tingle_version: $JSON_MIN_VALUE" \
                "$(remedy "$REMEDY_INVALID_MIN" "$name" "$origin")"
            ;;
    esac
}

# Set to 1 by report_catalog_read once the catalog has been read.
REPORT_CATALOG_READ=""

# report_catalog_read
# Reads the local catalog (catalog_read, install/sources.sh) on the first call
# only. It must run in the current shell, never inside $(...): it leaves
# CATALOG_SPECS and CATALOG_EXISTS set for this library and for the sourcing
# script.
report_catalog_read() {
    [ -z "$REPORT_CATALOG_READ" ] || return 0
    catalog_read "$TINGLE_ROOT"
    REPORT_CATALOG_READ=1
}

# add_index_findings <name> <origin> <version> <zip>
# Index changed for installed version: the cached index of the origin source
# lists <version> of <name> with a sha256 other than the recorded <zip>.
# <zip> is empty unless the record is "ok" (add_block). The catalog is only
# read for a source origin with a zip hash, so that a `path` install never
# gets catalog_read's warnings.
add_index_findings() {
    local name="$1" origin="$2" version="$3" zip="$4"
    local spec found="" out listed sha
    case "$origin" in
        path|unknown) return 0 ;;
    esac
    [ -n "$zip" ] || return 0
    report_catalog_read
    for spec in ${CATALOG_SPECS[@]+"${CATALOG_SPECS[@]}"}; do
        if [ "${spec%%=*}" = "$origin" ]; then
            found="$spec"
            break
        fi
    done
    [ -n "$found" ] || return 0
    out="$(sources_resolve "$origin/$name" "$found")" || return 0
    # "<source>\t<name>\t<version>\t<url>\t<sha256>"
    IFS=$'\t' read -r _ _ listed _ sha <<< "$out"
    [ "$listed" = "$version" ] || return 0
    [ "$sha" != "$zip" ] || return 0
    add_block_finding "$name" \
        "index changed for installed version $version: $origin lists sha256 $sha" \
        "$(remedy "$REMEDY_INDEX_CHANGED" "$name" "$origin")"
}

# When set, the scans below look at this module only (show.sh); empty means
# every module (list.sh).
SCAN_ONLY=""

# in_scope <name>: <name> is the module the scans are restricted to, or they
# are not restricted.
in_scope() {
    [ -z "$SCAN_ONLY" ] || [ "$1" = "$SCAN_ONLY" ]
}

# scan_maps
# commands/vendor/*.json with a valid stem (an invalid stem is an unmanaged
# entry, from its `skipped` record): a symlink is flagged; a registered map
# with no vendor/<name> is an orphan map, unless vendor/.<name>.tingle-old/
# makes it an interrupted replacement (scan_vendor). Then the staged maps
# commands/vendor/.<name>.json.tingle-new.
scan_maps() {
    local file name
    local -a files=()
    shopt -s nullglob
    files=("$MAPS"/*.json)
    shopt -u nullglob
    for file in ${files[@]+"${files[@]}"}; do
        name="${file##*/}"
        name="${name%.json}"
        module_name_is_valid "$name" || continue
        in_scope "$name" || continue
        if [ -L "$file" ]; then
            add_finding "$name" "commands/vendor/$name.json" \
                "symlink: commands/vendor/$name.json (not followed)" \
                "$(remedy "$REMEDY_SYMLINK" "$name" unknown)"
            continue
        fi
        is_registered "$name" || continue
        present "$VENDOR/$name" && continue
        if [ -d "$VENDOR/.$name.tingle-old" ] && [ ! -L "$VENDOR/.$name.tingle-old" ]; then
            continue
        fi
        add_other_finding "commands/vendor/$name.json" \
            "orphan map: commands/vendor/$name.json" \
            "$(remedy "$REMEDY_ORPHAN" "$name" unknown plain)" "$name"
    done
    shopt -s nullglob
    files=("$MAPS"/.*.json.tingle-new)
    shopt -u nullglob
    for file in ${files[@]+"${files[@]}"}; do
        name="${file##*/}"
        name="${name#.}"
        name="${name%.json.tingle-new}"
        module_name_is_valid "$name" || continue
        in_scope "$name" || continue
        add_finding "$name" "commands/vendor/.$name.json.tingle-new" \
            "interrupted install: commands/vendor/.$name.json.tingle-new" \
            "$(remedy "$REMEDY_INTERRUPTED_INSTALL" "$name" unknown)"
    done
}

# staging_name <entry>
# Prints <name> when <entry> is .<name>.tingle-new, -old or -trash with a
# valid <name>; fails otherwise.
staging_name() {
    local name
    case "$1" in
        .*.tingle-new) name="${1%.tingle-new}" ;;
        .*.tingle-old) name="${1%.tingle-old}" ;;
        .*.tingle-trash) name="${1%.tingle-trash}" ;;
        *) return 1 ;;
    esac
    name="${name#.}"
    module_name_is_valid "$name" || return 1
    printf '%s\n' "$name"
}

# scan_vendor
# Every entry of vendor/, dot-entries included, -L tested first. A valid
# name: a symlink is flagged, a folder with no map is an orphan folder. A
# staging folder is an interrupted install, or an interrupted replacement
# for a .tingle-old with no vendor/<name>. A folder (or a symlink) with any
# other name is an unmanaged entry. Regular files are ignored.
scan_vendor() {
    local entry base name origin plain
    local -a entries=()
    [ -d "$VENDOR" ] || return 0
    shopt -s nullglob dotglob
    entries=("$VENDOR"/*)
    shopt -u nullglob dotglob
    for entry in ${entries[@]+"${entries[@]}"}; do
        base="${entry##*/}"
        case "$base" in
            .|..) continue ;;
        esac
        if module_name_is_valid "$base"; then
            name="$base"
            in_scope "$name" || continue
            if [ -L "$entry" ]; then
                add_finding "$name" "vendor/$name" "symlink: vendor/$name (not followed)" \
                    "$(remedy "$REMEDY_SYMLINK" "$name" unknown)"
            elif [ -d "$entry" ] && ! present "$MAPS/$name.json"; then
                # Plain --replace passes the drift guard only over a
                # folder whose record is sound (module.md, "Replacement and
                # the drift guard").
                origin="$(origin_of "$entry")"
                plain=plain
                [ "$origin" = "unknown" ] && plain=""
                add_other_finding "vendor/$name/" "orphan folder: vendor/$name/" \
                    "$(remedy "$REMEDY_ORPHAN" "$name" "$origin" "$plain")"
            fi
        elif name="$(staging_name "$base")" && [ ! -L "$entry" ]; then
            [ -d "$entry" ] || continue
            in_scope "$name" || continue
            case "$base" in
                *.tingle-old)
                    if ! present "$VENDOR/$name"; then
                        add_other_finding "vendor/$base/" "interrupted replacement: vendor/$base/" \
                            "$(remedy "$REMEDY_INTERRUPTED_REPLACEMENT" "$name" "$(origin_of "$entry")" plain)"
                        continue
                    fi
                    ;;
            esac
            add_finding "$name" "vendor/$base/" "interrupted install: vendor/$base/" \
                "$(remedy "$REMEDY_INTERRUPTED_INSTALL" "$name" unknown)"
        elif [ -n "$SCAN_ONLY" ]; then
            continue
        elif [ -L "$entry" ]; then
            add_other_finding "vendor/$base" "unmanaged entry: vendor/$base" "$REMEDY_UNMANAGED"
        elif [ -d "$entry" ]; then
            add_other_finding "vendor/$base/" "unmanaged entry: vendor/$base/" "$REMEDY_UNMANAGED"
        fi
    done
}

# scan_skipped
# The `skipped` records of `commands --status`: the invalid-module-name
# reason is an unmanaged entry; any other is a skipped map with the loader's
# reason, byte for byte, unless the map is a symlink (flagged by scan_maps).
scan_skipped() {
    local i name reason
    for i in ${skip_mods[@]+"${!skip_mods[@]}"}; do
        name="${skip_mods[$i]}"
        reason="${skip_reasons[$i]}"
        in_scope "$name" || continue
        if ! module_name_is_valid "$name"; then
            case "$reason" in
                "$SKIP_INVALID_NAME_PREFIX"*)
                    add_other_finding "commands/vendor/$name.json" \
                        "unmanaged entry: commands/vendor/$name.json" "$REMEDY_UNMANAGED"
                    ;;
            esac
            continue
        fi
        [ -L "$MAPS/$name.json" ] && continue
        add_other_finding "commands/vendor/$name.json" \
            "skipped map: commands/vendor/$name.json: $reason" \
            "$(skip_remedy "$name" "$reason" "$(origin_of "$VENDOR/$name")")"
    done
}

# --- Blocks and the findings of a module ------------------------------------------

# add_block <name>
# Gives <name> a block when the loader registered a command of it and it has
# a folder (or a symlink there): reads its integrity record and appends it to
# the block arrays.
add_block() {
    local name="$1" origin=unknown version=""
    is_registered "$name" || return 0
    has_folder "$name" || return 0
    read_record "$VENDOR/$name"
    if [ "$REC_STATE" = "ok" ]; then
        origin="$REC_SOURCE"
        version="$REC_VERSION"
    fi
    block_names+=("$name")
    block_origins+=("$origin")
    block_versions+=("$version")
    block_records+=("$REC_STATE")
    # read_record leaves it empty unless the record is "ok".
    block_zips+=("$REC_ZIP_SHA256")
}

# INSTALLED_VERSION is set by module_block_findings: the installed tingle
# version, "" when unknown.
INSTALLED_VERSION=""

# module_block_findings [<name>]
# Runs every check of a module block, in the order of the findings table of
# module.md, "tingle module list": the missing files, the symlinks and the
# interrupted installs (found by the scans, which also find the orphans and
# the skipped maps), then the invalid module.json, the integrity record, the
# changed index and the compatibility findings. Without <name> it covers every block (and every
# entry of vendor/ and commands/vendor/), as list.sh needs; with <name>, only
# that module (show.sh). The blocks must have been added first (add_block).
module_block_findings() {
    local only="${1:-}" i name origin
    SCAN_ONLY="$only"
    INSTALLED_VERSION="$(module_installed_version "$TINGLE_ROOT")"
    for i in ${block_names[@]+"${!block_names[@]}"}; do
        name="${block_names[$i]}"
        origin="${block_origins[$i]}"
        in_scope "$name" || continue
        [ -L "$VENDOR/$name" ] && continue
        [ -L "$MAPS/$name.json" ] || check_files "$name" "$origin"
    done

    scan_maps
    scan_vendor
    scan_skipped

    for i in ${block_names[@]+"${!block_names[@]}"}; do
        name="${block_names[$i]}"
        origin="${block_origins[$i]}"
        in_scope "$name" || continue
        [ -L "$VENDOR/$name" ] && continue
        check_module_json "$name" "$origin"
        case "${block_records[$i]}" in
            missing)
                add_block_finding "$name" \
                    "missing integrity record: vendor/$name/.tingle-integrity.json" \
                    "$(remedy "$REMEDY_REPLACE" "$name" "$origin")"
                ;;
            corrupt)
                add_block_finding "$name" \
                    "corrupt integrity record: vendor/$name/.tingle-integrity.json" \
                    "$(remedy "$REMEDY_REPLACE" "$name" "$origin")"
                ;;
        esac
        add_index_findings "$name" "$origin" "${block_versions[$i]}" "${block_zips[$i]}"
        add_compat_findings "$name" "$origin"
    done
    SCAN_ONLY=""
}
