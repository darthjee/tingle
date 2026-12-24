"""Tests for code_check.docker_check.report_server over a real loopback socket."""

from __future__ import annotations

import errno
import http.client
import socket
import threading
from urllib.parse import urlsplit

import pytest

from code_check.docker_check import report_server
from code_check.docker_check.errors import DockerCheckError
from code_check.docker_check.report_server import ReportServer, allowed_host

ENTRY = "overview.html"
PAGE = b"<html>overview</html>"
STYLE = b"body { color: red; }"


def make_report(root):
    """Create a report folder with a page and an asset, next to a file that must stay private."""
    report = root / "report"
    (report / "assets").mkdir(parents=True)
    (report / "overview.html").write_bytes(PAGE)
    (report / "assets" / "app.css").write_bytes(STYLE)
    (root / "secret.txt").write_text("secret")
    return report


@pytest.fixture(scope="module")
def server(tmp_path_factory):
    """Serve a report folder on a free port in a thread, shared by the request tests."""
    report = ReportServer(0, DockerCheckError, ENTRY)
    folder = make_report(tmp_path_factory.mktemp("served"))
    thread = threading.Thread(target=report.serve, args=(folder,), daemon=True)
    thread.start()
    yield report
    report.close()
    thread.join(timeout=5)
    assert not thread.is_alive()


def request(server, path, method="GET", host="default"):
    """Send one request; return `(status, headers, body)`. `host=None` sends no `Host`."""
    port = urlsplit(server.url).port
    connection = http.client.HTTPConnection("127.0.0.1", port, timeout=5)
    try:
        connection.putrequest(method, path, skip_host=True)
        if host is not None:
            connection.putheader("Host", f"127.0.0.1:{port}" if host == "default" else host)
        connection.endheaders()
        response = connection.getresponse()
        return response.status, dict(response.getheaders()), response.read()
    finally:
        connection.close()


def test_url_is_the_loopback_one(server):
    assert server.url.startswith("http://127.0.0.1:")
    assert server.url.endswith("/")


@pytest.mark.parametrize("path", ["/", "/?from=terminal"])
def test_root_redirects_to_the_overview(server, path):
    status, headers, body = request(server, path)

    assert status == 302
    assert headers["Location"] == "/overview.html"
    assert body == b""


@pytest.mark.parametrize(
    ("path", "content"), [("/overview.html", PAGE), ("/assets/app.css", STYLE)]
)
def test_files_are_served(server, path, content):
    status, _headers, body = request(server, path)

    assert (status, body) == (200, content)


def test_head_sends_no_body(server):
    status, headers, body = request(server, "/overview.html", method="HEAD")

    assert (status, body) == (200, b"")
    assert headers["Content-Length"] == str(len(PAGE))


@pytest.mark.parametrize("path", ["/assets/", "/missing.html"])
def test_listings_and_missing_files_are_not_found(server, path):
    status, _headers, body = request(server, path)

    assert status == 404
    assert b"app.css" not in body


@pytest.mark.parametrize(
    "path",
    ["/../secret.txt", "/%2e%2e/secret.txt", "/assets/../../secret.txt", "//../secret.txt"],
)
def test_paths_outside_the_folder_are_refused(server, path):
    status, _headers, body = request(server, path)

    assert status == 404
    assert b"secret" not in body


@pytest.mark.parametrize("host", ["localhost", "LocalHost:8080", "127.0.0.1", "127.0.0.1:1"])
def test_loopback_hosts_are_accepted(server, host):
    assert request(server, "/overview.html", host=host)[0] == 200


@pytest.mark.parametrize(
    "host",
    [None, "", "evil.example", "evil.example:8080", "127.0.0.1.evil.example",
     "localhost.evil.example", "localhost:evil", "0.0.0.0", "[::1]:8080"],
)
@pytest.mark.parametrize("path", ["/", "/overview.html"])
def test_foreign_or_missing_host_is_forbidden(server, host, path):
    status, headers, body = request(server, path, host=host)

    assert status == 403
    assert "Location" not in headers
    assert PAGE not in body


@pytest.mark.parametrize("method", ["HEAD", "POST"])
def test_foreign_host_is_forbidden_for_every_method(server, method):
    assert request(server, "/overview.html", method=method, host="evil.example")[0] == 403


def test_requests_print_nothing(server, capsys):
    request(server, "/overview.html")
    request(server, "/missing.html")
    request(server, "/overview.html", host="evil.example")

    assert capsys.readouterr() == ("", "")


@pytest.mark.parametrize(
    ("error", "printed"), [(BrokenPipeError(), False), (ValueError("boom"), True)]
)
def test_only_unexpected_errors_print_a_traceback(capsys, error, printed):
    report = ReportServer(0, DockerCheckError, ENTRY)
    try:
        try:
            raise error
        except type(error):
            report._httpd.handle_error(None, ("127.0.0.1", 1))
    finally:
        report.close()

    assert ("Traceback" in capsys.readouterr().err) is printed


def test_busy_port():
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]

        with pytest.raises(DockerCheckError) as exc_info:
            ReportServer(port, DockerCheckError, ENTRY)

    assert exc_info.value.message == (
        f"port {port} is already in use on 127.0.0.1; pick another with --port"
    )


def test_a_second_server_cannot_share_the_port():
    first = ReportServer(0, DockerCheckError, ENTRY)
    try:
        with pytest.raises(DockerCheckError, match="is already in use"):
            ReportServer(urlsplit(first.url).port, DockerCheckError, ENTRY)
    finally:
        first.close()


def test_other_bind_errors_carry_the_reason(monkeypatch):
    def refuse(address, handler):
        raise OSError(errno.EACCES, "Permission denied")

    monkeypatch.setattr(report_server, "_Server", refuse)

    with pytest.raises(DockerCheckError) as exc_info:
        ReportServer(80, DockerCheckError, ENTRY)

    assert exc_info.value.message == (
        "cannot serve the report on 127.0.0.1:80: Permission denied"
    )


def test_close_before_serving_and_twice_releases_the_port():
    report = ReportServer(0, DockerCheckError, ENTRY)
    port = urlsplit(report.url).port

    report.close()
    report.close()

    ReportServer(port, DockerCheckError, ENTRY).close()


def test_close_after_an_interrupted_serve_does_not_hang(monkeypatch, tmp_path):
    report = ReportServer(0, DockerCheckError, ENTRY)

    def interrupt():
        raise KeyboardInterrupt

    monkeypatch.setattr(report._httpd, "serve_forever", interrupt)
    with pytest.raises(KeyboardInterrupt):
        report.serve(tmp_path)

    report.close()


def test_allowed_host_ignores_surrounding_space():
    assert allowed_host(" localhost:8080 ") is True


def test_the_entry_page_is_the_one_given(tmp_path):
    report = ReportServer(0, DockerCheckError, "index.html")
    (tmp_path / "index.html").write_bytes(b"<html>index</html>")
    thread = threading.Thread(target=report.serve, args=(tmp_path,), daemon=True)
    thread.start()
    try:
        status, headers, _body = request(report, "/")
    finally:
        report.close()
        thread.join(timeout=5)

    assert (status, headers["Location"]) == (302, "/index.html")
