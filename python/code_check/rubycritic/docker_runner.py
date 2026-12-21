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
import subprocess  # nosec B404 - also kept reachable as `docker_runner.subprocess`
from pathlib import Path

from code_check.docker_check import docker_runner as docker_check_runner
from code_check.docker_check.docker_runner import DOCKER, decode, write_stderr
from code_check.rubycritic.constants import Constants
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
        super().__init__(image, error_class=RubycriticError, command=COMMAND, tool=TOOL)
        self.report_dir = report_dir

    def run_args(self, root: Path) -> list[str]:
        """Return the `docker run` arguments, adding the report mount and `--html` if asked.

        Raises `RubycriticError` when the report folder holds a `:`, which
        Docker's `-v` cannot express.
        """
        args = super().run_args(root)
        if self.report_dir is None:
            return args
        if ":" in str(self.report_dir):
            raise RubycriticError(
                f"cannot mount {self.report_dir}: Docker volume paths cannot contain ':'; "
                "set TMPDIR to another folder, then retry"
            )
        mount = f"{self.report_dir}:{Constants.CONTAINER_REPORT_DIR}"
        return [*args[:-1], "-v", mount, args[-1], Constants.HTML_ARGUMENT]

    def run(self, root: Path, lines: list[str]) -> subprocess.CompletedProcess:
        """Run as the base does; in web mode, Ctrl+C also removes the container."""
        try:
            return super().run(root, lines)
        except KeyboardInterrupt:
            self._remove_report_container()
            raise

    def _remove_report_container(self) -> None:
        """Remove the container of an interrupted web run, which outlives its client.

        The argument list gives it no name, so it is the one whose mounts hold
        the report folder's (unique) name; Docker Desktop prefixes the source
        path, so the whole path cannot be compared. Docker failures are
        ignored: Ctrl+C must still end the run cleanly.
        """
        if self.report_dir is None:
            return
        listing = [
            DOCKER, "ps", "--all", "--no-trunc",
            "--filter", f"volume={Constants.CONTAINER_REPORT_DIR}",
            "--format", "{{.ID}} {{.Mounts}}",
        ]
        try:
            found = subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                listing,
                capture_output=True,
                timeout=Constants.DOCKER_INFO_TIMEOUT,
                check=False,
            )
            containers = [
                line.split(" ", 1)[0]
                for line in decode(found.stdout).splitlines()
                if self.report_dir.name in line
            ]
            if containers:
                subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                    [DOCKER, "rm", "--force", *containers],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    timeout=Constants.DOCKER_INFO_TIMEOUT,
                    check=False,
                )
        except (OSError, subprocess.SubprocessError):
            pass

    def check_outcome(self, proc: subprocess.CompletedProcess, root: Path) -> None:
        """Raise for a failed run, naming the report folder when Docker could not mount it."""
        if self._report_mount_failed(proc):
            write_stderr(proc)
            raise RubycriticError(
                f"Docker could not mount {self.report_dir}; set TMPDIR to a folder "
                "shared with Docker, then retry"
            )
        super().check_outcome(proc, root)

    def _report_mount_failed(self, proc: subprocess.CompletedProcess) -> bool:
        """Return True for a Docker mount failure whose stderr names the report folder."""
        if self.report_dir is None or proc.returncode != 125:
            return False
        stderr = decode(proc.stderr).lower()
        return str(self.report_dir).lower() in stderr and any(
            marker in stderr for marker in Constants.MOUNT_ERROR_MARKERS
        )
