# Flags and option rules

- Add `--web` (`action="store_true"`) and `--port` (`type=int`, `default=None`) to `FLAGS`, right after `--image`; `--no-config` must stay last. Suggested help texts: "Serve RubyCritic's HTML report on 127.0.0.1 until Ctrl+C" and "Port for --web (default: 8080)". Completion reads `FLAGS`, so it needs no code change.
- Add the default port, the loopback host, the container report path (`/report`), the HTML argument (`--html`) and the entry page (`overview.html`) to `Constants`.
- Override `_merge` in `CheckRubycritic`, because only there are the command-line and config values still separate:
  - reject `--fail-on` from the command line together with `--web`;
  - set `fail_on` to `None` in web mode, so a config value is ignored;
  - carry `web` and `port` from the command line only. Do not add them to `SINGLE_DEFAULTS`, whose values also come from the config.
- Override `_validate` to reject `--port` without `--web`, then a port outside `1..65535`, then apply the default port. Call the base method for the existing rules.
- `web` and `port` stay out of the config `SCHEMA`, so they are already rejected as unknown keys. Add a test that pins this.

Tests: flag order, defaults and help texts; each rejection message with exit `1` and no Docker call; `fail_on` in the config is ignored with `--web` and still gates a batch run; the existing merge and completion tests, updated for the new options.

## Files to Change

- `python/code_check/rubycritic/flags.py` — the two flags.
- `python/code_check/rubycritic/constants.py` — web-mode constants.
- `python/code_check/rubycritic/executor.py` — `_merge` and `_validate` overrides.
- `python/tests/code_check/rubycritic/test_flags.py`, `test_config.py`, `test_executor_merge.py`, `test_executor_errors.py`, `test_executor_gate.py` — coverage.
- `python/tests/code_check/test_completion.py`, `python/tests/code_check/test_completion_subcommands.py` — only if they list the rubycritic flags.
