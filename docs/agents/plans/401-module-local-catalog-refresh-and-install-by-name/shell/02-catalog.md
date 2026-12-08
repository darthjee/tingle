# Catalog: refresh, cache storage and reading

Create `install/catalog.sh`, a sourced library beside `install/module.sh` that follows its conventions: `set -euo pipefail`-safe, bash 3.2, a header comment documenting its interface. It provides three functions.

**`catalog_refresh <root> [<source>]`**
- Reads the source list through #467's reader: `sources/default.json`, then `sources/vendor/*.json`, in #467's order. An unknown `<source>` is refused with exit 1.
- Fetches the sources one after another with `curl -q -fsSL --proto =https --proto-redir =https --connect-timeout 10 --max-time 30 --max-filesize 1048576 -o <tmp> <url>`, then checks the size again after the download.
- Validates each index with #467's routine, all or nothing. A rejected index keeps the previous cache file.
- Writes `sources/cache/<source>.json` atomically: a temporary file in `sources/cache/`, a `jq` check, then `mv`. The file holds the index plus `fetched_at` (UTC ISO-8601) and `url`, and stores `sha256` in lowercase. `sources/cache/` is created on demand.
- Before writing, removes leftover temporary files from an interrupted refresh, and deletes cache files that have no matching source file. That deletion only happens on a full refresh, not on a single-source one.
- Reports each failed source on stderr, keeps going, and exits 1 if any source failed.

**`catalog_read <root>`**
- Merges the cache files of the sources that still exist.
- Ignores a cache file with no source file.
- Ignores a corrupt or unreadable cache file, with a warning suggesting `tingle module refresh`. A corrupt file does not count as "no catalog".
- Distinguishes "no catalog" (no readable or corrupt cache file at all) from "a catalog exists".

**`catalog_lookup <root> <source-or-empty> <name> <check>`**
- With no catalog:
  - with `--check`, refuses, suggesting `refresh`, without any network access;
  - otherwise, refreshes once first, goes ahead if the name is found even when the refresh partly failed, and refuses with the network error if the refresh failed entirely, writing no empty cache file.
- Resolves the name through #467's ambiguity routine: refused when not found (suggesting `refresh`), refused when ambiguous (listing every candidate), and narrowed by `<source>/`.
- Returns the source, version, URL and `sha256`.

## Files to Change
- `install/catalog.sh`: new; refresh, cache storage, catalog reading and lookup.
- Whatever shared file #467 created for the index validation and resolution: extract it there only if #467 left the code inline.
