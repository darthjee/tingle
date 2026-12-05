# Plan: Reduce test files: kube

Issue: [440-reduce-test-files-kube.md](../../issues/440-reduce-test-files-kube.md)

## Overview

Pure test refactor of `python/tests/kube`: extract shared helpers into `support.py`, replace stacked `@patch` decorators with `pods_patches` / `shell_patches` fixtures in `conftest.py`, split `test_executor_list_pods.py` and `test_executor_shell.py` below ~300 lines, and dedupe helpers in the sibling modules. Owned entirely by the `python` agent.

See [python.md](python.md) for the full plan.
