# Baseline

#436 is merged, and what it delivered is recorded in the issue file. Before changing anything, skim `php_complexity/conftest.py` and the php `test_executor_*.py` modules: they are the template for every js module.

From `python/`, record the baseline into the scratch space (not the repo). There is no repo change in this step.

1. Run `python -m pytest --collect-only -q -o addopts=""`. Strip the path from each node ID, keep `Class::test[params]`, then sort.
2. Run `python -m pytest` and keep `coverage.xml`.

## Files to Change
- none (read-only)
