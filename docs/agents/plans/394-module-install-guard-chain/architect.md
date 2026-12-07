# Architect Plan: module: install guard chain

Main plan: [plan.md](plan.md)

## Shared contracts

The architect produces `install/lock.sh` and `install/module.sh` exactly as described in [plan.md](plan.md#shared-contracts): the lock interface (`tingle_lock_take`, `tingle_lock_release`, the `tingle_lock_on_stale` hook), the public functions and request globals of `install/module.sh`, the byte-identical copies taken from `bin/tingle`, the `module_rehash` output, and the integrity record. `mv`, `cp` and `rm` are always called through `PATH`, so the harness rules can intercept them.

## Steps

- [01 — Extract the shared lock library](architect/01-shared-lock-library.md)
- [02 — Skeleton, copies and request globals of install/module.sh](architect/02-module-skeleton.md)
- [03 — Check 0, the snapshot and checks 1 to 10](architect/03-guard-checks.md)
- [04 — Recovery step, write procedure, rollback and integrity record](architect/04-write-procedure.md)
- [05 — Re-hash, drift guard and dry run; the install orchestrator](architect/05-replace-and-orchestrator.md)

## CI Checks
- `python/tests/shell/` (both lanes): `make tests` (CircleCI runs the same Make targets: `tests-main` on Debian with bash 5, `tests-bash32` on Alpine with bash 3.2)

## Notes
- Write for bash 3.2 throughout. Don't use associative arrays, `mapfile`, `${var,,}` or `declare -n`.
- `install/module.sh` sets no shell options and runs nothing when sourced, following the shape of `install/update.sh`. Its header `Functions:` list is the whole interface.
- Commit in the order of the steps, so each commit is reviewable on its own. The tests come from the shell agent, so keep each step's functions callable in isolation through `call_fn`.
