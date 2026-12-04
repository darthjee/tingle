"""Docker failure paths of CheckJsComplexity: missing docker, daemon, pull, mount, container."""

from __future__ import annotations

import json
import subprocess
from functools import partial
from types import SimpleNamespace

import pytest

from code_check.js_complexity.errors import JsComplexityError
from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.js_complexity.sample_output import output
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


def test_docker_not_on_path(fixture_dir, capsys, docker):
    docker.state["which"] = None

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == (
        "Error: docker not found on PATH; tingle code_check js_complexity needs Docker to run FTA"
    )
    assert docker.get().calls == []


@pytest.mark.parametrize("info", [1, subprocess.TimeoutExpired(["docker", "info"], 30)])
def test_daemon_not_responding(fixture_dir, capsys, docker, info):
    docker.configure(info=info)

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == (
        "Error: the Docker daemon is not responding (docker info failed); start Docker and retry"
    )


def test_pull_failure(fixture_dir, capsys, docker):
    docker.configure(inspect=1, pull=1)

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines()[-1] == "Error: could not pull image img"


def test_mount_failure(fixture_dir, capsys, docker):
    docker.configure(run_status=125, stderr=b"docker: Error response: mounts denied\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines() == [
        "docker: Error response: mounts denied",
        (
            f"Error: Docker could not mount {fixture_dir.resolve()}; on Docker Desktop, share it "
            "(or a parent folder) under Settings > Resources > File sharing, then retry"
        ),
    ]


def test_container_failure(fixture_dir, capsys, docker):
    docker.configure(run_status=3, stderr=b"tingle_js_complexity: boom\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines() == [
        "tingle_js_complexity: boom",
        "Error: FTA failed in img (exit 3)",
    ]


@pytest.mark.parametrize(
    ("stdout", "reason"),
    [
        ("nope", "invalid JSON: "),
        ("[]", "expected a JSON object"),
        (json.dumps(output([])), "files do not match the sent lines"),
    ],
)
def test_unparsable_output(fixture_dir, capsys, docker, stdout, reason):
    docker.configure(stdout=stdout, stderr=b"container noise\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    err = capsys.readouterr().err.splitlines()
    assert err[0] == "container noise"
    assert err[1].startswith(f"Error: could not parse the output of img: {reason}")


def test_parse_output_raises_with_reason():
    proc = SimpleNamespace(returncode=0, stdout=b"[]", stderr=b"")

    with pytest.raises(JsComplexityError) as exc_info:
        CheckJsComplexity._parse_output(proc, ["a.js"], "img")

    assert exc_info.value.message == "could not parse the output of img: expected a JSON object"
