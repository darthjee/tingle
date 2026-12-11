# Issue: module: implement `tingle module show`

## Description
Implement `tingle module show <name> | <source>/<name>`, the read-only detail view of one module, decided in #381.

Part of the `tingle module` epic #364. The normative spec is `docs/agents/specs/module/README.md` → *`tingle module show`*, together with *Version visibility*, *Module metadata*, *Output and message conventions* and *Untrusted text on the terminal*. Everything that issue depended on is closed: #378, #381, #389, #391, #395, #401, #421, #467. This issue also covers the `show` part of #424 (`min_tingle_version`).

Responsible agents: `shell` (implementation and spec update), `cli` (dispatch, `--help`, completion), `guide` (`docs/guides/module.md`), `examples` (`examples/module/show.txt`).

## Problem
`tingle module list` gives one block per module, and `tingle module check` re-hashes files. Nothing shows everything tingle knows about one module: where it was installed from, its recorded and declared versions, the zip hash, its commands, its metadata, and what the local catalog offers under the same name. Nothing shows a catalog entry for a module that is not installed either.

## Expected Behavior

### What is shown

- **Installed module** (`commands/vendor/<name>.json` or `vendor/<name>/` exists, either half):
  - origin, from the integrity record (`unknown` if the record is missing or corrupt, or `vendor/<name>` is a symlink);
  - `version: <recorded>`, or `version: -` (a `path` install, or a missing or corrupt record);
  - `declared version: <value> (module.json, set by the module author)` when `module.json` has a string `version`. A mismatch with the recorded version is not a finding;
  - `zip sha256: <hash>`, or `-`;
  - the commands it registers, read from the loader (`bin/tingle commands --status`) as `list` does, `, ` separated and in `LC_ALL=C` order, or `-`;
  - from `module.json`, known keys only: a non-empty string `description`, a `min_tingle_version` matching `^[0-9]+\.[0-9]+\.[0-9]+$` (shown only, never compared), and an `images` array of non-empty strings, one per line. Each is labelled `(module.json, set by the module author)`. Anything absent, empty or malformed is not printed. Unknown keys (`source` included) are never printed;
  - **the same `!` findings and `→` remedies that `list` prints for that module, with the same texts**: a missing map or folder half, skipped maps, symlinks, a missing or corrupt integrity record, invalid `module.json` (the fixed reasons, never the value), `Requires newer tingle`, `Invalid min_tingle_version`. Drift is not a finding here (that is `check`);
  - the catalog block(s), see below.
- **Not installed, but in the local catalog:** the heading, `installed: no`, then the catalog block.
- **Neither:** refused, status 1, `tingle module show: <name> is neither installed nor in the catalog; run tingle module refresh to update the catalog`.

### Catalog blocks

An index entry has only `name`, `version`, `url` and `sha256`. Each block prints the entry's `version`, `url` and `sha256`, sanitized. An index `description` is not printed: it stays an unknown field until `search` defines it.

| Case | Catalog part |
|---|---|
| Installed, origin is source `S` | `catalog (S):` with `S`'s entry. `catalog: not in the local catalog` when `S` is gone from the source list or has no entry for the name. |
| Installed, origin `path` or `unknown` | Every source's entry for the name, each `catalog (<source>, not the installed origin):`. Never refused, even when several sources match: the ambiguity rule only refuses lookups that would choose a source. |
| Installed, `<source>/<name>` given | Narrowed to `<source>`, labelled `not the installed origin` when it differs from the origin. |
| Installed, no local catalog | `catalog: no local catalog; run tingle module refresh to fetch it` |
| Not installed, bare name in one source | That entry. |
| Not installed, bare name in several sources | Refused, status 1, with the ambiguity text of `sources.md` → *Ambiguous names* (prefix `tingle module show:`, candidate `<source>/<name> <version>` lines). |
| Not installed, `<source>/<name>` not in that source (or unknown source), or no local catalog | Refused with the not-found text, status 1. |
| Corrupt or unreadable cache file | `catalog_read`'s existing warning on stderr. That source is ignored. |

Catalog lines are information, not `!` findings.

### Output layout

The order is fixed. This is a human report, not a stable interface: two-space indent, everything on stdout.

```
foo
  origin: default
  version: 1.2.0
  declared version: 1.3.0 (module.json, set by the module author)
  zip sha256: <64 hex>
  commands: foo-a, foo-b
  description: <text> (module.json, set by the module author)
  min tingle version: 0.9.0 (module.json, set by the module author)
  images (module.json, set by the module author):
    repo/img:1.0
  ! <finding, as in list>
  → <remedy, as in list>
  catalog (default):
    version: 1.2.0
    url: https://…
    sha256: <64 hex>
```

### Arguments, exit status and guarantees

- `<name>`, and `<source>` in `<source>/<name>`, must pass `module_name_is_valid` before any path is built. Otherwise `tingle module show: invalid module name '<arg>'`, status 1. `a/b/c` is also invalid.
- No argument, a second positional, or an unknown option is a usage error, status 2. `--help`/`-h` prints the help, status 0.
- Exit status: 0 whenever something is shown (even with findings), 1 on a refusal, 2 on a usage error.
- It never re-hashes, never fetches or refreshes the catalog, never calls `curl`, takes no lock, writes nothing, never reads through a symlink and never executes a module file. A concurrent `install`/`remove` may show a half-written state, as documented for `list`.
- Every untrusted string (record fields, `module.json` values, catalog fields, image refs) is sanitized: each control character (C0, DEL, C1) becomes `?`.
- Completion for `show` offers the installed module names, as for `check`.

## Solution

### Code (`shell`)

- New read-only `shell/module/show.sh`, reached through `executor.sh show <arg>` like `list.sh` and `check.sh`.
- **Shared report library:** the per-module parts of `list.sh` move into a sourced `shell/module/report.sh`, used by both `list` and `show`. That covers the loader status reader, `read_record` (extended to return `zip_sha256`), `check_module_json` and its jq program, the compatibility findings, and the per-module finding and remedy logic. `list`'s behaviour and output stay unchanged.
- **Catalog access:** `catalog_read` plus `sources_resolve` from `install/sources.sh`. **Never** `catalog_lookup`, because it refreshes when there is no catalog.
- Rejected: a `show` mode inside `list.sh` (it mixes two outputs in a 700-line script), and copying the readers (the copies would drift apart).

### CLI (`cli`)

- `show_usage`/`show_help`/`show_error` and `run_show` dispatch in `shell/module/main.sh`, following `run_check`'s parsing (`--help` before `--` wins, `--` ends options).
- A `show` row in `shell/module/completion.sh`.

### Spec and docs

- Update `docs/agents/specs/module/README.md` → *`tingle module show`*. Replace "only `! invalid module.json`" with "the findings of `list` for that module". Add the "installed means either half" rule, the catalog-block table, the output layout and the catalog entry fields. Mark #415 done in *Merge order*/*Dependencies*, and record that #424's `show` part is covered.
- `docs/guides/module.md`: a `show` section (`guide`).
- `examples/module/show.txt` walkthrough (`examples`).

### Tests

In both bash lanes of the #421 harness:

- New `python/tests/shell/test_module_show.py` (report content) and `test_module_show_cli.py` (dispatch, `--help`, usage errors, exit codes). One more row in `test_module_completion.py`.
- Every test listed in the spec's `show` section, one per row of the catalog table, and one per `list` finding kind (same `!`/`→` lines as `list`). Also orphan halves and a symlinked `vendor/<name>`.
- Never fetches: the fake `curl` fails the test if it is called, including in the no-catalog case.
- Never re-hashes: edit an installed file after install, then check that `show` prints no drift and the fake `sha256sum`/`shasum` is never called.
- Sanitizing: control characters in `module.json` fields, the catalog `url` and `images` entries print as `?`.
- `test_module_list.py` and `test_module_check*.py` pass unchanged after the extraction.

### Out of scope

- Version or hash comparison with the catalog ("update available"; deferred by #378).
- `search`, `--json`, and catalog names in completion (deferred).

## Benefits
- One place to see everything tingle knows about a module, installed or not, without hashing or network access.
- `show` and `list` share the same reader and finding code, so they never disagree about a module's state.
- It closes the last open `show` item of the `tingle module` epic, and the `show` part of #424.
