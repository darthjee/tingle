# Web flow in the executor

Split `_execute` so that both modes share the analysis and the table, and only web mode adds the server and the temporary folder. The batch path keeps its order of calls, output and exit status.

Web mode, in this order:

1. Resolve the target, print the header and select the files, as today. An empty selection still exits `0` here.
2. Bind the report server, before any Docker call.
3. `preflight` and `ensure_image`, as today.
4. Create the temporary folder with `tempfile`, and run the container with it as `report_dir`.
5. `check_outcome` and parse the output, as today. If `html_report` is `None`, raise the old-image error before the table, like `_check_methods`.
6. Print the parse warnings and the table, as today.
7. If `html_report` is `False`, print the "nothing to serve" line and return `0`.
8. If `overview.html` is not in the folder, raise the "did not reach" error.
9. Print the `Web:` line and serve. Flush stdout first: the command then blocks, and buffered output would never appear when stdout is not a terminal.

A `KeyboardInterrupt` at any point after step 2 returns `0`, with no URL if serving had not started. The server is closed and the temporary folder deleted on every way out, including errors. A failure to delete must not hide the original error.

Update the module docstring (exit status, `--web` and `--port`, an example).

Tests, with Docker mocked: a fake `docker run` that writes `overview.html` into the mounted folder; the order of calls (a busy port means no Docker call); the `Web:` line only in web mode and only after the table; folder deleted after success, container failure, old image, missing report and interrupt; `Ctrl+C` during the run and while serving; the "nothing to serve" case; `--min-level` and `--top` still affect only the table; batch output unchanged.

## Files to Change

- `python/code_check/rubycritic/executor.py` — the web flow and the docstring.
- `python/tests/code_check/rubycritic/test_executor_web.py` — new.
- `python/tests/code_check/support/docker.py` — only if the fake needs a hook to write files during `run`.
