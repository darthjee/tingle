"""Stream helpers shared by the code_check reporter and palette tests."""

from __future__ import annotations

import io


class FakeTTY(io.StringIO):
    """In-memory stream that reports itself as a TTY."""

    def isatty(self) -> bool:
        return True


def out_lines(capsys) -> list[str]:
    """Return the lines captured on stdout so far."""
    return capsys.readouterr().out.splitlines()
