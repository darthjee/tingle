# Plan: module: loader

Issue: [393-module-loader.md](../../issues/393-module-loader.md)

## Overview
Rebuild how `bin/tingle` loads commands, following [`loader.md`](../../specs/module/loader.md) and the shared contracts in the [module README](../../specs/module/README.md). Core maps load first, then hand-placed vendor maps from `commands/vendor/`, all through one `jq` reader per map. The hub gains the hidden `commands` and `commands --status` verbs and a `Modules:` help section, and bash completion asks the hub for command names instead of loading maps itself. Shell tests in the #421 harness cover the spec's whole test list, plus the shared work the spec gives this sub-issue (fixtures, `.gitignore`, updater/release tests, docs).

**Blocked on #421** (the base shell test harness). Do not start until it is merged into `main`.

## Agents involved

- [cli](cli.md): `bin/tingle`, `completions/bash/tingle.sh`, `.gitignore`.
- [shell](shell.md): fixtures and tests under `python/tests/shell/`, plus the one-off `jq`/bash matrix run and the D3 check.
- [product-owner](product-owner.md): `docs/agents/folder-structure.md`, `docs/agents/architecture.md`, and the matrix/D3 results in `docs/agents/specs/module/technical-checks.md`.
- [guide](guide.md): `README.md` and `docs/guides/install.md`.

`completions/` and `.gitignore` are architect-owned root files. They go to `cli` because they are tightly coupled to the hub (completion calls `tingle commands`; `commands/vendor/` sits under the `commands/` tree `cli` owns). `README.md` goes to `guide` because the changes are end-user documentation. The new top-level `vendor/` folder (git-ignored, never committed) is owned by `architect`. Only its rules are touched here.

Order: `cli` first; `shell` once the hub exists; `product-owner` and `guide` can run in parallel with `shell`. The matrix results reach `product-owner` from `shell`.

## Shared contracts

All texts below are normative in the specs. Copy them exactly.

**Hub functions (in `bin/tingle`, byte-identical to the spec code blocks):** `module_name_is_valid`, `command_name_is_valid` (rejects `help`, `resolve`, `commands`), `command_path_is_safe <module> <path>`, `JQ_MAP_PROGRAM`, `read_command_map <file>`, `append_command <name> <path> <short> <long> [<module>]`, `register_core_map <file>`, `register_vendor_map <file>`. Parallel arrays: `command_names`, `command_paths`, `command_short_helps`, `command_long_helps`, `command_modules`; `skipped_modules`, `skipped_reasons`; scalar `core_count`. `install/module.sh` (#394) will later hold a byte-identical copy of the first five, so keep them self-contained.

**Hub verbs (internal, absent from `--help`):**
- `tingle commands` (sole argument): registered names, one per line, core then vendor. One empty line when none.
- `tingle commands --status` (exactly two arguments): stdout records only, exit 0:
  - `command<TAB><module><TAB><name><TAB><short_help>`, one per registered **vendor** command;
  - `skipped<TAB><module><TAB><reason>`, one per skipped vendor map (sanitized stem for an invalid file name).
- `tingle commands foo` and `tingle commands --status foo` fall through to command lookup.

**stderr texts:**
- `Warning: skipping command map '<file>': module name '<module>' is not valid.` (control characters in `<file>`/`<module>` shown as `?`)
- `Warning: skipping command map '<file>': <reason>.`, where `<reason>` is one of `not a valid command map`, `invalid or reserved command name '<name>'`, `redefines core command '<name>'`, `redefines module command '<name>'`, `unsafe path for '<name>'`, `declares no commands`.
- `Error: failed to parse '<file>' as JSON.` (core, exit 1), `Error: no command mapping files found in <commands dir>` (exit 1). Both unchanged.

**Help layout:** `Commands:` with the core entries; then, only when a vendor command is registered, one blank line, `Modules:` and the vendor entries (same `printf "  %-13s %s\n"` line format). The "command not found" error uses the same list. With no vendor map, output is byte-for-byte unchanged.

**Completion:** `completions/bash/tingle.sh` runs `"$tingle_folder/bin/tingle" commands 2>/dev/null` and feeds the result to `compgen`. A non-zero exit suggests nothing.

**Test harness (from #421):** `run_tingle(args, root=..., env=...)`, `call_fn(script, fn, *args)`, the copied-root fixture, `fake_command`, `write_map`. Use whatever names #421 actually ships. This issue adds the module-tree fixtures, the call-counting `jq` shim and `installed_root`.

## CI Checks
- `python/`: `make tests` (CircleCI `tests` job: `pytest` in `tingle_tests`, which includes `tests/shell/` on Debian bash 5).
- `python/tests/shell/`: the bash 3.2 lane service added by #421 (e.g. `docker-compose run --rm tingle_shell_tests_bash32`), running `pytest tests/shell --no-cov`.
- `python/`: `ruff check .` (CircleCI lint job).
