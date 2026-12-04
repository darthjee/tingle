# Baseline and #436 check

Confirm that #436 is merged and record what it delivered. Then capture the baseline that step 07 compares against.

1. Check that `python/tests/code_check/support.py` exists and contains the helpers #436 promised. Check that `conftest.py` holds the `docker`, `no_docker`, `fake_git` and `selection_spy` fixtures. Read the php successor modules to see:
   - which config modules php was split into, and how its `--no-config`, missing-section and image/VERSION banners were mapped;
   - how the default `FIXTURE_OUTPUT` reaches php's `docker` fixture;
   - whether `EchoDocker`, `no_git_env`, `_touch` and `_git` were shared or kept local.
2. From `python/`, record the baseline into the scratch space (not the repo). There is no repo change in this step.
   1. Run `python -m pytest --collect-only -q -o addopts=""`. Strip the path from each node ID, keep `Class::test[params]`, then sort.
   2. Run `python -m pytest` and keep `coverage.xml`.

## Files to Change
- none (read-only)
