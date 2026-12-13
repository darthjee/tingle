# Plan: module: list does not report a republished zip hash

Issue: [484-module-list-does-not-report-a-republished-zip-hash.md](../../issues/484-module-list-does-not-report-a-republished-zip-hash.md)

## Overview
Add the block finding **index changed for installed version** to the shared findings library `shell/module/report.sh`, so `tingle module list` and `tingle module show` both report a module whose origin source's local cached index lists the installed version with a `sha256` different from the recorded `zip_sha256`. `list` gains a read of the local catalog (`sources/cache/`), done lazily and only when a block has a source origin. It never fetches, refreshes, locks or writes. The agent docs and the user guide drop the "known gap, #484" wording and document the new finding.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

**Finding text** (block finding, printed as `! <text>` under the module's block in both `list` and `show`):

```text
index changed for installed version <version>: <source> lists sha256 <catalog sha256>
```

**Remedy** (printed as `→ <remedy>`):

```text
check with the source, then tingle module install --replace --force <name>
```

- `<version>` is the record's `version`, `<source>` is the record's `source` (the origin), `<catalog sha256>` is the `sha256` of the origin's cached index entry, and `<name>` is the module name. Every value goes through `module_sanitize`, like every other finding.
- Position: after the integrity record findings (missing/corrupt record) and before the compatibility findings (`requires newer tingle`, `invalid min_tingle_version`), so the findings table order in the docs is: ... `missing integrity record` / `corrupt integrity record`, **`index changed for installed version`**, `requires newer tingle`, `invalid min_tingle_version`.

**When it fires** (all must hold):
1. The integrity record is `ok`, its `source` is neither `path` nor `unknown`, and its `zip_sha256` is a non-empty string.
2. The source is configured and its cached index is valid (`catalog_read` lists it in `CATALOG_SPECS`).
3. `sources_resolve "<source>/<name>"` against that source's spec finds an entry whose `version` equals the record's `version` (a string comparison).
4. That entry's `sha256` differs from the record's `zip_sha256` (a byte comparison, no case folding).

It never fires for a different version in the catalog (an upgrade), for another source's entry, for a `path`/`unknown` origin, for a missing/corrupt record, when there is no cache, or when the origin source was removed.

**What `list` reads now**: `sources/default.json`, `sources/vendor/*.json` and `sources/cache/*.json`, through `catalog_read` and `sources_resolve` only, and only when at least one block has a source origin with a zip hash. It never calls `catalog_lookup` or `catalog_refresh`, and never runs `curl`. stderr may carry `catalog_read`'s existing warnings (a corrupt cached index, a missing/invalid `sources/default.json`, an ignored vendor source); the exit status stays 0.
