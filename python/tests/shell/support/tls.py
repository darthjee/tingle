"""A local HTTPS server for the few real-TLS tests of the catalog (#401).

- ``make_certificate(folder)`` generates a self-signed certificate and key for
  ``127.0.0.1`` with ``openssl`` (both lanes ship it); they are generated per
  session and never committed.
- ``TlsServer`` binds ``127.0.0.1`` on port 0, in a thread, and serves
  ``routes``: a path maps to ``bytes`` (200) or to ``Redirect(location)``
  (302). Every request path is logged in ``requests``.

The tests trust the certificate through ``CURL_CA_BUNDLE`` and remove the
``curl`` guard, so the real ``curl`` runs with tingle's options: HTTPS only,
redirects included (``--proto-redir =https``).
"""

from __future__ import annotations

import http.server
import ssl
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import Self

from tests.shell.support.env import SYSTEM_PATH


@dataclass(frozen=True)
class Redirect:
    """A 302 response to ``location``."""

    location: str


@dataclass(frozen=True)
class Certificate:
    cert: Path
    key: Path


def make_certificate(folder: Path) -> Certificate:
    """Generate a self-signed certificate for ``127.0.0.1`` (and its key) in ``folder``."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    cert, key = folder / "cert.pem", folder / "key.pem"
    config = folder / "openssl.cnf"
    config.write_text(
        "[req]\n"
        "distinguished_name = dn\n"
        "x509_extensions = ext\n"
        "prompt = no\n"
        "[dn]\n"
        "CN = 127.0.0.1\n"
        "[ext]\n"
        "subjectAltName = IP:127.0.0.1\n"
        "basicConstraints = critical,CA:TRUE\n"
        "keyUsage = digitalSignature,keyEncipherment,keyCertSign\n"
        "extendedKeyUsage = serverAuth\n"
    )
    subprocess.run(
        [
            "openssl",
            "req",
            "-x509",
            "-newkey",
            "rsa:2048",
            "-nodes",
            "-days",
            "1",
            "-config",
            str(config),
            "-keyout",
            str(key),
            "-out",
            str(cert),
        ],
        env={"PATH": SYSTEM_PATH, "HOME": str(folder)},
        capture_output=True,
        check=True,
        timeout=60,
    )
    return Certificate(cert, key)


class _Handler(http.server.BaseHTTPRequestHandler):
    server: _Server

    def do_GET(self):
        self.server.requests.append(self.path)
        response = self.server.routes.get(self.path)
        if response is None:
            self.send_response(404)
            self.send_header("Content-Length", "0")
            self.end_headers()
        elif isinstance(response, Redirect):
            self.send_response(302)
            self.send_header("Location", response.location)
            self.send_header("Content-Length", "0")
            self.end_headers()
        else:
            self.send_response(200)
            self.send_header("Content-Length", str(len(response)))
            self.end_headers()
            self.wfile.write(response)

    def log_message(self, *args):
        """Keep the test output clean."""


class _Server(http.server.ThreadingHTTPServer):
    routes: dict
    requests: list


class TlsServer:
    """An HTTPS server on ``127.0.0.1:<port 0>`` serving ``routes``; a context manager."""

    def __init__(self, certificate: Certificate):
        self.server = _Server(("127.0.0.1", 0), _Handler)
        self.server.routes = {}
        self.server.requests = []
        context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        context.load_cert_chain(str(certificate.cert), str(certificate.key))
        self.server.socket = context.wrap_socket(self.server.socket, server_side=True)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)

    @property
    def port(self) -> int:
        return self.server.server_address[1]

    def url(self, path: str) -> str:
        """Return ``https://127.0.0.1:<port><path>``."""
        return f"https://127.0.0.1:{self.port}{path}"

    def serve(self, path: str, response) -> None:
        """Serve ``response`` (``bytes`` or a ``Redirect``) at ``path``."""
        self.server.routes[path] = response

    @property
    def requests(self) -> list[str]:
        return list(self.server.requests)

    def __enter__(self) -> Self:
        self.thread.start()
        return self

    def __exit__(self, *exc) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=10)
