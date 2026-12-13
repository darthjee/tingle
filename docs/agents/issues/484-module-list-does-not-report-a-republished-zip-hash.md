# Issue: module: list does not report a republished zip hash

## Description
`tingle module list` does not report that the zip hash of an installed version changed in the index (a republished zip).

Found while folding the module specs into the agent docs (#398, parent #364).

The removed spec (`docs/agents/specs/module/`, deleted by #398, text in git history at `5b0b5d7^`):
- `module-list.md` (*Findings*, *Integrity findings*, *What it reads*) defines the finding "Index changed for an installed version".
- `catalog.md` (*Install by name* edge cases) and `README.md` (*Curation*) say `list` compares the recorded zip hash with the local catalog.

## Problem
- `shell/module/list.sh` (header, *What it reads*) never reads `sources/cache/`, so it cannot compare a module's recorded `zip_sha256` with the index.
- `shell/module/report.sh` has no such finding in `module_block_findings`; `zip_sha256` is only displayed.
- `shell/module/show.sh` reads the catalog and prints the installed `zip sha256` next to the catalog `sha256`, but never flags a difference.
- #398 documented the gap as known: `docs/agents/module.md` (*tingle module list*, ~L616; *Sources edge cases*, ~L1254) and the docstring of `python/tests/shell/test_module_list.py` say a republished zip "is not reported (known gap, #484)". The finding had been deferred to #401, which shipped without it.

A zip silently republished under the same version (a compromised or careless source) is therefore never surfaced to the user after `tingle module refresh`.

## Expected Behavior
`tingle module list` and `tingle module show` report a block finding **index changed for an installed version** when the module's origin source, in its local cached index, lists the installed version with a `sha256` different from the one recorded at install. The remedy asks the user to check with the source before reinstalling. Nothing is fetched, refreshed, locked or written, and the exit status stays 0.

### Rule
The finding is added to a module's block only when **all** of these hold:
1. The integrity record is valid, its `source` is a source name (not `path`, not `unknown`), and its `zip_sha256` is a string.
2. That source is still configured and has a valid cached index (`catalog_read` put it in `CATALOG_SPECS`).
3. `sources_resolve "<source>/<name>"` finds an entry whose `version` is equal (as a string) to the record's `version`.
4. The entry's `sha256` differs from the record's `zip_sha256`.

Text (subject to plan wording): `! index changed for installed version <version>: <source> now lists sha256 <catalog sha256>`
Remedy: `→ check with the source, then tingle module install --replace --force <name>`. The order matters: replacing the module installs the republished zip, so the user has to confirm with the source that the new zip is legitimate before replacing.

## Solution
### Decision
Implement the finding. A zip republished under the same version is the supply-chain signal the removed spec was written to catch. `list` already reads every integrity record, and reading the local cache adds no network access and no write. The "known gap" wording added by #398 is reverted.

### Scope boundaries
In scope:
- A new finding **index changed for an installed version**, computed in `shell/module/report.sh` (inside `module_block_findings`), so `list` and `show` print it with the same text and remedy. `show` already prints both hashes next to each other; the finding makes the difference explicit.
- `list` reads `sources/cache/*.json` through the existing `catalog_read` + `sources_resolve` (from `install/sources.sh`). It never calls `catalog_lookup` or `catalog_refresh`, and never runs `curl`, so it stays lock-free, offline and write-free.
- `show` reuses the catalog that `report.sh` already read instead of calling `catalog_read` a second time, so a corrupt-cache warning is printed only once.
- Docs: `docs/agents/module.md` (*tingle module list* paragraph at ~L616, the findings table at ~L628, the *Sources edge cases* row at ~L1254); `docs/guides/module.md` (*Findings* table); the headers of `list.sh` and `show.sh` (*What it reads*); the docstring of `python/tests/shell/test_module_list.py`.

Out of scope:
- `tingle module check` (it compares the files with the record, not the record with the index).
- Any automatic refresh, fetch or re-hash from `list`.
- Changing what `install` or `refresh` do. A warning at `tingle module refresh` time, when a refreshed index changes the hash of an installed version, is left out of this issue.

### Edge cases
| Case | Behaviour |
|---|---|
| No `sources/cache/` or no cache for the origin | no finding (nothing to compare) |
| Cache of the origin corrupt or not a regular file | no finding; `catalog_read`'s existing warning goes to stderr (once) and the exit status stays 0 |
| Origin source removed with `sources remove` | no finding (its cache is not read) |
| The catalog lists a different version (a new release) | no finding: that is an upgrade, not a republish |
| The same name offered by other sources | only the origin's entry is compared, never another source's |
| Origin `path` or `unknown`, or record missing/corrupt | no finding (the missing/corrupt record findings already cover the last two) |
| `zip_sha256` null or not a string | no finding |
| Stale cache (not refreshed) | compared as is; `list` never refreshes, and the finding reflects the last `refresh` |
| Hash case differs (`ABC…` vs `abc…`) | compare as is: `install` records the hash as computed and `sources_validate_index` enforces the format, so no normalisation is added |
| `refresh` running concurrently | safe: the cache is replaced with an atomic `mv`, so `list` reads either the old or the new file |
| Untrusted catalog strings | the version and sha256 are printed through `module_sanitize`, like every other finding |

### Alternative solutions
- **Accept the gap and document it as intended.** Rejected: it drops the only persistent signal of a republished zip, and the spec already asked for it.
- **Warn at `tingle module refresh` time** when an installed version's hash changes. Rejected as the main fix: it is a one-shot message that is lost after the refresh, while a `list` finding persists until the user acts. It is out of scope here.
- **Only in `show`.** Rejected: `list` is the command for an overview of every module's health, and every other integrity finding is already in both.

### Backward compatibility
Additive only: one possible new `!`/`→` pair in a module block. The exit status is unchanged (0 with findings), and the output is meant to be read by people, not parsed. The only new stderr output is `catalog_read`'s existing warning for a corrupt cache, which `show` already prints. This is accepted: `list` was silent on stderr on success, but a corrupt cached index is worth surfacing, and the exit status stays 0.

### Testing strategy
In `python/tests/shell/test_module_list.py` (and the `show` test file), add fixtures with a record from source `default` and a cached index that has:
- the same version and the same sha256 → no finding;
- the same version and a different sha256 → the finding and its remedy, in both `list` and `show`;
- a different version → no finding;
- no cache, a corrupt cache (warning on stderr, exit 0), or the source removed → no finding;
- a `path` origin with a matching cache entry → no finding;
- another source listing the same name with a different hash → no finding.

Replace the assertion "no `sources/cache/` read" with "no fetch, no write, no lock" (for example, `curl` absent from `PATH` and the root tree unchanged).

### Performance & security
- Cost: `catalog_read` validates each cached index once (one `jq` per source), then makes one `sources_resolve` `jq` call per module that has a source origin, in addition to the `jq` call per record that `list` already makes. This is negligible for a personal tool. If needed, it can later become a single `jq` per index.
- Security: read-only, no network, files never followed through a symlink (`catalog_read` already rejects a cache that is a symlink or not a regular file), and every printed string is sanitized. The remedy asks the user to verify with the source before running `--replace --force`, so tingle never suggests blindly accepting a republished zip.

## Benefits
- A republished zip, the supply-chain signal tingle's integrity record exists for, becomes visible in the everyday overview command instead of only by comparing hashes by hand in `show`.
- `list` and `show` share one finding through `report.sh`, keeping their texts identical.
- The docs and tests stop describing a known gap.
