# Shell Plan: module: remove a module's Docker images

Main plan: [plan.md](plan.md)

## Shared contracts

Implement exactly what [plan.md](plan.md#shared-contracts) defines:

- the `images` key semantics (never checked at install; malformed → warn and
  ignore; `-` entries skipped; refs after `--`);
- the CLI surface, help lines and the usage error
  `--prune-images requires --replace`;
- the executor protocol with `<prune>` after `<force>`, and the
  `MODULE_PRUNE_IMAGES` request global;
- the message table, the exit-code additions and the selection algorithm
  (steps 1–4).

## Steps

- [01 — CLI parsing, help, completion and executor protocol](shell/01-cli-and-executor.md)
- [02 — Image pruning library in install/module.sh](shell/02-prune-library.md)
- [03 — Wire pruning into remove and install --replace](shell/03-wire-remove-and-replace.md)
- [04 — Tests](shell/04-tests.md)

## CI Checks

- `python/tests/shell/`: `make tests-main` (CI job: `tests`) and `make tests-bash32` (CI job: `tests-bash32`).
- `python/`: `ruff check .` (CI job: `lint`).

## Notes

- **Bash 3.2:** CI runs the suite under bash 3.2 too. Don't use associative
  arrays, `mapfile`/`readarray` or `${var,,}`. Keep ID → module lookups in
  parallel indexed arrays or newline-separated strings.
- **Timeout:** macOS has no `timeout(1)`. Run `docker info` in the background
  with a watchdog that kills it after 10 s, or reuse an existing portable
  helper if one exists in `install/` or `shell/`.
- `install/module.sh` runs with the caller's shell options unset (see
  `executor.sh`'s header). Check every status explicitly and don't add `set -e`.
- Don't add an `images` field to `MODULE_JSON_PROGRAM`: its fixed field count
  (8) belongs to the install checks, and `images` must never affect install.
  Read `images` with a separate jq call.
- `show` (#415) is not implemented yet. If it is merged when this issue is
  implemented, also print `declared images (module.json, set by the module
  author):` followed by one ref per line. Otherwise #415 picks it up from the
  spec.
