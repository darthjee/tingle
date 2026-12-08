#!/usr/bin/env bash
#
# sources.sh - Sourced helper library of the module sources
# (docs/agents/specs/module/sources.md): the source files, the index format
# and the ambiguous-name rule, shared by `tingle module source` and, later,
# by the catalog (`refresh`, install by name, `show`).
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
#   sources/cache/<name>.json   the fetched index of a source, with
#                               "fetched_at" (YYYY-MM-DDTHH:MM:SSZ), written
#                               by the catalog (#401) and only read here
#
# Functions (the whole interface; every other function is internal):
#
#   module_name_is_valid <name>
#     The module name pattern (README "Naming"), also used for source names.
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
# Dependencies: jq, wc, sort.
#

# Name check (docs/agents/specs/module/README.md, "Naming"). ASCII only,
# whatever the caller's locale. bin/tingle holds a byte-identical copy.
module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

# The index size cap, in bytes (sources.md "Size cap").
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
