"""Pytest hooks shared by the whole suite."""

import subprocess

from tests.shell.support.env import SYSTEM_PATH


def pytest_report_header(config):
    """Report the first line of ``bash --version`` (the bash the shell tests run)."""
    try:
        result = subprocess.run(
            ["bash", "--version"],
            env={"PATH": SYSTEM_PATH},
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )
        lines = result.stdout.splitlines()
        return lines[0] if result.returncode == 0 and lines else "bash: not found"
    except (OSError, subprocess.SubprocessError):
        return "bash: not found"
