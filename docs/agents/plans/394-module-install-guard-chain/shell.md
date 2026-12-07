# Shell Plan: module: install guard chain

Main plan: [plan.md](plan.md)

## Shared contracts

- **What the tests rely on.** The tests call the public functions of `install/module.sh` and set the request globals after sourcing, both through `call_fn`. They rely on the lock interface of `install/lock.sh`, on `module_rehash`'s NUL-terminated records and 0/1/2 status, and on the integrity record schema. All of these are defined in [plan.md](plan.md#shared-contracts).
- **Byte-identical copies.** The comparison test extracts each copy with `support/hub.py` (`definition`) from `bin/tingle` and from `install/module.sh`.
- **Injected failures.** `install/module.sh` calls `mv`, `cp` and `rm` through `PATH`, so the new harness rules can make them fail, or send TERM to their parent, on matching arguments.
- **Results to hand over.** Give product-owner the `jq` matrix results: pass and skip counts per lane and `jq` version, plus native macOS, in the shape of `technical-checks.md` section L1.

## Steps

- [01 — Harness fixtures: non-root guarantee and mv/cp/rm rules](shell/01-harness-fixtures.md)
- [02 — Tests: interface, copies, lock and release zip](shell/02-interface-tests.md)
- [03 — Tests: check 0, snapshot and checks 1 to 10](shell/03-guard-tests.md)
- [04 — Tests: recovery, write procedure, integrity record, replacement and dry run](shell/04-write-tests.md)
- [05 — Run the jq matrix once](shell/05-jq-matrix.md)

## CI Checks
- `python/tests/shell/` (both lanes): `make tests` (CircleCI jobs run `tests-main` and `tests-bash32`)

## Notes
- Each bullet of `install-guard.md` *Tests* (including the #385, #390, #376 and #391 blocks) maps to one test or one parametrized case. Every refusal asserts its exact text and that nothing changed under the install root: compare a tree listing with hashes before and after.
- No test needs a `/dev/tty`.
- The Alpine lane runs bash 3.2 with busybox tools. Assert no GNU-only behaviour of `cp`, `find` or `stat` in the fixtures.
