"""Option-validation and target-resolution tests for DockerCheck (fake check)."""

from __future__ import annotations

import os

import pytest

from tests.code_check.docker_check.fake_check import (
    DetailsCheck,
    FakeCheck,
    FakeError,
    WebCheck,
    resolved_options,
)

pytestmark = pytest.mark.usefixtures("reset_fake")

# --- validate ----------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"error": -1}, "--error must be a number >= 0"),
        ({"critical": float("nan")}, "--critical must be a number >= 0"),
        ({"top": -1}, "--top must be an integer >= 0"),
        ({"image": ""}, "--image must not be empty"),
    ],
)
def test_validate_rejects(overrides, message):
    with pytest.raises(FakeError) as exc_info:
        FakeCheck._validate(resolved_options(**overrides))

    assert exc_info.value.message == message


def test_validate_ignores_details_without_details_option():
    options = resolved_options(details=-1)

    assert FakeCheck._validate(options) is options


def test_validate_checks_details_with_details_option():
    assert DetailsCheck._validate(resolved_options(details=None))["details"] is None
    assert DetailsCheck._validate(resolved_options(details=0))["details"] == 0
    with pytest.raises(FakeError) as exc_info:
        DetailsCheck._validate(resolved_options(details=-1))

    assert exc_info.value.message == "--details must be an integer >= 0"


# --- web options ------------------------------------------------------------------


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"port": 8080}, "--port needs --web"),
        ({"port": 0}, "--port needs --web"),
        ({"web": False, "port": 9000}, "--port needs --web"),
        ({"web": True, "port": 0}, "--port must be an integer between 1 and 65535"),
        ({"web": True, "port": -1}, "--port must be an integer between 1 and 65535"),
        ({"web": True, "port": 65536}, "--port must be an integer between 1 and 65535"),
    ],
)
def test_validate_rejects_a_bad_port(overrides, message):
    with pytest.raises(FakeError) as exc_info:
        WebCheck._validate(resolved_options(**overrides))

    assert exc_info.value.message == message


@pytest.mark.parametrize("port", [1, 8080, 65535])
def test_validate_accepts_a_port_in_range(port):
    options = WebCheck._validate(resolved_options(web=True, port=port))

    assert options["port"] == port


def test_validate_defaults_the_port_in_web_mode_only():
    assert WebCheck._validate(resolved_options(web=True, port=None))["port"] == 8080
    assert WebCheck._validate(resolved_options(web=False, port=None))["port"] is None


def test_validate_ignores_the_port_without_web_support():
    options = resolved_options(port=8080)

    assert FakeCheck._validate(options) is options


# --- resolve_target ----------------------------------------------------------------


def test_resolve_target_directory_and_file(tmp_path):
    (tmp_path / "a.js").write_text("x")

    assert FakeCheck._resolve_target(str(tmp_path)) == (tmp_path.resolve(), tmp_path.resolve())
    target, root = FakeCheck._resolve_target(str(tmp_path / "a.js"))
    assert target == (tmp_path / "a.js").resolve()
    assert root == tmp_path.resolve()


def test_resolve_target_missing(tmp_path):
    with pytest.raises(FakeError) as exc_info:
        FakeCheck._resolve_target(str(tmp_path / "nope"))

    assert exc_info.value.message == f"path not found: {tmp_path.resolve() / 'nope'}"


def test_resolve_target_unreadable(tmp_path, monkeypatch):
    monkeypatch.setattr(os, "access", lambda path, mode: False)

    with pytest.raises(FakeError) as exc_info:
        FakeCheck._resolve_target(str(tmp_path))

    assert exc_info.value.message == f"path not readable: {tmp_path.resolve()}"


def test_resolve_target_colon_in_root(tmp_path):
    root = tmp_path / "a:b"
    root.mkdir()

    with pytest.raises(FakeError) as exc_info:
        FakeCheck._resolve_target(str(root))

    assert exc_info.value.message == (
        f"cannot mount {root.resolve()}: Docker volume paths cannot contain ':'"
    )
