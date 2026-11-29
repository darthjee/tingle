# Remove the shim package and its coverage entry
Delete the `tingle check_file_size` shim, which only prints a deprecation warning and forwards to `CheckFileSize`, together with the test folder that exists only to pin it. Drop the package from the coverage `source`, so coverage stops looking for a package that no longer exists.

## Files to Change
- `python/check_file_size/__init__.py` — delete.
- `python/check_file_size/main.py` — delete.
- `python/tests/check_file_size/__init__.py`, `python/tests/check_file_size/conftest.py`, `python/tests/check_file_size/test_main.py` — delete the whole folder (also remove any `__pycache__` left locally; it is not tracked).
- `python/pyproject.toml` — line 21: `source = ["check_file_size", "code_check", "common", "kube"]` → `source = ["code_check", "common", "kube"]`.
