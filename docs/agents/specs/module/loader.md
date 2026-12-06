# Spec: loader

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Implementation sub-issue: [#393](https://github.com/darthjee/tingle/issues/393).

The shared contracts are in [README.md](README.md). This spec covers how
[`bin/tingle`](../../../../bin/tingle) loads the two registries, and how
[`completions/bash/tingle.sh`](../../../../completions/bash/tingle.sh) asks it
for the command names. This is the first feature in the
[merge order](README.md#merge-order).

## Current behaviour

- `bin/tingle` globs `commands/*.json`, sorts the paths and registers every key
  of every map. The first file to define a name wins, silently.
- A map that does not parse aborts the hub with
  `Error: failed to parse '<file>' as JSON.` and status 1.
- Each map costs two `jq` processes, plus three per command: 24 per hub
  invocation with the released maps ([P](technical-checks.md#p-process-count)).
- `completions/bash/tingle.sh` repeats the glob, the sort and the first-wins
  rule itself, and skips a map that does not parse.

## Scope

| File | Change |
|---|---|
| `bin/tingle` | Two loops, `register_core_map`, `register_vendor_map`, `read_command_map`, `append_command`, the name and path checks, the `commands` verb and its `--status` form, the `Modules:` help section. |
| `completions/bash/tingle.sh` | Drops its own loader and calls `tingle commands`. |
| `completions/bash/commands.sh` | None. It reads only `tingle resolve`. |

`bin/tingle` keeps parallel arrays (`command_names`, `command_paths`,
`command_short_helps`, `command_long_helps`, and `command_modules`, the owner
module of each command, empty for a core command), with no associative array,
and runs on bash 3.2. A second pair of parallel arrays, `skipped_modules` and
`skipped_reasons`, records each skipped vendor map for
[`commands --status`](#commands---status)
([#390](https://github.com/darthjee/tingle/issues/390)). With `set -u`, bash 3.2 fails on the expansion of an empty
array ([D2](technical-checks.md#d2-set--u-and-empty-arrays)), so no expansion
of a possibly empty array may abort the hub. Only `"${arr[@]}"` and
`"${arr[*]}"` abort there; `${#arr[@]}` and `"${!arr[@]}"` are safe on an empty
array ([D2](technical-checks.md#d2-set--u-and-empty-arrays),
[L](technical-checks.md#notes-from-the-run)).

The loader, `--help` and completion **never read or hash** a module's
[integrity record](README.md#integrity-record),
`vendor/<name>/.tingle-integrity.json`
([#370](https://github.com/darthjee/tingle/issues/370)).

## The two loops

Core maps are read by one loop, vendor maps by a second loop that runs after
it. Each loop has its own registration function, because the two registries
have opposite failure policies.

```bash
shopt -s nullglob
core_files=("$COMMANDS_DIR"/*.json)
vendor_candidates=("$COMMANDS_DIR"/vendor/*.json)
shopt -u nullglob

if [ ${#core_files[@]} -eq 0 ]; then
    echo "Error: no command mapping files found in $COMMANDS_DIR" >&2
    exit 1
fi

# Vendor file names: an invalid module name is warned about and dropped before
# the sort, so no name that holds a newline ever reaches it.
vendor_files=()
for cmd_file in ${vendor_candidates[@]+"${vendor_candidates[@]}"}; do
    module="${cmd_file##*/}"
    module="${module%.json}"
    if module_name_is_valid "$module"; then
        vendor_files+=("$cmd_file")
    else
        # The file name is printed with every control character replaced with ?.
        echo "Warning: skipping command map '${cmd_file//[[:cntrl:]]/?}': module name '${module//[[:cntrl:]]/?}' is not valid." >&2
        # Recorded for `commands --status`: the sanitized stem and the reason.
        skipped_modules+=("${module//[[:cntrl:]]/?}")
        skipped_reasons+=("module name '${module//[[:cntrl:]]/?}' is not valid")
    fi
done

# Deterministic order: byte order of the file names, in every locale.
# set -f keeps the file names from being globbed again.
set -f
IFS=$'\n' core_files=($(printf '%s\n' "${core_files[@]}" | LC_ALL=C sort))
IFS=$'\n' vendor_files=($(printf '%s\n' ${vendor_files[@]+"${vendor_files[@]}"} | LC_ALL=C sort))
unset IFS
set +f

for cmd_file in "${core_files[@]}"; do
    register_core_map "$cmd_file"
done

core_count=${#command_names[@]}

for cmd_file in ${vendor_files[@]+"${vendor_files[@]}"}; do
    register_vendor_map "$cmd_file"
done
```

- All core maps load before any vendor map, whatever the file names.
- No core map is a release bug and stays fatal. No vendor map is not an error:
  no message is printed.
- Each matched file is read exactly once. An oddly named file never changes how
  another map is loaded.
- **Both sorts run as `LC_ALL=C sort`**
  ([#388](https://github.com/darthjee/tingle/issues/388)). The order is the
  byte order of the file names, `.json` included, so `a-b.json` sorts before
  `a.json`, and the winner of a collision is the same on every machine and
  locale. The `LC_ALL=C` is an environment prefix of `sort`: it adds no
  process.
- **The vendor loop validates every module name before the sort**
  ([#388](https://github.com/darthjee/tingle/issues/388),
  [deviation 23](README.md#deviations-from-364)). A file name that fails
  `module_name_is_valid` is warned about and dropped, with the same warning
  text as before, and only valid names are sorted. A valid module name holds no
  newline, so a line of the sort is always one whole, valid file name, and
  nothing is ever read from the current working directory. The invalid name is
  the only text in a loader warning that can hold a control character, so the
  file name (and the module name) is printed with every control character
  replaced with `?`. C0 characters and DEL are replaced in every locale; C1
  characters (U+0080 to U+009F) are replaced only under a UTF-8 locale. Under
  `C` or `POSIX`, or when the caller's locale is not installed, they reach the
  warning and the `commands --status` record unreplaced; the map is still
  dropped ([L5](technical-checks.md#l5-varcntrl)). The warnings of invalid
  names come out before the sort, in glob order. This is the only module-name check of the loader:
  [`register_vendor_map`](#register_vendor_map) receives valid names only. The
  core loop only gains `LC_ALL=C`, because core file names come with the
  release.
- `core_count` is assigned once, between the two loops. Indices below it are
  core commands; the rest are vendor commands. Only the vendor loop and the
  help output read it.
- The globs are not recursive. `commands/*.json` never sees `commands/vendor/`,
  and neither glob matches a name that starts with `.`, so a staged
  `.<name>.json.tingle-new` is never loaded.

This block was checked on bash 3.2.57 and 5.2.15 for #368: see
[B](technical-checks.md#b-bash-primitives) (the sort with and without `set -f`),
[D2](technical-checks.md#d2-set--u-and-empty-arrays) (empty arrays),
[D20](technical-checks.md#d20-glob-characters-in-a-vendor-file-name) (odd file
names) and [S](technical-checks.md#s-sort-and-glob-order) (sort order). The
`LC_ALL=C` prefix and the filtering loop were
verified in the prototype of
[#388](https://github.com/darthjee/tingle/issues/388) (macOS bash 3.2.57, with
`vendor/x<newline>evil.json`, `vendor/Bad.json` and a planted `./evil.json`: both
invalid names warned as `vendor/x?evil.json`, `evil.json` not read, valid names
in the order `a-b a a0 ab b`). The implemented loader was run on bash 3.2.57
and 5.2.37 ([L](technical-checks.md#l-the-loader-run-393)). The spelling of the
control-character replacement (`${var//[[:cntrl:]]/?}` above) was checked there
on bash 3.2.57, 5.2.37 and 5.3.9 under UTF-8 locales, and under `C`
([L5](technical-checks.md#l5-varcntrl)): it works as written, with the C1
limitation above.

The [naming checks](README.md#naming) match ASCII only, whatever the locale, so
a bracket range in them must not follow the locale's collation. The loader
implementation makes that hold (see the [README](README.md#naming)).

Every vendor map that is present is loaded, subject to the skip rules of
[`register_vendor_map`](#register_vendor_map). There is no disabled state:
disabling a module is explicitly deferred by
[#380](https://github.com/darthjee/tingle/issues/380) (see
[Enable and disable](README.md#enable-and-disable)).

## `read_command_map`

Both registration functions read a map only through `read_command_map`. The
program and its output are in the README's
[map reading contract](README.md#map-reading-contract). The
[minimum `jq` version](README.md#minimum-jq-version) is 1.6. In short:

- one `jq -s -j` process per map file;
- NUL-terminated fields: the header `ok`, then name, `path`, `short_help` and
  `long_help` for each command;
- no output at all for a file that is not exactly one JSON object, that breaks
  a field rule, or that holds a raw NUL byte. A bash-builtin pre-check
  (`IFS= read -r -d '' _nul < "$1"`) refuses the raw NUL byte on every `jq`
  version, with no added process
  ([deviation 22](README.md#deviations-from-364),
  [#388](https://github.com/darthjee/tingle/issues/388));
- the field rules, enforced inside the `jq` program: a command value must be an
  object; `path`, `short_help` and `long_help` are absent, `null` (both `""`) or
  strings; a control character in a command name or `path` refuses the map;
  control characters in the help texts become `?` (`long_help` keeps newline and
  tab). No field can hold a NUL, so the framing cannot shift.

The loader replaces `jq empty`, `keys_unsorted[]` and the per-field `jq` calls
with it. It runs at most one `jq` process per map file, whatever the number of
commands: 3 per hub invocation with the released maps, against 24 today
([P](technical-checks.md#p-process-count)). Bash 3.2 reading the stream is
checked in [B](technical-checks.md#b-bash-primitives), and the reader on several
`jq` versions in [R](technical-checks.md#r-reader-matrix).

## `append_command`

`append_command <name> <path> <short_help> <long_help> [<module>]` appends one
command to the five arrays (`command_modules` gets `<module>`, empty for a core
command, [#390](https://github.com/darthjee/tingle/issues/390)). It replaces an
empty `short_help` or `long_help` with `(no description)`. It reads nothing from
disk. Both registration functions use it, and nothing else appends to the
arrays.

## `register_core_map`

A core map keeps today's registration rules; only the reading changes.

- A map without the `ok` header is fatal: print
  `Error: failed to parse '<file>' as JSON.` on stderr and exit 1.
- An empty command name is ignored.
- A name that an earlier core map registered is skipped silently. The first
  file in sort order wins.
- Core names and paths are not validated at load.
- An empty object `{}` is valid and registers nothing.

```bash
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
```

The `{ ... } < <(...)` group runs in the current shell, so `exit 1` aborts the
hub and the arrays stay visible afterwards.

The reader is stricter than today's: an empty file, an empty array, a
top-level string, number or `null`, and a file with several JSON documents are
fatal, while today they load. See
[deviation 5](README.md#deviations-from-364) and
[D5](technical-checks.md#d5-the-stricter-reader-against-todays-hub).

The field rules of the [map reading contract](README.md#map-reading-contract)
apply to core maps too
([#388](https://github.com/darthjee/tingle/issues/388)). A core map that breaks
one (a non-object command value, a non-string field, a control character in a
command name or `path`) has no `ok` header, so it is fatal with the unchanged
message `Error: failed to parse '<file>' as JSON.`. For core maps the rules are
a release-time safety net: the released maps load byte for byte as before, and a
test keeps it so.

## `register_vendor_map`

A vendor map is registered **whole or not at all**. The function validates every
entry into local arrays first, and appends only when nothing failed. On the
first failure it prints one warning on stderr, registers nothing from that map
and returns 0. A module is never half loaded.

The function receives only file names whose module name already passed
`module_name_is_valid`: the [vendor loop](#the-two-loops) checks it before the
sort
([#388](https://github.com/darthjee/tingle/issues/388)), so a map with an
invalid name costs no `jq` process and is never passed here.

Validation order:

1. **Header.** `read_command_map` must produce `ok`.
2. Then, for each command in the map's key order:
   1. **Command name:** must pass `command_name_is_valid`.
   2. **Collision:** must not be registered already. A match below `core_count`
      is a core command; any other match is another module's command.
   3. **Path:** must pass `command_path_is_safe "<module>" "<path>"`.
3. **Not empty.** The map must declare at least one command.

The three checks are defined in the README, under [Naming](README.md#naming)
and [The `path` rule](README.md#the-path-rule). The warning texts are under
[Warning and error text](README.md#warning-and-error-text).

```bash
register_vendor_map() {
    local cmd_file="$1" module header name path short_help long_help
    local existing_index reason="" i
    local -a names=() paths=() shorts=() longs=()

    # The vendor loop has already checked the module name.
    module="${cmd_file##*/}"
    module="${module%.json}"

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
        # Recorded for `commands --status`, with the reason exactly as warned.
        skipped_modules+=("$module")
        skipped_reasons+=("$reason")
        return 0
    fi

    for i in "${!names[@]}"; do
        append_command "${names[$i]}" "${paths[$i]}" "${shorts[$i]}" "${longs[$i]}" "$module"
    done
}
```

Rules that follow:

- Vendor maps are read in sort order. When two define the same name, the first
  keeps it, and the second is skipped whole with a `redefines module command`
  warning.
- A skipped map claims no name: a later map may register a name that only the
  skipped map declared. This rule is **unchanged**
  ([#390](https://github.com/darthjee/tingle/issues/390)): at run time a skipped
  map registers nothing. The [install guard](install-guard.md#check-details)
  is stricter on purpose: its check 5 counts the names of **every** installed
  map, skipped or not, so that an install never creates a collision that a
  later change (removing the map that caused a skip) could flip. The loader
  does not change for it, and the guard simulates no part of the loader.
- A skipped map warns **on every invocation**, including `resolve`, `commands`
  and invocations from scripts, until it is fixed or removed. Warnings go only
  to stderr and never change the exit status.
- A vendor map never aborts the hub.
- The loader never stats a vendor file. A map whose `path` does not exist on
  disk is registered, and running it fails with the shell's own error.
  Preventing that state is the job of the
  [install guard chain](install-guard.md).

- The loader never reads `module.json`, so it never checks a module's
  `min_tingle_version` ([#376](https://github.com/darthjee/tingle/issues/376)):
  no extra `jq` call per module per invocation, and the maps stay its only
  input. A module registered after a downgrade below its minimum is loaded as
  usual, and [`tingle module list`](module-list.md#findings) reports it. The
  check happens at install, in the
  [install guard chain](install-guard.md#check-details) (check 2a). See
  [Compatibility](README.md#compatibility).
- A `tingle <cmd>` call made from inside a module is like any other
  invocation: a full load, then `exec`
  ([#379](https://github.com/darthjee/tingle/issues/379), see
  [Inter-module calls](README.md#inter-module-calls)).

## The `commands` verb

`bin/tingle` gains a hidden `commands` verb, handled next to `resolve`:

```bash
if [ "$1" = "commands" ] && [ $# -eq 1 ]; then
    printf '%s\n' ${command_names[@]+"${command_names[@]}"}
    exit 0
fi
```

- It prints the registered command names, one per line, in registration order:
  core first, then vendor.
- Only registered commands appear. Loader warnings go to stderr.
- It matches only as the sole argument, or as the sole argument followed by
  `--status` (see [`commands --status`](#commands---status)).
  `tingle commands foo` and `tingle commands --status foo` fall through to
  command lookup.
- `--help` does not list it. Like `resolve`, it is an internal verb and not a
  command name.
- With no registered command it prints one empty line
  ([D2](technical-checks.md#d2-set--u-and-empty-arrays)). A release always has
  core commands.

The other verbs are in the README's [Hub verbs](README.md#hub-verbs).

### `commands --status`

[`tingle module list`](module-list.md) needs the registered vendor commands and
the reason of each skipped map. The loader is the only copy of the skip policy,
so `list` asks it and never re-validates a map or parses stderr
([#390](https://github.com/darthjee/tingle/issues/390)). The hub's `commands`
verb gains a second sole-argument form, `tingle commands --status`:

```bash
if [ "$1" = "commands" ] && [ "${2:-}" = "--status" ] && [ $# -eq 2 ]; then
    for i in "${!command_names[@]}"; do
        [ "$i" -ge "$core_count" ] || continue
        printf 'command\t%s\t%s\t%s\n' "${command_modules[$i]}" \
            "${command_names[$i]}" "${command_short_helps[$i]}"
    done
    for i in ${skipped_modules[@]+"${!skipped_modules[@]}"}; do
        printf 'skipped\t%s\t%s\n' "${skipped_modules[$i]}" "${skipped_reasons[$i]}"
    done
    exit 0
fi
```

(The spelling is a sketch; the arrays are those of the [loader](#scope).)

- **Records.** One tab-separated record per line, on stdout, in loader order
  (loader warnings still go to stderr):
  - `command<TAB><module><TAB><name><TAB><short_help>` for each registered
    **vendor** command (core commands are not listed);
  - `skipped<TAB><module><TAB><reason>` for each vendor map that was skipped,
    with the reason text exactly as in the warning, the invalid-module-name case
    included. For an invalid name the `module` field is the sanitized stem.
- **No field holds a tab or a newline.** Command names, module names and reasons
  are made of validated characters (a control character in a command name or
  `path` refuses the map, so the reason text never holds one); `short_help` has
  every control character, tab and newline included, replaced with `?`; an
  invalid file name is already sanitized for the warning, and the same text goes
  in the `module` field.
- **No field is ever empty.** `short_help` falls back to `(no description)`, so
  a reader can use `IFS=<TAB> read` without empty fields collapsing.
- **Internal and unversioned.** `--status` joins `commands` and `resolve` as an
  internal option, absent from `--help`. It adds **no** reserved name, so the
  fixed list of [hub verbs](README.md#hub-verbs) and the answer of
  [#389](https://github.com/darthjee/tingle/issues/389) are unchanged. `list`
  always runs the `bin/tingle` of its own tree, so the two cannot be out of
  step. A reader ignores a record kind it does not know, so a kind can be added
  without touching old readers. The loader never exits non-zero because of a bad
  map.
- **Called from `list`.** `"$TINGLE_ROOT/bin/tingle" commands --status 2>/dev/null`.
  Like any hub invocation it is a full load: one extra hub invocation per
  `list`, at most one `jq` process per map, the same cost as `tingle <TAB>`
  already accepted below. There is no caching.

Alternatives considered:

| Alternative | Why rejected |
|---|---|
| `list` re-implements the vendor loop | A second copy of the policy to keep in step, which is what the question forbids. The byte-identical copies of the validators are justified by one reader each; the loop is policy. |
| Parsing the loader's stderr | The text is for humans, it mixes in unrelated warnings, and the invalid-name warnings come in glob order. |
| An exported variable set by the hub | It would leak into every module process the hub `exec`s. |
| A new verb such as `registry` | It reserves one more name for no benefit. |

## Help output

`print_commands_list`, used by general help and by the "command not found"
error, prints:

- `Commands:` with the entries below `core_count`;
- then, only when at least one vendor command is registered, one blank line,
  `Modules:` and the remaining entries.

With no vendor command registered the output is byte-for-byte unchanged. The
line format and an example are in the README's
[`--help` layout](README.md#--help-layout).

`tingle --help <cmd>` prints the `long_help` of a core or vendor command, with
its newlines and tabs unchanged.

## Dispatch and `resolve`

Vendor commands use the same code as core commands. No code is specific to a
command or a module.

- `tingle <cmd> [args...]` runs
  `exec "$TINGLE_FOLDER/<path>" "run" "$@"`: the `run` verb is prepended, the
  arguments are unchanged and the command's exit status is the hub's.
- When a vendor command's `path` is missing or not executable, the hub `exec`s
  it as usual. The shell prints its own error naming the path, and the status is
  the shell's, non-zero, and depends on the bash version: a missing file gave 1
  on macOS `/bin/bash` 3.2.57 (as a missing core path did before the loader)
  and 127 on bash 5.2 ([L](technical-checks.md#notes-from-the-run)). The hub
  does not stat `path` before dispatch: no pre-`exec` check and no
  tingle-specific message.
  [`tingle module list`](module-list.md#findings) reports the state as
  **Missing file**. The hub keeps no record of a dispatched command's outcome
  ([#377](https://github.com/darthjee/tingle/issues/377)). See
  [Failure policies](README.md#failure-policies).
- `tingle resolve <cmd>` prints `$TINGLE_FOLDER/<path>`, an absolute path
  inside the install root for a vendor command.
- `tingle <cmd> <TAB>` works unchanged: `completions/bash/commands.sh` looks
  for `completion.<ext>` beside the resolved path and calls the entrypoint with
  `complete`. Without it, native file and folder completion applies. A handler
  that prints `__tingle_files__` gets the same fallback.

## Completion asks the hub

`completions/bash/tingle.sh` no longer loads the registries:

- It drops its own glob, sort, JSON parsing and dedup.
- It takes the names from
  `"$tingle_folder/bin/tingle" commands 2>/dev/null` and feeds them to
  `compgen`. Discarding stderr keeps loader warnings out of the terminal.
- It suggests exactly the names the hub registers, so it never suggests a
  command the hub skipped.
- When the hub exits non-zero (for example on a broken core map or without
  `jq`), it suggests nothing and prints nothing.
- Its header comment, which says it follows the same load order as the hub, is
  rewritten to say that it delegates to the hub.

The cost is one extra process per `tingle <TAB>`, plus one `jq` process per map
file: 3 `jq` calls with the released maps, against 6 today
([P](technical-checks.md#p-process-count)).

## Edge cases

| Case | Behaviour |
|---|---|
| No vendor map | No error, no warning; same behaviour as without module support. |
| `commands/vendor/` present but empty | Same as absent. |
| Two core maps define a name | The first file in sort order wins, silently. |
| Two vendor maps define a name | The first map keeps it; the second is skipped whole, with its other commands. |
| Vendor map redefines a core command | Skipped whole, including its non-colliding commands. |
| Vendor `path` absent, `null`, empty, absolute, with `..` or `//`, or outside `vendor/<module>/` | The whole map is skipped (`unsafe path for '<name>'`): absent and `null` read as `""`, so `path` is required in a vendor map. |
| Vendor `path` inside another module's folder | The whole map is skipped. |
| Invalid vendor map file name, for example `My_Mod.json` | Skipped whole with a warning. |
| Vendor map not valid JSON, not an object, empty object, or with an empty-string key | Skipped whole with a warning. |
| Vendor map registers `help`, `resolve`, `commands`, `--help`, an upper-case name or a name with spaces | Skipped whole at load (and refused at install). |
| Vendor `path` missing on disk | Registered; execution fails with the shell's own error. |
| Vendor command without `completion.<ext>` | Native file and folder completion, unchanged. |
| Vendor command completion prints `__tingle_files__` | The existing sentinel fallback applies, unchanged. |
| Integrity record of a module missing or corrupt | No effect: the loader never reads it. |
| Core map not a valid command map | Exit 1 with the "failed to parse" error. |
| A `\u0000` in a command name or in `path` | The map is not valid: a vendor map is skipped whole, a core map is fatal. |
| A `\u0000` in `short_help` or `long_help` | Replaced with `?`; the map loads. |
| ESC, DEL or a C1 character in `short_help` | Replaced with `?`; in `long_help` too (newline and tab are kept there). |
| ESC, DEL or a C1 character in a command name or `path` | The map is not valid. |
| A command value that is not an object, or a non-string `path`, `short_help` or `long_help` | The map is not valid (`null` and absent read as `""`). |
| Unknown extra key in a command object | Ignored. |
| Map file holds a raw NUL byte | The map is not valid, on every `jq` version. |
| Vendor file name that holds a newline, for example `x<newline>evil.json` | Warned about (file name shown with `?`) and dropped before the sort; nothing is read from the current working directory. |
| Vendor file name that holds a C1 character | Warned about and dropped. The C1 character is shown as `?` under a UTF-8 locale, and unreplaced under `C` or `POSIX`. |
| Collision between two vendor maps under glibc `en_US.UTF-8` | The same winner as under `LC_ALL=C`: the first map in byte order of the file names. |
| No core map | Exit 1 with "no command mapping files found". |

## Tests

These tests run in the [shell test harness](README.md#test-harness).

Registration:

- Core maps only, no `commands/vendor/`: the same command list and order as
  without module support.
- One vendor map: its commands appear after the core commands.
- Vendor map redefining a core name: warning on stderr, core command kept, none
  of the map's commands registered.
- Two vendor maps defining a name: warning, the first kept, none of the second
  map's commands registered.
- Two core maps defining a name: no warning, the first kept.
- Vendor map with invalid JSON, a non-object, an empty object or an
  empty-string key: warning, and the hub still lists the core commands.
- Vendor map whose file name is not a valid module name: warning, map skipped.
- Vendor entry with a `path` that is absolute, empty, contains `..` or `//`, is
  outside `vendor/`, or is inside another module's folder: the whole map is
  skipped, including its valid entries.
- Vendor map with an invalid or reserved command name: the whole map is
  skipped.
- Core map with invalid JSON: exit 1 with the existing message.
- Core map with trailing garbage, several JSON documents or a top-level array:
  exit 1.
- No core map: exit 1 with "no command mapping files found".
- A skipped vendor map warns on every invocation and writes nothing to stdout.
- Each map costs at most one `jq` process, counted with a `jq` shim on `PATH`
  that logs each call.
- Every core command name passes `command_name_is_valid`.
- No core map defines `help`, `resolve` or `commands`.
- The hub runs on bash 3.2 with no `commands/vendor/` (added by these specs).
- Upper-case and accented names are refused under a UTF-8 locale on bash 3.2
  (added by these specs). The defect it guards against reproduces on macOS
  bash 3.2, not on Alpine bash 3.2
  ([D3](technical-checks.md#d3-a-z-under-a-utf-8-locale)), so the test is only
  meaningful on macOS or a system with a similar collation. It passed on macOS
  `/bin/bash` 3.2.57 under `en_US.UTF-8`, and the defect reproduced there
  without `LC_ALL=C` ([L4](technical-checks.md#l4-d3-on-macos-with-the-hubs-name-checks)).
- A vendor file name holding glob characters does not change how other maps
  load (added by these specs).

Map reading edge cases
([#388](https://github.com/darthjee/tingle/issues/388)). The reader rows run on
`jq` 1.6, 1.7.1, 1.8.1 and 1.8.2, and the shell cases on bash 3.2 and 5.2. The
matrix was run for #393: every row and test passes on `jq` 1.6, 1.7.1, 1.8.1 and
1.8.2 with bash 3.2.57 and 5.2.37, and `index([$c])` on arrays works on `jq` 1.6
([L](technical-checks.md#l-the-loader-run-393)).

- `\u0000` in a command name, in `path`, in `short_help` and in `long_help`:
  the first two refuse the map, the other two give `?`.
- ESC, DEL and a C1 character in each of the four fields: refused in a name and
  in `path`, replaced with `?` in the help texts.
- A number, boolean, array or object in `path`, `short_help` and `long_help`
  (one case per type and field): the map is refused. `null` and an absent field
  read as `""`.
- A command value that is a string, number, boolean, array or `null`: the map
  is refused.
- An unknown extra key in a command object: ignored.
- `long_help` keeps its newlines and tabs; `short_help` loses them (`?`).
- A raw NUL byte (probes X01 to X04): the map is refused on every `jq` version.
- Sort: under glibc `en_US.UTF-8`, the vendor order of `a`, `a-b`, `a0`, `ab`,
  `b` matches `LC_ALL=C`, and a collision between two of them has the same
  winner as under `C`.
- Name checks: `module_name_is_valid` and `command_name_is_valid` reject
  upper-case and non-ASCII names under `en_US.UTF-8`.
- A vendor file name with a newline, next to `vendor/Bad.json` and a map planted
  in the working directory: both invalid names are warned about (`?` in place of
  the newline), the planted map is not read, and the valid maps load in byte
  order.
- Process count unchanged (P): one `jq` per map, and the NUL check adds none.
- The three released core maps produce the same output as with the previous
  program.

Help, verbs, dispatch and `resolve`:

- `long_help` with newlines and tabs: printed unchanged by `--help <cmd>`.
- `--help` with no vendor map: byte-for-byte unchanged.
- `--help` with a vendor map: vendor commands under `Modules:`, after the core
  `Commands:` list; the same layout in the "command not found" error.
- `commands`: core then vendor names in registration order, one per line, and
  absent from `--help`.
- `commands --status`
  ([#390](https://github.com/darthjee/tingle/issues/390)): the exact records,
  one fixture each, with a skipped map costing no registered command:
  - a registered vendor map: one `command` record per command, with its module,
    name and `short_help`, and no record for a core command;
  - a skipped map, for every reason of the
    [warning text table](README.md#warning-and-error-text): one `skipped` record
    with the reason exactly as in the warning;
  - a map with an invalid file name: one `skipped` record, with the sanitized
    stem and `module name '<stem>' is not valid`;
  - a colliding map (two maps, or a core name): the first keeps its `command`
    records, the second yields one `skipped` record with `redefines ...`;
  - a map whose `short_help` holds a tab and a newline yields exactly one record,
    with `?` in their place;
  - stdout holds only records, warnings stay on stderr, and the exit status is 0
    with a bad map present;
  - `commands --status` is absent from `--help`, and `commands --status foo`
    falls through to command lookup.
- `resolve` on a vendor command prints an absolute path inside the install root.
- A vendor command runs with `run` prepended and receives its arguments
  unchanged.
- A vendor command that exits with status N makes `tingle <cmd>` exit with N,
  and the run creates no file under the install root.
- A vendor command whose `path` is missing exits non-zero, and stderr names the
  path. The test does not pin the status, because it depends on the bash
  version (1 on macOS bash 3.2.57, 127 on bash 5.2).

Completion:

- With `commands/vendor/` absent, level-one completion lists exactly the core
  commands.
- With a vendor map present, its names are completed.
- A vendor map skipped by the hub is not completed.
- No loader warning reaches the terminal during completion.

Integrity record:

- Deleting or corrupting a module's `.tingle-integrity.json` changes nothing in
  dispatch, `--help` or completion.
