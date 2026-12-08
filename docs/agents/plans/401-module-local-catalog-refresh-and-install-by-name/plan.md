# Plan: module: local catalog, refresh and install by name

Issue: [401-module-local-catalog-refresh-and-install-by-name.md](../../issues/401-module-local-catalog-refresh-and-install-by-name.md)

## Overview
Add `tingle module refresh [<source>]`, a per-source catalog cache under `sources/cache/`, and `tingle module install <name>|<source>/<name>`. Install by name runs a fetch step (download, `sha256` check, zip entry check, unpack, zip root rule) and then hands the chosen tree to the existing guard chain, exactly as `--path` does. The normative text is `docs/agents/specs/module/catalog.md`. The sources layer (#467) must be merged first: it provides `sources/default.json`, the source file reader, the index validation and the ambiguous-name resolution, and this plan reuses all of them.

## Agents involved

- [shell](shell.md)
- [guide](guide.md)

## Shared contracts

The guide documents what the shell work ships, so the user-facing surface below is the contract between them. Exact message texts come from `catalog.md`; where the spec does not fix a text, `shell` chooses it, and `guide` copies it from the code and tests after `shell` is done.

- **Usage**
  - `tingle module refresh [<source>]`: fetches every source's index, or only `<source>`'s.
  - `tingle module install [--check] [--replace [--force]] <name>`
  - `tingle module install [--check] [--replace [--force]] <source>/<name>`
  - `tingle module install [--check] [--replace [--force]] --path <dir>`: unchanged.
- **Refused arguments**
  - A URL argument (`https://`, `http://`, `git@`, any `<scheme>://`) is refused with a message pointing to sources.
  - An argument holding `@` is refused with "pinning is not supported yet".
- **Exit status of `refresh`**
  - 0 when every source refreshed.
  - 1 when any source failed. The successful sources are still updated, and failed ones keep their previous copy.
  - 2 on a usage error.
- **Cache files**
  - Path: `sources/cache/<source>.json`.
  - Content: the fetched index, plus `fetched_at` and `url`.
  - Git-ignored (`/sources/cache/`), and never touched by `tingle update`.
- **Install by name behaviour**
  - With no catalog at all, it refreshes once automatically.
  - Otherwise it never reaches the network to refresh.
  - `--check` never refreshes; with no catalog it suggests `tingle module refresh`.
  - It records the origin (`default` or `<source name>`), `version` and `zip_sha256` in `.tingle-integrity.json`.
  - It prints no trust notice.
- **Completion**: `refresh` joins the subcommand list. Source names are not completed (deferred by `sources.md`).
