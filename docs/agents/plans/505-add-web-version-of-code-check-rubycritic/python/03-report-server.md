# Report server

New module `python/code_check/rubycritic/report_server.py`, built on `http.server` (`ThreadingHTTPServer` and `SimpleHTTPRequestHandler`), with three operations: bind, serve a folder, close.

- **Bind** `127.0.0.1:<port>` when the server is created, before the folder exists. `EADDRINUSE` raises the busy-port error; any other `OSError` (for example a privileged port) raises `RubycriticError` with the reason.
- **Serve** a given folder until interrupted.
- `/` redirects to `/overview.html`.
- Refuse directory listings. The handler's own path handling already keeps requests inside the folder; pin that with a test.
- Answer `403` when the `Host` header is not `127.0.0.1` or `localhost`, with or without a port, compared without regard to case. A missing header is refused too. Apply the check to every request, `HEAD` included, so overriding `send_head` is a good place for it.
- Print no request logs, and no traceback when a browser drops a connection.
- **Close** must be safe to call more than once, and before serving started.

Tests: use a real loopback socket on a free port, with the server in a thread: redirect, page and asset content, directory listing refused, a path outside the folder refused, foreign and missing `Host` refused, busy port, close before serving.

## Files to Change

- `python/code_check/rubycritic/report_server.py` — new.
- `python/tests/code_check/rubycritic/test_report_server.py` — new.
