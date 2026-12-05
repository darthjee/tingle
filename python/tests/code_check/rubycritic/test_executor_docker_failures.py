"""Docker and container output failures of CheckRubycritic, with Docker mocked."""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.rubycritic.executor import CheckRubycritic
from tests.code_check.rubycritic.sample_output import FIXTURE_OUTPUT, sample
from tests.code_check.support.cli import run_exit_code

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckRubycritic)


# --- docker failures ---------------------------------------------------------------------


def test_end_to_end_docker_missing(fixture_dir, capsys, docker):
    docker.state["which"] = None

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert "Error: docker not found on PATH" in capsys.readouterr().err
    assert docker.get().calls == []


def test_end_to_end_daemon_down(fixture_dir, capsys, docker):
    fake = docker.configure(info=1)

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert "Error: the Docker daemon is not responding" in capsys.readouterr().err
    assert fake.subcommands == ["info"]


def test_end_to_end_pull_failure(fixture_dir, capsys, docker):
    fake = docker.configure(inspect=1, pull=1)

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err.endswith("Error: could not pull image img\n")
    assert "run" not in fake.subcommands


def test_end_to_end_mount_failure(fixture_dir, capsys, docker):
    docker.configure(run_status=125, stderr=b"docker: mounts denied: nope\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err == (
        "docker: mounts denied: nope\n"
        f"Error: Docker could not mount {fixture_dir.resolve()}; on Docker Desktop, share it "
        "(or a parent folder) under Settings > Resources > File sharing, then retry\n"
    )


def test_end_to_end_container_failure(fixture_dir, capsys, docker):
    docker.configure(run_status=1, stderr=b"boom\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    captured = capsys.readouterr()
    assert captured.err == "boom\nError: RubyCritic failed in img (exit 1)\n"
    assert "Summary:" not in captured.out


# --- output failures ---------------------------------------------------------------------


def test_end_to_end_invalid_json(fixture_dir, capsys, docker):
    docker.configure(stdout="Score: 80\n", stderr=b"progress\n")

    assert run([str(fixture_dir), "--image", "img"]) == 1

    err = capsys.readouterr().err
    assert err.startswith("progress\nError: could not parse the RubyCritic output from img: ")
    assert "invalid JSON: " in err


def test_end_to_end_structural_failure(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(sample(score="x")))

    assert run([str(fixture_dir), "--image", "img"]) == 1

    assert capsys.readouterr().err == (
        "Error: could not parse the RubyCritic output from img: unexpected score\n"
    )


def test_end_to_end_success_discards_container_stderr(fixture_dir, capsys, docker):
    docker.configure(stdout=json.dumps(FIXTURE_OUTPUT), stderr=b"rubycritic progress\n")

    assert run([str(fixture_dir), "--image", "img"]) == 0

    assert "rubycritic progress" not in capsys.readouterr().err
