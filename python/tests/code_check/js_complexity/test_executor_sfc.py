"""Single-file component tests (#326) for code_check.js_complexity.executor.

Docker and git are mocked: the fake container answers with the `SFC` sample,
so each test asserts on the files sent and on the report of the SFC rows.
"""

from __future__ import annotations

import json
from functools import partial

import pytest

from code_check.js_complexity.executor import CheckJsComplexity
from tests.code_check.js_complexity.sample_output import SFC, SFC_LINES
from tests.code_check.support.cli import run_exit_code
from tests.code_check.support.files import make_fixture_dir

pytestmark = pytest.mark.usefixtures("fake_git")

run = partial(run_exit_code, executor=CheckJsComplexity)


@pytest.fixture
def sfc_dir(tmp_path):
    """Create the single-file component tree, next to a stylesheet that must not be sent."""
    return make_fixture_dir(
        tmp_path / "fixture", (*SFC_LINES, "src/style.css"), "<template><p/></template>\n"
    )


def test_sfc_files_are_sent_on_stdin(sfc_dir, capsys, docker, monkeypatch):
    monkeypatch.setenv("NO_COLOR", "1")
    docker.configure(stdout=json.dumps(SFC))

    assert run([str(sfc_dir), "--image", "img"]) == 0

    assert docker.get().run_call()[1]["input"].decode().splitlines() == SFC_LINES


def test_sfc_rows_are_reported_under_the_original_path(
    sfc_dir, capsys, docker, monkeypatch
):
    monkeypatch.delenv("NO_COLOR", raising=False)
    docker.configure(stdout=json.dumps(SFC))

    assert run([str(sfc_dir), "--details", "--image", "img"]) == 0

    captured = capsys.readouterr()
    assert captured.out.splitlines()[6:13] == [
        "✅ OK              30.7      3     11      0  OK                 fixture/src/Cart.vue",
        f"{'':<16} cyclo   2  sloc    3  <anonymous>  (fixture/src/Cart.vue:13)",
        f"{'':<16} cyclo   1  sloc    2  addItem  (fixture/src/Cart.vue:17)",
        "✅ OK               0.0      -      -      0  -                  fixture/src/NoScript.vue",
        "⛔ PARSE              -      -      -      -  -                  fixture/src/Coffee.vue",
        "",
        "─" * 78,
    ]
    assert captured.err.splitlines() == [
        'Warning: cannot parse fixture/src/Coffee.vue: unsupported <script lang="coffee">',
    ]
