# Plan: module: implement `tingle module show`

Issue: [415-module-implement-tingle-module-show.md](../../issues/415-module-implement-tingle-module-show.md)

## Overview

Add `tingle module show <name> | <source>/<name>`, a read-only detail view of one module. It prints the integrity record, the commands, the `module.json` metadata, the same findings `list` prints for that module, and the matching local catalog entries. It never hashes, fetches, locks or writes. To keep `list` and `show` in agreement, the per-module readers and the finding logic of `shell/module/list.sh` move into a shared `shell/module/report.sh`. The work follows the split #414 (`check`) used: `shell` owns the code and tests, `cli` the hub help, `product-owner` the spec and architecture docs, `guide` and `examples` the user docs.

## Agents involved

- [shell](shell.md)
- [cli](cli.md)
- [product-owner](product-owner.md)
- [guide](guide.md)
- [examples](examples.md)

## Shared contracts

### Command surface

```
tingle module show <name>
tingle module show <source>/<name>
```

- `--help` / `-h` anywhere before `--` prints the help, status 0. `--` ends options. Any other `-…` word before `--` is `unknown option '<arg>'`. No positional is `missing module name`, and two positionals is `unexpected argument '<arg>'`. All three are usage errors, status 2, in `run_check`'s style.
- An argument that fails `module_name_is_valid` (on `<name>`, on `<source>`, or `a/b/c`) prints `tingle module show: invalid module name '<arg>'`, status 1, no usage lines.
- Exit status: 0 whenever a report is printed (findings included), 1 on a refusal, 2 on a usage error.
- Completion: `show` offers the installed module names (the same list as `check`, all of them, not filtered by committed words, since `show` takes one name).

### Internal call

`main.sh show …` → `executor.sh show <raw arg>` → `show.sh <raw arg>`. `show.sh` validates the name, like `check.sh` does.

### Refusal texts (stderr)

- Not found: `tingle module show: <arg> is neither installed nor in the catalog; run tingle module refresh to update the catalog`
- Ambiguous (not installed, bare name, several sources): `tingle module show: <name> is offered by several sources; use <source>/<name>:` followed by `  <source>/<name> <version>` lines, `LC_ALL=C` sorted (same shape as install's).

### Report (stdout)

Fixed order, two-space indent, every untrusted string sanitized (control character → `?`):

```
<name>
  origin: <default|source|path|unknown>
  version: <recorded or ->
  declared version: <v> (module.json, set by the module author)
  zip sha256: <hash or ->
  commands: <a, b or ->
  description: <text> (module.json, set by the module author)
  min tingle version: <X.Y.Z> (module.json, set by the module author)
  images (module.json, set by the module author):
    <image>
  ! <finding text, exactly as list>
  → <remedy text, exactly as list>
  catalog (<source>):
    version: <v>
    url: <url>
    sha256: <hash>
```

- The `declared version`, `description`, `min tingle version` and `images` lines appear only when valid and present.
- A catalog block for a source other than the installed origin is headed `catalog (<source>, not the installed origin):`.
- Information lines: `catalog: not in the local catalog`, and `catalog: no local catalog; run tingle module refresh to fetch it`.
- A module that is not installed prints `<name>`, then `  installed: no`, then its catalog block (no record, commands, metadata or findings lines).
- "Installed" means `commands/vendor/<name>.json` or `vendor/<name>/` exists. The catalog rules per case are in the issue's *Catalog blocks* table.

### Hub help (`commands/shell.json`)

Add `tingle module show <name>` and `tingle module show <source>/<name>` to the `Usage:` lines after `check`. Add a paragraph: "tingle module show prints what tingle knows about one module: its origin, recorded and declared versions, zip hash, commands, the metadata of its module.json, the same findings as tingle module list, and its entries in the local catalog. A module that is not installed shows its catalog entry only. It never hashes files, never uses the network and changes nothing." `short_help` becomes "Install, list, show, check and remove modules …".
