"""docker_runner.py — Run a check's tool in its Docker image.

`DockerRunner` checks that Docker is usable (`preflight`), pulls the image
when it is missing (`ensure_image`), runs the container with the selected
files on stdin (`run`) and turns a failed container run into an error
(`check_outcome`). Every failure raises the caller's `error_class` with the
user-facing message. Commands are list-form, never through a shell.

With a `report_dir` (web mode) the container also gets that host folder,
writable, at `/report` and the `--html` argument, a mount failure naming the
folder is reported for it and Ctrl+C during the run also removes the
container.
"""

from __future__ import annotations

import io
import os
import shutil
import subprocess  # nosec B404 - fixed `docker` binary, list-form args, no shell
import sys
from pathlib import Path

from code_check.docker_check.constants import Constants
from code_check.docker_check.errors import DockerCheckError
from code_check.palette import Palette

DOCKER = "docker"


def decode(data: bytes | None) -> str:
    """Decode container output as UTF-8, replacing invalid bytes."""
    return (data or b"").decode("utf-8", errors="replace")


def write_stderr(proc: subprocess.CompletedProcess) -> None:
    """Pass the container's stderr through to tingle's stderr."""
    text = decode(proc.stderr)
    if text:
        sys.stderr.write(text)
        sys.stderr.flush()


class DockerRunner:
    """Run a check's image with Docker.

    `command` (the tingle command) and `tool` (the analysed tool's name) fill
    the tool-specific messages; every failure raises `error_class`. `report_dir`
    is the host folder the HTML report is written to; `None` (the default) runs
    the batch analysis, without any HTML report.
    """

    def __init__(
        self,
        image: str,
        *,
        error_class: type[DockerCheckError],
        command: str,
        tool: str,
        report_dir: Path | None = None,
    ):
        """Store the resolved `image`, the error class and the message parameters."""
        self.image = image
        self.report_dir = report_dir
        self.error_class = error_class
        self.command = command
        self.tool = tool

    def preflight(self) -> None:
        """Check that `docker` is on PATH and that the daemon answers `docker info`."""
        if shutil.which(DOCKER) is None:
            raise self.error_class(
                f"docker not found on PATH; {self.command} needs Docker "
                f"to run {self.tool}"
            )
        try:
            result = subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                [DOCKER, "info"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=Constants.DOCKER_INFO_TIMEOUT,
                check=False,
            )
        except (subprocess.TimeoutExpired, OSError):
            result = None
        if result is None or result.returncode != 0:
            raise self.error_class(
                "the Docker daemon is not responding (docker info failed); "
                "start Docker and retry"
            )

    def ensure_image(self) -> None:
        """Pull the image when `docker image inspect` does not find it locally."""
        if self._quiet_ok([DOCKER, "image", "inspect", self.image]):
            return
        err = Palette(sys.stderr)
        print(f"{err.DIM}Pulling {self.image} ...{err.RESET}", file=sys.stderr)
        if not self._pull():
            raise self.error_class(f"could not pull image {self.image}")

    def run(self, root: Path, lines: list[str]) -> subprocess.CompletedProcess:
        """Run the container on `root`, sending `lines` on stdin; capture its output.

        In web mode, Ctrl+C also removes the container.
        """
        stdin = "".join(f"{line}\n" for line in lines).encode("utf-8")
        try:
            return subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                self.run_args(root),
                input=stdin,
                capture_output=True,
                check=False,
            )
        except OSError as exc:
            raise self.error_class(f"could not run docker: {exc}") from exc
        except KeyboardInterrupt:
            self._remove_report_container()
            raise

    def run_args(self, root: Path) -> list[str]:
        """Return the exact `docker run` argument list for the mount `root`.

        With a `report_dir`, adds the report mount and `--html`; raises
        `error_class` when the report folder holds a `:`, which Docker's `-v`
        cannot express.
        """
        args = [
            DOCKER, "run", "--rm", "-i", "--pull", "never", "--network", "none",
            "--security-opt", "no-new-privileges",
            "--user", f"{os.getuid()}:{os.getgid()}",
            "-v", f"{root}:/src:ro",
            "-w", "/src",
            self.image,
        ]
        if self.report_dir is None:
            return args
        if ":" in str(self.report_dir):
            raise self.error_class(
                f"cannot mount {self.report_dir}: Docker volume paths cannot contain ':'; "
                "set TMPDIR to another folder, then retry"
            )
        mount = f"{self.report_dir}:{Constants.CONTAINER_REPORT_DIR}"
        return [*args[:-1], "-v", mount, args[-1], Constants.HTML_ARGUMENT]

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
            raise self.error_class(
                f"Docker could not mount {self.report_dir}; set TMPDIR to a folder "
                "shared with Docker, then retry"
            )
        status = proc.returncode
        if status == 0:
            return
        write_stderr(proc)
        stderr = decode(proc.stderr).lower()
        if status == 125 and any(m in stderr for m in Constants.MOUNT_ERROR_MARKERS):
            raise self.error_class(
                f"Docker could not mount {root}; on Docker Desktop, share it (or a parent "
                "folder) under Settings > Resources > File sharing, then retry"
            )
        raise self.error_class(f"{self.tool} failed in {self.image} (exit {status})")

    def _report_mount_failed(self, proc: subprocess.CompletedProcess) -> bool:
        """Return True for a Docker mount failure whose stderr names the report folder."""
        if self.report_dir is None or proc.returncode != 125:
            return False
        stderr = decode(proc.stderr).lower()
        return str(self.report_dir).lower() in stderr and any(
            marker in stderr for marker in Constants.MOUNT_ERROR_MARKERS
        )

    @staticmethod
    def _quiet_ok(args: list[str]) -> bool:
        """Run `args` with output discarded; return True on exit status 0."""
        try:
            result = subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                args,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                check=False,
            )
        except OSError:
            return False
        return result.returncode == 0

    def _pull(self) -> bool:
        """Run `docker pull`, showing its progress on stderr; return True on success."""
        args = [DOCKER, "pull", self.image]
        sys.stderr.flush()
        try:
            fileno = sys.stderr.fileno()
        except (AttributeError, OSError, ValueError, io.UnsupportedOperation):
            fileno = None
        try:
            if fileno is None:
                result = subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                    args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=False
                )
                sys.stderr.write(decode(result.stdout))
            else:
                result = subprocess.run(  # nosec B603 - fixed binary, list-form args, no shell
                    args, stdout=fileno, stderr=fileno, check=False
                )
        except OSError:
            return False
        return result.returncode == 0
