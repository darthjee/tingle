"""Unit tests for code_check.js_complexity.docker_runner (Docker is never run)."""

from __future__ import annotations

import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from code_check.js_complexity import docker_runner
from code_check.js_complexity.docker_runner import DockerRunner, decode, write_stderr
from code_check.js_complexity.errors import JsComplexityError

IMAGE = "tingle_js_complexity:dev"


def _proc(status, stderr=b""):
    return SimpleNamespace(returncode=status, stdout=b"", stderr=stderr)


def test_binds_error_class_command_and_tool():
    runner = DockerRunner(IMAGE)

    assert runner.image == IMAGE
    assert runner.error_class is JsComplexityError
    assert runner.command == "tingle code_check js_complexity"
    assert runner.tool == "FTA"


def test_preflight_docker_missing(monkeypatch):
    monkeypatch.setattr(docker_runner.shutil, "which", lambda name: None)

    with pytest.raises(JsComplexityError) as exc_info:
        DockerRunner(IMAGE).preflight()

    assert exc_info.value.message == (
        "docker not found on PATH; tingle code_check js_complexity needs Docker to run FTA"
    )


def test_preflight_daemon_not_responding(monkeypatch):
    monkeypatch.setattr(docker_runner.shutil, "which", lambda name: "/usr/bin/docker")
    monkeypatch.setattr(
        docker_runner.subprocess, "run", lambda *a, **k: SimpleNamespace(returncode=1)
    )

    with pytest.raises(JsComplexityError) as exc_info:
        DockerRunner(IMAGE).preflight()

    assert exc_info.value.message == (
        "the Docker daemon is not responding (docker info failed); start Docker and retry"
    )


def test_pull_failure(monkeypatch, capsys):
    monkeypatch.setattr(
        docker_runner.subprocess,
        "run",
        lambda *a, **k: SimpleNamespace(returncode=1, stdout=b"", stderr=b""),
    )

    with pytest.raises(JsComplexityError) as exc_info:
        DockerRunner(IMAGE).ensure_image()

    assert exc_info.value.message == f"could not pull image {IMAGE}"
    assert f"Pulling {IMAGE} ..." in capsys.readouterr().err


def test_run_args_are_exact(tmp_path):
    assert DockerRunner(IMAGE).run_args(tmp_path) == [
        "docker", "run", "--rm", "-i", "--pull", "never", "--network", "none",
        "--security-opt", "no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{tmp_path}:/src:ro",
        "-w", "/src",
        IMAGE,
    ]


@pytest.mark.parametrize("status", [1, 125, 127])
def test_container_failure_message(capsys, status):
    with pytest.raises(JsComplexityError) as exc_info:
        DockerRunner(IMAGE).check_outcome(_proc(status, b"boom\n"), Path("/r"))

    assert exc_info.value.message == f"FTA failed in {IMAGE} (exit {status})"
    assert capsys.readouterr().err == "boom\n"


def test_mount_failure_hint(capsys):
    stderr = b"docker: Error response from daemon: Mounts denied: nope\n"

    with pytest.raises(JsComplexityError) as exc_info:
        DockerRunner(IMAGE).check_outcome(_proc(125, stderr), Path("/r"))

    assert exc_info.value.message == (
        "Docker could not mount /r; on Docker Desktop, share it (or a parent folder) "
        "under Settings > Resources > File sharing, then retry"
    )
    assert capsys.readouterr().err == stderr.decode()


def test_success_writes_nothing(capsys):
    DockerRunner(IMAGE).check_outcome(_proc(0, b"noise"), Path("/r"))

    assert capsys.readouterr().err == ""


def test_reexported_helpers():
    assert decode(b"a\xffb") == "a�b"
    assert callable(write_stderr)


# --- web mode ----------------------------------------------------------------------


def test_report_dir_defaults_to_none():
    assert DockerRunner(IMAGE).report_dir is None


def test_web_run_args_add_the_report_mount_and_html(tmp_path):
    root = tmp_path / "src"
    report = tmp_path / "report"

    assert DockerRunner(IMAGE, report_dir=report).run_args(root) == [
        "docker", "run", "--rm", "-i", "--pull", "never", "--network", "none",
        "--security-opt", "no-new-privileges",
        "--user", f"{os.getuid()}:{os.getgid()}",
        "-v", f"{root}:/src:ro",
        "-w", "/src",
        "-v", f"{report}:/report",
        IMAGE,
        "--html",
    ]


def test_web_run_rejects_a_report_folder_with_a_colon(monkeypatch, tmp_path):
    calls = []
    monkeypatch.setattr(docker_runner.subprocess, "run", lambda *a, **k: calls.append(a))

    with pytest.raises(JsComplexityError) as exc_info:
        DockerRunner(IMAGE, report_dir=Path("/tmp/a:b")).run(tmp_path, ["a.js"])

    assert exc_info.value.message == (
        "cannot mount /tmp/a:b: Docker volume paths cannot contain ':'; "
        "set TMPDIR to another folder, then retry"
    )
    assert calls == []


def test_report_mount_failure_names_the_folder(capsys):
    stderr = b"docker: Mounts denied: The path /private/var/T/tingle-x is not shared from the host\n"
    runner = DockerRunner(IMAGE, report_dir=Path("/var/T/tingle-x"))

    with pytest.raises(JsComplexityError) as exc_info:
        runner.check_outcome(_proc(125, stderr), Path("/r"))

    assert exc_info.value.message == (
        "Docker could not mount /var/T/tingle-x; set TMPDIR to a folder shared with Docker, "
        "then retry"
    )
    assert capsys.readouterr().err == stderr.decode()
