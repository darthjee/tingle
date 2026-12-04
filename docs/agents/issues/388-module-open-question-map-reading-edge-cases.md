# Issue: module: open question — map reading edge cases

## Description
Resolve a group of related open questions of the module design (parent #364): **Map reading edge cases**.

How command maps with a NUL character or with unexpected value types are handled, and whether the sort order of the maps is pinned to one locale. The technical checks of #368 provide evidence for the sort locale question; they do not answer it.

The questions, as listed in the specs `README.md`:

| Topic | Question | Affects |
|---|---|---|
| NUL in a map | How is a map handled whose key or value holds a NUL character (`\u0000` is legal JSON and shifts the field framing)? | map reading, loader, install guard chain |
| Field types | Must `path`, `short_help` and `long_help` be strings, may they hold newlines or other control characters, and what happens to a command whose value is not an object? | map reading, loader, install guard chain |
| Sort locale | Is the sort order of the maps pinned to one locale (for example `LC_ALL=C`), so that the winner of a collision is the same on every machine? | precedence, loader |
| Raw NUL byte | Is a map file that holds a raw NUL byte, which `jq` below 1.8.2 can accept, refused, or accepted as a known limitation? | map reading, loader, install guard chain |
| Newline in a file name | How is a vendor file name that holds a newline handled, given that the sort splits it and a map can be read from the current working directory? | precedence, loader |

The last two questions were added by the technical checks of #368 (deviations 22 and 23 of the specs):

- **Raw NUL byte** is about a zero byte in the file, which is distinct from **NUL in a map**, about the legal `\u0000` JSON escape. No change to the map reading program was found that fixes it, and the minimum `jq` version (1.6) was not raised for it.
- **Newline in a file name**: a candidate fix is to filter such names out before the sort and to warn as for an invalid module name. This candidate has **not** been verified.

The specs written by #367 under `docs/agents/specs/module/` list these questions as unresolved in the `README.md` `## Open questions` section, and mark them inline with `> **Open question:**` wherever a spec depends on them.

Depends on #367.

## Problem
Until these questions are answered, the parts of the specs that depend on them stay unsettled. They block the implementation of the loader and of the install guard chain, which share the map reader.

## Expected Behavior
- Each question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: each answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and its `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If an answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- This issue changes only the specs. The code reaches the implementation through #393 (loader) and #394 (install guard chain), which already depend on this issue, so no separate implementation issue is spawned.

### Out of scope
- Any code change.
- The other open questions, each of which is tracked by its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution
The five questions resolve into four changes, all inside the map reader and the
vendor loop. None adds a process per map. Each was prototyped on `jq` 1.8.1 and
macOS bash 3.2.57; the version matrix is left to the implementation (see
[Testing strategy](#testing-strategy)).

### 1. NUL in a map and 2. Field types — a stricter map program

One rule set, enforced inside the `jq` program, so the framing can never shift:

- **Command value:** must be an object. Any other type (string, number,
  boolean, array, `null`) makes the whole map **not a valid command map**
  (today: three empty fields).
- **`path`, `short_help`, `long_help`:** each is absent, `null` or a string.
  Absent and `null` both read as `""`. Any other type makes the map not valid
  (today: `tostring`, whose number output differs between `jq` versions).
  Unknown extra keys in a command object are ignored, for forward
  compatibility.
- **Command name (key) and `path`:** a control character (C0 including NUL,
  DEL, C1) makes the map not valid. Neither has a legitimate use for one, and
  both reach the terminal raw (`resolve` prints the path).
- **`short_help`:** every control character, NUL included, is replaced with
  `?`. It is a one-line text shown in `--help` and `list`.
- **`long_help`:** every control character except newline and tab is
  replaced with `?`, NUL included. Newlines and tabs are kept; the released
  maps use them.

So a `\u0000` can never reach the output inside a field: in a key or `path` it
refuses the map, in a help text it becomes `?`. The help rule is the same as
[Untrusted text on the terminal](../specs/module/README.md#untrusted-text-on-the-terminal),
applied once at read time, which closes the `short_help` gap that section
leaves to this issue.

"Not a valid command map" keeps today's consequences: no `ok` header, so a core
map is fatal (`Error: failed to parse '<file>' as JSON.`, text unchanged) and a
vendor map is skipped whole with `not a valid command map`.

Sanitizing the help texts rather than refusing them was chosen so that a stray
`\r` or escape sequence in a vendor's help costs that text, not the whole
module.

Prototype (verified on `jq` 1.8.1; uses `explode`/`implode`, not regex, so it
does not depend on a `jq` built with Oniguruma):

```jq
def isctl: . < 32 or (. >= 127 and . < 160);
def hasctl: explode | any(.[]; isctl);
def field($k): if has($k) and .[$k] != null then .[$k] else "" end;
def clean($keep): explode | map(. as $c | if ($c | isctl) and ($keep | index([$c]) | not) then 63 else $c end) | implode;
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
| tostring + "\u0000"
```

The three released core maps (`node.json`, `python.json`, `shell.json`)
produce byte-identical output under this program and the current one.

### 3. Sort locale — pinned to `LC_ALL=C`

Both loops sort with `LC_ALL=C sort`. The collision winner, the first map in
sort order, is then byte order on every machine. That is consistent with every
other order in the specs (`list`, the integrity record, the install and remove
messages), which already use `LC_ALL=C`. Check S found glibc `en_US.UTF-8` to
be the only differing case; pinning removes it.

The order stays the order of the **file names**, `.json` included (so
`a-b.json` sorts before `a.json`), as the specs already say. Under `LC_ALL=C`
that is deterministic, which is the requirement.

Related edge case: the name checks (`module_name_is_valid`,
`command_name_is_valid`) match **ASCII only, whatever the locale**. A bracket
range like `[a-z]` in `=~` goes through the libc regex and can follow locale
collation. The specs state the rule, and the implementation must make it hold
(for example explicit character lists or `LC_ALL=C` around the match).

### 4. Raw NUL byte — refused, without a new process

`read_command_map` first checks the file for a raw zero byte with the bash
builtin `IFS= read -r -d '' _ < "$1"`. It succeeds only when it finds a NUL
delimiter. If it does, the function prints nothing, so the map is "not a valid
command map" on every `jq` version. No process is added: the one-`jq`-per-map
contract holds.

```bash
read_command_map() {
    local _nul
    # A raw NUL byte: refuse the file whatever the jq version (deviation 22).
    if IFS= read -r -d '' _nul < "$1"; then
        return 0
    fi
    jq -s -j "$JQ_MAP_PROGRAM" "$1" 2>/dev/null
}
```

Verified on bash 3.2.57: a file holding a NUL is detected; a clean file and an
empty file are not. An unreadable file falls through to `jq`, which fails as
before. Both copies (`bin/tingle` and `install/module.sh`) carry the check, so
they stay byte-identical. This resolves deviation 22. The minimum `jq` stays
1.6. Alternatives rejected: raising the minimum to `jq` 1.8.2 (too new for
distribution packages); an external NUL check (`tr`, `grep`, `cmp`), which adds
a process per map.

### 5. Newline in a file name — filter before the sort

The vendor loop validates every module name **before** the sort: a file whose
name fails `module_name_is_valid` gets its warning there and is dropped, and
only valid names go into the newline-separated sort. A valid module name cannot
hold a newline, so the sort can no longer split one, and nothing is read from
the current working directory. This resolves deviation 23.

- The check moves from `register_vendor_map` (step 1 of its validation order)
  to the loop, with the same warning text. The file name in that warning is
  printed with control characters replaced with `?`. It is the only loader
  warning that can carry one: a valid name has none, and a key with one now
  refuses the map before any per-command warning.
- Invalid-name warnings come out in glob order, before the sort. This only
  affects the order of those warning lines.
- The core loop is unchanged apart from `LC_ALL=C`: core file names come with
  the release.

Verified on macOS bash 3.2.57 with `vendor/x<newline>evil.json`,
`vendor/Bad.json` and a planted `./evil.json`: both invalid names are warned
(`vendor/x?evil.json`), `evil.json` is not read, and the valid names come out
as `a-b a a0 ab b`.

### Scope boundaries
- In scope: the spec text for the five questions, in `README.md`
  (map reading contract, minimum `jq` version, deviations 22 and 23, untrusted
  text, naming), `loader.md` and `install-guard.md`.
- The rules apply to **core and vendor maps alike**, since both are read by the
  same program. For core maps they are a release-time safety net.
- Code: no new implementation issue is spawned. The loader (#393) and the
  install guard chain (#394) already implement the specs and depend on this
  issue, so the answers reach the code through them.
- Out of scope: any other open question under #364.

### Backward compatibility
- The released core maps load identically (checked byte for byte).
- Vendor maps are not released yet, so stricter vendor rules break nothing.
- What changes against today's hub, all for malformed maps only: a non-object
  command value, a non-string field, or a control character in a key or `path`
  now refuses the map (fatal for core); control characters in help texts are
  shown as `?`.

### Testing strategy
- New reader-matrix rows, run on `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2: `\u0000` in
  a key, in `path`, in `short_help`, in `long_help`; ESC, DEL and a C1
  character in each field; each non-string type per field; `null` and absent
  fields; each non-object command value; unknown extra keys; `long_help` keeping
  `\n` and `\t`.
- Raw NUL byte: probes X01 to X04 are refused on every `jq` version, on bash
  3.2 and 5.2.
- Sort: under glibc `en_US.UTF-8`, the vendor order of `a`, `a-b`, `a0`, `ab`,
  `b` matches `LC_ALL=C`, and a collision between two of them has the same
  winner as under `C`.
- Name checks reject uppercase and non-ASCII names under `en_US.UTF-8`.
- Newline in a file name: warned with `?`, a planted map in the working
  directory is not read, on bash 3.2 and 5.2.
- Process count unchanged (P): one `jq` per map.
- The released core maps produce the same output as today.

### Performance and security
- No added process per map: the NUL check is a builtin, the type and
  control-character rules run inside the existing `jq` process, and
  `LC_ALL=C` is an environment prefix.
- Fail-closed: a map that cannot be represented safely is refused, not
  partially read. Escape sequences from a map can no longer reach the terminal
  through `--help`, `list` or `resolve`.
- The remaining time-of-check gap (the file changing between the NUL check and
  `jq`) needs write access to `commands/`, which already means full control of
  tingle.

## Benefits
- Unblocks the loader (#393) and the install guard chain (#394), which share the map reader.
- Deviations 22 and 23 are resolved instead of documented as known gaps.
- Collision winners and name checks behave the same on every machine and locale.
- Escape sequences and NUL characters from a map can no longer reach the terminal or shift the field framing, at no extra process cost.
