# Plan: Reduce test files: non-executor code_check modules

Issue: [441-reduce-test-files-non-executor-code-check-modules.md](../../issues/441-reduce-test-files-non-executor-code-check-modules.md)

## Overview

Bring the nine non-executor test modules under `python/tests/code_check/` that exceed 300 lines down to at most 300 lines each. First, move the duplicated `FakeTTY` / `target` / `_out` reporter scaffolding into the shared `tests/code_check/support/` package and `conftest.py`. Then split each module along its existing `# --- … ---` banners. All work is under `python/tests/`.

See [python.md](python.md) for the full plan.
