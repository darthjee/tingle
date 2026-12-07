# Technical checks (#368)

MIN_JQ=1.6

`MIN_JQ` is computed over the planned reader cases (R01 to R31) and the feature probes (F1 to F6). The `EXTRA` raw-NUL probes (X01 to X04) are reported as a deviation and are not counted: X01 and X02 also fail on `jq` 1.8.1, and no change to the `jq` program was found that would fix them. `jq` 1.5 is a stretch goal and does not affect `MIN_JQ`. No change to the map reading program is needed for 1.6.

| Check | Verdict |
|---|---|
| R | DEVIATION (raw NUL bytes only; all planned cases pass on 1.6+) |
| S | PASS (report only) |
| P | PASS |
| B | PASS |
| D1 | PASS |
| D2 | PASS |
| D3 | PASS (reproduced on macOS bash 3.2 only) |
| D5 | PASS (row 5 is incomplete, see note) |
| D20 | DEVIATION (glob claim confirmed; a newline in a file name breaks the same guarantee) |
| L | PASS (the #393 run of the implemented loader: `jq` 1.6 to 1.8.2 on bash 3.2.57 and 5.2.37) |
| M | PASS (the #394 run of the install guard chain tests: `jq` 1.6 to 1.8.2 on bash 3.2.57 and 5.2.37; one expected failure pinned a lock race, fixed afterwards) |

The sections up to D20 record the #368 checks, run on a prototype before
[#388](https://github.com/darthjee/tingle/issues/388) changed the map reading
program. [L](#l-the-loader-run-393) records the run of the implemented loader
([#393](https://github.com/darthjee/tingle/issues/393)), and
[M](#m-the-install-guard-chain-run-394) the run of the install guard chain
tests ([#394](https://github.com/darthjee/tingle/issues/394)).

## Shared setup

Environment: host macOS 26.3.1 arm64 (Apple M4 Pro), Docker 29.3.0 (Docker Desktop 4.66.0). Images: `debian:bookworm` `sha256:1d04200c2ece1d4d75a2a6f8e11ebce7d86a2ae28b34bb2c9cbb3ee9f4953e75`; `bash:3.2` (linux/amd64 pull) `sha256:2556c2da19c32c1614d318645c73a7bf64d38be21cf69e98e3ca51f053983719`. `jq` binaries: official release assets; the SHA-256 of 1.7.1, 1.8.1 and 1.8.2 matched the release `sha256sum.txt`; 1.5 and 1.6 were not compared with a published sum. `jq` 1.8.2 is the latest 1.8.x release at run time and was run in addition to the planned versions. Hub under test: checkout at `3a00314` (`bin/` and `commands/` last changed in `f940611`).

SHA-256 of the binaries used:

```text
c6b3a7d7d3e7b70c6f51b706a3b90bd01833846c54d32ca32f0027f00226ff6d  jq-1.5
af986793a515d500ab2d35f8d2aecd656e764504b789b66d7e1a0b727a124c44  jq-1.6
5942c9b0934e510ee61eb3e30273f1b3fe2590df93933a93d7c58b81d19c8ff5  jq-1.7.1
020468de7539ce70ef1bceaf7cde2e8c4f2ca6c3afb84642aabc5c97d9fc2a0d  jq-1.8.1
b1c22172dd303f3be49e935aa56aa48a8b7a46e0bc838b4997d3bb451495870f  jq-1.8.2
```

`W` is a new, empty scratch directory; `REPO` is a checkout of the repository. Nothing is written into `REPO`. Every command block below was re-executed, in order, from this file in a fresh `W`: the outputs matched the recorded ones (P timings vary). Pulling `bash:3.2` with `--platform linux/amd64` moves the local `bash:3.2` tag if another architecture was already present.

```bash
mkdir -p "$W/jq" "$W/hub/completions" "$W/new/bin" "$W/scripts" "$W/tmp"
base=https://github.com/jqlang/jq/releases/download
curl -fsSL -o "$W/jq/jq-1.5"   "$base/jq-1.5/jq-linux64"
curl -fsSL -o "$W/jq/jq-1.6"   "$base/jq-1.6/jq-linux64"
curl -fsSL -o "$W/jq/jq-1.7.1" "$base/jq-1.7.1/jq-linux-amd64"
curl -fsSL -o "$W/jq/jq-1.8.1" "$base/jq-1.8.1/jq-linux-amd64"
curl -fsSL -o "$W/jq/jq-1.8.2" "$base/jq-1.8.2/jq-linux-amd64"
chmod 755 "$W"/jq/jq-*
shasum -a 256 "$W"/jq/jq-*
cp -R "$REPO/bin" "$REPO/commands" "$W/hub/"
cp -R "$REPO/completions/bash" "$W/hub/completions/"
```

Prototype of the new loader, used by P, B, D5 and D20. The reader, the name and path checks, both registration functions, the two loops and the `commands` verb are byte-identical to the code blocks of `README.md` and `loader.md` at `3a00314`; `append_command` is written from its prose; the rest is today's `bin/tingle`. The `Modules:` help section is not implemented.

```bash
cat > "$W/new/bin/tingle" <<'TINGLE'
#!/usr/bin/env bash
# Scratch prototype of the new loader. Not repository code.
# Verbatim from the specs: JQ_MAP_PROGRAM, read_command_map, the name checks,
# command_path_is_safe, register_core_map, register_vendor_map, the two loops
# and the "commands" verb. append_command is written from its prose. The rest is
# today's bin/tingle. The "Modules:" help section is not implemented.
set -euo pipefail

TINGLE_FOLDER="$(cd "$(dirname "$0")/.." && pwd)"
COMMANDS_DIR="$TINGLE_FOLDER/commands"

if ! command -v jq >/dev/null 2>&1; then
    echo "Error: jq is required to run tingle but was not found on PATH." >&2
    exit 1
fi

command_names=()
command_paths=()
command_short_helps=()
command_long_helps=()

find_command_index() {
    local target="$1"
    local i
    for i in "${!command_names[@]}"; do
        if [ "${command_names[$i]}" = "$target" ]; then
            echo "$i"
            return 0
        fi
    done
}

# --- README.md "Map reading contract" ---
JQ_MAP_PROGRAM='
  if length == 1 and (.[0] | type) == "object" then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | if type == "object"
                then (.path // ""), (.short_help // ""), (.long_help // "")
                else "", "", "" end))
  else error("not a command map") end
  | tostring + "\u0000"'

read_command_map() {
    jq -s -j "$JQ_MAP_PROGRAM" "$1" 2>/dev/null
}

# --- README.md "Naming" ---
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

# --- README.md "The path rule" ---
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

# --- loader.md "append_command" (written from the prose) ---
append_command() {
    local short_help="$3" long_help="$4"
    [ -z "$short_help" ] && short_help="(no description)"
    [ -z "$long_help" ] && long_help="(no description)"
    command_names+=("$1")
    command_paths+=("$2")
    command_short_helps+=("$short_help")
    command_long_helps+=("$long_help")
}

# --- loader.md "register_core_map" ---
register_core_map() {
    local cmd_file="$1" header name path short_help long_help

    {
        if ! IFS= read -r -d '' header || [ "$header" != "ok" ]; then
            echo "Error: failed to parse '$cmd_file' as JSON." >&2
            exit 1
        fi

        while IFS= read -r -d '' name \
            && IFS= read -r -d '' path \
            && IFS= read -r -d '' short_help \
            && IFS= read -r -d '' long_help; do
            [ -z "$name" ] && continue
            # First core file to define a command name wins.
            [ -n "$(find_command_index "$name")" ] && continue
            append_command "$name" "$path" "$short_help" "$long_help"
        done
    } < <(read_command_map "$cmd_file")
}

# --- loader.md "register_vendor_map" ---
register_vendor_map() {
    local cmd_file="$1" module header name path short_help long_help
    local existing_index reason="" i
    local -a names=() paths=() shorts=() longs=()

    module="$(basename "$cmd_file" .json)"

    if ! module_name_is_valid "$module"; then
        echo "Warning: skipping command map '$cmd_file': module name '$module' is not valid." >&2
        return 0
    fi

    {
        if ! IFS= read -r -d '' header || [ "$header" != "ok" ]; then
            reason="not a valid command map"
        fi

        while [ -z "$reason" ] \
            && IFS= read -r -d '' name \
            && IFS= read -r -d '' path \
            && IFS= read -r -d '' short_help \
            && IFS= read -r -d '' long_help; do
            if ! command_name_is_valid "$name"; then
                reason="invalid or reserved command name '$name'"
            elif existing_index="$(find_command_index "$name")" && [ -n "$existing_index" ]; then
                if [ "$existing_index" -lt "$core_count" ]; then
                    reason="redefines core command '$name'"
                else
                    reason="redefines module command '$name'"
                fi
            elif ! command_path_is_safe "$module" "$path"; then
                reason="unsafe path for '$name'"
            else
                names+=("$name"); paths+=("$path")
                shorts+=("$short_help"); longs+=("$long_help")
            fi
        done
    } < <(read_command_map "$cmd_file")

    if [ -z "$reason" ] && [ ${#names[@]} -eq 0 ]; then
        reason="declares no commands"
    fi

    if [ -n "$reason" ]; then
        echo "Warning: skipping command map '$cmd_file': $reason." >&2
        return 0
    fi

    for i in "${!names[@]}"; do
        append_command "${names[$i]}" "${paths[$i]}" "${shorts[$i]}" "${longs[$i]}"
    done
}

# --- loader.md "The two loops" ---
shopt -s nullglob
core_files=("$COMMANDS_DIR"/*.json)
vendor_files=("$COMMANDS_DIR"/vendor/*.json)
shopt -u nullglob

if [ ${#core_files[@]} -eq 0 ]; then
    echo "Error: no command mapping files found in $COMMANDS_DIR" >&2
    exit 1
fi

# Deterministic order. set -f keeps the file names from being globbed again.
set -f
IFS=$'\n' core_files=($(printf '%s\n' "${core_files[@]}" | sort))
IFS=$'\n' vendor_files=($(printf '%s\n' ${vendor_files[@]+"${vendor_files[@]}"} | sort))
unset IFS
set +f

for cmd_file in "${core_files[@]}"; do
    register_core_map "$cmd_file"
done

core_count=${#command_names[@]}

for cmd_file in ${vendor_files[@]+"${vendor_files[@]}"}; do
    register_vendor_map "$cmd_file"
done

print_commands_list() {
    echo "Commands:"
    local i
    for i in "${!command_names[@]}"; do
        printf "  %-13s %s\n" "${command_names[$i]}" "${command_short_helps[$i]}"
    done
}

print_general_help() {
    echo "Usage: tingle <command> [args...]"
    echo
    print_commands_list
}

command_not_found() {
    echo "Error: command '$1' not found." >&2
    print_commands_list >&2
    exit 1
}

if [ $# -eq 0 ]; then
    print_general_help
    exit 0
fi

if { [ "$1" = "help" ] || [ "$1" = "--help" ]; } && [ $# -eq 1 ]; then
    print_general_help
    exit 0
fi

if [ "$1" = "--help" ]; then
    command_name="$2"
    index="$(find_command_index "$command_name")"
    if [ -z "$index" ]; then
        command_not_found "$command_name"
    fi
    echo "${command_long_helps[$index]}"
    exit 0
fi

if [ "$1" = "resolve" ] && [ $# -eq 2 ]; then
    command_name="$2"
    index="$(find_command_index "$command_name")"
    if [ -z "$index" ]; then
        command_not_found "$command_name"
    fi
    echo "$TINGLE_FOLDER/${command_paths[$index]}"
    exit 0
fi

# --- loader.md "The commands verb" ---
if [ "$1" = "commands" ] && [ $# -eq 1 ]; then
    printf '%s\n' ${command_names[@]+"${command_names[@]}"}
    exit 0
fi

command_name="$1"
index="$(find_command_index "$command_name")"
if [ -z "$index" ]; then
    command_not_found "$command_name"
fi
shift

exec "$TINGLE_FOLDER/${command_paths[$index]}" "run" "$@"
TINGLE
chmod 755 "$W/new/bin/tingle"
```

## R: reader matrix

This section records the #368 run of the **previous** map reading program, the
one in the script below. [#388](https://github.com/darthjee/tingle/issues/388)
replaced it with the stricter program of the README's
[map reading contract](README.md#map-reading-contract), which changes the
expected result of several rows: see
[Expectations since #388](#expectations-since-388). The run of the current
program is in [L2](#l2-reader-rows-and-feature-probes).

Environment: debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15, `jq` 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, container default (POSIX) locale, user 65534. Also macOS 26.3.1 arm64, `/bin/bash` 3.2.57, `/usr/bin/jq` 1.7.1-apple and Homebrew `jq` 1.8.1, locale `en_US.UTF-8`.

```bash
cat > "$W/scripts/r.sh" <<'SCRIPT'
# r.sh - reader matrix. Arguments: label=/path/to/jq ...
# Optional environment: CORE=<dir with the released commands/*.json>
# Output: case <TAB> jq label <TAB> verdict <TAB> exit status <TAB> output
main() {
set -u
d=$(mktemp -d "${TMPDIR:-/tmp}/r.XXXXXX")

# --- verbatim from README.md "Map reading contract" ---
JQ_MAP_PROGRAM='
  if length == 1 and (.[0] | type) == "object" then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | if type == "object"
                then (.path // ""), (.short_help // ""), (.long_help // "")
                else "", "", "" end))
  else error("not a command map") end
  | tostring + "\u0000"'

read_command_map() {
    jq -s -j "$JQ_MAP_PROGRAM" "$1" 2>/dev/null
}
# -------------------------------------------------------

# prints NUL as \0, newline as \n, tab as \t, CR as \r, backslash as \\
esc() { perl -0777 -pe 's/\\/\\\\/g; s/\0/\\0/g; s/\n/\\n/g; s/\t/\\t/g; s/\r/\\r/g'; }

fx() { printf '%s' "$2" > "$d/$1.json"; }
nl=$'\n'
fx R01 '{"a": '
fx R02 '{"a" "b"}'
fx R03 'not json'
fx R04 '{"a":{"path":"p"}} garbage'
fx R05 '{"a":{"path":"p"}}}'
fx R06 '{"a":{"path":"p"}},'
fx R07 '{"a":{"path":"p"}} {'
fx R08 "{\"a\":{}}${nl}{\"b\":{}}${nl}"
fx R09 '{}{}'
fx R10 ''
fx R11 "  ${nl}${nl}"
fx R12 '[]'
fx R13 '[{"a":{}}]'
fx R14 '"x"'
fx R15 '1'
fx R16 'null'
fx R17 'true'
mkdir "$d/R19.json"                       # a directory (R18 is a missing file)
fx R20 '{}'
fx R21 '{"a":"x"}'
fx R22 '{"a":1}'
fx R23 '{"a":[1,2]}'
fx R24 '{"a":null,"b":true}'
fx R25 '{"a":{"path":"p\tq","short_help":"line1\nline2","long_help":"\n\tindented\n\n"}}'
fx R26 '{"k\n\tk":{}}'
fx R27 '{"a":{"path":" p ","short_help":"\\ \"q\" \r","long_help":"é ß \u00e9 \ud800\udf48"}}'
cat > "$d/R28.json" <<'JSON'
{
  "zeta": {
    "path": "vendor/m/z.sh",
    "short_help": "Z",
    "long_help": "Zed",
    "extra": 1
  },
  "alpha": {
    "path": "vendor/m/a.sh",
    "short_help": "A",
    "long_help": "Ay"
  }
}
JSON
fx R29 '{"a":{}}'
# informational only (open questions "Field types" and "NUL in a map")
fx I01 '{"a":{"path":1.50,"short_help":true,"long_help":{"x":[1,"y"]}}}'
fx I02 '{"a":{"path":false,"short_help":null,"long_help":100000000000000000001}}'
fx I03 '{"a":{"path":"x\u0000y","short_help":"s","long_help":"l"}}'
# extra probes: a raw NUL byte (not the \u0000 escape) followed by junk
printf '{"a":{"path":"p"}}\0]]]]' > "$d/X01.json"
printf '{}\n\0garbage'     > "$d/X02.json"   # no final newline
printf '{}\n\0garbage\n'   > "$d/X03.json"   # final newline
printf '{"a":{"path":\0zz}}\n'   > "$d/X04.json"   # NUL where a value is expected
# R31: a large multibyte field, shifted by 0..3 bytes across read buffers
chunk=$'x\xc3\xa9\xe2\x82\xac\xf0\x90\x8d\x88'
big=$(perl -e 'print $ARGV[0] x 20000' "$chunk")
for p in 0 1 2 3; do
    printf '%*s{"a":{"path":"p","short_help":"s","long_help":"%s"}}\n' "$p" '' "$big" > "$d/R31-$p.json"
done
printf 'ok\0a\0p\0s\0%s\0' "$big" > "$d/R31.exp"

E=''
e4='\0\0\0'
expect() {
    case "$1" in
        R0*|R1*) printf '%s' "$E" ;;
        R20) printf '%s' 'ok\0' ;;
        R21|R22|R23|R29) printf '%s' 'ok\0a\0\0\0\0' ;;
        R24) printf '%s' 'ok\0a\0\0\0\0b\0\0\0\0' ;;
        R25) printf '%s' 'ok\0a\0p\tq\0line1\nline2\0\n\tindented\n\n\0' ;;
        R26) printf '%s' 'ok\0k\n\tk\0\0\0\0' ;;
        R27) printf '%s' 'ok\0a\0 p \0\\ "q" \r\0é ß é 𐍈\0' ;;
        R28) printf '%s' 'ok\0zeta\0vendor/m/z.sh\0Z\0Zed\0alpha\0vendor/m/a.sh\0A\0Ay\0' ;;
    esac
}

n=0
for spec in "$@"; do
    label=${spec%%=*}; bin=${spec#*=}
    n=$((n+1)); mkdir -p "$d/bin$n"; ln -s "$bin" "$d/bin$n/jq"
    (
        PATH="$d/bin$n:$PATH"; hash -r
        printf 'VERSION\t%s\t%s\n' "$label" "$(jq --version)"
        for c in R01 R02 R03 R04 R05 R06 R07 R08 R09 R10 R11 R12 R13 R14 R15 \
                 R16 R17 R18 R19 R20 R21 R22 R23 R24 R25 R26 R27 R28 R29 X01 X02 X03 X04 I01 I02 I03; do
            rc=0; read_command_map "$d/$c.json" > "$d/out" || rc=$?
            got=$(esc < "$d/out")
            case "$c" in
                I*) v=info ;;
                X*) if [ -z "$got" ]; then v=PASS; else v=FAIL; fi ;;
                *) if [ "$got" = "$(expect "$c")" ]; then v=PASS; else v=FAIL; fi ;;
            esac
            printf '%s\t%s\t%s\trc=%s\t%s\n' "$c" "$label" "$v" "$rc" "$got"
        done

        v=PASS; rcs=''
        for p in 0 1 2 3; do
            rc=0; read_command_map "$d/R31-$p.json" > "$d/out" || rc=$?
            cmp -s "$d/out" "$d/R31.exp" || v=FAIL; rcs=$rc
        done
        printf 'R31\t%s\t%s\trc=%s\tlast stream cksum=%s, expected cksum=%s\n' "$label" "$v" "$rcs" \
            "$(cksum < "$d/out")" "$(cksum < "$d/R31.exp")"

        # the four jq features the program relies on, one by one
        feat() { # id expected command...
            id=$1; want=$2; shift 2
            rc=0; "$@" > "$d/out" 2>/dev/null || rc=$?
            got=$(esc < "$d/out")
            if [ "$got" = "$want" ]; then v=PASS; else v=FAIL; fi
            printf '%s\t%s\t%s\trc=%s\t%s\n' "$id" "$label" "$v" "$rc" "$got"
        }
        printf '1 2'   > "$d/two"
        printf '1 x'   > "$d/bad"
        printf '["a","b"]' > "$d/arr"
        feat F1-slurp    '[1,2]\n'  jq -s -c . "$d/two"
        feat F2-slurperr ''         jq -s -c . "$d/bad"
        feat F3-join     'ab'       jq -j '.[]' "$d/arr"
        feat F4-tostring 's|1|{"k":[true,null]}' jq -n -j '[("s"|tostring), (1|tostring), ({"k":[true,null]}|tostring)] | join("|")'
        feat F5-u0000    'a\0b'     jq -n -j '"a\u0000b"'
        feat F6-u0000len '3'        jq -n -j '"a\u0000b" | length'

        # the released core maps: field count and checksum of the raw stream
        if [ -n "${CORE:-}" ]; then
            for m in "$CORE"/*.json; do
                rc=0; read_command_map "$m" > "$d/out" || rc=$?
                printf 'CORE-%s\t%s\tinfo\trc=%s\tfields=%s cksum=%s\n' "${m##*/}" "$label" "$rc" \
                    "$(tr -cd '\0' < "$d/out" | wc -c | tr -d ' ')" "$(cksum < "$d/out")"
            done
        fi
    )
done

# cannot be read: a mode 000 file (meaningless as root, so skipped there)
if [ "$(id -u)" -ne 0 ]; then
    printf '{}' > "$d/noperm.json"; chmod 000 "$d/noperm.json"
    n=0
    for spec in "$@"; do
        label=${spec%%=*}; n=$((n+1))
        rc=0; ( PATH="$d/bin$n:$PATH"; hash -r; read_command_map "$d/noperm.json" ) > "$d/out" || rc=$?
        got=$(esc < "$d/out"); if [ -z "$got" ]; then v=PASS; else v=FAIL; fi
        printf 'R30\t%s\t%s\trc=%s\t%s\n' "$label" "$v" "$rc" "$got"
    done
    chmod 600 "$d/noperm.json"
fi
}
main "$@"
SCRIPT
docker run --rm -i --platform linux/amd64 --user 65534:65534 -v "$W/jq:/jq:ro" -v "$W/hub:/hub:ro" \
  -e CORE=/hub/commands debian:bookworm bash -s -- \
  1.5=/jq/jq-1.5 1.6=/jq/jq-1.6 1.7.1=/jq/jq-1.7.1 1.8.1=/jq/jq-1.8.1 1.8.2=/jq/jq-1.8.2 < "$W/scripts/r.sh"
TMPDIR="$W/tmp" CORE="$W/hub/commands" /bin/bash "$W/scripts/r.sh" \
  1.7.1-apple=/usr/bin/jq 1.8.1-brew=/opt/homebrew/bin/jq
```

NUL is shown as `\0`, newline `\n`, tab `\t`, CR `\r`, backslash `\\`. `<NUL>` in a case description is a raw NUL byte in the file. The reader's exit status (never read by the loader) was 4 for parse errors on 1.5 and 1.6 and 5 on 1.7.1 and later, 5 for the program's own `error(...)`, and 2 for a file that cannot be read.

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| R01 malformed: `{"a": ` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R02 malformed: `{"a" "b"}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R03 malformed: `not json` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R04 trailing garbage: `{"a":{"path":"p"}} garbage` | 1.5 | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | `ok\0a\0p\0\0\0` | NO |
| R04 trailing garbage: `{"a":{"path":"p"}} garbage` | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R05 trailing garbage: `{"a":{"path":"p"}}}` | 1.5 | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | `ok\0a\0p\0\0\0` | NO |
| R05 trailing garbage: `{"a":{"path":"p"}}}` | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R06 trailing garbage: `{"a":{"path":"p"}},` | 1.5 | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | `ok\0a\0p\0\0\0` | NO |
| R06 trailing garbage: `{"a":{"path":"p"}},` | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R07 trailing truncated document: `{"a":{"path":"p"}} {` | 1.5 | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | `ok\0a\0p\0\0\0` | NO |
| R07 trailing truncated document: `{"a":{"path":"p"}} {` | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R08 two documents on two lines: `{"a":{}}` / `{"b":{}}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R09 two documents, concatenated: `{}{}` | 1.5 | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | `ok\0` | NO |
| R09 two documents, concatenated: `{}{}` | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R10 empty file (0 bytes) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R11 whitespace-only file | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R12 `[]` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R13 `[{"a":{}}]` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R14 top-level string `"x"` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R15 top-level number `1` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R16 top-level `null` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R17 top-level `true` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "does not parse, has trailing garbage, holds several JSON documents, is empty, or is not a single object produces **no output at all**, not even the header" | (no output) | yes |
| R18 missing file | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | reason table: "the file does not parse [...] or cannot be read" is not a valid command map, so no output | (no output) | yes |
| R19 a directory named `*.json` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | reason table: "the file does not parse [...] or cannot be read" is not a valid command map, so no output | (no output) | yes |
| R20 `{}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "An empty object `{}` produces only the header." | `ok\0` | yes |
| R21 string value `{"a":"x"}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "A command value that is not an object produces three empty fields." | `ok\0a\0\0\0\0` | yes |
| R22 number value `{"a":1}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "A command value that is not an object produces three empty fields." | `ok\0a\0\0\0\0` | yes |
| R23 array value `{"a":[1,2]}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "A command value that is not an object produces three empty fields." | `ok\0a\0\0\0\0` | yes |
| R24 null and boolean values `{"a":null,"b":true}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "A command value that is not an object produces three empty fields." | `ok\0a\0\0\0\0b\0\0\0\0` | yes |
| R25 newlines and tabs, incl. leading and trailing newlines, in the three fields | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "Field contents, including newlines and tabs, are passed through unchanged." | `ok\0a\0p\tq\0line1\nline2\0\n\tindented\n\n\0` | yes |
| R26 newline and tab in a command name | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "Field contents, including newlines and tabs, are passed through unchanged." | `ok\0k\n\tk\0\0\0\0` | yes |
| R27 spaces, backslash, quotes, CR, UTF-8 and `\u` escapes in fields | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "Field contents, including newlines and tabs, are passed through unchanged." | `ok\0a\0 p \0\\ "q" \r\0é ß é 𐍈\0` | yes |
| R28 valid pretty-printed two-command map, keys `zeta` then `alpha`, one extra inner key | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "the header `ok`, then four fields per command (name, `path`, `short_help`, `long_help`), in the map's key order" | `ok\0zeta\0vendor/m/z.sh\0Z\0Zed\0alpha\0vendor/m/a.sh\0A\0Ay\0` | yes |
| R29 object value with no fields `{"a":{}}` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | program: `(.path // "")`, same for `short_help`, `long_help` | `ok\0a\0\0\0\0` | yes |
| R30 file with mode 000, non-root user | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | reason table: "the file does not parse [...] or cannot be read" is not a valid command map, so no output | (no output) | yes |
| R31 200000-byte multibyte `long_help`, file shifted by 0 to 3 bytes | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "Field contents, including newlines and tabs, are passed through unchanged." | byte-identical to the expected stream | yes |
| F1-slurp `jq -s -c .` on `1 2` | 1.5 | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." | `[1]\n2\n` | NO |
| F1-slurp `jq -s -c .` on `1 2` | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." | `[1,2]\n` | yes |
| F2-slurperr `jq -s -c .` on `1 x` (parse error while slurping) | 1.5 | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." and `-s` yields nothing on a parse error | `[1]\n` | NO |
| F2-slurperr `jq -s -c .` on `1 x` (parse error while slurping) | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." and `-s` yields nothing on a parse error | (no output) | yes |
| F3-join `jq -j '.[]'` on `["a","b"]` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." | `ab` | yes |
| F4-tostring `tostring` of a string, a number, an object, joined with `\|` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." | `s\|1\|{"k":[true,null]}` | yes |
| F5-u0000 `jq -n -j '"a\u0000b"'` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." | `a\0b` | yes |
| F6-u0000len `jq -n -j '"a\u0000b" \| length'` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "The program relies on `-s`, `-j`, `tostring` and the `"\u0000"` string escape." | `3` | yes |
| X01 EXTRA: raw NUL byte then junk after the object, no final newline: `{"a":{"path":"p"}}<NUL>]]]]` | 1.5, 1.6, 1.7.1, 1.8.1, 1.7.1-apple, 1.8.1-brew | same "no output at all" sentence (the file does not parse / has trailing garbage) | `ok\0a\0p\0\0\0` | NO |
| X01 EXTRA: raw NUL byte then junk after the object, no final newline: `{"a":{"path":"p"}}<NUL>]]]]` | 1.8.2 | same "no output at all" sentence (the file does not parse / has trailing garbage) | (no output) | yes |
| X02 EXTRA: raw NUL then junk on a last line without newline: `{}\n<NUL>garbage` | 1.5, 1.6, 1.7.1, 1.8.1, 1.7.1-apple, 1.8.1-brew | same "no output at all" sentence (the file does not parse / has trailing garbage) | `ok\0` | NO |
| X02 EXTRA: raw NUL then junk on a last line without newline: `{}\n<NUL>garbage` | 1.8.2 | same "no output at all" sentence (the file does not parse / has trailing garbage) | (no output) | yes |
| X03 EXTRA (control): `{}\n<NUL>garbage\n` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | same "no output at all" sentence (the file does not parse / has trailing garbage) | (no output) | yes |
| X04 EXTRA: raw NUL where a value is expected: `{"a":{"path":<NUL>zz}}\n` | 1.5, 1.6 | same "no output at all" sentence (the file does not parse / has trailing garbage) | `ok\0a\00\0\0\0` | NO |
| X04 EXTRA: raw NUL where a value is expected: `{"a":{"path":<NUL>zz}}\n` | 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | same "no output at all" sentence (the file does not parse / has trailing garbage) | (no output) | yes |
| I01 INFO: `path` 1.50, `short_help` true, `long_help` object | 1.5, 1.6 | (open question; not specified) | `ok\0a\01.5\0true\0{"x":[1,"y"]}\0` | info |
| I01 INFO: `path` 1.50, `short_help` true, `long_help` object | 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | (open question; not specified) | `ok\0a\01.50\0true\0{"x":[1,"y"]}\0` | info |
| I02 INFO: `path` false, `short_help` null, `long_help` 100000000000000000001 | 1.5, 1.6 | (open question; not specified) | `ok\0a\0\0\01e+20\0` | info |
| I02 INFO: `path` false, `short_help` null, `long_help` 100000000000000000001 | 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | (open question; not specified) | `ok\0a\0\0\0100000000000000000001\0` | info |
| I03 INFO: `\u0000` escape inside `path` `"x\u0000y"` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | (open question; not specified) | `ok\0a\0x\0y\0s\0l\0` | info |
| released map `node.json`: NUL-terminated field count and `cksum` of the stream | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | same stream on every version | `fields=1 cksum=1841056114 3` | yes |
| released map `python.json`: NUL-terminated field count and `cksum` of the stream | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | same stream on every version | `fields=9 cksum=135948780 27631` | yes |
| released map `shell.json`: NUL-terminated field count and `cksum` of the stream | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | same stream on every version | `fields=17 cksum=663682862 6469` | yes |

Summary: R01 to R31 pass on 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple and 1.8.1-brew (R30 included). `jq` 1.5 fails R04, R05, R06, R07, R09, F1 and F2: its `-s` can run the program on only part of the input (what precedes a parse error, or the values before the last one at the end of the file), so a map with trailing garbage is accepted.

Verdict: DEVIATION: all planned cases pass on `jq` 1.6 and later, but a map file holding a raw NUL byte can still be accepted (bytes after the NUL silently dropped on 1.5 to 1.8.1 when its line has no final newline; the NUL read as the number 0 on 1.5 and 1.6), so "does not parse or has trailing garbage produces no output at all" does not hold for such a file below `jq` 1.8.2.

### Expectations since #388

The "Expected" column above quotes the previous contract. Under the current
program ([#388](https://github.com/darthjee/tingle/issues/388)) the rows below
expect a different result, and the observed output above no longer applies to
them:

| Rows | Previous expectation | Expectation since #388 |
|---|---|---|
| R21 to R24 (a command value that is a string, number, array, `null` or boolean) | three empty fields | no output: the map is not valid |
| R25, tab in `path` | passed through | no output: a control character in `path` refuses the map |
| R25b, newlines and tabs in the help texts | passed through | `short_help`: every control character, newline and tab included, becomes `?`; `long_help` keeps newlines and tabs |
| R26, newline and tab in a command name | passed through | no output: a control character in a name refuses the map |
| R27, CR in `short_help` | passed through | the CR becomes `?`; spaces, backslash, quotes, UTF-8 and `\u` escapes unchanged |
| C04, C05 (control characters in the help texts) | (new rows) | each control character becomes `?`, except newline and tab in `long_help` |
| R32, `null` fields | (new row) | read as `""` |
| I01, I02 (non-string `path`, `short_help` or `long_help`) | informational | no output: the map is not valid |
| I03, `\u0000` in `path` | informational | no output: the map is not valid |
| X01 to X04 (raw NUL byte) | reported as a deviation | no output on every `jq` version: `read_command_map` refuses the file before `jq` runs |

The other rows keep their expectation. The rows were run against the current
program in [L2](#l2-reader-rows-and-feature-probes): all pass on `jq` 1.6,
1.7.1, 1.8.1 and 1.8.2 on bash 3.2.57 and 5.2.37, and on macOS.

## S: sort and glob order

Environment: macOS 26.3.1 arm64, `/bin/bash` 3.2.57, `/usr/bin/sort` 2.3-Apple (197). debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15, coreutils 9.1-1, libc6 and locales 2.36-9+deb12u14 (`en_US.UTF-8` generated). Optional: bash:3.2 image, Alpine 3.22.8 amd64 musl (emulated), bash 3.2.57. Locales `C` and `en_US.UTF-8`. `jq` not involved.

```bash
cat > "$W/scripts/s.sh" <<'SCRIPT'
# s.sh - sort and glob order. Run with the bash under test.
main() {
d=$(mktemp -d "${TMPDIR:-/tmp}/s.XXXXXX")
cd "$d" || exit 1
touch b.json ab.json a0.json a.json a-b.json
printf 'bash %s\n' "$BASH_VERSION"
printf 'sort: %s\n' "$(command -v sort)"
for loc in C en_US.UTF-8; do
    if command -v locale >/dev/null 2>&1; then
        printf '== LC_ALL=%s  (%s)\n' "$loc" "$(LC_ALL=$loc locale 2>&1 | grep -E 'LC_COLLATE|Cannot' | tr '\n' ' ')"
    else
        printf '== LC_ALL=%s  (no locale command)\n' "$loc"
    fi
    # glob order, as bash expands it
    LC_ALL=$loc "$BASH" -c 'cd "$1" && f=(*.json) && echo "glob, base names:  ${f[*]}"' _ "$d" 2>&1
    LC_ALL=$loc "$BASH" -c 'f=("$1"/*.json); f=("${f[@]##*/}"); echo "glob, full paths:  ${f[*]}"' _ "$d" 2>&1
    # sort order of the same names
    LC_ALL=$loc "$BASH" -c 'cd "$1" && echo "sort, base names:  $(printf "%s\n" *.json | sort | tr "\n" " ")"' _ "$d" 2>&1
    # module names only, without the .json suffix (extra, for comparison)
    LC_ALL=$loc "$BASH" -c 'echo "sort, no suffix:   $(printf "%s\n" b ab a0 a a-b | sort | tr "\n" " ")"' 2>&1
    # exactly as the loader does it: full paths, set -f, sort
    LC_ALL=$loc "$BASH" -c '
        set -euo pipefail
        f=("$1"/*.json)
        set -f
        IFS=$'\''\n'\'' f=($(printf "%s\n" "${f[@]}" | sort))
        unset IFS
        set +f
        f=("${f[@]##*/}"); echo "loader snippet:    ${f[*]}"' _ "$d" 2>&1
done
cd / && rm -rf "$d"
}
main "$@"
SCRIPT
TMPDIR="$W/tmp" /bin/bash "$W/scripts/s.sh"
docker run --rm -i --platform linux/amd64 -v "$W/scripts:/s:ro" debian:bookworm bash -c '
  set -e
  apt-get update -qq >/dev/null
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq locales >/dev/null 2>&1
  sed -i "s/^# *\(en_US.UTF-8 UTF-8\)/\1/" /etc/locale.gen
  locale-gen >/dev/null
  dpkg-query -W -f="\${Package} \${Version}\n" locales libc6 coreutils
  locale -a | tr "\n" " "; echo
  bash /s/s.sh'
docker run --rm -i --platform linux/amd64 -v "$W/scripts:/s:ro" bash:3.2 bash /s/s.sh
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| glob (base names), glob (full paths), `printf \| sort` and the loader snippet (full paths) | macOS 26.3.1 arm64, `C` | maps load "in sorted order"; the locale is an open question | `a-b.json a.json a0.json ab.json b.json` | recorded |
| glob (base names), glob (full paths), `printf \| sort` and the loader snippet (full paths) | macOS 26.3.1 arm64, `en_US.UTF-8` | maps load "in sorted order"; the locale is an open question | `a-b.json a.json a0.json ab.json b.json` | recorded |
| glob (base names), glob (full paths), `printf \| sort` and the loader snippet (full paths) | debian:bookworm, `C` | maps load "in sorted order"; the locale is an open question | `a-b.json a.json a0.json ab.json b.json` | recorded |
| glob (base names), glob (full paths), `printf \| sort` and the loader snippet (full paths) | debian:bookworm, `en_US.UTF-8` | maps load "in sorted order"; the locale is an open question | `a0.json a-b.json ab.json a.json b.json` | recorded |
| glob (base names), glob (full paths), `printf \| sort` and the loader snippet (full paths) | bash:3.2 Alpine, `C` and `en_US.UTF-8` (no `locale` command) | maps load "in sorted order"; the locale is an open question | `a-b.json a.json a0.json ab.json b.json` | recorded |
| extra: `sort` of the names without `.json` | all of the above except debian `en_US.UTF-8` | maps load "in sorted order"; the locale is an open question | `a a-b a0 ab b` | recorded |
| extra: `sort` of the names without `.json` | debian:bookworm, `en_US.UTF-8` | maps load "in sorted order"; the locale is an open question | `a a0 a-b ab b` | recorded |

Only glibc under `en_US.UTF-8` differs, and there the `.json` suffix takes part in the comparison (`a` sorts first without it and fourth with it). The decision belongs to the *Map reading edge cases* issue, which pinned both loops to `LC_ALL=C` ([#388](https://github.com/darthjee/tingle/issues/388), see [Precedence](README.md#precedence)). The Alpine run says nothing about glibc.

Verdict: PASS

## P: process count

Environment: macOS 26.3.1 arm64 (Apple M4 Pro), `/bin/bash` 3.2.57, native arm64 `jq` 1.8.1 (`/opt/homebrew/bin/jq`), locale `en_US.UTF-8`. Today's hub and the prototype run from scratch copies in which every registered command is replaced by a stub that does nothing, so only the hub's own `jq` calls are counted.

```bash
cat > "$W/scripts/p.sh" <<'SCRIPT'
# p.sh - jq processes per hub invocation, and one timing.
# Needs $W/hub (today's bin, commands, completions) and $W/new/bin/tingle.
main() {
set -u
d=$(mktemp -d "${TMPDIR:-/tmp}/p.XXXXXX")
cp -R "$W/hub" "$d/today"
cp -R "$W/hub" "$d/new"; cp "$W/new/bin/tingle" "$d/new/bin/tingle"
# stub every registered command, so that only the hub's own jq calls are counted
for root in "$d/today" "$d/new"; do
    jq -r '.[].path' "$root"/commands/*.json | while IFS= read -r p; do
        mkdir -p "$root/${p%/*}"; printf '#!/bin/sh\nexit 0\n' > "$root/$p"; chmod +x "$root/$p"
    done
done
real=$(command -v jq)
printf 'bash %s\njq %s at %s\n' "$BASH_VERSION" "$("$real" --version)" "$real"
printf 'core maps: %s, core commands: %s\n' "$(ls "$d"/today/commands/*.json | wc -l | tr -d ' ')" \
    "$("$BASH" "$d/today/bin/tingle" --help | grep -c '^  ')"

mkdir "$d/shim"
cat > "$d/shim/jq" <<EOF
#!/bin/sh
{ printf '%s ' "\$@" | tr '\n' ' '; echo; } >> "\$JQ_LOG"
exec "$real" "\$@"
EOF
chmod +x "$d/shim/jq"

count() { # label command...
    label=$1; shift; : > "$d/log"
    rc=0; JQ_LOG="$d/log" PATH="$d/shim:$PATH" "$@" > "$d/stdout" 2> "$d/stderr" || rc=$?
    printf '%-44s jq calls=%-3s status=%s stderr_lines=%s\n' "$label" \
        "$(wc -l < "$d/log" | tr -d ' ')" "$rc" "$(wc -l < "$d/stderr" | tr -d ' ')"
}
complete_today='source "$1/completions/bash/tingle.sh"; COMP_WORDS=(tingle ""); COMP_CWORD=1; _tingle_complete_command_names; echo "${COMPREPLY[*]}"'

for v in today new; do
    count "$v: tingle --help"         "$BASH" "$d/$v/bin/tingle" --help
    count "$v: tingle install (dispatch)" "$BASH" "$d/$v/bin/tingle" install
    count "$v: tingle resolve install" "$BASH" "$d/$v/bin/tingle" resolve install
done
count "today: tingle <TAB> (completion script)" "$BASH" -c "$complete_today" _ "$d/today"
echo "today, calls of 'tingle --help' by kind:"
: > "$d/log"; JQ_LOG="$d/log" PATH="$d/shim:$PATH" "$BASH" "$d/today/bin/tingle" --help >/dev/null
printf '  jq empty: %s\n' "$(grep -c '^empty ' "$d/log")"
printf '  jq keys_unsorted[]: %s\n' "$(grep -c 'keys_unsorted' "$d/log")"
printf '  jq per field: %s\n' "$(grep -c -- '--arg name' "$d/log")"
count "new: tingle commands (what completion runs)" "$BASH" "$d/new/bin/tingle" commands

"$BASH" "$d/today/bin/tingle" --help > "$d/h1"; "$BASH" "$d/new/bin/tingle" --help > "$d/h2"
cmp -s "$d/h1" "$d/h2" && echo "--help output, today vs new, core maps only: identical"

# two valid modules and one invalid module name, new loader
mkdir -p "$d/new/commands/vendor"
for m in hello other; do
    printf '{"%s":{"path":"vendor/%s/main.sh","short_help":"h","long_help":"h"}}\n' "$m" "$m" > "$d/new/commands/vendor/$m.json"
done
printf '{"x":{"path":"vendor/Bad_Mod/main.sh"}}\n' > "$d/new/commands/vendor/Bad_Mod.json"
count "new + hello, other, Bad_Mod: tingle --help" "$BASH" "$d/new/bin/tingle" --help
echo "  jq calls by map file:"; awk '{print "    " $NF}' "$d/log" | sed "s|$d/new/||"
sed "s|$d/new/||; s|^|  stderr: |" "$d/stderr"
rm -rf "$d/new/commands/vendor"

# wall-clock timing, real jq, no shim; one warm-up run first
TIMEFORMAT='%3R'
for v in today new; do
    for args in --help install; do
        "$BASH" "$d/$v/bin/tingle" $args >/dev/null
        t=$( { time "$BASH" "$d/$v/bin/tingle" $args >/dev/null; } 2>&1 )
        t20=$( { time for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do "$BASH" "$d/$v/bin/tingle" $args >/dev/null; done; } 2>&1 )
        printf 'timing %-6s tingle %-8s one run: %s s   20 runs in a row: %s s\n' "$v" "$args" "$t" "$t20"
    done
done
rm -rf "$d"
}
main "$@"
SCRIPT
TMPDIR="$W/tmp" W="$W" /bin/bash "$W/scripts/p.sh"
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| today: `tingle --help` | `jq` 1.8.1 | today: "Each map costs two `jq` processes, plus three per command" (3 maps, 6 commands) | 24 calls (3 `empty`, 3 `keys_unsorted[]`, 18 per field), status 0 | yes |
| today: `tingle install` (dispatch to a stub) | `jq` 1.8.1 | today: "Each map costs two `jq` processes, plus three per command" (3 maps, 6 commands) | 24 calls, status 0 | yes |
| today: `tingle resolve install` | `jq` 1.8.1 | today: "Each map costs two `jq` processes, plus three per command" (3 maps, 6 commands) | 24 calls, status 0 | yes |
| today: `tingle <TAB>` (completion script) | `jq` 1.8.1 | (baseline; two per map) | 6 calls | yes |
| new: `tingle --help` | `jq` 1.8.1 | "at most one `jq` process per map file" (3 core maps) | 3 calls, status 0, no stderr | yes |
| new: `tingle install` (dispatch to a stub) | `jq` 1.8.1 | "at most one `jq` process per map file" (3 core maps) | 3 calls, status 0, no stderr | yes |
| new: `tingle resolve install` | `jq` 1.8.1 | "at most one `jq` process per map file" (3 core maps) | 3 calls, status 0, no stderr | yes |
| new: `tingle commands` (what the new completion runs) | `jq` 1.8.1 | "at most one `jq` process per map file" (3 core maps) | 3 calls, status 0, no stderr | yes |
| new: `--help` with vendor maps `hello`, `other`, `Bad_Mod` | `jq` 1.8.1 | "three for the core, plus one per installed module with a valid name" | 5 calls (3 core, `hello`, `other`; none for `Bad_Mod`), one warning for `Bad_Mod`, status 0 | yes |
| `--help` stdout, today vs new, core maps only | `jq` 1.8.1 | "byte-for-byte unchanged" | identical | yes |
| timing, one run (after one warm-up): `--help` | `jq` 1.8.1 | (for the record) | today 0.117 s, new 0.035 s | recorded |
| timing, one run (after one warm-up): `install` dispatch | `jq` 1.8.1 | (for the record) | today 0.096 s, new 0.041 s | recorded |
| timing, 20 runs in a row: `--help` | `jq` 1.8.1 | (for the record) | today 1.909 s, new 0.677 s | recorded |
| timing, 20 runs in a row: `install` dispatch | `jq` 1.8.1 | (for the record) | today 2.005 s, new 0.747 s | recorded |

A second execution of the same block gave the same call counts, with one-run timings of 0.096 s and 0.105 s today and 0.041 s and 0.040 s new (`--help`, dispatch), and 20-run timings of 2.089 s, 1.979 s, 0.723 s and 0.782 s.

Verdict: PASS

## B: bash primitives

Environment: macOS 26.3.1 arm64, `/bin/bash` 3.2.57, `jq` 1.8.1, locales `C` and `en_US.UTF-8`. Also bash:3.2 image, Alpine 3.22.8 amd64 musl (emulated) with `jq` 1.6, and debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15 with `jq` 1.6, both locale `C`.

```bash
cat > "$W/scripts/b.sh" <<'SCRIPT'
# b.sh - bash primitives. Run with the bash under test; needs jq on PATH,
# $W/hub and $W/new/bin/tingle. LOCALES defaults to "C en_US.UTF-8".
main() {
set -u
d=$(mktemp -d "${TMPDIR:-/tmp}/b.XXXXXX")
printf 'bash %s, %s\n' "$BASH_VERSION" "$(jq --version)"

# ---- shared by the read cases: reader verbatim from README.md ----
cat > "$d/reader.sh" <<'EOF'
set -euo pipefail
JQ_MAP_PROGRAM='
  if length == 1 and (.[0] | type) == "object" then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | if type == "object"
                then (.path // ""), (.short_help // ""), (.long_help // "")
                else "", "", "" end))
  else error("not a command map") end
  | tostring + "\u0000"'
read_command_map() {
    jq -s -j "$JQ_MAP_PROGRAM" "$1" 2>/dev/null
}
esc() { local s=$1; s=${s//\\/\\\\}; s=${s//$'\n'/\\n}; s=${s//$'\t'/\\t}; s=${s//$'\r'/\\r}; printf '%s' "$s"; }
EOF

# B1: every field read back byte for byte
cat > "$d/b1.sh" <<'EOF'
. "$1/reader.sh"
map=$1/full.json; : > "$1/back"; n=0
{
    IFS= read -r -d '' header
    printf '%s\0' "$header" >> "$1/back"
    while IFS= read -r -d '' name \
        && IFS= read -r -d '' path \
        && IFS= read -r -d '' short_help \
        && IFS= read -r -d '' long_help; do
        n=$((n+1))
        printf '%s\0' "$name" "$path" "$short_help" "$long_help" >> "$1/back"
        echo "  command $n: [$(esc "$name")] [$(esc "$path")] [$(esc "$short_help")] [$(esc "$long_help")]"
    done
} < <(read_command_map "$map")
read_command_map "$map" > "$1/raw"
cmp -s "$1/raw" "$1/back" && echo "  header=$header commands=$n; stream rebuilt from the variables is identical to jq's output"
echo "  after the group, in the same shell: header=$header n=$n"
EOF
cat > "$d/full.json" <<'JSON'
{
  "a": {"path": "  lead and trail  ", "short_help": "back\\slash \\n literal", "long_help": "\n\tline one\nline two\n\n"},
  "b": {},
  "c": {"path": "é€𐍈", "short_help": "* ? [a] $HOME `x` \"q\"", "long_help": "-r -d"}
}
JSON
for loc in ${LOCALES:-C en_US.UTF-8}; do
    echo "== B1 read -r -d '' under set -u, LC_ALL=$loc"
    LC_ALL=$loc "$BASH" "$d/b1.sh" "$d" 2>&1; echo "  status=$?"
done

# B2-B4: the header test of register_core_map / register_vendor_map
cat > "$d/b2.sh" <<'EOF'
. "$1/reader.sh"
map=$1/$2.json; reason=""; n=0
{
    if ! IFS= read -r -d '' header || [ "$header" != "ok" ]; then
        reason="not a valid command map"
    fi
    while [ -z "$reason" ] \
        && IFS= read -r -d '' name \
        && IFS= read -r -d '' path \
        && IFS= read -r -d '' short_help \
        && IFS= read -r -d '' long_help; do
        n=$((n+1))
    done
} < <(read_command_map "$map")
echo "  reason=[$reason] commands=$n"
EOF
printf '{"a":' > "$d/broken.json"; printf '' > "$d/empty.json"; printf '{}' > "$d/obj.json"
for m in broken empty obj; do
    echo "== B2 header check, map '$m'"; "$BASH" "$d/b2.sh" "$d" "$m" 2>&1; echo "  status=$?"
done
cat > "$d/b3.sh" <<'EOF'
. "$1/reader.sh"
{
    if ! IFS= read -r -d '' header || [ "$header" != "ok" ]; then
        echo "  inside the group: exit 1" >&2
        exit 1
    fi
} < <(read_command_map "$1/broken.json")
echo "  NOT REACHED"
EOF
echo "== B3 exit 1 inside { } < <(...)"; "$BASH" "$d/b3.sh" "$d" 2>&1; echo "  status=$?"

# B4: the sort block of loader.md, with and without set -f
mkdir -p "$d/g/commands/vendor"
cat > "$d/sort-f.sh" <<'EOF'
set -euo pipefail
COMMANDS_DIR=$1
shopt -s nullglob
core_files=("$COMMANDS_DIR"/*.json)
vendor_files=("$COMMANDS_DIR"/vendor/*.json)
shopt -u nullglob
if [ ${#core_files[@]} -eq 0 ]; then echo "no core map" >&2; exit 1; fi
# Deterministic order. set -f keeps the file names from being globbed again.
set -f
IFS=$'\n' core_files=($(printf '%s\n' "${core_files[@]}" | sort))
IFS=$'\n' vendor_files=($(printf '%s\n' ${vendor_files[@]+"${vendor_files[@]}"} | sort))
unset IFS
set +f
echo "  matched vendor files: ${#vendor_files[@]}"
for f in ${vendor_files[@]+"${vendor_files[@]}"}; do echo "    <${f##*/}>"; done
case $- in *f*) echo "  noglob still on" ;; *) set -- "$COMMANDS_DIR"/*.json; echo "  globbing restored: ${1##*/}" ;; esac
EOF
sed -e '/^set -f$/d' -e '/^set +f$/d' "$d/sort-f.sh" > "$d/sort-nof.sh"
printf '{}' > "$d/g/commands/core.json"
echo "== B4a no vendor map (empty array, set -u)"; "$BASH" "$d/sort-f.sh" "$d/g/commands" 2>&1; echo "  status=$?"
( cd "$d/g/commands/vendor" && for f in 'a*.json' 'a.json' 'ab.json' 'b c.json' '?.json' '[ab].json'; do printf '{}' > "$f"; done )
echo "== files in commands/vendor: $(cd "$d/g/commands/vendor" && set -f && printf '<%s> ' $(ls -1 | tr ' ' '_'))(a space is shown as _)"
echo "== B4b with set -f (loader.md)";  "$BASH" "$d/sort-f.sh"   "$d/g/commands" 2>&1; echo "  status=$?"
echo "== B4c without set -f (control)"; "$BASH" "$d/sort-nof.sh" "$d/g/commands" 2>&1; echo "  status=$?"

# B5: whole prototype loader on this bash
mkdir -p "$d/h/bin" "$d/h/commands"
cp "$W/new/bin/tingle" "$d/h/bin/tingle"; cp "$W"/hub/commands/*.json "$d/h/commands/"
run() { echo "== B5 $1"; shift; rc=0; "$BASH" "$d/h/bin/tingle" "$@" > "$d/o" 2> "$d/e" || rc=$?
        echo "  status=$rc stdout_lines=$(wc -l < "$d/o" | tr -d ' ') stderr_lines=$(wc -l < "$d/e" | tr -d ' ')"
        sed "s|$d/h|<root>|g; s|^|  stderr: |" "$d/e"; }
run "no commands/vendor: --help" --help
run "no commands/vendor: commands" commands
echo "  names: $(tr '\n' ' ' < "$d/o")"
mkdir -p "$d/h/commands/vendor"
run "empty commands/vendor: commands" commands
printf '{}' > "$d/h/commands/vendor/nothing.json"
printf '{"x":' > "$d/h/commands/vendor/broken.json"
printf '{"hi":{"path":"vendor/ok/main.sh","long_help":"l1\\n\\tl2"}}' > "$d/h/commands/vendor/ok.json"
run "vendor maps nothing ({}), broken, ok: commands" commands
echo "  names: $(tr '\n' ' ' < "$d/o")"
run "--help hi" --help hi
sed 's/	/\\t/g; s|^|  stdout: |' "$d/o"
rm -rf "$d"
}
main "$@"
SCRIPT
TMPDIR="$W/tmp" W="$W" /bin/bash "$W/scripts/b.sh"
for img in bash:3.2 debian:bookworm; do
  docker run --rm -i --platform linux/amd64 -v "$W/jq:/jq:ro" -v "$W/hub:/w/hub:ro" -v "$W/new:/w/new:ro" -v "$W/scripts:/s:ro" -e W=/w -e LOCALES=C "$img" \
    sh -c 'mkdir -p /tmp/b && ln -s /jq/jq-1.6 /tmp/b/jq && PATH=/tmp/b:$PATH bash /s/b.sh'
done
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| B1 `read -r -d ''` over the `jq -j` stream under `set -u`: 3 commands with empty fields, leading/trailing spaces and newlines, tabs, backslashes, glob and `$` characters, UTF-8 | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "Bash reads it with `read -r -d ''`, which bash 3.2 supports." | `ok`, 3 commands; stream rebuilt from the variables is byte-identical to `jq`'s output; status 0 | yes |
| B1 variables after the group | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "The `{ ... } < <(...)` group runs in the current shell, so `exit 1` aborts the hub and the arrays stay visible afterwards." | `header=ok n=3` visible after the group | yes |
| B2 broken map, empty file | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "A missing `ok` header means \"not a valid command map\"." | `reason=[not a valid command map] commands=0`, no unbound-variable error, status 0 | yes |
| B2 `{}` | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "An empty object `{}` produces only the header." | `reason=[] commands=0`, status 0 | yes |
| B3 `exit 1` inside the group | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "The `{ ... } < <(...)` group runs in the current shell, so `exit 1` aborts the hub and the arrays stay visible afterwards." | status 1; the line after the group is not reached | yes |
| B4a sort block, no vendor map, `set -u` | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "no expansion of a possibly empty array may abort the hub" | 0 vendor files, globbing restored afterwards, status 0 | yes |
| B4b sort block with `set -f`; files `a*.json`, `?.json`, `[ab].json`, `a.json`, `ab.json`, `b c.json` | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "set -f keeps the file names from being globbed again"; "Each matched file is read exactly once." | 6 files, each listed once, name with a space kept whole | yes |
| B4c same without `set -f` (control) | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | (shows why `set -f` is needed) | 9 entries: `a.json` 4 times, `ab.json` twice, and `[ab].json` is lost | yes (defect reproduced) |
| B5 whole prototype, no `commands/vendor/`: `--help`, `commands` | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "The hub runs on bash 3.2 with no `commands/vendor/`" | status 0, no stderr, 6 command names | yes |
| B5 empty `commands/vendor/` | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | "Same as absent." | status 0, no stderr, 6 command names | yes |
| B5 vendor maps `{}`, broken JSON and a valid one | 3.2.57 macOS (`C`, `en_US.UTF-8`), 3.2.57 Alpine (`C`), 5.2.15 Debian (`C`) | warnings `declares no commands` and `not a valid command map`; the valid map loads | status 0, both warnings, `hi` registered; `--help hi` prints newline and tab unchanged | yes |

Verdict: PASS

## D1: the draft's `"\^@"` escape

> **Correction:** the premise of this section is wrong. The stored body of #364
> holds `"\u0000"`, not `"\^@"`; `"\^@"` appears only in `gh` output, which
> rewrites control-character escapes. The results below still hold for the
> `"\^@"` program (it does not compile), but "draft" in this section means the
> copy taken from `gh` output. See row 1 of
> [Deviations from #364](README.md#deviations-from-364).

Environment: debian:bookworm 12.15 amd64 (emulated on arm64), `jq` 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2. macOS 26.3.1 arm64, `jq` 1.7.1-apple and 1.8.1.

```bash
cat > "$W/scripts/d1.sh" <<'SCRIPT'
# d1.sh - the program exactly as printed in the #364 draft. Arguments: label=/path/to/jq ...
main() {
d=$(mktemp -d "${TMPDIR:-/tmp}/d1.XXXXXX")
cat > "$d/draft.jq" <<'EOF'

  if length == 1 and (.[0] | type) == "object" then
    "ok",
    (.[0] | to_entries[] | .key,
      (.value | if type == "object"
                then (.path // ""), (.short_help // ""), (.long_help // "")
                else "", "", "" end))
  else error("not a command map") end
  | tostring + "\^@"
EOF
JQ_MAP_PROGRAM=$(cat "$d/draft.jq")
printf '{"a":{"path":"p"}}' > "$d/map.json"
for spec in "$@"; do
    label=${spec%%=*}; bin=${spec#*=}
    rc=0; "$bin" -s -j "$JQ_MAP_PROGRAM" "$d/map.json" > "$d/out" 2> "$d/err" || rc=$?
    printf '== %s (%s): status=%s stdout_bytes=%s\n' "$label" "$("$bin" --version)" "$rc" "$(wc -c < "$d/out" | tr -d ' ')"
    sed 's/^/   stderr: /' "$d/err"
done
rm -rf "$d"
}
main "$@"
SCRIPT
docker run --rm -i --platform linux/amd64 -v "$W/jq:/jq:ro" debian:bookworm bash -s -- \
  1.5=/jq/jq-1.5 1.6=/jq/jq-1.6 1.7.1=/jq/jq-1.7.1 1.8.1=/jq/jq-1.8.1 1.8.2=/jq/jq-1.8.2 < "$W/scripts/d1.sh"
TMPDIR="$W/tmp" /bin/bash "$W/scripts/d1.sh" 1.7.1-apple=/usr/bin/jq 1.8.1-brew=/opt/homebrew/bin/jq
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| draft program | 1.5, 1.6, 1.7.1, 1.7.1-apple | Deviation 1: "The program as printed does not compile (`jq` 1.8.1: `Invalid escape`)." | status 3, no stdout, `jq: error: Invalid escape at line 1, column 4 (while parsing '"\^"') at <top-level>, line 9:` then `jq: 1 compile error` | yes |
| draft program | 1.8.1, 1.8.1-brew, 1.8.2 | Deviation 1: "The program as printed does not compile (`jq` 1.8.1: `Invalid escape`)." | status 3, no stdout, `jq: error: Invalid escape at line 1, column 4 (while parsing '"\^"') at <top-level>, line 9, column 17:` then `jq: 1 compile error` | yes |

Verdict: PASS

## D2: `set -u` and empty arrays

Environment: macOS 26.3.1 arm64, `/bin/bash` 3.2.57; bash:3.2 image, Alpine 3.22.8 amd64 musl (emulated), bash 3.2.57; debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15. Default locales. `jq` not involved.

```bash
cat > "$W/scripts/d2.sh" <<'SCRIPT'
# d2.sh - set -u and empty arrays. Run with the bash under test.
main() {
d=$(mktemp -d "${TMPDIR:-/tmp}/d2.XXXXXX")
printf 'bash %s\n' "$BASH_VERSION"

t() { # one expansion of an empty array, in a fresh shell under set -u
    rc=0; out=$("$BASH" -c "set -u; a=(); $1" 2>&1) || rc=$?
    printf '%-44s status=%s output=[%s]\n' "$1" "$rc" "$(printf '%s' "$out" | sed 's/^.*: line [0-9]*: //; s/^[^ ]*bash: //')"
}
echo "== expansions of a=()"
t 'printf "<%s>" "${a[@]}"'
t 'for x in "${a[@]}"; do :; done; echo ok'
t 'echo "${a[*]}"'
t 'echo "${#a[@]}"'
t 'for i in "${!a[@]}"; do :; done; echo ok'
t 'set -- ${a[@]+"${a[@]}"}; echo "words=$#"'
t 'f() { local -a b=(); echo "${#b[@]}"; }; f'

# the loader blocks, run against stub registration functions
cat > "$d/head.sh" <<'EOF'
set -euo pipefail
COMMANDS_DIR=$1
command_names=()
register_core_map()   { echo "  core: ${1##*/}"; }
register_vendor_map() { echo "  vendor: ${1##*/}"; }
EOF
{ cat "$d/head.sh"; cat <<'EOF'
# --- verbatim from the #364 draft ---
shopt -s nullglob
core_files=("$COMMANDS_DIR"/*.json)
vendor_files=("$COMMANDS_DIR"/vendor/*.json)
shopt -u nullglob

IFS=$'\n' core_files=($(printf '%s\n' "${core_files[@]}" | sort)); unset IFS
IFS=$'\n' vendor_files=($(printf '%s\n' "${vendor_files[@]}" | sort)); unset IFS

if [ ${#core_files[@]} -eq 0 ]; then
    echo "Error: no command mapping files found in $COMMANDS_DIR" >&2
    exit 1
fi

for cmd_file in "${core_files[@]}"; do
    register_core_map "$cmd_file"
done

core_count=${#command_names[@]}

for cmd_file in "${vendor_files[@]}"; do
    register_vendor_map "$cmd_file"
done
echo "  loader block finished"
EOF
} > "$d/draft.sh"
{ cat "$d/head.sh"; cat <<'EOF'
# --- verbatim from loader.md "The two loops" ---
shopt -s nullglob
core_files=("$COMMANDS_DIR"/*.json)
vendor_files=("$COMMANDS_DIR"/vendor/*.json)
shopt -u nullglob

if [ ${#core_files[@]} -eq 0 ]; then
    echo "Error: no command mapping files found in $COMMANDS_DIR" >&2
    exit 1
fi

# Deterministic order. set -f keeps the file names from being globbed again.
set -f
IFS=$'\n' core_files=($(printf '%s\n' "${core_files[@]}" | sort))
IFS=$'\n' vendor_files=($(printf '%s\n' ${vendor_files[@]+"${vendor_files[@]}"} | sort))
unset IFS
set +f

for cmd_file in "${core_files[@]}"; do
    register_core_map "$cmd_file"
done

core_count=${#command_names[@]}

for cmd_file in ${vendor_files[@]+"${vendor_files[@]}"}; do
    register_vendor_map "$cmd_file"
done
echo "  loader block finished"
EOF
} > "$d/spec.sh"

mkdir -p "$d/core-only" "$d/both/vendor" "$d/none" "$d/empty-vendor/vendor"
for x in core-only both empty-vendor; do printf '{}' > "$d/$x/core.json"; done
printf '{}' > "$d/both/vendor/m.json"
for s in draft spec; do
    for x in core-only empty-vendor both none; do
        echo "== $s block, fixture '$x'"; rc=0
        "$BASH" "$d/$s.sh" "$d/$x" > "$d/o" 2>&1 || rc=$?
        sed "s|$d|<tmp>|g" "$d/o"; echo "  status=$rc"
    done
done

echo "== commands verb with no registered command"
for e in 'printf "%s\n" "${command_names[@]}"' 'printf "%s\n" ${command_names[@]+"${command_names[@]}"}'; do
    rc=0; "$BASH" -c "set -euo pipefail; command_names=(); $e" > "$d/o" 2> "$d/e" || rc=$?
    printf '  %s -> status=%s stdout_lines=%s stderr=[%s]\n' "$e" "$rc" "$(wc -l < "$d/o" | tr -d ' ')" "$(sed 's/^.*: line [0-9]*: //; s/^[^ ]*bash: //' "$d/e")"
done
rm -rf "$d"
}
main "$@"
SCRIPT
TMPDIR="$W/tmp" /bin/bash "$W/scripts/d2.sh"
for img in bash:3.2 debian:bookworm; do
  docker run --rm -i --platform linux/amd64 -v "$W/scripts:/s:ro" "$img" bash /s/d2.sh
done
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| `"${a[@]}"` (as an argument and in `for`), `a=()` | 3.2.57 (macOS and Alpine) | Deviation 2: "Under `set -u`, bash 3.2 fails with `unbound variable`" | status 127, `a[@]: unbound variable` | yes |
| `"${a[*]}"` | 3.2.57 (macOS and Alpine) | Deviation 2: "Under `set -u`, bash 3.2 fails with `unbound variable`" | status 127, `a[*]: unbound variable` | yes |
| `${#a[@]}`, `"${!a[@]}"`, empty `local -a` length | 3.2.57 (macOS and Alpine) | used unguarded by the spec snippets | status 0 (`0`, no iteration, `0`) | yes |
| `${a[@]+"${a[@]}"}` | 3.2.57 (macOS and Alpine) | the guarded form used by the spec snippets | status 0, `words=0` | yes |
| all of the expansions above | 5.2.15 (Debian) | (comparison) | status 0, no error | yes |
| draft loader block, core map and no vendor folder, or empty vendor folder | 3.2.57 (macOS and Alpine) | Deviation 2: "Under `set -u`, bash 3.2 fails with `unbound variable`" | `vendor_files[@]: unbound variable`, status 1 | yes (defect reproduced) |
| draft loader block, no core map | 3.2.57 (macOS and Alpine) | "Expanding an empty array must not abort the hub, and the core map check runs before the sort." | `core_files[@]: unbound variable`, status 1; the "no command mapping files" message is never printed | yes (defect reproduced) |
| draft loader block, all four fixtures | 5.2.15 (Debian) | (comparison) | no unbound-variable error; no core map prints the message, status 1 | yes |
| spec loader block: core only, empty vendor folder, core and vendor | 3.2.57 (macOS and Alpine), 5.2.15 (Debian) | "Expanding an empty array must not abort the hub, and the core map check runs before the sort." | status 0, registration functions called as expected | yes |
| spec loader block, no core map | 3.2.57 (macOS and Alpine), 5.2.15 (Debian) | `Error: no command mapping files found in <commands dir>`, exit 1 | that message, status 1 | yes |
| draft `commands` verb, no registered command | 3.2.57 (macOS and Alpine) | Deviation 2: "Under `set -u`, bash 3.2 fails with `unbound variable`" | `command_names[@]: unbound variable`, status 1 | yes (defect reproduced) |
| spec `commands` verb, no registered command | 3.2.57 (macOS and Alpine), 5.2.15 (Debian) | "Expanding an empty array must not abort the hub, and the core map check runs before the sort." | status 0, prints one empty line | yes |

Note: with zero registered commands the spec's `commands` verb prints one empty line. A release always has core commands, so this is not reachable there.

Verdict: PASS

## D3: `[a-z]` under a UTF-8 locale

Environment: macOS 26.3.1 arm64, `/bin/bash` 3.2.57; debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15 (`en_US.UTF-8` generated, `globasciiranges` on); bash:3.2 image, Alpine 3.22.8 amd64 musl (emulated), bash 3.2.57. Locales: `LC_ALL=C`, `LC_ALL=en_US.UTF-8`, and `LANG=en_US.UTF-8` with `LC_ALL` unset. `jq` not involved.

```bash
cat > "$W/scripts/d3.sh" <<'SCRIPT'
# d3.sh - [a-z] under a UTF-8 locale. Run with the bash under test.
main() {
d=$(mktemp -d "${TMPDIR:-/tmp}/d3.XXXXXX")
printf 'bash %s\n' "$BASH_VERSION"
cat > "$d/t.sh" <<'EOF'
set -u
# --- reference form, verbatim from README.md "Naming" ---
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
# --- the same patterns without the local LC_ALL=C (control) ---
module_plain() {
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}
command_plain() {
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9_-]*) return 1 ;;
        help|resolve|commands) return 1 ;;
    esac
    return 0
}

range() { # which characters match [a-z] right now
    local c out=""
    for c in A B C D E F G H I J K L M N O P Q R S T U V W X Y Z é É à À ñ Ñ ç ø Ø å ß; do
        case "$c" in [a-z]) out="$out$c" ;; esac
    done
    echo "${out:-(none)}"
}
echo "  [a-z] accepts, of A-Z and é É à À ñ Ñ ç ø Ø å ß: $(range)"
for f in module_plain module_name_is_valid command_plain command_name_is_valid; do
    ok="" no=""
    for s in a ab-c0 a_b hello Hello hEllo helloZ héllo abÉ é Ab 0a -a help commands ""; do
        if $f "$s"; then ok="$ok '$s'"; else no="$no '$s'"; fi
    done
    echo "  $f"; echo "    accepts:$ok"; echo "    refuses:$no"
done
w=é
echo "  after the calls, same shell: [a-z] accepts: $(range); length of é = ${#w}; LC_ALL=[${LC_ALL-unset}]"
EOF
run() { echo "== $1"; shift; env -u LC_ALL -u LC_CTYPE -u LC_COLLATE -u LANG "$@" "$BASH" "$d/t.sh" 2>&1; }
run "LC_ALL=C (control)"                 LC_ALL=C
run "LC_ALL=en_US.UTF-8"                 LC_ALL=en_US.UTF-8
run "LANG=en_US.UTF-8, LC_ALL unset"     LANG=en_US.UTF-8
rm -rf "$d"
}
main "$@"
SCRIPT
TMPDIR="$W/tmp" /bin/bash "$W/scripts/d3.sh"
docker run --rm -i --platform linux/amd64 -v "$W/scripts:/s:ro" debian:bookworm bash -c '
  set -e
  apt-get update -qq >/dev/null
  DEBIAN_FRONTEND=noninteractive apt-get install -y -qq locales >/dev/null 2>&1
  sed -i "s/^# *\(en_US.UTF-8 UTF-8\)/\1/" /etc/locale.gen
  locale-gen >/dev/null
  bash /s/d3.sh
  shopt -p globasciiranges'
docker run --rm -i --platform linux/amd64 -v "$W/scripts:/s:ro" bash:3.2 bash /s/d3.sh
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| `[a-z]` against A-Z and `é É à À ñ Ñ ç ø Ø å ß` | 3.2.57 macOS, both UTF-8 settings | "on bash 3.2 under a UTF-8 locale it also accepts some upper-case and accented letters" | accepts `ABCDEFGHIJKLMNOPQRSTUVWXYéÉàÀñÑçøØåß` (all but `Z`) | yes (defect reproduced) |
| same | 5.2.15 Debian and 3.2.57 Alpine, both UTF-8 settings | (comparison) | accepts none | info |
| same | all three bashes, `LC_ALL=C` | (control) | accepts none | yes |
| patterns without `local LC_ALL=C`, module name | 3.2.57 macOS, both UTF-8 settings | "on bash 3.2 under a UTF-8 locale it also accepts some upper-case and accented letters" | also accepts `Hello hEllo héllo abÉ é Ab`; refuses `helloZ` | yes (defect reproduced) |
| patterns without `local LC_ALL=C`, command name | 3.2.57 macOS, both UTF-8 settings | "on bash 3.2 under a UTF-8 locale it also accepts some upper-case and accented letters" | also accepts `Hello hEllo héllo abÉ é Ab`; refuses `helloZ` | yes (defect reproduced) |
| reference `module_name_is_valid` | all three bashes, all three locale settings | "Both patterns match ASCII characters only, whatever the caller's locale." | accepts `a ab-c0 hello help commands`; refuses `a_b Hello hEllo helloZ héllo abÉ é Ab 0a -a` and the empty string | yes |
| reference `command_name_is_valid` | all three bashes, all three locale settings | "Both patterns match ASCII characters only, whatever the caller's locale." Hub verbs are refused. | accepts `a ab-c0 a_b hello`; refuses `Hello hEllo helloZ héllo abÉ é Ab 0a -a help commands` and the empty string | yes |
| locale after the reference functions return | 3.2.57 macOS, both UTF-8 settings | `local` limits the change to the function | `[a-z]` and `${#w}` behave as before the call (`é` has length 1); `LC_ALL` is `en_US.UTF-8` or unset again | yes |

The defect was reproduced on macOS bash 3.2.57 only, not on the musl build of the same bash version nor on Debian bash 5.2.15. A test for it is only meaningful on macOS (or another system whose UTF-8 collation interleaves the cases).

Verdict: PASS

## D5: the stricter reader against today's hub

Environment: debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15, `jq` 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2. macOS 26.3.1 arm64, `/bin/bash` 3.2.57, `jq` 1.7.1-apple and 1.8.1. Each fixture is a second core map next to a valid one that registers `good`.

```bash
cat > "$W/scripts/d5.sh" <<'SCRIPT'
# d5.sh - today's hub against the new loader. Arguments: label=/path/to/jq ...
# Needs $W/hub and $W/new/bin/tingle. Run with the bash under test.
# Output: case | jq | hub | status | commands listed | first stderr line
main() {
set -u
d=$(mktemp -d "${TMPDIR:-/tmp}/d5.XXXXXX")
printf 'bash %s\n' "$BASH_VERSION"
esc() { perl -0777 -pe 's/\\/\\\\/g; s/\0/\\0/g; s/\n/\\n/g; s/\t/\\t/g'; }
mkdir -p "$d/fx"
fx() { printf "$2" > "$d/fx/$1"; }
fx 01-empty-file      ''
fx 02-empty-array     '[]'
fx 03-two-documents   '{"x":{"path":"p","short_help":"one"}}\n{"y":{"path":"q","short_help":"two"}}\n'
fx 04-value-string    '{"x":"str"}'
fx 05-value-number    '{"x":1}'
fx 06-value-array     '{"x":[1]}'
fx 07-value-null      '{"x":null}'
fx 08-value-boolean   '{"x":true}'
fx 09-trailing-lf     '{"x":{"path":"p","short_help":"S\\n\\n","long_help":"L\\n\\n"}}'
fx 10-top-string      '"str"'
fx 11-top-number      '1'
fx 12-top-null        'null'
fx 13-top-array       '[1]'
fx 14-trailing-junk   '{"x":{}} junk'
fx 15-nul-then-junk   '{"x":{"path":"p"}}\0junk'

n=0
for spec in "$@"; do
    label=${spec%%=*}; bin=${spec#*=}
    n=$((n+1)); mkdir -p "$d/bin$n"; ln -s "$bin" "$d/bin$n/jq"
    for hub in today new; do
        r="$d/root-$n-$hub"; mkdir -p "$r/bin" "$r/commands"
        if [ $hub = today ]; then cp "$W/hub/bin/tingle" "$r/bin/"; else cp "$W/new/bin/tingle" "$r/bin/"; fi
        # a valid core map that sorts first, plus the fixture as a second core map
        printf '{"good":{"path":"g","short_help":"G"}}' > "$r/commands/a.json"
        for f in "$d"/fx/*; do
            c=${f##*/}; cp "$f" "$r/commands/x.json"
            rc=0; PATH="$d/bin$n:$PATH" "$BASH" "$r/bin/tingle" --help > "$d/o" 2> "$d/e" || rc=$?
            printf '%s | %s | %s | %s | [%s] | %s\n' "$c" "$label" "$hub" "$rc" \
                "$(awk '/^  /{printf "%s%s", s, $1; s=" "}' "$d/o")" \
                "$(head -1 "$d/e" | sed "s|$r|<root>|g")"
            if [ "$c" = 09-trailing-lf ]; then
                PATH="$d/bin$n:$PATH" "$BASH" "$r/bin/tingle" --help > "$d/o"
                printf '%s | %s | %s | stdout of --help:   %s\n' "$c" "$label" "$hub" "$(esc < "$d/o")"
                PATH="$d/bin$n:$PATH" "$BASH" "$r/bin/tingle" --help x > "$d/o"
                printf '%s | %s | %s | stdout of --help x: %s\n' "$c" "$label" "$hub" "$(esc < "$d/o")"
            fi
        done
        # the released maps
        rm "$r"/commands/*.json; cp "$W"/hub/commands/*.json "$r/commands/"
        (
            PATH="$d/bin$n:$PATH"; hash -r
            t() { "$BASH" "$r/bin/tingle" "$@" 2>&1; echo "status=$?"; }
            t --help
            for c in code_check kube install linux uninstall update; do
                t --help "$c"; t resolve "$c" | sed "s|$r|<root>|"
            done
        ) > "$d/released-$n-$hub"
    done
    if cmp -s "$d/released-$n-today" "$d/released-$n-new"; then same=identical; else same=DIFFERENT; fi
    printf 'released maps | %s | --help, --help <cmd>, resolve <cmd> for 6 commands: %s (%s non-zero statuses, cksum %s)\n' \
        "$label" "$same" "$(grep -c '^status=[^0]' "$d/released-$n-new")" "$(cksum < "$d/released-$n-new")"
done
rm -rf "$d"
}
main "$@"
SCRIPT
docker run --rm -i --platform linux/amd64 -v "$W/jq:/jq:ro" -v "$W/hub:/w/hub:ro" -v "$W/new:/w/new:ro" -v "$W/scripts:/s:ro" -e W=/w debian:bookworm \
  bash /s/d5.sh 1.5=/jq/jq-1.5 1.6=/jq/jq-1.6 1.7.1=/jq/jq-1.7.1 1.8.1=/jq/jq-1.8.1 1.8.2=/jq/jq-1.8.2
TMPDIR="$W/tmp" W="$W" /bin/bash "$W/scripts/d5.sh" 1.7.1-apple=/usr/bin/jq 1.8.1-brew=/opt/homebrew/bin/jq
```

`jq` 1.8.2 words the indexing errors as `... with string ("path")`; the table groups them with the older wording.

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| empty file (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "an empty file, an empty array and several JSON documents exit 1, while today they load" | status 0, listed `[good]` | yes |
| empty file (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "an empty file, an empty array and several JSON documents exit 1, while today they load" | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| `[]` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "an empty file, an empty array and several JSON documents exit 1, while today they load" | status 0, listed `[good]` | yes |
| `[]` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "an empty file, an empty array and several JSON documents exit 1, while today they load" | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| two documents (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "an empty file, an empty array and several JSON documents exit 1, while today they load" | status 0, listed `[good x y]` | yes |
| two documents (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "an empty file, an empty array and several JSON documents exit 1, while today they load" | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| value `"str"` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "A command value that is a string, number or array no longer aborts with a `jq` error; it yields empty fields." | status 5, listed `[]`, stderr `jq: error (at <root>/commands/x.json:0): Cannot index string with string "path"` | yes |
| value `"str"` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "A command value that is a string, number or array no longer aborts with a `jq` error; it yields empty fields." | status 0, listed `[good x]` | yes |
| value `1` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "A command value that is a string, number or array no longer aborts with a `jq` error; it yields empty fields." | status 5, listed `[]`, stderr `jq: error (at <root>/commands/x.json:0): Cannot index number with string "path"` | yes |
| value `1` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "A command value that is a string, number or array no longer aborts with a `jq` error; it yields empty fields." | status 0, listed `[good x]` | yes |
| value `[1]` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "A command value that is a string, number or array no longer aborts with a `jq` error; it yields empty fields." | status 5, listed `[]`, stderr `jq: error (at <root>/commands/x.json:0): Cannot index array with string "path"` | yes |
| value `[1]` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "A command value that is a string, number or array no longer aborts with a `jq` error; it yields empty fields." | status 0, listed `[good x]` | yes |
| value `null` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 | status 0, listed `[good x]` | info |
| value `null` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 | status 0, listed `[good x]` | info |
| value `true` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 | status 5, listed `[]`, stderr `jq: error (at <root>/commands/x.json:0): Cannot index boolean with string "path"` | info |
| value `true` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 | status 0, listed `[good x]` | info |
| top-level `"str"` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 0, listed `[good]`, stderr `jq: error (at <root>/commands/x.json:0): string ("str") has no keys` | info |
| top-level `"str"` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | info |
| top-level `1` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 0, listed `[good]`, stderr `jq: error (at <root>/commands/x.json:0): number (1) has no keys` | info |
| top-level `1` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | info |
| top-level `null` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 0, listed `[good]`, stderr `jq: error (at <root>/commands/x.json:0): null (null) has no keys` | info |
| top-level `null` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | info |
| top-level `[1]` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 5, listed `[]`, stderr `jq: error (at <root>/commands/x.json:0): Cannot index array with string "0"` | info |
| top-level `[1]` (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | not listed in row 5 (contract: a non-object top level is not a command map) | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | info |
| `{"x":{}} junk` (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | fatal today and with the new reader | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| `{"x":{}} junk` (new hub) | 1.5 | fatal today and with the new reader | status 0, listed `[good x]` | NO (stretch goal) |
| `{"x":{}} junk` (new hub) | 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | fatal today and with the new reader | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| `{...}<NUL>junk`, no final newline (today hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.7.1-apple, 1.8.1-brew | contract: trailing garbage is fatal | status 0, listed `[good x]` | NO (see R) |
| `{...}<NUL>junk`, no final newline (today hub) | 1.8.2 | contract: trailing garbage is fatal | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| `{...}<NUL>junk`, no final newline (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.7.1-apple, 1.8.1-brew | contract: trailing garbage is fatal | status 0, listed `[good x]` | NO (see R) |
| `{...}<NUL>junk`, no final newline (new hub) | 1.8.2 | contract: trailing garbage is fatal | status 1, listed `[]`, stderr `Error: failed to parse '<root>/commands/x.json' as JSON.` | yes |
| `short_help` `"S\n\n"`, `long_help` `"L\n\n"` (today hub): `--help` and `--help x` | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "Trailing newlines in a field are no longer stripped." | list line `  x             S\n`; `--help x` prints `L\n` | yes |
| same (new hub) | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | Deviation 5: "Trailing newlines in a field are no longer stripped." | list line `  x             S\n\n\n`; `--help x` prints `L\n\n\n` | yes |
| released maps: `--help`, then `--help <cmd>` and `resolve <cmd>` for 6 commands, today vs new | 1.5, 1.6, 1.7.1, 1.8.1, 1.8.2, 1.7.1-apple, 1.8.1-brew | "No released core map is affected." | identical output, no non-zero status, same `cksum` `1444535187 34347` everywhere | yes |

Note for the specs: row 5 is accurate but incomplete. A top-level string, number or `null` also loads today (with a `jq` error line on stderr) and is fatal with the new reader. A boolean command value also aborts today and yields empty fields with the new reader. A `null` value loads in both. A top-level `[1]` is fatal in both, with a different message and status.

Verdict: PASS

## D20: glob characters in a vendor file name

Environment: macOS 26.3.1 arm64, `/bin/bash` 3.2.57, `jq` 1.8.1; bash:3.2 image, Alpine 3.22.8 amd64 musl (emulated), bash 3.2.57, `jq` 1.6; debian:bookworm 12.15 amd64 (emulated on arm64), bash 5.2.15, `jq` 1.6. Default locales. The newline probe ran on macOS bash 3.2.57 and Debian bash 5.2.15.

```bash
cat > "$W/scripts/d20.sh" <<'SCRIPT'
# d20.sh - a vendor file name holding glob characters. Needs jq on PATH,
# $W/hub and $W/new/bin/tingle. Run with the bash under test.
main() {
set -u
d=$(mktemp -d "${TMPDIR:-/tmp}/d20.XXXXXX")
printf 'bash %s, %s\n' "$BASH_VERSION" "$(jq --version)"
mkdir -p "$d/r/bin" "$d/r/commands/vendor"
cp "$W"/hub/commands/*.json "$d/r/commands/"
cp "$W/new/bin/tingle" "$d/r/bin/tingle"                                  # loader.md: set -f
sed -e '/^set -f$/d' -e '/^set +f$/d' "$W/new/bin/tingle" > "$d/r/bin/tingle-nof"   # globbing left on
echo "'set -f'/'set +f' lines: loader copy $(grep -c '^set [-+]f$' "$d/r/bin/tingle"), control copy $(grep -c '^set [-+]f$' "$d/r/bin/tingle-nof")"
printf '{"hi":{"path":"vendor/ab/main.sh","short_help":"h"}}' > "$d/r/commands/vendor/ab.json"
printf '{"star":{"path":"vendor/ab/x.sh","short_help":"s"}}'  > "$d/r/commands/vendor/a*.json"
run() {
    for h in tingle tingle-nof; do
        rc=0; "$BASH" "$d/r/bin/$h" commands > "$d/o" 2> "$d/e" || rc=$?
        echo "== $1 / $h: status=$rc"
        echo "  stdout: $(tr '\n' ' ' < "$d/o")"
        sed "s|$d/r|<root>|g; s|^|  stderr: |" "$d/e"
    done
}
run "files ab.json and a*.json"
printf '{"yo":{"path":"vendor/cd/main.sh","short_help":"y"}}' > "$d/r/commands/vendor/cd.json"
mv "$d/r/commands/vendor/a*.json" "$d/r/commands/vendor/*.json"
run "files ab.json, cd.json and *.json"
rm -rf "$d"
}
main "$@"
SCRIPT
cat > "$W/scripts/d20b.sh" <<'SCRIPT'
# d20b.sh - extra probe: a vendor file name holding a newline. Needs jq on PATH,
# $W/hub and $W/new/bin/tingle. Run with the bash under test.
main() {
set -u
d=$(mktemp -d "${TMPDIR:-/tmp}/d20b.XXXXXX")
printf 'bash %s, %s\n' "$BASH_VERSION" "$(jq --version)"
mkdir -p "$d/r/bin" "$d/r/commands/vendor" "$d/cwd"
cp "$W"/hub/commands/*.json "$d/r/commands/"
cp "$W/new/bin/tingle" "$d/r/bin/tingle"
# the odd file in the vendor registry: "a<newline>zz.json"
printf '{}' > "$d/r/commands/vendor/a"$'\n'"zz.json"
# an unrelated file in the directory the user happens to be in
printf '{"fromcwd":{"path":"vendor/zz/main.sh","short_help":"read from the current directory"}}' > "$d/cwd/zz.json"
cd "$d/cwd" || exit 1
rc=0; "$BASH" "$d/r/bin/tingle" commands > "$d/o" 2> "$d/e" || rc=$?
echo "status=$rc"
echo "stdout: $(tr '\n' ' ' < "$d/o")"
sed "s|$d/r|<root>|g; s|^|stderr: |" "$d/e"
cd / && rm -rf "$d"
}
main "$@"
SCRIPT
TMPDIR="$W/tmp" W="$W" /bin/bash "$W/scripts/d20.sh"
TMPDIR="$W/tmp" W="$W" /bin/bash "$W/scripts/d20b.sh"
for run in "bash:3.2 d20.sh" "debian:bookworm d20.sh" "debian:bookworm d20b.sh"; do
  set -- $run
  docker run --rm -i --platform linux/amd64 -v "$W/jq:/jq:ro" -v "$W/hub:/w/hub:ro" -v "$W/new:/w/new:ro" -v "$W/scripts:/s:ro" -e W=/w -e S="$2" "$1" \
    sh -c 'mkdir -p /tmp/b && ln -s /jq/jq-1.6 /tmp/b/jq && PATH=/tmp/b:$PATH bash "/s/$S"'
done
```

| Case | Version / locale | Expected (per spec) | Observed | Pass |
|---|---|---|---|---|
| `ab.json` + `a*.json`, with `set -f` | 3.2.57 macOS, 3.2.57 Alpine, 5.2.15 Debian | "A vendor file name holding glob characters does not change how other maps load" | status 0, `hi` registered, one warning: `a*.json`: `module name 'a*' is not valid` | yes |
| same, `set -f` removed | 3.2.57 macOS, 3.2.57 Alpine, 5.2.15 Debian | Deviation 20: such a file "lists other maps twice, so a valid module gets a collision warning" | status 0, `hi` registered, the same warning plus `ab.json': redefines module command 'hi'.` | yes (defect reproduced) |
| `ab.json`, `cd.json`, `*.json`, with `set -f` | 3.2.57 macOS, 3.2.57 Alpine, 5.2.15 Debian | "A vendor file name holding glob characters does not change how other maps load" | status 0, `hi yo` registered, one warning for `*.json` | yes |
| same, `set -f` removed | 3.2.57 macOS, 3.2.57 Alpine, 5.2.15 Debian | Deviation 20: such a file "lists other maps twice, so a valid module gets a collision warning" | status 0, two extra warnings: `ab.json` redefines `hi`, `cd.json` redefines `yo` | yes (defect reproduced) |
| EXTRA: vendor file `a<newline>zz.json`; an unrelated `zz.json` in the current directory; spec snippet with `set -f` | 3.2.57 macOS, 5.2.15 Debian | "Each matched file is read exactly once. An oddly named file never changes how another map is loaded." | status 0; command `fromcwd`, defined only in the current directory's `zz.json`, is registered; warning `.../commands/vendor/a': not a valid command map.` | NO |

The sort splits its input on newlines, so a file name holding a newline becomes two entries. The second is a relative path, which is read from the caller's current directory as a vendor map. The `path` rule still confines what it registers to `vendor/<name>/`, and only someone who can write to `commands/vendor/` can create such a name.

Verdict: DEVIATION: deviation 20 is confirmed, but a vendor file name holding a newline still splits in the spec's sort and makes the loader read a map from the current working directory.

## L: the loader run (#393)

This section records the one-off run made for the loader
([#393](https://github.com/darthjee/tingle/issues/393)) against the hub as
implemented, not a prototype. It covers the full `jq` and bash matrix that
[#388](https://github.com/darthjee/tingle/issues/388) left to the
implementation, `index([$c])` on `jq` 1.6, D3 with the real name checks, and the
spelling of the control-character replacement of the vendor loop. The scripts
were scratch scripts outside the repository: no `jq` binary and no matrix CI job
were committed.

Environment:

- Host: macOS 26.3.1 (25D771280a) arm64, Docker Desktop, `linux/arm64`
  containers.
- Main lane image: Debian 13 trixie, bash 5.2.37(1),
  `aarch64-unknown-linux-gnu`. Its stock `jq` is 1.7.
- bash 3.2 lane image: Alpine, bash 3.2.57(1), `aarch64-unknown-linux-musl`. Its
  stock `jq` is 1.8.2.
- `jq` binaries: official static GitHub release binaries, bound over
  `/usr/local/bin/jq`. 1.7.1, 1.8.1 and 1.8.2 as `linux-arm64` (the `amd64`
  builds also ran), checked against the release `sha256sum.txt`. 1.6 only as
  `amd64` (`jq-linux64`, SHA-256 `af986793…124c44`, the binary of the #368 run),
  run under emulation.
- macOS native: `/bin/bash` 3.2.57(1) `arm64-apple-darwin25`, `/usr/bin/jq`
  1.7.1-apple and Homebrew `jq` 1.8.1, `LANG=en_US.UTF-8`.

| Check | Verdict |
|---|---|
| L1 loader tests on each `jq` | PASS |
| L2 reader rows and feature probes | PASS |
| L3 `index([$c])` on `jq` 1.6 | PASS |
| L4 D3 on macOS with the hub's name checks | PASS (defect reproduced without `LC_ALL=C`, fixed with it) |
| L5 `${var//[[:cntrl:]]/?}` | PASS (C1 replacement depends on the locale, see below) |

### L1: loader tests on each `jq`

The loader test files of the shell harness (`test_loader_map_reading`,
`test_loader_registration`, `test_loader_surface`, `test_completion`) ran with
each `jq` bound over `/usr/local/bin/jq`.

| Lane | `jq` 1.6 | `jq` 1.7.1 | `jq` 1.8.1 | `jq` 1.8.2 |
|---|---|---|---|---|
| Debian, bash 5.2.37 | 178 pass, 4 skip | 178 pass, 4 skip | 178 pass, 4 skip | 178 pass, 4 skip |
| Alpine, bash 3.2.57 | 178 pass, 4 skip | 178 pass, 4 skip (see note) | 178 pass, 4 skip | 178 pass, 4 skip |

Native macOS (`/bin/bash` 3.2.57, `jq` 1.7.1-apple): 182 passed, 0 skipped.

- The 4 skips are the tests that need glibc `en_US.UTF-8` collation (the vendor
  sort order, the collision winner, and the two name checks under glibc
  `en_US.UTF-8`). The Debian image lacks that locale, and Alpine uses musl. With
  the locale generated by hand in the Debian image, they pass on `jq` 1.7 and
  1.6.
- Alpine with `jq` 1.7.1: one transient timeout on the first run, under load. It
  did not come back in two reruns nor in a stress loop of 1,200 invocations.

### L2: reader rows and feature probes

The reader rows of [R](#r-reader-matrix), run with the hub's current
`JQ_MAP_PROGRAM` and `read_command_map`, against the
[#388](https://github.com/darthjee/tingle/issues/388) expectations listed under
[Expectations since #388](#expectations-since-388): R01 to R32, C01 to C05, I01
to I03, X01 to X04, R30 as a non-root user, and the feature probes F1 to F15
(including `index([$c])`, `explode`, `implode`, `any` and `all`).

| Platform | `jq` | Result |
|---|---|---|
| Debian, bash 5.2.37 | 1.6, 1.7.1, 1.8.1, 1.8.2 (`arm64` and `amd64`) | 472/472 PASS |
| Alpine, bash 3.2.57 | 1.6, 1.7.1, 1.8.1, 1.8.2 (`arm64` and `amd64`) | 472/472 PASS |
| macOS, `/bin/bash` 3.2.57 | 1.7.1-apple, 1.8.1 (Homebrew) | 118/118 PASS |

### L3: `index([$c])` on `jq` 1.6

`clean` relies on `index` over arrays. On `jq` 1.6, under both bash versions:

| Expression | Observed |
|---|---|
| `[9,10] \| index([10])` | `1` |
| `[9,10] \| index([9])` | `0` |
| `[9,10] \| index([63])` | `null` |
| `[] \| index([9])` | `null` |
| `index([13]) \| not` | `true` |
| `index([9]) \| not` | `false` |

Also on `jq` 1.6: C04 (NUL, ESC, DEL, a C1 character and a tab in both help
texts) gives `x?y?z?w?v?u` for `short_help` and `x?y?z?w?v\tu\nt?` for
`long_help`; X01 to X04 give no output; R31 is byte-identical to the expected
stream. No change to the program is needed for `jq` 1.6.

### L4: D3 on macOS with the hub's name checks

macOS, `/bin/bash` 3.2.57, `LANG` and `LC_ALL` set to `en_US.UTF-8`.

| Case | Observed | Pass |
|---|---|---|
| `test_name_checks_refuse_upper_and_accented_under_utf8` (both checks) | upper-case and accented names refused | yes |
| `test_hub_skips_upper_and_accented_maps_under_utf8` | maps with such names skipped | yes |
| `test_loader_map_reading` name-check, sort and collision tests | pass (not skipped on macOS) | yes |
| control: the same patterns without `local LC_ALL=C` | `Hello`, `hEllo`, `héllo`, `abÉ`, `é`, `Ab`, `ÀB` accepted; only `helloZ` refused | yes (defect reproduced) |

D3 reproduces on macOS, and the hub's `local LC_ALL=C` fixes it. On Debian with
`en_US.UTF-8` really generated, the control refuses all of these names: D3 does
not reproduce on glibc.

### L5: `${var//[[:cntrl:]]/?}`

The vendor loop prints an invalid file name and module name with
`${var//[[:cntrl:]]/?}`. Probes: newline, tab, ESC, CR, DEL, `0x01`, `0x1F`,
U+0085 and U+009F (UTF-8) must become `?`; U+00A0, `é` and ASCII must stay
unchanged.

| Bash | Locale | Result |
|---|---|---|
| macOS `/bin/bash` 3.2.57 | `en_US.UTF-8` | PASS |
| Alpine bash 3.2.57 | `C.UTF-8`, `en_US.UTF-8` | PASS |
| Debian bash 5.2.37 | `C.UTF-8`, `en_US.UTF-8` (really generated) | PASS |
| Homebrew bash 5.3.9 (macOS) | UTF-8 | PASS |

Under `C`, C0 characters and DEL are replaced, and the UTF-8 bytes of C1
characters are left as they are.

- Under a UTF-8 locale every probe passes. Under `C` or `POSIX`, or with a
  locale that is not installed, C1 characters reach the warning and the
  `commands --status` record unreplaced. The map is still dropped. The spec text
  says so in [loader.md](loader.md#the-two-loops).
- macOS bash 3.2 under UTF-8 also turned a lone invalid byte `\200` into `?`;
  bash 5.3 did not.

The spelling works and needs no change.

### Notes from the run

- **Missing vendor `path`.** Running a vendor command whose `path` does not
  exist exited 1 on macOS `/bin/bash` 3.2.57 (the same status the hub gave
  before the loader for a missing core path) and 127 on bash 5.2. The test only
  requires a non-zero status with the path on stderr.
  [loader.md](loader.md#dispatch-and-resolve) is corrected (it said 126 on
  bash 3.2).
- **`"${!arr[@]}"` under `set -u`.** On bash 3.2 it is safe on an empty array;
  only `"${arr[@]}"` (and `"${arr[*]}"`) abort, as the
  [D2](#d2-set--u-and-empty-arrays) table records. The hub's guarded
  `${skipped_modules[@]+"${!skipped_modules[@]}"}` in `commands --status` is
  therefore not needed, and harmless.
- **No `path` in a vendor command.** An absent or `null` `path` reads as `""`
  and fails `command_path_is_safe`, so the map is skipped with
  `unsafe path for '<name>'`: `path` is effectively required in a vendor map.

Verdict: PASS

## M: the install guard chain run (#394)

This section records the one-off run made for the install guard chain
([#394](https://github.com/darthjee/tingle/issues/394)): the tests of
`install/lock.sh` and `install/module.sh`, run on each `jq`, as
[L1](#l1-loader-tests-on-each-jq) did for the loader. No `jq` binary and no
matrix CI job were committed: CI runs the two lanes with their stock `jq`.

Environment:

- Host: macOS 26.3.1 arm64, Docker Desktop, `linux/arm64` containers.
- Main lane image: Debian, bash 5.2.37(1), `aarch64-unknown-linux-gnu`.
- bash 3.2 lane image: Alpine, bash 3.2.57(1), `aarch64-unknown-linux-musl`.
- `jq` binaries: official static GitHub release binaries, bound over
  `/usr/local/bin/jq`, each version confirmed with `jq --version`. 1.7.1,
  1.8.1 and 1.8.2 as `linux-arm64`, checked against the release
  `sha256sum.txt`. 1.6 only as `amd64` (`jq-linux64`, SHA-256
  `af986793…124c44`, the binary of the #368 and #393 runs), run under
  emulation.
- macOS native: `/bin/bash` 3.2.57(1) `arm64-apple-darwin25`, `/usr/bin/jq`
  1.7.1-apple, pytest 8.3.4. Homebrew `jq` 1.8.1 was not used: the harness's
  `PATH` does not include `/opt/homebrew/bin`.

| Check | Verdict |
|---|---|
| M1 install guard chain tests on each `jq` | PASS (one expected failure, see below) |

### M1: install guard chain tests on each `jq`

The test files added by #394 (`test_module_interface`, `test_lock`,
`test_module_guard_chain`, `test_module_write`, `test_module_replace`) and
`test_loader_updater_release.py::test_release_zip_ships_the_module_libraries`
ran with `--no-cov -p no:cacheprovider`, with each `jq` bound over
`/usr/local/bin/jq`.

| Lane | `jq` 1.6 | `jq` 1.7.1 | `jq` 1.8.1 | `jq` 1.8.2 |
|---|---|---|---|---|
| Debian, bash 5.2.37 | 474 pass, 0 skip, 1 xfail | 474 pass, 0 skip, 1 xfail | 474 pass, 0 skip, 1 xfail | 474 pass, 0 skip, 1 xfail |
| Alpine, bash 3.2.57 | 474 pass, 0 skip, 1 xfail | 474 pass, 0 skip, 1 xfail | 474 pass, 0 skip, 1 xfail | 474 pass, 0 skip, 1 xfail |

Native macOS (`/bin/bash` 3.2.57, `jq` 1.7.1-apple): 474 passed, 0 skipped,
1 xfailed.

- **The expected failure** is
  `test_lock.py::test_slow_clearer_never_clears_a_fresh_lock`. It pinned a real
  race in `tingle_lock_take`: a clearer that judged a lock stale, but renamed it
  late, could rename and delete a fresh lock that a faster clearer had just
  taken, so both processes held the lock. The atomic rename alone makes only
  one clearer win the rename of a given folder; it cannot tell the stale lock
  from a fresh one created at the same path in between. The race was fixed
  after this run (commit `ad6b4a9`): after its rename, a clearer compares the
  pid in the renamed folder with the pid it judged stale; on a mismatch it puts
  the lock back and retries, so it then sees the live holder and refuses (see
  [install-guard.md](install-guard.md#lock)). The `xfail` marker was removed.
- **After the fix**, the full lanes were run once more with their stock `jq`:
  `tests-main` 3132 passed, 4 skipped; `tests-bash32` 731 passed, 4 skipped.
  The per-`jq` matrix above was not run again after the fix, so it is recorded
  as measured, before the fix.
- **No skips and no flakes** in any cell. The `jq` 1.6 cells took about 112 to
  118 s against about 30 s for the others, because the `amd64` binary runs
  under emulation.

Verdict: PASS
