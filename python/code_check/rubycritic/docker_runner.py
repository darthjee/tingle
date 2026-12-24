"""docker_runner.py — Run RubyCritic in its Docker image.

`DockerRunner` checks that Docker is usable (`preflight`), pulls the image
when it is missing (`ensure_image`), runs the container with the selected
files on stdin (`run`) and turns a failed container run into an error
(`check_outcome`). Every failure raises `RubycriticError` with the
user-facing message. Commands are list-form, never through a shell.

With a `report_dir` (web mode) the container also gets that host folder,
writable, at `/report` and the `--html` argument, a mount failure naming the
folder is reported for it and Ctrl+C during the run also removes the
container.

The logic lives in `code_check.docker_check.docker_runner`; this module binds
the RubyCritic error class and message parameters. `shutil` and `subprocess`
stay importable from here for the tests that patch them.
"""

from __future__ import annotations

import shutil  # noqa: F401 - kept reachable as `docker_runner.shutil` for tests
import subprocess  # noqa: F401 # nosec B404 - kept reachable as `docker_runner.subprocess`
from pathlib import Path

from code_check.docker_check import docker_runner as docker_check_runner
from code_check.docker_check.docker_runner import DOCKER, decode, write_stderr
from code_check.rubycritic.errors import RubycriticError

__all__ = ["DOCKER", "DockerRunner", "decode", "write_stderr"]

# The tingle command and the tool named in the tool-specific messages.
COMMAND = "tingle code_check rubycritic"
TOOL = "RubyCritic"


class DockerRunner(docker_check_runner.DockerRunner):
    """Run the RubyCritic image with Docker."""

    def __init__(self, image: str, report_dir: Path | None = None):
        """Store the resolved `image`, binding the RubyCritic error class and messages.

        `report_dir` is the host folder the HTML report is written to; `None`
        (the default) runs the batch analysis, without any HTML report.
        """
        super().__init__(
            image,
            error_class=RubycriticError,
            command=COMMAND,
            tool=TOOL,
            report_dir=report_dir,
        )
