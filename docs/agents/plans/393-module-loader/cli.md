# Cli Plan: module: loader

Main plan: [plan.md](plan.md)

## Shared contracts

`cli` **produces** everything in the main plan's Shared contracts: the hub functions and arrays, the `commands` and `commands --status` verbs, the exact stderr texts, the help layout and the completion behaviour. Copy the function bodies from the spec code blocks ([loader.md](../../specs/module/loader.md), [README Naming / path rule / Map reading contract](../../specs/module/README.md#naming)) and keep them self-contained, because `install/module.sh` (#394) will hold byte-identical copies.

## Steps

- [01 — Reader and name/path checks](cli/01-reader-and-checks.md)
- [02 — Two registries and their loops](cli/02-registries-and-loops.md)
- [03 — `commands` verbs and help layout](cli/03-verbs-and-help.md)
- [04 — Completion asks the hub; `.gitignore`](cli/04-completion-and-gitignore.md)

## CI Checks
- `python/tests/shell/`: `make tests` and the bash 3.2 lane (from #421). The `shell` agent's tests exercise this code, so run them after step 04.

## Notes
- `bin/tingle` must stay bash 3.2 compatible: no associative arrays, and every expansion of a possibly empty array uses `${arr[@]+"${arr[@]}"}` (D2 under `set -u`).
- The spec says the exact spelling `${var//[[:cntrl:]]/?}` was **not** checked. Verify it on bash 3.2 (`/bin/bash` on this Mac) and bash 5.2, under `LANG=en_US.UTF-8` too. If it fails, replace it with an equivalent form and tell `product-owner` so the spec is updated.
- Update the header comments of `bin/tingle` and `completions/bash/tingle.sh` (AGENTS.md MUST).
