"""report_server.py — Serve RubyCritic's HTML report on the loopback interface.

A thin binding of `code_check.docker_check.report_server`: `ReportServer(port)`
redirects `/` to RubyCritic's entry page and raises `RubycriticError` when the
port cannot be bound. The behaviour (loopback only, `Host` check, no listings,
no request logs) lives in the shared module.

Dependencies: standard library only.
"""

from __future__ import annotations

from code_check.docker_check.report_server import (
    ALLOWED_HOSTS,
    ReportHandler,
    allowed_host,
)
from code_check.docker_check.report_server import ReportServer as _ReportServer
from code_check.rubycritic.constants import Constants
from code_check.rubycritic.errors import RubycriticError

__all__ = ["ALLOWED_HOSTS", "ReportHandler", "ReportServer", "allowed_host"]


class ReportServer(_ReportServer):
    """The report's HTTP server, bound to RubyCritic's entry page and error."""

    def __init__(self, port: int):
        """Bind `127.0.0.1:<port>`; raise `RubycriticError` when it cannot be bound."""
        super().__init__(port, RubycriticError, Constants.ENTRY_PAGE)
