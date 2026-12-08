# Issue: module: local catalog, refresh and install by name

## Description
Implement the local module catalog, `tingle module refresh` and install by name (parent #364), as decided in #369.

Normative text: [`docs/agents/specs/module/catalog.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/catalog.md). The shared contracts are in [`README.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md), and the source and index formats are in [`sources.md`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/sources.md).

### Depends on
- #395 (`tingle module install`): closed.
- #400 (sources list and index format): closed, but **spec only**. The sources implementation is #467, a separate sub-issue of #364. #401 depends on #467, as the [merge order](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/README.md#merge-order) requires.
- #421 (shell test harness, the implementation of #382): closed.

## Expected Behavior
- `tingle module refresh [<source>]`: fetches every source's index, or one source's, one after another, and validates each with the index validation routine that the sources implementation ships (reused here, not rewritten).
- The catalog cache under `sources/cache/<source>.json`, and reading it (see `catalog.md → Catalog`).
- Install by name: `tingle module install [--check] [--replace [--force]] <name>|<source>/<name>`, including:
  - ambiguous-name resolution, reusing the sources implementation's routine;
  - refusing direct URLs;
  - refusing `@version` ("pinning is not supported yet").
- The fetch step that runs before the guard chain (`catalog.md → Fetch step contract`), including:
  - the zip root rule;
  - the origin and trust notice;
  - timeouts;
  - the `--proto =https --proto-redir =https` curl flags.
- The tests listed in [`catalog.md#tests`](https://github.com/darthjee/tingle/blob/main/docs/agents/specs/module/catalog.md#tests).

## Solution
### Scope boundaries
In scope:
- `refresh` and its `--help`, usage errors and shell completion in `shell/module/` (`main.sh`, `completion.sh`).
- The catalog cache, install by name and the fetch step.
- `.gitignore` entry `/sources/cache/`, and the updater/release tests showing that `sources/cache/` survives `tingle update`.
- The test fixtures this feature owns (per the README "Shared work" table): the local TLS server, the zip builder and the fake `curl`'s behaviour.
- Extending `docs/guides/module.md` with `refresh` and install by name.

Out of scope:
- `sources/default.json`, `tingle module source list|add|remove`, the source file and index validation, and ambiguous-name resolution. These belong to #467.
- The shared `sources/` work, which moves to #467 because it creates `sources/` first (the "first sub-issue that needs it" rule):
  - `AGENTS.md` and `.claude/agents/shell.md`: `sources/` as an allowed non-code folder in the `shell` scope;
  - `docs/agents/folder-structure.md`: `sources/`;
  - `.gitignore` `/sources/vendor/`.

  This replaces the earlier "add `sources/` to `AGENTS.md`" item of this issue. #467 updates the README "Shared work" table rows to match.
- Everything under `catalog.md → Deferred` / `Future work`: `search`, `list` flagging updates, pinning, private sources and signing (#372).

### Alternative solutions
The spec's choice stands: apt-like sources with a local catalog (`catalog.md → Alternatives`). Local paths stay supported through `--path`. Direct URLs passed to `install` were rejected because they offer no discovery. Folding the sources implementation into this issue was also considered and rejected: the spec's merge order keeps them as two reviewable PRs, and the catalog only consumes the sources implementation's validation and resolution routines.

### Edge cases
Normative list in `catalog.md → Edge cases` (refresh, install by name) and the `Install argument` rules. Nothing new is added here. In particular:
- an install with an existing catalog never triggers a refresh;
- an already-installed name fails before any download.

### Backward compatibility
- `install --path <dir>` is unchanged and still works with no configured source.
- A bare `install <name>` now works, where #395 refused it with "install by name is not supported yet" (`shell/module/main.sh`). The test asserting that refusal (`python/tests/shell/test_module_cli.py`) is replaced by the install-by-name tests. No existing usage changes.
- On disk, a module installed by name looks the same as one installed with `--path`: only the integrity record's `source`, `version` and `zip_sha256` differ, so there is no migration. Downgrading prunes `sources/default.json` and leaves `sources/cache/` and installed modules untouched.

### Testing strategy
As specified in `catalog.md → Tests`, run in the #421 shell harness:
- no network and no test hook in tingle's code;
- a fake `curl` (`fake_command`, replace mode) serving fixtures, with a call log;
- a few real-TLS tests against a local self-signed HTTPS server on `127.0.0.1:0`;
- fixtures generated at run time.

The index validation tests themselves live with #467. This issue tests only how `refresh` uses that validation.

### Performance & security considerations
Already settled by the spec: `catalog.md → Trust and hardening`, `Timeouts` and `Performance` (HTTPS-only with no `file://` escape hatch, a `sha256` check of the zip before the guard chain, size caps, sequential fetches). Nothing new is added here.

Responsible agent: `shell`, with `guide` for `docs/guides/module.md`. The `cli` agent has no part: `tingle module` is already registered in `commands/shell.json`, and its subcommand dispatch, `--help` and completion live in `shell/module/`.

## Benefits
Modules can be discovered and installed by name from configured sources, instead of only from a local directory with `--path`. Install by name keeps HTTPS-only fetching and a `sha256` check of the zip before the existing guard chain.
