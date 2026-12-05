# Plan: Reduce test files: rubycritic

Issue: [438-reduce-test-files-rubycritic.md](../../issues/438-reduce-test-files-rubycritic.md)

## Overview

Move the `rubycritic` executor tests onto the shared `tests/code_check/support/` package and the `tests/code_check/conftest.py` fixtures, mirroring what #436 (php) and #437 (js) shipped. Split `test_executor.py` (772 lines) and `test_executor_config.py` (405) into behaviour-axis modules of at most ~300 lines each. This is a test-only refactor owned entirely by the `python` agent.

See [python.md](python.md) for the full plan.
