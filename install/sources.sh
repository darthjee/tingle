#!/usr/bin/env bash
#
# sources.sh - Sourced helper library of the module sources
# (docs/agents/module.md, "Sources and catalog"): the source files, the index
# format and the ambiguous-name rule, shared by `tingle module source` and the
# catalog (same section: `refresh`, install by name; later `show`), whose code
# lives at the end of this file.
#
# This file only defines functions and constants: it sets no shell options,
# runs nothing when sourced and sources nothing. Sourcing it twice, or next
# to install/module.sh, is harmless. Bash 3.2 compatible: no associative
# arrays, no mapfile. Every function returns a status and never exits:
# callers keep control of exit statuses. Messages go to stderr, data to
# stdout. Values are never eval'ed and reach jq only through --arg.
#
# module_name_is_valid is a byte-identical copy of bin/tingle's (a test
# compares the text): edit every copy together.
#
# Layout under <root> (the tingle install root):
#   sources/default.json        the default source (written by the release)
#   sources/vendor/<name>.json  the sources the user added
#   sources/cache/<name>.json   the fetched index of a source (normalised by
#                               sources_validate_index), with "fetched_at"
#                               (YYYY-MM-DDTHH:MM:SSZ) and "url", written by
#                               catalog_refresh
#
# Functions (the whole interface; every other function is internal):
#
#   module_name_is_valid <name>
#     The module name pattern (module.md, "Naming"), also used for source names.
#
#   sources_url_is_valid <url>
#     0 when <url> starts with https://, has a non-empty authority (the part
#     between https:// and the first "/", "?" or "#") holding no "@", and
#     holds no whitespace or control character (C0, DEL, C1); 1 otherwise.
#     A query string is allowed.
#
#   sources_read <root>
#     Prints "<name>\t<url>" for every valid source, in display order:
#     default first, then sources/vendor/*.json sorted with LC_ALL=C.
#     Entries that are not regular files (symlinks included) are skipped
#     silently. An invalid source file is skipped with
#       tingle module: warning: ignoring source '<name>': <reason>
#     on stderr (reasons: invalid name, reserved name, not a JSON object,
#     unknown format, invalid url); a missing or invalid sources/default.json
#     with the "default source is missing or invalid" warning. Always 0.
#
#   sources_validate_index <file>
#     0 and the normalised index on stdout (one line of JSON: format 1 and
#     the entries reduced to name, version, url and sha256 in lowercase), or
#     1 and a one-line reason on stderr: too large (over 1048576 bytes,
#     checked before jq runs), cannot be read, not valid JSON, unknown
#     format (not an object, format other than 1, modules not an array),
#     invalid entry <n>: <field> (<n> counts from 1; <field> is name,
#     version, url, sha256, or "not an object"), duplicate module '<name>'.
#
#   sources_resolve <arg> <source>=<index file>...
#     Looks <arg>, a bare <name> or <source>/<name>, up in the given
#     (already validated) index files. A <source>/ prefix narrows the lookup
#     to that one source. Statuses:
#       0  one match; prints "<source>\t<name>\t<version>\t<url>\t<sha256>"
#       1  not found; prints nothing
#       2  <arg> is malformed (a name or source part failing the name
#          pattern, or more than one "/"); prints nothing
#       3  ambiguous; prints "<source>/<name>\t<version>" per candidate, in
#          LC_ALL=C order
#     The caller writes the messages.
#
#   sources_list_main <root>
#     `tingle module source list`: prints "<name>\t<url>\t<fetched_at>" per
#     valid source (sources_read's order and warnings), where <fetched_at>
#     is the string read from sources/cache/<name>.json as it is, or
#     "never" (no warning about the cache). Returns 0.
#
#   sources_add_main <root> <name> <url>
#     `tingle module source add`: checks the name pattern, the reserved
#     names, the URL, then that sources/vendor/<name>.json does not exist
#     (valid or not); creates sources/vendor/ and writes the source file
#     atomically (a ".tingle-<name>.XXXXXX" temporary file in
#     sources/vendor/, then a rename; it is removed on any failure). Prints
#     the trust notice and the refresh hint on stderr. Returns 0, or 1 on a
#     refusal (message on stderr, nothing written).
#
#   sources_remove_main <root> <name>
#     `tingle module source remove`: refuses "default", then an invalid or
#     unknown name (no sources/vendor/<name>.json); deletes the vendor file
#     (valid or not) and sources/cache/<name>.json, then prints "Removed
#     source '<name>'." on stdout. Returns 0, or 1 on a refusal.
#
#   The three take no lock: they write only to sources/vendor/ and
#   sources/cache/, which `tingle update` never touches, never touch
#   vendor/ or commands/vendor/, and never use the network.
#
#   sources_folder_has_mode <folder> <octal>
#     0 when <folder> itself (a symlink is followed) has every bit of <octal>
#     set; 1 otherwise, also when it is missing. One find, with -perm -<octal>,
#     the one syntax BSD, GNU and busybox find share. Nothing on stderr.
#
#   sources_unsafe_paths <root>
#     The unsafe write access of the source folders and files (the rule of
#     docs/agents/module.md, "Sources and catalog"), shared by `tingle module
#     check` and the install and refresh warning. Prints one NUL-terminated
#     record "folder\t<path>" or "file\t<path>" per unsafe path, the path
#     relative to <root>, in this order: sources, sources/default.json,
#     sources/vendor, its files, sources/cache, its files (files in LC_ALL=C
#     order). Folders are unsafe with o+w; files with o+w, and with g+w when
#     the folder that holds them is not group-writable (for sources/default.json,
#     sources/). Symlinked folders and a symlinked sources/default.json are
#     judged by their target; symlinks, dot-files and ".tingle-*" files in
#     sources/vendor/ and sources/cache/ are skipped. A missing or unreadable
#     path is no finding. Always 0, nothing on stderr; a fixed number of find
#     calls whatever the number of sources.
#
#   sources_warn_unsafe <root>
#     When sources_unsafe_paths finds at least one unsafe path, prints on
#     stderr, once and whatever the number of findings:
#       tingle module: warning: other users can change the module sources; run 'tingle module check' for details
#     Never changes stdout or the status: always 0, and a failed permission
#     read prints nothing. Called only by shell/module/executor.sh, before
#     install by name and refresh, never by catalog_refresh or catalog_install
#     (an install with no catalog refreshes by itself: the line would repeat).
#
# The catalog (module.md, "Sources and catalog"):
#
#   catalog_refresh <root> [<source>]
#     `tingle module refresh`: fetches every valid source's index (or only
#     <source>'s), one after another, with curl -q, HTTPS only (redirects
#     included), --connect-timeout 10, --max-time 30 and --max-filesize
#     1048576; validates it with sources_validate_index (all or nothing) and
#     writes sources/cache/<source>.json atomically (a ".tingle-*" temporary
#     file in sources/cache/, then a rename). Prints "Refreshed <source>
#     (<n> modules)" per refreshed source on stdout and one line per failed
#     source on stderr; a failed source keeps its previous copy. First
#     removes leftover ".tingle-*" files and, on a full refresh, cache files
#     with no source file. Returns 0, or 1 when any source failed, <source>
#     is unknown or there is no valid source. Takes no lock.
#
#   catalog_read <root>
#     Sets CATALOG_SPECS ("<source>=<cache file>" per valid cache of a valid
#     source) and CATALOG_EXISTS ("1" when any such source has a cache
#     file, even a corrupt one, which is ignored with a warning). Always 0.
#
#   catalog_lookup <root> <source> <name> <check>
#     Resolves <name> (or <source>/<name>) through the catalog. With no
#     catalog it refreshes once, unless <check> is "1" (refused with the
#     refresh suggestion). Status 0 and "<source>\t<name>\t<version>\t<url>\t<sha256>"
#     on stdout, or 1 and a refusal on stderr.
#
#   catalog_install <root> <source> <name>
#     Install by name: catalog_lookup, the roll-back of an interrupted
#     replacement (only vendor/.<name>.tingle-old left, no --replace; under
#     the write lock, released before the download), the already-installed
#     pre-check, the fetch step (module.md, "Fetch step contract"), then module_install_main
#     on the chosen tree with MODULE_ORIGIN* set from the entry. Needs
#     install/module.sh sourced first. Exits 0 or 1 (module_install_main
#     exits), or returns 1 on a refusal before it.
#
# Dependencies: jq, wc, sort, mkdir, mktemp, chmod, mv, rm, date, find; curl for
# the catalog; unzip and sha256sum or shasum for install by name.
#

# Name check (docs/agents/module.md, "Naming"). ASCII only,
# whatever the caller's locale. bin/tingle holds a byte-identical copy.
module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

# The index size cap, in bytes (module.md, "Index format").
SOURCES_MAX_INDEX_BYTES=1048576

# The default source's warning (every reader).
SOURCES_DEFAULT_WARNING="tingle module: warning: the default source is missing or invalid; run 'tingle update' to restore it"

# jq definitions shared by the source-file and the index programs. url_ok
# mirrors sources_url_is_valid; bad_char is a space or a control character
# (C0, DEL, C1) as a code point. Regexes are anchored with \A and \z: jq's
# "$" also matches before a final newline.
SOURCES_JQ_DEFS='
  def bad_char: . <= 32 or (. >= 127 and . < 160);
  def url_ok: type == "string" and startswith("https://")
    and (explode | any(.[]; bad_char) | not)
    and (.[8:] | sub("[/?#].*"; "") | length > 0 and (contains("@") | not));
  def name_ok: type == "string" and test("\\A[a-z][a-z0-9-]*\\z");
  def version_ok: type == "string"
    and test("\\A(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)\\.(0|[1-9][0-9]*)(-(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(\\.(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*)?(\\+[0-9a-zA-Z-]+(\\.[0-9a-zA-Z-]+)*)?\\z");
  def sha_ok: type == "string" and test("\\A[0-9a-fA-F]{64}\\z");
'

# Reads a slurped source file: "=<url>" when valid, "!<reason>" otherwise.
SOURCES_JQ_SOURCE_PROGRAM="$SOURCES_JQ_DEFS"'
  if length != 1 or (.[0] | type) != "object" then "!not a JSON object"
  else .[0]
    | if (.format | type) != "number" or .format != 1 then "!unknown format"
      elif (.url | url_ok | not) then "!invalid url"
      else "=" + .url end
  end'

# Reads a slurped index: "=<normalised index>" when valid, "!<reason>"
# otherwise. Entries are checked in order (the first invalid one is
# reported), then duplicate names.
# shellcheck disable=SC2016  # jq program: $vars are jq's, not the shell's
SOURCES_JQ_INDEX_PROGRAM="$SOURCES_JQ_DEFS"'
  def problem:
    if type != "object" then "not an object"
    elif (.name | name_ok | not) then "name"
    elif (.version | version_ok | not) then "version"
    elif (.url | url_ok | not) then "url"
    elif (.sha256 | sha_ok | not) then "sha256"
    else empty end;
  if length != 1 then "!not valid JSON"
  else .[0]
    | if type != "object" or (.format | type) != "number" or .format != 1
         or (.modules | type) != "array"
      then "!unknown format"
      else
        ([.modules | to_entries[] | (.value | problem) as $p
          | "!invalid entry \(.key + 1): \($p)"] | first)
        // (reduce .modules[].name as $n ({seen: {}, dup: null};
              if .dup != null then .
              elif .seen[$n] then .dup = $n
              else .seen[$n] = true end)
            | .dup | if . == null then null else "!duplicate module \u0027\(.)\u0027" end)
        // ("=" + ({format: 1, modules: [.modules[]
              | {name, version, url, sha256: (.sha256 | ascii_downcase)}]} | tojson))
      end
  end'

# sources_sanitize <text>
# Prints <text> with every control character (C0, DEL, and C1 in its UTF-8
# encoding) replaced with "?", whatever the locale. A copy of
# module_sanitize in install/module.sh: the two must stay equal.
sources_sanitize() {
    local LC_ALL=C text="$1" c1=$'\xc2[\x80-\x9f]'
    text="${text//$c1/?}"
    text="${text//[[:cntrl:]]/?}"
    printf '%s\n' "$text"
}

# sources_has_nul <file>
# 0 when <file> holds a raw NUL byte (refused whatever the jq version).
sources_has_nul() {
    local _nul
    IFS= read -r -d '' _nul < "$1"
}

sources_url_is_valid() {
    local LC_ALL=C url="$1" authority c1=$'\xc2[\x80-\x9f]'
    case "$url" in
        https://*) ;;
        *) return 1 ;;
    esac
    case "$url" in
        *[[:space:][:cntrl:]]*|*$c1*) return 1 ;;
    esac
    authority="${url#https://}"
    authority="${authority%%[/?#]*}"
    case "$authority" in
        ''|*@*) return 1 ;;
    esac
    return 0
}

# sources_file_url <file>
# Reads one source file. Status 0: prints its url. Status 1: prints the
# reason it is invalid (not a JSON object, unknown format, invalid url).
# The name checks are the caller's.
sources_file_url() {
    local file="$1" out
    if [ ! -f "$file" ] || sources_has_nul "$file"; then
        echo "not a JSON object"
        return 1
    fi
    out="$(jq -s -r "$SOURCES_JQ_SOURCE_PROGRAM" "$file" 2> /dev/null)"
    case "$out" in
        =*)
            printf '%s\n' "${out#=}"
            return 0
            ;;
        '!'*)
            printf '%s\n' "${out#!}"
            return 1
            ;;
    esac
    echo "not a JSON object"
    return 1
}

# sources_ignore <name> <reason>
# The warning of an invalid source file, on stderr.
sources_ignore() {
    sources_sanitize "tingle module: warning: ignoring source '$1': $2" >&2
}

# sources_vendor_names <root>
# Sets SOURCES_VENDOR_NAMES to the names (file names without .json) of the
# regular files sources/vendor/*.json (symlinks excluded), sorted with
# LC_ALL=C. Empty when the folder is missing. The names are sorted
# themselves, not the file names: "a.json" comes before "a-b.json".
SOURCES_VENDOR_NAMES=()
sources_vendor_names() {
    local LC_ALL=C file name i
    SOURCES_VENDOR_NAMES=()
    for file in "$1"/sources/vendor/*.json; do
        [ -f "$file" ] && [ ! -L "$file" ] || continue
        name="${file##*/}"
        name="${name%.json}"
        # Insertion sort, in byte order (a handful of sources).
        i="${#SOURCES_VENDOR_NAMES[@]}"
        while [ "$i" -gt 0 ] && [[ "${SOURCES_VENDOR_NAMES[i - 1]}" > "$name" ]]; do
            SOURCES_VENDOR_NAMES[i]="${SOURCES_VENDOR_NAMES[i - 1]}"
            i=$((i - 1))
        done
        SOURCES_VENDOR_NAMES[i]="$name"
    done
}

sources_read() {
    local root="$1" name url i
    if url="$(sources_file_url "$root/sources/default.json")"; then
        printf 'default\t%s\n' "$url"
    else
        echo "$SOURCES_DEFAULT_WARNING" >&2
    fi
    sources_vendor_names "$root"
    i=0
    while [ "$i" -lt "${#SOURCES_VENDOR_NAMES[@]}" ]; do
        name="${SOURCES_VENDOR_NAMES[i]}"
        i=$((i + 1))
        if ! module_name_is_valid "$name"; then
            sources_ignore "$name" "invalid name"
            continue
        fi
        case "$name" in
            default|path)
                sources_ignore "$name" "reserved name"
                continue
                ;;
        esac
        if url="$(sources_file_url "$root/sources/vendor/$name.json")"; then
            printf '%s\t%s\n' "$name" "$url"
        else
            sources_ignore "$name" "$url"
        fi
    done
    return 0
}

sources_validate_index() {
    local file="$1" size out
    if ! size="$(wc -c 2> /dev/null < "$file")"; then
        echo "cannot be read" >&2
        return 1
    fi
    size="${size//[!0-9]/}"
    if [ -z "$size" ]; then
        echo "cannot be read" >&2
        return 1
    fi
    if [ "$size" -gt "$SOURCES_MAX_INDEX_BYTES" ]; then
        echo "too large" >&2
        return 1
    fi
    if sources_has_nul "$file"; then
        echo "not valid JSON" >&2
        return 1
    fi
    out="$(jq -s -r "$SOURCES_JQ_INDEX_PROGRAM" "$file" 2> /dev/null)"
    case "$out" in
        =*)
            printf '%s\n' "${out#=}"
            return 0
            ;;
        '!'*)
            sources_sanitize "${out#!}" >&2
            return 1
            ;;
    esac
    echo "not valid JSON" >&2
    return 1
}

sources_resolve() {
    local LC_ALL=C arg="$1" want="" name spec src file entry
    local count=0 found="" candidates=""
    shift
    case "$arg" in
        */*/*)
            return 2
            ;;
        */*)
            want="${arg%%/*}"
            name="${arg#*/}"
            module_name_is_valid "$want" || return 2
            ;;
        *)
            name="$arg"
            ;;
    esac
    module_name_is_valid "$name" || return 2

    for spec in "$@"; do
        src="${spec%%=*}"
        file="${spec#*=}"
        if [ -n "$want" ] && [ "$src" != "$want" ]; then
            continue
        fi
        entry="$(jq -r --arg name "$name" \
            'first(.modules[] | select(.name == $name)) | [.version, .url, .sha256] | join("\t")' \
            "$file" 2> /dev/null)" || continue
        [ -n "$entry" ] || continue
        count=$((count + 1))
        found="$src	$name	$entry"
        candidates="$candidates$src/$name	${entry%%	*}
"
    done

    case "$count" in
        0)
            return 1
            ;;
        1)
            printf '%s\n' "$found"
            return 0
            ;;
    esac
    printf '%s' "$candidates" | LC_ALL=C sort
    return 3
}

# --- `tingle module source` subcommand bodies ---------------------------------

# sources_refuse <verb> <text...>
# Prints "tingle module source <verb>: <text>" on stderr, sanitized.
sources_refuse() {
    local verb="$1"
    shift
    sources_sanitize "tingle module source $verb: $*" >&2
}

# sources_fetched_at <root> <name>
# Prints the "fetched_at" string of sources/cache/<name>.json, sanitized, or
# "never" when the file is missing or unreadable, is not one JSON object, or
# has no non-empty string "fetched_at". Never warns: cache problems belong
# to the catalog readers.
sources_fetched_at() {
    local cache="$1/sources/cache/$2.json" value=""
    if [ -f "$cache" ]; then
        value="$(jq -s -r \
            'if length == 1 and (.[0] | type) == "object" and (.[0].fetched_at | type) == "string"
             then .[0].fetched_at else empty end' \
            "$cache" 2> /dev/null)" || value=""
    fi
    if [ -z "$value" ]; then
        echo "never"
        return 0
    fi
    sources_sanitize "$value"
}

sources_list_main() {
    local root="$1" listing name url
    listing="$(sources_read "$root")"
    while IFS='	' read -r name url; do
        [ -n "$name" ] || continue
        printf '%s\t%s\t%s\n' "$name" "$url" "$(sources_fetched_at "$root" "$name")"
    done <<EOF_LISTING
$listing
EOF_LISTING
    return 0
}

sources_add_main() {
    local root="$1" name="$2" url="$3" vendor target tmp
    if ! module_name_is_valid "$name"; then
        sources_refuse add "invalid source name '$name'"
        return 1
    fi
    case "$name" in
        default|path)
            sources_refuse add "'$name' is a reserved source name"
            return 1
            ;;
    esac
    if ! sources_url_is_valid "$url"; then
        sources_refuse add "invalid URL '$url': it must start with https:// and hold no credentials, spaces or control characters"
        return 1
    fi
    vendor="$root/sources/vendor"
    target="$vendor/$name.json"
    if [ -e "$target" ] || [ -L "$target" ]; then
        sources_refuse add "source '$name' already exists; remove it first"
        return 1
    fi

    # The temporary file lives in sources/vendor/ itself, so the rename
    # stays on one filesystem; its ".tingle-" name is skipped by readers.
    if ! mkdir -p "$vendor" 2> /dev/null \
        || ! tmp="$(mktemp "$vendor/.tingle-$name.XXXXXX" 2> /dev/null)"; then
        sources_refuse add "cannot write sources/vendor/$name.json; check the permissions of the tingle folder"
        return 1
    fi
    if ! jq -n --arg url "$url" '{format: 1, url: $url}' > "$tmp" 2> /dev/null \
        || ! chmod 644 "$tmp" 2> /dev/null \
        || ! mv -f -- "$tmp" "$target" 2> /dev/null; then
        rm -f -- "$tmp" 2> /dev/null
        sources_refuse add "cannot write sources/vendor/$name.json; check the permissions of the tingle folder"
        return 1
    fi

    echo "$name is not maintained by tingle; installing from it means trusting it to run code as you." >&2
    echo "Run 'tingle module refresh $name' to fetch its index." >&2
    return 0
}

sources_remove_main() {
    local root="$1" name="$2" target
    if [ "$name" = "default" ]; then
        sources_refuse remove "the default source cannot be removed"
        return 1
    fi
    target="$root/sources/vendor/$name.json"
    if ! module_name_is_valid "$name" || { [ ! -e "$target" ] && [ ! -L "$target" ]; }; then
        sources_refuse remove "unknown source '$name'"
        return 1
    fi
    if ! rm -f -- "$target" 2> /dev/null || [ -e "$target" ] || [ -L "$target" ]; then
        sources_refuse remove "cannot delete sources/vendor/$name.json; check the permissions of the tingle folder"
        return 1
    fi
    if ! rm -f -- "$root/sources/cache/$name.json" 2> /dev/null; then
        sources_refuse remove "cannot delete sources/cache/$name.json; check the permissions of the tingle folder"
        return 1
    fi
    echo "Removed source '$name'."
    return 0
}

# sources_folder_has_mode <folder> <octal>
# Succeeds when <folder> itself has every bit of <octal> set. `find -perm -<octal>`
# is the one syntax BSD, GNU and busybox find share (stat has none).
sources_folder_has_mode() {
    [ -n "$(find "$1/." -prune -perm "-$2" -print 2>/dev/null)" ]
}

# sources_unsafe_files <label> <folder>
# Prints the "file" records of the regular *.json files (no dot-files, no
# symlinks) of <folder>, <label> being its path relative to the root, in
# LC_ALL=C order of their names, with one find for the folder.
sources_unsafe_files() {
    local LC_ALL=C label="$1" dir="$2" path name file
    local -a unsafe_test=('(' -perm -0002 -o -perm -0020 ')')
    local -a unsafe_names=() listed=()
    # The glob runs in a subshell: the caller's nullglob is never touched.
    while IFS= read -r -d '' file; do
        listed+=("$file")
    done < <(shopt -s nullglob; for file in "$dir"/*.json; do printf '%s\0' "$file"; done)
    [ ${#listed[@]} -gt 0 ] || return 0
    sources_folder_has_mode "$dir" 0020 && unsafe_test=(-perm -0002)
    while IFS= read -r -d '' path; do
        unsafe_names+=("${path##*/}")
    done < <(find "$dir/." -maxdepth 1 -type f -name '*.json' ! -name '.*' \
        "${unsafe_test[@]}" -print0 2>/dev/null)
    [ ${#unsafe_names[@]} -gt 0 ] || return 0
    for file in "${listed[@]}"; do
        name="${file##*/}"
        for path in "${unsafe_names[@]}"; do
            if [ "$path" = "$name" ]; then
                printf 'file\t%s/%s\0' "$label" "$name"
                break
            fi
        done
    done
    return 0
}

sources_unsafe_paths() {
    local LC_ALL=C root="$1" file="$1/sources/default.json"
    local -a unsafe_test=('(' -perm -0002 -o -perm -0020 ')')
    sources_folder_has_mode "$root/sources" 0002 && printf 'folder\tsources\0'
    sources_folder_has_mode "$root/sources" 0020 && unsafe_test=(-perm -0002)
    if [ -n "$(find -H "$file" -type f "${unsafe_test[@]}" -print 2>/dev/null)" ]; then
        printf 'file\tsources/default.json\0'
    fi
    sources_folder_has_mode "$root/sources/vendor" 0002 && printf 'folder\tsources/vendor\0'
    sources_unsafe_files sources/vendor "$root/sources/vendor"
    sources_folder_has_mode "$root/sources/cache" 0002 && printf 'folder\tsources/cache\0'
    sources_unsafe_files sources/cache "$root/sources/cache"
    return 0
}

# The warning of sources_warn_unsafe (one line, stderr).
SOURCES_UNSAFE_WARNING="tingle module: warning: other users can change the module sources; run 'tingle module check' for details"

sources_warn_unsafe() {
    local first
    # Process substitution, not a command substitution: the records hold NULs.
    # shellcheck disable=SC2034  # only the status of the read matters
    if IFS= read -r -d '' first < <(sources_unsafe_paths "$1"); then
        echo "$SOURCES_UNSAFE_WARNING" >&2
    fi
    return 0
}

# --- The catalog (docs/agents/module.md, #401) --------------------------------

# The fixed curl options of an index fetch (module.md, "Refresh and storage").
# -q must come first: it keeps the user's ~/.curlrc out. HTTPS only, redirects
# included.
CATALOG_INDEX_CURL_OPTS=(-q -fsSL --proto '=https' --proto-redir '=https'
    --connect-timeout 10 --max-time 30 --max-filesize 1048576)

# catalog_read's results: "<source>=<cache file>" per readable cache file of
# a source that still exists, in display order, and "1" when at least one
# cache file (readable or corrupt) of an existing source is present.
CATALOG_SPECS=()
CATALOG_EXISTS=""

# catalog_now
# The current UTC time as YYYY-MM-DDTHH:MM:SSZ.
catalog_now() {
    date -u '+%Y-%m-%dT%H:%M:%SZ'
}

# catalog_require <prefix> <tool...>
# 0 when every tool is on PATH; otherwise prints
# "<prefix>: <tool> is required; install it and retry" and returns 1.
catalog_require() {
    local prefix="$1" tool
    shift
    for tool in "$@"; do
        if ! command -v "$tool" > /dev/null 2>&1; then
            echo "$prefix: $tool is required; install it and retry" >&2
            return 1
        fi
    done
    return 0
}

# catalog_source_file_exists <root> <name>
# 0 when a source file of that name is present (valid or not): the default
# source's sources/default.json, or sources/vendor/<name>.json.
catalog_source_file_exists() {
    local root="$1" name="$2" file
    if [ "$name" = "default" ]; then
        file="$root/sources/default.json"
    else
        module_name_is_valid "$name" || return 1
        file="$root/sources/vendor/$name.json"
    fi
    [ -e "$file" ] || [ -L "$file" ]
}

# catalog_prune <root> <listing> <full>
# Removes the leftover ".tingle-*" temporary files of an interrupted refresh
# from sources/cache/ and, when <full> is 1, the cache files that have no
# matching source file (a source removed by hand).
catalog_prune() {
    local root="$1" listing="$2" full="$3" cache="$1/sources/cache" file name
    for file in "$cache"/.tingle-*; do
        if [ -e "$file" ] || [ -L "$file" ]; then
            rm -f -- "$file" 2> /dev/null
        fi
    done
    [ "$full" = "1" ] || return 0
    for file in "$cache"/*.json; do
        [ -e "$file" ] || [ -L "$file" ] || continue
        name="${file##*/}"
        name="${name%.json}"
        case "
$listing" in
            *"
$name	"*) continue ;;
        esac
        catalog_source_file_exists "$root" "$name" && continue
        rm -f -- "$file" 2> /dev/null
    done
    return 0
}

# catalog_fetch_one <root> <name> <url>
# Fetches one source's index into a temporary file of sources/cache/,
# validates it with sources_validate_index (all or nothing), adds fetched_at
# and url, then renames it over sources/cache/<name>.json. Prints
# "Refreshed <name> (<n> modules)" on stdout, or a failure line on stderr
# and returns 1, keeping the previous cache file.
catalog_fetch_one() {
    local root="$1" name="$2" url="$3" cache="$1/sources/cache" tmp norm reason
    local status=0 count prefix="tingle module refresh"
    if ! tmp="$(mktemp "$cache/.tingle-$name.XXXXXX" 2> /dev/null)" \
        || ! norm="$(mktemp "$cache/.tingle-$name.XXXXXX" 2> /dev/null)"; then
        [ -n "${tmp:-}" ] && rm -f -- "$tmp" 2> /dev/null
        sources_sanitize "$prefix: $name: cannot write sources/cache/$name.json; check the permissions of the tingle folder" >&2
        return 1
    fi
    curl "${CATALOG_INDEX_CURL_OPTS[@]}" -o "$tmp" "$url" || status=$?
    if [ "$status" -ne 0 ]; then
        rm -f -- "$tmp" "$norm" 2> /dev/null
        case "$status" in
            63) reason="the index is too large" ;;
            28) reason="the connection timed out" ;;
            22) reason="the server returned an HTTP error" ;;
            *) reason="curl exit $status" ;;
        esac
        sources_sanitize "$prefix: $name: could not fetch $url ($reason); keeping the previous copy" >&2
        return 1
    fi
    if ! reason="$(sources_validate_index "$tmp" 2>&1 > "$norm")"; then
        rm -f -- "$tmp" "$norm" 2> /dev/null
        if [ "$reason" = "unknown format" ]; then
            sources_sanitize "$prefix: $name: index rejected ($reason); keeping the previous copy; run 'tingle update' if the source needs a newer tingle" >&2
        else
            sources_sanitize "$prefix: $name: index rejected ($reason); keeping the previous copy" >&2
        fi
        return 1
    fi
    if ! jq -c --arg at "$(catalog_now)" --arg url "$url" \
            '. + {fetched_at: $at, url: $url}' "$norm" > "$tmp" 2> /dev/null \
        || ! count="$(jq -r '.modules | length' "$tmp" 2> /dev/null)" \
        || ! chmod 644 "$tmp" 2> /dev/null \
        || ! mv -f -- "$tmp" "$cache/$name.json" 2> /dev/null; then
        rm -f -- "$tmp" "$norm" 2> /dev/null
        sources_sanitize "$prefix: $name: cannot write sources/cache/$name.json; check the permissions of the tingle folder" >&2
        return 1
    fi
    rm -f -- "$norm" 2> /dev/null
    if [ "$count" = "1" ]; then
        echo "Refreshed $name (1 module)"
    else
        echo "Refreshed $name ($count modules)"
    fi
    return 0
}

# catalog_refresh <root> [<source>]
# `tingle module refresh [<source>]`: fetches every valid source's index (in
# sources_read's order), or only <source>'s, one after another. A failed
# source keeps its previous cache file and is reported on stderr; the
# others still refresh. Before fetching, removes leftover temporary files
# and, on a full refresh, cache files with no source file. Returns 0 when
# every source refreshed, 1 when any failed, or when <source> is unknown
# or there is no valid source at all. Takes no lock: sources/cache/ is
# never touched by `tingle update`, and every write is an atomic rename.
catalog_refresh() {
    local root="$1" only="${2:-}" listing name url failed=0 found=""
    local cache="$1/sources/cache" prefix="tingle module refresh"
    catalog_require "$prefix" curl jq || return 1
    listing="$(sources_read "$root")"
    if [ -n "$only" ]; then
        if ! module_name_is_valid "$only"; then
            sources_sanitize "$prefix: unknown source '$only'" >&2
            return 1
        fi
        case "
$listing" in
            *"
$only	"*) ;;
            *)
                sources_sanitize "$prefix: unknown source '$only'" >&2
                return 1
                ;;
        esac
    fi
    if [ -z "$listing" ]; then
        echo "$prefix: no valid source to refresh" >&2
        return 1
    fi
    if ! mkdir -p "$cache" 2> /dev/null || [ ! -d "$cache" ] || [ -L "$cache" ]; then
        echo "$prefix: cannot write sources/cache/; check the permissions of the tingle folder" >&2
        return 1
    fi
    if [ -n "$only" ]; then
        catalog_prune "$root" "$listing" 0
    else
        catalog_prune "$root" "$listing" 1
    fi
    while IFS='	' read -r name url; do
        [ -n "$name" ] || continue
        if [ -n "$only" ] && [ "$name" != "$only" ]; then
            continue
        fi
        found=1
        catalog_fetch_one "$root" "$name" "$url" || failed=1
    done <<EOF_CATALOG_LISTING
$listing
EOF_CATALOG_LISTING
    [ -n "$found" ] || return 1
    return "$failed"
}

# catalog_read <root>
# Reads the catalog: sets CATALOG_SPECS to "<source>=<cache file>" for every
# valid source (sources_read's order, warnings included) whose cache file
# passes sources_validate_index, and CATALOG_EXISTS to "1" when any of
# them has a cache file at all. A corrupt or unreadable cache file is
# ignored with a warning suggesting refresh, and still counts as a catalog;
# a cache file with no source is ignored silently. Always 0.
catalog_read() {
    local root="$1" listing name url file reason
    CATALOG_SPECS=()
    CATALOG_EXISTS=""
    listing="$(sources_read "$root")"
    while IFS='	' read -r name url; do
        [ -n "$name" ] || continue
        file="$root/sources/cache/$name.json"
        [ -e "$file" ] || [ -L "$file" ] || continue
        CATALOG_EXISTS=1
        if [ ! -f "$file" ] || [ -L "$file" ]; then
            reason="not a regular file"
        elif reason="$(sources_validate_index "$file" 2>&1 > /dev/null)"; then
            CATALOG_SPECS+=("$name=$file")
            continue
        fi
        sources_sanitize "tingle module: warning: ignoring the cached index of source '$name' ($reason); run 'tingle module refresh $name'" >&2
    done <<EOF_CATALOG_LISTING
$listing
EOF_CATALOG_LISTING
    return 0
}

# catalog_lookup <root> <source> <name> <check>
# Looks <name> (narrowed to <source> when it is not empty) up in the
# catalog for `install`. With no catalog: under <check> "1" it refuses
# with the refresh suggestion and never reaches the network; otherwise it
# refreshes once (its report on stderr) and goes on when that yields a
# catalog, even partly. Status 0: prints
# "<source>\t<name>\t<version>\t<url>\t<sha256>". Status 1: a refusal
# (not found, ambiguous, invalid name, no catalog), message on stderr.
catalog_lookup() {
    local root="$1" src="$2" name="$3" check="$4" arg status=0 out line
    local prefix="tingle module install"
    arg="$name"
    [ -n "$src" ] && arg="$src/$name"
    catalog_read "$root"
    if [ -z "$CATALOG_EXISTS" ]; then
        if [ "$check" = "1" ]; then
            sources_sanitize "$prefix: $arg: there is no local catalog yet; run tingle module refresh to fetch it" >&2
            return 1
        fi
        catalog_refresh "$root" >&2
        catalog_read "$root"
        if [ -z "$CATALOG_EXISTS" ]; then
            sources_sanitize "$prefix: $arg: could not fetch the catalog; nothing was installed" >&2
            return 1
        fi
    fi
    out="$(sources_resolve "$arg" ${CATALOG_SPECS[@]+"${CATALOG_SPECS[@]}"})" || status=$?
    case "$status" in
        0)
            printf '%s\n' "$out"
            return 0
            ;;
        1)
            sources_sanitize "$prefix: $arg is not in the catalog; run tingle module refresh to update the catalog" >&2
            ;;
        2)
            sources_sanitize "$prefix: invalid module name '$arg'" >&2
            ;;
        3)
            sources_sanitize "$prefix: $name is offered by several sources; use <source>/<name>:" >&2
            while IFS='	' read -r arg line; do
                [ -n "$arg" ] || continue
                sources_sanitize "  $arg $line" >&2
            done <<EOF_CATALOG_CANDIDATES
$out
EOF_CATALOG_CANDIDATES
            ;;
    esac
    return 1
}

# --- Install by name: the fetch step (module.md "Fetch step contract") --------

# The fixed curl options of a zip download (module.md, "Fetch step contract"):
# no total limit, aborted only when it stalls.
CATALOG_ZIP_CURL_OPTS=(-q -fsSL --proto '=https' --proto-redir '=https'
    --connect-timeout 10 --speed-limit 1024 --speed-time 30)

# The fetch step's work folder, removed by catalog_fetch_cleanup until
# module_install_main's trap takes over (it is then in MODULE_CLEANUP_PATHS).
CATALOG_WORK=""

# catalog_fetch_cleanup
# The fetch step's EXIT trap: releases the write lock when this process holds
# it (the recovery step), removes the work folder, then exits 1 on a failure
# or a signal, 0 otherwise.
catalog_fetch_cleanup() {
    local status=$?
    trap '' INT TERM
    tingle_lock_release
    if [ -n "$CATALOG_WORK" ]; then
        chmod -R u+rwx "$CATALOG_WORK" 2> /dev/null
        rm -rf -- "$CATALOG_WORK" 2> /dev/null
    fi
    trap - EXIT
    if [ "$status" -ne 0 ]; then
        exit 1
    fi
    exit 0
}

# catalog_zip_entries_are_safe <zip>
# Step 6: lists the zip's entries (unzip -Z) without unpacking anything and
# refuses (status 1) an absolute path, a ".." component, a backslash or a
# symlink. Status 2 when the file cannot be listed (not a zip).
catalog_zip_entries_are_safe() {
    local zip="$1" names long line
    names="$(unzip -Z1 "$zip" 2> /dev/null)" || return 2
    long="$(unzip -Z -s "$zip" 2> /dev/null)" || return 2
    while IFS= read -r line; do
        case "$line" in
            /*|..|../*|*/..|*/../*|*\\*) return 1 ;;
        esac
    done <<EOF_CATALOG_NAMES
$names
EOF_CATALOG_NAMES
    while IFS= read -r line; do
        case "$line" in
            l[-rwxsStT][-rwxsStT][-rwxsStT][-rwxsStT][-rwxsStT][-rwxsStT][-rwxsStT][-rwxsStT][-rwxsStT]' '*)
                return 1
                ;;
        esac
    done <<EOF_CATALOG_LONG
$long
EOF_CATALOG_LONG
    return 0
}

# catalog_zip_root <tree>
# Step 8, the zip root rule: prints the module source tree inside <tree>
# (the unpacked zip): <tree> itself when it holds commands.json, otherwise
# its single top-level entry when that is a folder holding commands.json.
# Status 1 otherwise. Applied once, at the top level.
catalog_zip_root() {
    local tree="$1" entry only="" count=0
    if [ -e "$tree/commands.json" ] || [ -L "$tree/commands.json" ]; then
        printf '%s\n' "$tree"
        return 0
    fi
    for entry in "$tree"/* "$tree"/.[!.]* "$tree"/..?*; do
        [ -e "$entry" ] || [ -L "$entry" ] || continue
        count=$((count + 1))
        only="$entry"
    done
    if [ "$count" -eq 1 ] && [ -d "$only" ] && [ ! -L "$only" ] \
        && { [ -e "$only/commands.json" ] || [ -L "$only/commands.json" ]; }; then
        printf '%s\n' "$only"
        return 0
    fi
    return 1
}

# catalog_recover_interrupted <root> <name>
# Install by name without --replace, with only vendor/.<name>.tingle-old left
# (vendor/<name> absent, a dangling symlink counting as present): rolls the
# old folder back with module_recover, under the lock (--dry-run under
# --check). Does nothing otherwise. Leaves the lock held for the caller to
# release; returns 1, after a refusal, on any failure. The state is read
# before the lock; module_recover reads it again under it.
catalog_recover_interrupted() {
    local root="$1" name="$2" dry=""
    [ -z "$MODULE_REPLACE" ] || return 0
    module_present "$root/vendor/.$name.tingle-old" || return 0
    ! module_present "$root/vendor/$name" || return 0
    [ -n "$MODULE_DRY_RUN" ] && dry="--dry-run"
    module_check_root_writable "$root" || return 1
    module_take_lock "$root" || return 1
    if ! module_recover "$root" "$name" ${dry:+"$dry"}; then
        tingle_lock_release
        return 1
    fi
    return 0
}

catalog_install() {
    local root="$1" src="$2" name="$3" entry origin version url sha got chosen
    local status=0 saved_verb="$MODULE_VERB" check=""
    local prefix="tingle module install"
    MODULE_VERB="install"
    [ -n "$MODULE_DRY_RUN" ] && check=1

    # 1. The tools.
    catalog_require "$prefix" curl unzip jq || return 1
    if ! command -v sha256sum > /dev/null 2>&1 && ! command -v shasum > /dev/null 2>&1; then
        echo "$prefix: sha256sum or shasum is required; install one and retry" >&2
        return 1
    fi

    # 2. The lookup (refreshing once when there is no catalog), then the
    # already-installed refusal before any download. The guard chain checks
    # again as the final authority.
    entry="$(catalog_lookup "$root" "$src" "$name" "$check")" || return 1
    IFS='	' read -r origin name version url sha <<EOF_CATALOG_ENTRY
$entry
EOF_CATALOG_ENTRY
    if ! module_name_is_valid "$name" || ! sources_url_is_valid "$url"; then
        sources_sanitize "$prefix: $name: invalid catalog entry; run tingle module refresh" >&2
        return 1
    fi
    # The traps come first: an interrupted run must not leave the lock that
    # the recovery below may take. They also remove the work folder (3).
    trap catalog_fetch_cleanup EXIT
    trap 'exit 130' INT
    trap 'exit 143' TERM
    # MODULE_NAME is read by module_check_installed, which sets the
    # MODULE_HAS_* globals; all three (and MODULE_SIM_RECOVER, set by a
    # simulated recovery) are reset for the guard chain. An interrupted
    # replacement is rolled back first, under the lock, which is released
    # before the download.
    # shellcheck disable=SC2034
    {
        MODULE_NAME="$name"
        catalog_recover_interrupted "$root" "$name" || return 1
        if ! module_check_installed "$root"; then
            tingle_lock_release
            return 1
        fi
        tingle_lock_release
        MODULE_NAME=""
        MODULE_HAS_MAP=""
        MODULE_HAS_FOLDER=""
        MODULE_SIM_RECOVER=""
    }

    # 3. The work folder, outside the install root, removed by the trap set
    # above until module_install_main's replaces it.
    if ! CATALOG_WORK="$(mktemp -d "${TMPDIR:-/tmp}/tingle-module.XXXXXX" 2> /dev/null)" \
        || [ -z "$CATALOG_WORK" ]; then
        CATALOG_WORK=""
        echo "$prefix: could not create a temporary folder; nothing was changed" >&2
        exit 1
    fi

    # 4. The download.
    curl "${CATALOG_ZIP_CURL_OPTS[@]}" -o "$CATALOG_WORK/module.zip" "$url" || status=$?
    if [ "$status" -ne 0 ]; then
        sources_sanitize "$prefix: $name: could not download $url (curl exit $status); run tingle module refresh if the catalog is stale" >&2
        exit 1
    fi

    # 5. The hash, before anything in the zip is parsed.
    got="$(tingle_sha256 "$CATALOG_WORK/module.zip" 2> /dev/null)" || got=""
    got="$(printf '%s' "$got" | tr 'A-F' 'a-f')"
    sha="$(printf '%s' "$sha" | tr 'A-F' 'a-f')"
    case "$got" in
        *[!0-9a-f]*|'') got="" ;;
    esac
    if [ "${#got}" -ne 64 ] || [ "${#sha}" -ne 64 ] || [ "$got" != "$sha" ]; then
        sources_sanitize "$prefix: $name: the downloaded zip does not match the catalog's sha256; the catalog may be stale, run tingle module refresh" >&2
        exit 1
    fi

    # 6. The entries, then 7. the unpacking.
    status=0
    catalog_zip_entries_are_safe "$CATALOG_WORK/module.zip" || status=$?
    case "$status" in
        0) ;;
        1)
            sources_sanitize "$prefix: $name: the zip holds an absolute path, a '..' component or a symlink; the source's zip is unsafe" >&2
            exit 1
            ;;
        *)
            sources_sanitize "$prefix: $name: the download is not a valid zip; the source's zip is malformed" >&2
            exit 1
            ;;
    esac
    if ! mkdir "$CATALOG_WORK/tree" 2> /dev/null \
        || ! unzip -qq -o "$CATALOG_WORK/module.zip" -d "$CATALOG_WORK/tree" < /dev/null > /dev/null 2>&1; then
        sources_sanitize "$prefix: $name: could not unpack the zip; nothing was installed" >&2
        exit 1
    fi

    # 8. The zip root rule.
    if ! chosen="$(catalog_zip_root "$CATALOG_WORK/tree")"; then
        sources_sanitize "$prefix: $name: no commands.json at the zip root or in its single top-level folder; the source's zip is malformed" >&2
        exit 1
    fi

    # 9. The hand-off: from here on the install is `--path <chosen>`, with
    # the entry's origin, version and hash recorded and no trust notice.
    # module_install_main's trap replaces ours and removes the work folder.
    # shellcheck disable=SC2034  # read by module_install_main
    {
        MODULE_ORIGIN="$origin"
        MODULE_ORIGIN_VERSION="$version"
        MODULE_ORIGIN_SHA256="$sha"
        MODULE_EXPECTED_NAME="$name"
        MODULE_VERB="$saved_verb"
    }
    MODULE_CLEANUP_PATHS+=("$CATALOG_WORK")
    module_install_main "$root" "$chosen"
}
