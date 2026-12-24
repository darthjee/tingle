"""Config and merge tests for code_check.docker_check.executor.DockerCheck (fake check)."""

from __future__ import annotations

from functools import partial
from pathlib import Path
from types import SimpleNamespace

import pytest

from code_check.docker_check.executor import DockerCheck
from tests.code_check.docker_check.fake_check import FakeCheck, FakeError, WebCheck
from tests.code_check.support.cli import cli_options, run_exit_code
from tests.code_check.support.files import write_config

pytestmark = pytest.mark.usefixtures("reset_fake")

run = partial(run_exit_code, executor=FakeCheck)

# --- config ------------------------------------------------------------------------


def test_config_is_loaded_and_shown(tmp_path, capsys):
    path = write_config({"fake": {"warn": 3}})

    FakeCheck().run([str(tmp_path)])

    out = capsys.readouterr().out
    assert "Thresholds: warn=3 | error=20 | critical=40" in out
    assert f"Config: {path}" in out


def test_no_config_skips_the_file(tmp_path, capsys):
    write_config({"fake": {"warn": 3}})

    FakeCheck().run([str(tmp_path), "--no-config"])

    out = capsys.readouterr().out
    assert "warn=10" in out
    assert "Config:" not in out


def test_load_config_without_file_or_section():
    assert FakeCheck._load_config(False) == ({}, None)
    write_config({"other": {}})
    assert FakeCheck._load_config(False) == ({}, None)
    assert FakeCheck._load_config(True) == ({}, None)


def test_invalid_config_prints_error_and_exits_one(tmp_path, capsys):
    path = write_config({"fake": []})

    assert run([str(tmp_path)]) == 1
    assert capsys.readouterr().err == f"Error: {path}: 'fake' must be an object\n"


def test_load_section_hook_is_used(monkeypatch):
    seen = []
    monkeypatch.setattr(
        FakeCheck, "_load_section",
        staticmethod(lambda name, path=None: seen.append(name) or {"top": 1}),
    )

    config, _path = FakeCheck._load_config(False)

    assert config == {"top": 1}
    assert seen == ["fake"]


def test_default_hooks_are_abstract():
    with pytest.raises(NotImplementedError):
        DockerCheck.validate_config({}, Path("x"))
    with pytest.raises(NotImplementedError):
        DockerCheck._gate_value(None)
    with pytest.raises(NotImplementedError):
        DockerCheck()._execute({})


def test_default_select_files_hook_uses_extensions(tmp_path, monkeypatch):
    from code_check.file_size.git_ignore import GitIgnore

    monkeypatch.setattr(GitIgnore, "ignored_paths", staticmethod(lambda root: None))
    (tmp_path / "a.go").write_text("x")
    (tmp_path / "b.txt").write_text("x")

    selection = DockerCheck._select_files(tmp_path, tmp_path, extensions=[".go"], excludes=[])

    assert selection.lines == ["a.go"]


# --- merge -------------------------------------------------------------------------


def test_merge_order_cli_over_config_over_defaults():
    merged = FakeCheck._merge(cli_options(warn=1.0), {"warn": 2, "error": 3, "image": None})

    assert merged["warn"] == 1.0
    assert merged["error"] == 3
    assert merged["critical"] == 40
    assert merged["image"] is None


def test_merge_lists_concatenate_and_dedup():
    merged = FakeCheck._merge(
        cli_options(ignore=["b", "c"], include=["x"], exclude="d,e"),
        {"ignore": ["a", "b"], "exclude": ["d", "z"]},
    )

    assert merged["ignore"] == ["a", "b", "c"]
    assert merged["include"] == ["x"]
    assert merged["exclude"] == ["d", "z", "e"]


def test_merge_negative_flags_win_over_config():
    merged = FakeCheck._merge(
        cli_options(no_default_excludes=True, no_gitignore=True),
        {"no_default_excludes": False, "gitignore": True},
    )
    assert merged["no_default_excludes"] is True
    assert merged["gitignore"] is False

    merged = FakeCheck._merge(cli_options(), {"no_default_excludes": True, "gitignore": False})
    assert merged["no_default_excludes"] is True
    assert merged["gitignore"] is False


def test_selection_options_use_default_excludes():
    options = {"exclude": ["x"], "no_default_excludes": False}
    assert FakeCheck._selection_options(options) == {
        "excludes": ["node_modules", "dist", "x"],
        "ignore": [],
        "include": [],
        "gitignore": True,
    }
    options["no_default_excludes"] = True
    assert FakeCheck._selection_options(options)["excludes"] == ["x"]


def test_select_passes_selection_options(tmp_path):
    out = SimpleNamespace(YELLOW="", RESET="")

    FakeCheck._select(out, tmp_path, tmp_path, {"ignore": ["g"], "gitignore": False})

    assert FakeCheck.calls == [(
        "select", tmp_path, tmp_path,
        {"excludes": ["node_modules", "dist"], "ignore": ["g"], "include": [], "gitignore": False},
    )]



# --- web options -------------------------------------------------------------------


def test_merge_adds_no_web_options_without_web_support():
    merged = FakeCheck._merge(cli_options(web=True, port=9000), {})

    assert "web" not in merged
    assert "port" not in merged


def test_merge_carries_web_and_port_from_the_command_line():
    merged = WebCheck._merge(cli_options(web=True, port=9000), {})

    assert (merged["web"], merged["port"]) == (True, 9000)
    assert WebCheck._merge(cli_options(), {})["web"] is False
    assert WebCheck._merge(cli_options(), {})["port"] is None


def test_merge_rejects_fail_on_with_web():
    with pytest.raises(FakeError) as exc_info:
        WebCheck._merge(cli_options(web=True, fail_on="warn"), {})

    assert exc_info.value.message == "--fail-on cannot be used with --web"


def test_merge_drops_a_config_fail_on_in_web_mode():
    assert WebCheck._merge(cli_options(web=True), {"fail_on": "error"})["fail_on"] is None
    assert WebCheck._merge(cli_options(), {"fail_on": "error"})["fail_on"] == "error"
    assert WebCheck._merge(cli_options(fail_on="warn"), {})["fail_on"] == "warn"
