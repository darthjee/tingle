# Folder Structure

## Project Root

| Directory / File | Description |
|-----------------|-------------|
| `bin/`          | Callable entry points meant to be on `PATH`; each thin wrapper dispatches into the matching script under `shell/`, `python/`, or `node/`. |
| `scripts/`      | CI/release tooling scripts (not user-facing commands — see `bin/` for those). Holds `scripts/release_image.sh`, the Docker image build/publish/description script for `darthjee/tingle` and, with the `rubycritic`, `js_complexity` and `php_complexity` selectors, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity` and `darthjee/tingle_php_complexity` — see [tingle-linux-image.md](tingle-linux-image.md), [tingle-rubycritic-image.md](tingle-rubycritic-image.md), [tingle-js-complexity-image.md](tingle-js-complexity-image.md) and [tingle-php-complexity-image.md](tingle-php-complexity-image.md) — and `scripts/release_cli.sh`, the `tingle` release-zip build/sign/publish script, run locally by the maintainer since the signing key never reaches CI — see [tingle-release-zip.md](tingle-release-zip.md). |
| `dist/`         | Git-ignored build-output directory for `scripts/release_cli.sh` (`tingle-<tag>.zip`, the `.sha256` sidecar and, after `release_cli.sh sign`, the `.sig` signature). Not committed, not packaged into the release zip. |
| `docker/`       | Docker images for `tingle code_check` checks, one sub-folder per image (`docker/rubycritic/` builds `tingle_rubycritic`, see [tingle-rubycritic-image.md](tingle-rubycritic-image.md); `docker/js_complexity/` builds `tingle_js_complexity`, see [tingle-js-complexity-image.md](tingle-js-complexity-image.md); `docker/php_complexity/` builds `tingle_php_complexity`, see [tingle-php-complexity-image.md](tingle-php-complexity-image.md)). Owned by the `shell` agent. |
| `commands/`     | The core command registry: one JSON command map per language (`node.json`, `python.json`, `shell.json`), shipped in the release. Each key is a command name and each value holds its `path`, `short_help` and `long_help`. `bin/tingle` loads these maps first. Owned by the `cli` agent. See [architecture.md](architecture.md#command-registries). |
| `commands/vendor/` | Git-ignored, never committed. The vendor (module) registry: one command map per module, `commands/vendor/<module>.json`, with the same format as a core map. `bin/tingle` loads these maps after the core maps. Every vendor `path` must point inside `vendor/<module>/`. |
| `vendor/`       | Git-ignored, never committed. Module code: one tree per module, `vendor/<module>/`, holding the files its command map points at. Owned by `architect`. |
| `shell/`        | Bash/Shell utility scripts. |
| `python/`       | Python utility scripts. |
| `node/`         | Node.js utility scripts. |
| `completions/`  | Holds the bash completion scripts for `tingle`: `completions/tingle.bash` (central hub, sourced from `~/.bashrc` by `tingle install`), `completions/bash/tingle.sh` (level-one: command names, taken from `bin/tingle commands`), and `completions/bash/commands.sh` (level-two: command-specific args, delegating to a command's `completion.<ext>` via `tingle resolve <cmd>`, or falling back to native file/folder completion — also used when a handler prints exactly the sentinel `__tingle_files__`). |
| `docs/agents/`  | Agent-facing documentation only (architecture, flow, plans, issues, and the specs index `specs.md` with temporary feature specs under `specs/`); not end-user guides. |
| `docs/guides/`  | End-user guides, one per `tingle` command, indexed by `docs/guides/README.md`. Owned by the `guide` agent. |
| `examples/`     | End-user walkthrough text files, one folder per `tingle` command (`examples/<command>/<name>.txt`), shipped in the release zip (`INCLUDES`) and printed by tingle commands at runtime, resolved from the install root. First file: `examples/kube/end_to_end.txt`, printed by `tingle kube example`. Owned by the `examples` agent. |
| `.github/`      | GitHub templates (PR and commit message templates, Copilot instructions). |
| `README.md`     | Project overview, name origin, and usage instructions. |
| `LICENSE`       | MIT license. |
