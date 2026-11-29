# Plan: module: refine the specs in docs/agents/specs/module/

Issue: [368-module-refine-the-specs-in-docs-agents-specs-module.md](../../issues/368-module-refine-the-specs-in-docs-agents-specs-module.md)

## Overview
A specs-only refinement of `docs/agents/specs/module/`, in one PR and three ordered steps. First, spawn the eight grouped open-question issues and link every `(no issue yet)` marker to them. Second, reproduce the draft's technical claims (`jq` versions, sort and glob order, process count, bash 3.2 primitives) and record the results, which settles the minimum `jq` version. Third, spawn the five implementation sub-issues and the cleanup sub-issue of #364, with their owners and "Depends on" lists. No code is committed.

## Agents involved

- [product-owner](product-owner.md): owns `docs/agents/specs/module/`, spawns every GitHub issue, and records the results.
- [shell](shell.md): runs the technical checks, which are about bash and `jq`, and hands the results to `product-owner`.

## Shared contracts

**Check results handed from `shell` to `product-owner`.** One markdown block per check, written to a scratch file outside the repo (for example `$TMPDIR/tingle-368-checks.md`), with:

- A header line: check id (`R` reader matrix, `S` sort/glob, `P` process count, `B` bash primitives, `D1`/`D2`/`D3`/`D5`/`D20` re-runs) and title.
- An environment line: platform (`macOS <ver> arm64` or `debian:bookworm amd64`), bash version, `jq` version(s), and locale(s).
- The exact commands, in a fenced `bash` block, so the run can be repeated by hand.
- A table: `| Case | Version / locale | Expected (per spec) | Observed | Pass |`. "Expected" quotes the spec's normative text. "Observed" is the literal output, with NUL shown as `\0`.
- A verdict line: `PASS`, or `DEVIATION: <one sentence>`. A `DEVIATION` becomes a new row in "Deviations from #364" (numbered from 22), or an adaptation of the map reading program.

Plus one summary line: `MIN_JQ=<version>`, the oldest version for which every `R` case passes. If `jq` 1.6 fails, `MIN_JQ=adapt` and a proposed program change that `shell` has verified on 1.6, 1.7.1 and 1.8.1.

**Group issue names** used by both agents and by the "Depends on" table: *Install source and the meaning of "installed"*, *Write-procedure robustness*, *`install/module.sh` interface*, *Map reading edge cases*, *CLI surface details*, *`list`/`remove` consistency*, *Metadata*, *Release guard*.

## Order

1. `product-owner` step 01 (spawn the grouped issues). Independent, so it can run in parallel with `shell`.
2. `shell` runs every check and writes the results file.
3. `product-owner` step 02 (record the results), then step 03 (the implementation split).
