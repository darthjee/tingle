"""constants.py — Immutable configuration shared by the Docker-backed checks."""

from __future__ import annotations

from pathlib import Path
from typing import ClassVar


class Constants:
    """Immutable configuration: web mode, Docker timeouts, mount markers and the version file."""

    # The only address the report server binds (web mode)
    LOOPBACK_HOST: ClassVar[str] = "127.0.0.1"

    # Web mode (`--web`): the port used without `--port`
    DEFAULT_PORT: ClassVar[int] = 8080

    # Highest port `--port` accepts
    MAX_PORT: ClassVar[int] = 65535

    # Web mode: where the report folder is mounted in the container and the
    # argument asking the image for the HTML report
    CONTAINER_REPORT_DIR: ClassVar[str] = "/report"
    HTML_ARGUMENT: ClassVar[str] = "--html"

    # Seconds to wait for `docker info`
    DOCKER_INFO_TIMEOUT: ClassVar[int] = 30

    # Container stderr fragments (lower-case) that mean a Docker mount failure
    MOUNT_ERROR_MARKERS: ClassVar[tuple[str, ...]] = (
        "mounts denied", "not shared from the host",
    )

    # Runtime source of truth for the tingle version (from the repo root)
    VERSION_FILE: ClassVar[Path] = (
        Path(__file__).resolve().parents[3] / "shell" / "linux" / "VERSION"
    )
