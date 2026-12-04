# Plan: Reduce test files: js_complexity

Issue: [437-reduce-test-files-js-complexity.md](../../issues/437-reduce-test-files-js-complexity.md)

## Overview

This is a pure test refactor of `python/tests/code_check/js_complexity/`. The four executor test modules move onto the shared `code_check` scaffolding from #436 (the `support/` package and the provider-fixture conftest), and the three oversized ones are re-split into the module layout php uses after #436, so that no module goes over ~300 lines. The collected test names, production coverage and ruff result must not change. The work is entirely in the `python` agent's scope.

See [python.md](python.md) for the full plan.
