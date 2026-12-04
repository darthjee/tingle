"""Docker failure paths of CheckPhpComplexity: missing docker, daemon, pull, mount, container."""

from __future__ import annotations

import json
import subprocess
from functools import partial
from types import SimpleNamespace

import pytest

from code_check.php_complexity.errors import PhpComplexityError
from code_check.php_complexity.executor import CheckPhpComplexity
from tests.code_check.php_complexity.sample_output import SAMPLE, output
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckPhpComplexity)


def test_docker_not_on_path(fixture_dir, capsys, docker):
    docker.state["which"] = None

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.strip() == (
        "Error: docker not found on PATH; "
        "tingle code_check php_complexity needs Docker to run PDepend"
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


@pytest.mark.parametrize("stderr", [b"docker: mounts denied\n", b"path is not shared from the host\n"])
def test_mount_failure(fixture_dir, capsys, docker, stderr):
    docker.configure(run_status=125, stderr=stderr)

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines() == [
        stderr.decode().strip(),
        (
            f"Error: Docker could not mount {fixture_dir.resolve()}; on Docker Desktop, share it "
            "(or a parent folder) under Settings > Resources > File sharing, then retry"
        ),
    ]


@pytest.mark.parametrize("status", [1, 3, 137])
def test_container_failure(fixture_dir, capsys, docker, status):
    docker.configure(run_status=status, stderr=b"tingle_php_complexity: boom\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.splitlines() == [
        "tingle_php_complexity: boom",
        f"Error: PDepend failed in img (exit {status})",
    ]


def _bad_tool_versions():
    return json.dumps(output([], None) | {"tool_versions": {"php": "8.5.11"}})


def _bad_entry():
    data = json.loads(json.dumps(SAMPLE))
    data["files"][0]["parse_error"] = 1
    return json.dumps(data)


def _bad_warnings():
    data = json.loads(json.dumps(SAMPLE))
    data["warnings"].append({"tool": "phpstan", "message": "m"})
    return json.dumps(data)


@pytest.mark.parametrize(
    ("stdout", "reason"),
    [
        ("nope", "invalid JSON: "),
        ("[]", "expected a JSON object"),
        (_bad_tool_versions(), "unexpected tool_versions"),
        (json.dumps(output([])), "files do not match the sent lines"),
        (_bad_entry(), "unexpected files entry: 0"),
        (_bad_warnings(), "unexpected warnings"),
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

    with pytest.raises(PhpComplexityError) as exc_info:
        CheckPhpComplexity._parse_output(proc, ["a.php"], "img")

    assert exc_info.value.message == "could not parse the output of img: expected a JSON object"
