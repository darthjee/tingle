# Plan: Reduce test files: shared code_check helpers + php_complexity

Issue: [436-reduce-test-files-shared-code-check-helpers-php-complexity.md](../../issues/436-reduce-test-files-shared-code-check-helpers-php-complexity.md)

## Overview
Test-only refactor in three tiers: a check-agnostic `python/tests/code_check/support/` package (plain helpers), generic non-autouse fixtures in `python/tests/code_check/conftest.py`, and check-bound provider fixtures in a new `python/tests/code_check/php_complexity/conftest.py`. The three oversized `php_complexity` executor test modules are then split into seven modules built on that scaffolding. No production code changes.

See [python.md](python.md) for the full plan.
