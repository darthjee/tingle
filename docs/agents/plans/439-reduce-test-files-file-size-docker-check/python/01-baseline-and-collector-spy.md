# Baseline and shared FileCollector spy

Before touching any test, record the baselines on the unchanged tree, from `python/`:

- `pytest --collect-only -q -p no:cacheprovider --no-cov tests/code_check/file_size tests/code_check/docker_check > /tmp/439-before.txt`
- `pytest tests/code_check --cov --cov-report=term > /tmp/439-cov-before.txt` (per-file coverage of `code_check/file_size/*` and `code_check/docker_check/*`)

Then add `spy_file_collector(monkeypatch) -> dict` to `support/fakes.py`. It wraps `FileCollector.__init__` and records the
`excludes` and `extensions` positional arguments and every keyword argument into one dict. It then calls the real `__init__`,
so collection still runs. It is a superset of the three local spies (`_spy_collector` in `file_size/test_executor_config.py`,
`_spy_excludes` and `_spy_collector_kwargs` in `file_size/test_executor.py`), so their `seen["excludes"]`, `seen["extensions"]`,
`seen["ignore"]`, `seen["gitignore"]` and similar lookups keep working. Signature to wrap: `spy_init(self, excludes, extensions, **kwargs)`.
Before relying on that, confirm the order of `FileCollector.__init__`'s positional parameters in `code_check/file_size/file_collector.py`.
Update the module docstring.

## Files to Change
- `python/tests/code_check/support/fakes.py` — add `spy_file_collector`; import `FileCollector` from `code_check.file_size.file_collector`
