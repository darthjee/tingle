"""report_server.py — Serve a check's HTML report on the loopback interface.

`ReportServer` binds `127.0.0.1:<port>` as soon as it is created (before the
report exists, so a busy port fails early), serves a folder with `serve`
until interrupted and releases the port with `close`. A failed bind raises
the `error_class` given, with the user-facing message.

`/` redirects to the entry page given, directory listings are refused and
nothing outside the folder is served. A request whose `Host` header is not
`127.0.0.1` or `localhost` gets `403`: the report holds source code, and this
stops another website from reading it through DNS rebinding. Request logs are
not printed.

Dependencies: standard library only.
"""

from __future__ import annotations

import errno
import sys
from functools import partial
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit

from code_check.docker_check.constants import Constants
from code_check.docker_check.errors import DockerCheckError

# Host names a request may carry in its `Host` header.
ALLOWED_HOSTS = (Constants.LOOPBACK_HOST, "localhost")


def allowed_host(header: str | None) -> bool:
    """Return True for a `Host` header naming the loopback, with or without a port."""
    if header is None:
        return False
    host = header.strip().lower()
    name, colon, port = host.rpartition(":")
    if colon and port.isdigit():
        host = name
    return host in ALLOWED_HOSTS


class ReportHandler(SimpleHTTPRequestHandler):
    """Serve the report files to loopback requests only, silently."""

    def parse_request(self) -> bool:
        """Parse the request, refusing a foreign or missing `Host` for every method."""
        if not super().parse_request():
            return False
        if not allowed_host(self.headers.get("Host")):
            self.send_error(HTTPStatus.FORBIDDEN)
            return False
        return True

    def send_head(self):
        """Redirect `/` to the entry page; otherwise answer as the base handler does."""
        if urlsplit(self.path).path != "/":
            return super().send_head()
        self.send_response(HTTPStatus.FOUND)
        self.send_header("Location", f"/{self.server.entry_page}")
        self.send_header("Content-Length", "0")
        self.end_headers()
        return None

    def list_directory(self, path):
        """Refuse directory listings."""
        self.send_error(HTTPStatus.NOT_FOUND)

    def log_message(self, format, *args):
        """Print no request (or error) log."""


class _Server(ThreadingHTTPServer):
    """A threading HTTP server that stays quiet when a browser drops a connection."""

    def handle_error(self, request, client_address):
        """Ignore dropped connections; report any other failure as the base class does."""
        if not isinstance(sys.exc_info()[1], ConnectionError):
            super().handle_error(request, client_address)


class ReportServer:
    """The report's HTTP server: bound when created, then serving one folder."""

    def __init__(self, port: int, error_class: type[DockerCheckError], entry_page: str):
        """Bind `127.0.0.1:<port>`; raise `error_class` when it cannot be bound.

        `/` redirects to `entry_page`, a file name inside the served folder.
        """
        host = Constants.LOOPBACK_HOST
        try:
            self._httpd = _Server((host, port), ReportHandler)
        except OSError as exc:
            if exc.errno == errno.EADDRINUSE:
                raise error_class(
                    f"port {port} is already in use on {host}; pick another with --port"
                ) from exc
            raise error_class(
                f"cannot serve the report on {host}:{port}: {exc.strerror or exc}"
            ) from exc
        self._httpd.entry_page = entry_page
        self._serving = False

    @property
    def url(self) -> str:
        """Return the URL the report is served at."""
        host, port = self._httpd.server_address[:2]
        return f"http://{host}:{port}/"

    def serve(self, folder: Path) -> None:
        """Serve `folder`, blocking until interrupted or closed from another thread."""
        self._httpd.RequestHandlerClass = partial(ReportHandler, directory=str(folder))
        self._serving = True
        try:
            self._httpd.serve_forever()
        finally:
            self._serving = False

    def close(self) -> None:
        """Stop serving and release the port; safe to repeat and before `serve`."""
        # `shutdown` waits for `serve_forever`, so it would hang when none is running.
        if self._serving:
            self._httpd.shutdown()
        self._httpd.server_close()
