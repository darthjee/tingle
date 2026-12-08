# Issue: module: sources implementation (default source and `tingle module source`)

## Description
Implement the module sources (parent #364), as specified by #400.

Normative text: [`docs/agents/specs/module/sources.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/sources.md).

This is the "implementation sub-issue to be spawned under #364" that `sources.md` and the [merge order](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#merge-order) refer to. It merges after #395 and before the catalog (#401), which reads the sources and shares their index validation.

### Depends on
- #395 (`tingle module install`): closed
- #400 (sources spec): closed
- #421 (shell test harness): closed
- #452 (release guard): closed

## Expected Behavior
- `sources/default.json`, tingle's default source, generated into the release zip by `release_cli.sh build` (like `VERSION`) and replaced by `tingle update`; `sources/index/default.json` ships through the allowlist (see [Release mechanism](#release-mechanism)).
- The source file format and its validation (name pattern, reserved names `path` and `default`, `format`, HTTPS URLs without credentials).
- The index format validation (version grammar, `sha256`, duplicate names, size cap, unknown `format`), written as a shared routine that the catalog (#401) reuses.
- Ambiguous-name resolution across sources, as a shared routine that the catalog (#401) reuses.
- `tingle module source list|add|remove`, with its usage errors, the `source add` trust notice and shell completion.
- The release build steps of the default source in `scripts/release_cli.sh` (see `sources.md → Release mechanism`).
- The tests listed in [`sources.md#tests`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/sources.md#tests).

### Shared `sources/` work (moved here from the catalog)
The README's "Shared work" table assigns these rows to the catalog. Its rule is that shared work goes to "the first sub-issue that needs it", and this issue creates `sources/` first, so they move here. The table rows are updated to match:
- `AGENTS.md`: `sources/` in the list of allowed non-code folders and in the `shell` agent's scope (also `.claude/agents/shell.md`).
- `docs/agents/folder-structure.md`: `sources/`.
- `.gitignore` entry `/sources/vendor/`.
- Updater and release tests for `sources/default.json` and `sources/vendor/`.

The catalog (#401) keeps `/sources/cache/` and its tests.

Responsible agent: `shell`; `product-owner` for `docs/agents/` (folder structure, the spec table); `guide` for `docs/guides/module.md`; `architect` for `AGENTS.md`.

## Solution

### Scope boundaries
In scope: everything under Expected Behavior. Out of scope (stays in the catalog, #401):
- `tingle module refresh`, any fetch, and writing `sources/cache/`;
- install by name, `show <name>`, and every caller of the shared index-validation and ambiguity routines;
- the local TLS server, the zip builder and the fake `curl`'s serving behaviour (README "Shared work" table);
- `/sources/cache/` in `.gitignore` and its updater/release tests.

Building and hashing default-source module zips is out of scope too (see [Release mechanism](#release-mechanism)).

### Tests that depend on the catalog
Some tests in `sources.md#tests` cannot run until #401 lands. They are handled this way:
- **"`add` never calls `curl`"**: install #421's `fake_command(layout, "curl", mode="spy")` and assert `calls(layout, "curl") == []`. This issue does not need the fake `curl`'s serving behaviour, so that fixture stays with #401.
- **"Later installs from that source print nothing"**: moves to #401, which owns install by name. Here we only test that `source add` prints the trust notice exactly once on stderr.
- **"`--replace` follows the same rule"** (ambiguity): this issue tests the resolution routine directly with `call_fn`. The end-to-end `install --replace <name>` case moves to #401.
- `sources.md#tests` is updated to say which tests move to #401.

### Shared routines
- They live in a new library, `install/sources.sh`. It is sourced next to `install/module.sh` and owned by `shell`. `install/module.sh` is already ~1700 lines, and the catalog's fetch and refresh code will join `install/sources.sh` later.
- Functions (exact names are decided in the plan):
  - listing valid sources in display order, warning about and skipping invalid files;
  - validating one source file (name pattern, reserved names, `format`, URL rules);
  - validating an index file (size cap first, then JSON, `format`, entries: version grammar, `sha256`, duplicate names);
  - resolving a name, bare or `<source>/<name>`, against a given set of index files. The routine is given the index files, so it does not depend on how the catalog stores its cache.
- With no callers in this issue, each routine is tested directly through `call_fn` with table-driven cases. #401 then only adds integration tests.
- They return a status code and write messages on stderr. They never `exit`, so callers keep control of exit statuses.

### Cache file (`fetched_at`)
- `source list` reads `fetched_at` from `sources/cache/<name>.json` and `source remove` deletes that file, but only #401 writes it. Tests use hand-placed cache files.
- The format is fixed here so #401 conforms to it: `fetched_at` is an ISO 8601 UTC string, `YYYY-MM-DDTHH:MM:SSZ`. `catalog.md → Storage` is updated to say so.
- `source list` prints `fetched_at` as it is. A missing cache file, unreadable JSON or a missing or non-string `fetched_at` all print `never`. `list` never reports cache problems: corruption warnings belong to the catalog readers.

### Release mechanism
- **Tag format fix:** release tags are plain `X.Y.Z` (no `v`; CI ignores `v`-prefixed tags, see `.circleci/config.yml` and `scripts/release_cli.sh`). The default URL is therefore `https://raw.githubusercontent.com/darthjee/tingle/<X.Y.Z>/sources/index/default.json`, and asset URLs use `/releases/download/<X.Y.Z>/`. `sources.md` is corrected.
- **`sources/default.json` is generated at build time, like `VERSION`.** `release_cli.sh build` writes `{ "format": 1, "url": "<tagged URL>" }` into the zip and the MANIFEST, from the tag it builds. The file is not tracked in git, and the spec's "write, then commit, then tag" step is removed. This fits the existing flow, where the maintainer pushes the tag first and then builds from it. `sources.md → Default source / Release mechanism` and the release-zip doc (`docs/agents/tingle-release-zip.md`) are updated to match.
- `sources/index/default.json` stays tracked; the build ships it through the `INCLUDES` allowlist (`sources/` joins it, with `sources/vendor/` and `sources/cache/` still excluded by the release guard).
- A dev checkout has no `sources/default.json`, so it follows the "missing default" edge case (a warning on stderr). This is accepted.
- The default source has no modules yet, so `sources/index/default.json` is committed as `{ "format": 1, "modules": [] }`. Building, hashing and uploading default-source module zips is deferred to the issue that adds the first default-source module. `sources.md → Release mechanism` notes this.

### Edge cases (additions to the spec table)
- `source add` when `sources/vendor/` cannot be created or written: exit 1. The temporary file is removed and nothing is left behind.
- `source remove <name>` when there is no cache file: succeeds silently.
- `source add|remove` take no install lock. They write only to `sources/vendor/` and `sources/cache/`, which `tingle update` never touches, and every write is an atomic rename.
- An argument with a `/`, `..` or control characters is rejected by the name pattern before it is used in any path.

### Backward compatibility
New subcommands and a new shipped file only. `sources.md → Backward compatibility` stands. A dev checkout or an old install with no `sources/default.json` follows the existing "missing default" edge case: a warning, and `tingle update` restores the file.

### Testing strategy
- Everything runs in the #421 shell harness (`run_tingle`, `call_fn`, `fake_command`, copied root). No new fixture owners.
- `source add|list|remove`: end-to-end through `run_tingle`, covering every row of the edge-case table and usage errors (status 2).
- Validation and ambiguity: table-driven `call_fn` tests on `install/sources.sh`.
- Completion: the `source` verb and its subverbs; no source names.
- Release and updater: `release_cli.sh build` ships `sources/default.json` with the tag URL and `sources/index/default.json`. `tingle update` replaces `sources/default.json` and keeps `sources/vendor/` (and a hand-placed `sources/cache/`).

### Performance & security
- Name pattern before any path use; URL validated (HTTPS, no userinfo) before it is written; values never `eval`ed; `jq --arg` for all interpolation.
- Index size checked (≤ 1 MiB) before `jq` parses it.
- The atomic write uses a temporary file in `sources/vendor/` itself, so the rename stays on the same filesystem.
- No network I/O in any `source` subcommand.

### Size
Not split. Once module-zip building is deferred, the release part is small, and the CLI, the library and their tests make one reviewable change.
