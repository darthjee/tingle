# Add --web and --port options

Add `--web` (store_true) and `--port` (int, default `None`; help names the default 8080) to `python/code_check/js_complexity/flags.py`, after `--fail-on`, with help text like rubycritic's. Validation, mirroring rubycritic's executor: `--fail-on` with `--web` is an error (`--fail-on cannot be used with --web`), a config `fail_on` is dropped in web mode, `--port` needs `--web` (`--port needs --web`), `--port` must be an integer from 1 to 65535, the default port (8080) is applied in web mode; neither has a config key (`js_complexity/config.py` unchanged). Prefer moving the `_merge`/`_validate` web logic that rubycritic's executor has into `DockerCheck` (`docker_check/executor.py`), enabled by a class attribute, over copying it; rubycritic's behaviour and messages must not change. Add `DEFAULT_PORT`, `ENTRY_PAGE = "index.html"` and the jscpd report file name to `js_complexity/constants.py`. Shell completion is derived from `FLAGS`, so it needs no hand edit; extend the completion tests.

## Files to Change
- `python/code_check/js_complexity/flags.py`, `python/code_check/js_complexity/constants.py` — new flags and constants.
- `python/code_check/docker_check/executor.py`, `python/code_check/rubycritic/executor.py`, `python/code_check/js_complexity/executor.py` — shared web option handling, wired in both checks.
- `python/tests/code_check/js_complexity/test_flags.py`, `python/tests/code_check/js_complexity/test_config.py`, `python/tests/code_check/test_completion_subcommands.py` — new flag, validation and completion cases.
