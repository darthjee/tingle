# Plan: module: open question — module dependency declaration

Issue: [374-module-open-question-module-dependency-declaration.md](../../issues/374-module-open-question-module-dependency-declaration.md)

## Overview
This issue changes only the specs. It records the answer to the dependency-declaration open question in `docs/agents/specs/module/`:
- tingle neither resolves nor checks a module's runtime dependencies.
- A module declaring its dependencies is explicitly deferred.
- Each module's entry point fails on its own, following a preflight convention for module authors.

The work is documentation under `docs/agents/`, which `product-owner` owns.

See [product-owner.md](product-owner.md) for the full plan.
