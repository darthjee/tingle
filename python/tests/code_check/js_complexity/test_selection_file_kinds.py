"""Unit tests for code_check.js_complexity.selection: SFC, declaration and minified files."""

from __future__ import annotations

from pathlib import Path

import pytest

from code_check.js_complexity.constants import Constants
from code_check.js_complexity.selection import (
    Selection,
    is_declaration,
    is_minified,
    select_files,
)

pytestmark = pytest.mark.usefixtures("fake_git")


def _touch(root, *rel_paths, content="const a = 1;\n"):
    for rel in rel_paths:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content)


# --- single-file components --------------------------------------------------------


def _mixed_case(ext):
    return ext[:2].upper() + ext[2:]


@pytest.mark.parametrize("ext", Constants.SFC_EXTENSIONS)
@pytest.mark.parametrize("case", [str.lower, str.upper, _mixed_case])
def test_each_sfc_extension_in_any_case_is_selected(tmp_path, ext, case):
    name = f"Cart{case(ext)}"
    _touch(tmp_path, name, "README.md", "style.css", "index.html")

    assert select_files(tmp_path, tmp_path).lines == [name]


@pytest.mark.parametrize("ext", Constants.SFC_EXTENSIONS)
def test_sfc_single_file_is_selected(tmp_path, ext):
    _touch(tmp_path, f"Cart{ext}", "other.ts")

    assert select_files(tmp_path / f"Cart{ext}", tmp_path).lines == [f"Cart{ext}"]


def test_sfc_files_are_selected_with_core_files(tmp_path):
    _touch(
        tmp_path,
        "src/Cart.vue", "src/store.ts", "src/main.js",
        "src/Counter.svelte", "src/pages/Page.astro", "src/style.css",
    )

    assert select_files(tmp_path, tmp_path).lines == [
        "src/Cart.vue", "src/Counter.svelte", "src/main.js",
        "src/pages/Page.astro", "src/store.ts",
    ]


def test_sfc_and_its_ts_twin_are_both_selected(tmp_path):
    _touch(tmp_path, "Cart.vue", "Cart.vue.ts")

    assert select_files(tmp_path, tmp_path).lines == ["Cart.vue", "Cart.vue.ts"]


@pytest.mark.parametrize("name", ["Cart.min.vue", "Cart.d.vue"])
def test_no_skip_rule_applies_to_sfc_files(tmp_path, name):
    _touch(tmp_path, name)

    assert select_files(tmp_path, tmp_path).lines == [name]


def test_directory_lines_are_sorted_posix_and_relative(tmp_path):
    _touch(tmp_path, "z.js", "src/b.ts", "src/a.tsx", "ext/UPPER.JS", "notes.txt")

    selection = select_files(tmp_path, tmp_path)

    assert selection == Selection(
        tmp_path, ["ext/UPPER.JS", "src/a.tsx", "src/b.ts", "z.js"], []
    )


# --- declaration files -------------------------------------------------------------


@pytest.mark.parametrize("name", ["types.d.ts", "a.d.mts", "b.d.cts", "C.D.TS", "x.D.Mts"])
def test_declaration_files_are_skipped_in_a_directory(tmp_path, name):
    _touch(tmp_path, f"ext/{name}", "keep.ts")

    assert select_files(tmp_path, tmp_path) == Selection(tmp_path, ["keep.ts"], [])


@pytest.mark.parametrize("name", ["types.d.ts", "a.d.mts", "b.d.cts"])
def test_declaration_single_file_selects_nothing(tmp_path, name):
    _touch(tmp_path, name)

    assert select_files(tmp_path / name, tmp_path).lines == []


@pytest.mark.parametrize(
    ("name", "expected"),
    [("a.d.ts", True), ("A.D.CTS", True), ("a.ts", False), ("d.ts", False), ("a.d.tsx", False)],
)
def test_is_declaration(name, expected):
    assert is_declaration(Path("dir") / name) is expected


# --- minified bundles --------------------------------------------------------------


def test_minified_suffixes():
    assert Constants.MINIFIED_SUFFIXES == (".min.js", ".min.mjs", ".min.cjs")


@pytest.mark.parametrize(
    ("name", "expected"),
    [
        ("a.min.js", True),
        ("a.min.mjs", True),
        ("a.min.cjs", True),
        ("A.MIN.JS", True),
        ("A.MIN.MJS", True),
        ("A.MIN.CJS", True),
        ("a.Min.Js", True),
        ("a.mIn.mJS", True),
        ("a.MiN.cjS", True),
        ("a.min.ts", False),
        ("app.js", False),
        ("min.js", False),
    ],
)
def test_is_minified(name, expected):
    assert is_minified(Path("dir") / name) is expected


@pytest.mark.parametrize(
    "name", ["app.min.js", "a.min.mjs", "b.min.cjs", "C.MIN.JS", "d.Min.Mjs"]
)
def test_minified_files_are_skipped_in_a_directory_by_default(tmp_path, name):
    _touch(tmp_path, f"ext/{name}", "keep.js")

    assert select_files(tmp_path, tmp_path) == Selection(tmp_path, ["keep.js"], [])


def test_minified_files_are_kept_when_skip_minified_is_false(tmp_path):
    _touch(tmp_path, "app.min.js", "lib/B.MIN.MJS", "c.min.cjs", "keep.js")

    selection = select_files(tmp_path, tmp_path, skip_minified=False)

    assert selection.lines == ["app.min.js", "c.min.cjs", "keep.js", "lib/B.MIN.MJS"]


def test_skip_minified_false_still_skips_declaration_files(tmp_path):
    _touch(tmp_path, "app.min.js", "types.d.ts")

    assert select_files(tmp_path, tmp_path, skip_minified=False).lines == ["app.min.js"]


def test_min_ts_is_not_minified(tmp_path):
    _touch(tmp_path, "a.min.ts", "b.min.js")

    assert select_files(tmp_path, tmp_path).lines == ["a.min.ts"]


def test_include_does_not_rescue_minified_files(tmp_path):
    _touch(tmp_path, "app.min.js", "lib/b.min.js", "keep.js")

    assert select_files(tmp_path, tmp_path, include=["**/*.min.js"]).lines == []


def test_minified_single_file_selects_nothing_by_default(tmp_path):
    _touch(tmp_path, "bundle.min.js")

    assert select_files(tmp_path / "bundle.min.js", tmp_path).lines == []


def test_minified_single_file_is_kept_when_skip_minified_is_false(tmp_path):
    _touch(tmp_path, "bundle.min.js")

    selection = select_files(tmp_path / "bundle.min.js", tmp_path, skip_minified=False)

    assert selection.lines == ["bundle.min.js"]
