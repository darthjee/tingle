"""Tests for the RubyCritic binding of the shared report server."""

from __future__ import annotations

import socket

import pytest

from code_check.docker_check.report_server import ReportServer as SharedReportServer
from code_check.rubycritic.errors import RubycriticError
from code_check.rubycritic.report_server import ReportServer


def test_is_the_shared_server():
    report = ReportServer(0)
    try:
        assert isinstance(report, SharedReportServer)
        assert report.url.startswith("http://127.0.0.1:")
        assert report._httpd.entry_page == "overview.html"
    finally:
        report.close()


def test_a_busy_port_raises_the_rubycritic_error():
    with socket.socket() as busy:
        busy.bind(("127.0.0.1", 0))
        busy.listen()
        port = busy.getsockname()[1]

        with pytest.raises(RubycriticError) as exc_info:
            ReportServer(port)

    assert exc_info.value.message == (
        f"port {port} is already in use on 127.0.0.1; pick another with --port"
    )
