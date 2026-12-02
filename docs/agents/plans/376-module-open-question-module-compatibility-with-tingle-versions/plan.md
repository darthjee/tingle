# Plan: module: open question — module compatibility with tingle versions

Issue: [376-module-open-question-module-compatibility-with-tingle-versions.md](../../issues/376-module-open-question-module-compatibility-with-tingle-versions.md)

## Overview
This issue changes only the specs. It records the answer to the compatibility open question in `docs/agents/specs/module/`:
- A module may declare an optional `min_tingle_version` (`X.Y.Z`, a minimum only) in `module.json`.
- The install guard chain refuses an install when tingle is older than that minimum.
- The loader never reads the key.
- `list` reports a module that needs a newer tingle, and `show` displays the declared minimum.

The code is implemented by #424. The work here is documentation under `docs/agents/`, which `product-owner` owns.

See [product-owner.md](product-owner.md) for the full plan.
