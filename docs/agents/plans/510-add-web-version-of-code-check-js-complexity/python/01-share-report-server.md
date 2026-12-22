# Share the report server

Move the loopback report server out of `python/code_check/rubycritic/report_server.py` into `python/code_check/docker_check/report_server.py`, parameterised: `ReportServer(port, error_class, entry_page)`, with the handler redirecting `/` to `entry_page` and `ReportServer` raising `error_class` for a busy or unbindable port. Keep every behaviour: binds `127.0.0.1` only (bound when created, before any Docker call), `Host` header check (`127.0.0.1`/`localhost`, DNS rebinding), no directory listings, nothing served outside the folder, no request logs, quiet on dropped connections, `close()` safe before `serve`. `LOOPBACK_HOST` moves to `docker_check/constants.py`. `code_check/rubycritic/report_server.py` becomes a thin binding (same public names, error class `RubycriticError`, entry page `Constants.ENTRY_PAGE`) so its imports and tests keep working.

## Files to Change
- `python/code_check/docker_check/report_server.py` — new, the shared server.
- `python/code_check/docker_check/constants.py` — add `LOOPBACK_HOST` (and the other shared constants of step 02).
- `python/code_check/rubycritic/report_server.py` — thin binding.
- `python/tests/code_check/docker_check/test_report_server.py` — new, the server tests moved from `rubycritic/test_report_server.py`, run against the shared module; keep a small binding test for rubycritic.
