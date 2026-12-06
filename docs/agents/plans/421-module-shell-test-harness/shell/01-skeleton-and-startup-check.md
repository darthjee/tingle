# Package skeleton, repo-root guard and startup check
Create the `python/tests/shell/` package and the checks that run before any shell test.

- `python/tests/shell/__init__.py` (empty) and `python/tests/shell/support/__init__.py`. Helpers live in `tests/shell/support/`, which is importable as `tests.shell.support.*` because `pyproject.toml` has `pythonpath = ["."]`.
- `python/tests/shell/support/repo.py`: `repo_root() -> Path` reads `TINGLE_REPO_ROOT` only, with no fallback to `__file__`.
- `python/tests/shell/conftest.py`:
  - an **autouse, package-scoped** fixture that runs first. When `TINGLE_REPO_ROOT` is unset or not a directory, it calls `pytest.fail("TINGLE_REPO_ROOT is not set: the shell tests run only in the test images (make tests)", pytrace=False)`, so every shell test errors and no shell code runs. It must never raise at import time, which would abort the whole session, Python tests included.
  - a **session-scoped** startup-check fixture, autouse within the package. It checks that `bash`, `sh`, `jq`, `openssl`, `curl`, `zip` and `unzip` resolve on the system path (`shutil.which(name, path=SYSTEM_PATH)`), and parses `jq --version` (`jq-1.7.1`, `jq-1.6`) to require 1.6 or newer. A missing or too-old tool calls `pytest.fail` and never skips.
- `python/tests/shell/support/env.py`: `SYSTEM_PATH = "/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"`, the single constant for the image's system path.
- New `python/tests/conftest.py` with `pytest_report_header(config)`. It returns the first line of `bash --version`, run with `PATH=SYSTEM_PATH`, or `bash: not found`. The hook must live here and not in `tests/shell/conftest.py`: pytest only calls it from conftests loaded before collection, and a plain `pytest` (`testpaths = ["tests"]`) loads `tests/shell/conftest.py` too late. Keep it dependency-free and never failing, because it runs for the Python suite too.

## Files to Change
- `python/tests/conftest.py` — new; the `bash --version` report header.
- `python/tests/shell/__init__.py` — new.
- `python/tests/shell/conftest.py` — new; the repo-root guard and the startup check.
- `python/tests/shell/support/__init__.py`, `support/repo.py`, `support/env.py` — new.
