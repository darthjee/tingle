# Plan: module: open question — inter-module calls

Issue: [379-module-open-question-inter-module-calls.md](../../issues/379-module-open-question-inter-module-calls.md)

## Overview
A specs-only change under `docs/agents/specs/module/`. It records the #379 decision: modules may call other commands through `tingle <cmd>`, which is tolerated but not supported, and `tingle` is found on `PATH`, with an exported `TINGLE_BIN` deferred. It removes the four #379 open-question markers and moves the question to Resolved.

See [product-owner.md](product-owner.md) for the full plan.
