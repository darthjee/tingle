# Capture baseline

Before touching anything, on the issue branch (same tree as `main`), record:

- `cd python && pytest --collect-only -q tests/kube | grep '::' | sed 's#.*::##' | sort > /tmp/kube-tests-before.txt` (test function names only, since module paths change).
- `cd python && pytest --cov --cov-report=xml:/tmp/coverage-before.xml` — per-file line rate for `kube/*`.

Keep these outside the repo; they are only used in step 06.

## Files to Change

- none
