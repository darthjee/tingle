# Plan: Reduce test files: file_size + docker_check

Issue: [439-reduce-test-files-file-size-docker-check.md](../../issues/439-reduce-test-files-file-size-docker-check.md)

## Overview
Tests-only refactor. Split the four over-budget test modules under `python/tests/code_check/file_size/` and `docker_check/`
into behaviour-axis modules of at most ~300 lines each, and replace local scaffolding with the shared `support/` helpers
and `conftest.py` fixtures. No production code changes.

See [python.md](python.md) for the full plan.
