"""Unit tests for code_check.php_complexity.output_parser (rejection reasons)."""

from __future__ import annotations

import copy

import pytest

from code_check.php_complexity.output_parser import (
    OutputFormatError,
    parse,
)
from tests.code_check.php_complexity.sample_output import (
    LINES,
    SAMPLE,
    dumps,
    entry,
    output,
    sample,
)

PDEPEND = {"ccn": 2, "max_ccn": 2, "max_npath": 2, "min_mi": 79.5, "lloc": 2}


def _reason(stdout, lines=LINES):
    with pytest.raises(OutputFormatError) as exc_info:
        parse(stdout, lines)
    return exc_info.value.reason


def _with_file(index, **changes):
    data = copy.deepcopy(SAMPLE)
    data["files"][index].update(changes)
    return dumps(data)


def _pdepend(**changes):
    data = dict(PDEPEND)
    data.update(changes)
    return data


# --- reasons -----------------------------------------------------------------------


def test_invalid_json():
    assert _reason("not json").startswith("invalid JSON: ")


@pytest.mark.parametrize("stdout", ["[]", "1", '"x"', "null"])
def test_not_an_object(stdout):
    assert _reason(stdout) == "expected a JSON object"


@pytest.mark.parametrize(
    "versions",
    [
        None,
        [],
        {},
        {"php": None, "pdepend": "3.0.0", "jscpd": None},
        {"php": 8, "pdepend": "3.0.0", "jscpd": None},
        {"php": "8.5.11", "pdepend": None, "jscpd": None},
        {"php": "8.5.11", "jscpd": None},
        {"php": "8.5.11", "pdepend": "3.0.0"},
        {"php": "8.5.11", "pdepend": "3.0.0", "jscpd": 5},
        {"php": "8.5.11", "pdepend": "3.0.0", "jscpd": False},
    ],
)
def test_unexpected_tool_versions(versions):
    assert _reason(dumps(sample(tool_versions=versions))) == "unexpected tool_versions"


def test_missing_tool_versions():
    data = sample()
    del data["tool_versions"]

    assert _reason(dumps(data)) == "unexpected tool_versions"


@pytest.mark.parametrize("files", [None, {}, "x"])
def test_files_not_a_list(files):
    assert _reason(dumps(sample(files=files))) == "files do not match the sent lines"


def test_files_too_short():
    assert _reason(dumps(), LINES + ["extra.php"]) == "files do not match the sent lines"


def test_files_too_long():
    assert _reason(dumps(), LINES[:-1]) == "files do not match the sent lines"


def test_files_path_mismatch():
    lines = list(LINES)
    lines[1], lines[0] = lines[0], lines[1]

    assert _reason(dumps(), lines) == "unexpected files entry: 0"


@pytest.mark.parametrize(
    ("index", "changes"),
    [
        (0, {"path": 3}),
        (0, {"parse_error": None}),
        (0, {"parse_error": 0}),
        (0, {"pdepend": []}),
        (0, {"pdepend": _pdepend(ccn=True)}),
        (0, {"pdepend": _pdepend(ccn="2")}),
        (0, {"pdepend": _pdepend(ccn=2.0)}),
        (0, {"pdepend": _pdepend(ccn=-1)}),
        (0, {"pdepend": _pdepend(max_ccn=0)}),
        (0, {"pdepend": _pdepend(max_ccn=True)}),
        (0, {"pdepend": _pdepend(max_npath=0)}),
        (0, {"pdepend": _pdepend(max_npath=1.5)}),
        (0, {"pdepend": _pdepend(min_mi="80")}),
        (0, {"pdepend": _pdepend(min_mi=True)}),
        (0, {"pdepend": _pdepend(lloc=None)}),
        (0, {"pdepend": _pdepend(lloc=-1)}),
        (0, {"pdepend": _pdepend(lloc=False)}),
        (0, {"pdepend": {k: v for k, v in PDEPEND.items() if k != "max_ccn"}}),
        (0, {"pdepend": {k: v for k, v in PDEPEND.items() if k != "max_npath"}}),
        (0, {"pdepend": {k: v for k, v in PDEPEND.items() if k != "min_mi"}}),
        (0, {"pdepend": {k: v for k, v in PDEPEND.items() if k != "lloc"}}),
        (0, {"duplication": 0}),
        (0, {"duplication": {}}),
        (0, {"duplication": {"lines": -1}}),
        (0, {"duplication": {"lines": True}}),
        (0, {"duplication": {"lines": 1.5}}),
        (0, {"functions": {}}),
        (0, {"functions": [1]}),
        (0, {"functions": [{"name": 1, "line": 1, "ccn": 1, "npath": 1}]}),
        (0, {"functions": [{"name": "f", "line": 0, "ccn": 1, "npath": 1}]}),
        (0, {"functions": [{"name": "f", "line": 1, "ccn": True, "npath": 1}]}),
        (0, {"functions": [{"name": "f", "line": 1, "ccn": 1, "npath": 0}]}),
        (0, {"functions": [{"name": "f", "line": 1, "ccn": 1}]}),
        (6, {"pdepend": PDEPEND}),
        (6, {"duplication": {"lines": 0}}),
        (6, {"functions": []}),
    ],
)
def test_unexpected_files_entry(index, changes):
    assert _reason(_with_file(index, **changes)) == f"unexpected files entry: {index}"


def test_files_entry_not_an_object():
    data = sample()
    data["files"][3] = "Modern.php"

    assert _reason(dumps(data)) == "unexpected files entry: 3"


def test_missing_parse_error_key():
    data = sample()
    del data["files"][4]["parse_error"]

    assert _reason(dumps(data)) == "unexpected files entry: 4"


def test_first_bad_entry_is_reported():
    data = sample()
    data["files"][4]["pdepend"] = 1
    data["files"][1]["pdepend"] = 1

    assert _reason(dumps(data)) == "unexpected files entry: 1"


def test_functions_with_big_npath_are_accepted():
    big = 2**60
    data = output(
        [entry("a.php", 3, functions=[{"name": "f", "line": 1, "ccn": 3, "npath": big}])]
    )

    assert parse(dumps(data), ["a.php"]).results["a.php"].functions[0]["npath"] == big


@pytest.mark.parametrize(
    "warnings",
    [
        None,
        {},
        ["x"],
        [{"tool": "fta", "message": "m"}],
        [{"tool": "phpmd", "message": "m"}],
        [{"tool": "php"}],
        [{"tool": "php", "message": 1}],
        [{"tool": "pdepend", "message": "m", "path": None}],
        [{"message": "m"}],
    ],
)
def test_unexpected_warnings(warnings):
    assert _reason(dumps(sample(warnings=warnings))) == "unexpected warnings"


def test_missing_warnings():
    data = sample()
    del data["warnings"]

    assert _reason(dumps(data)) == "unexpected warnings"


def test_checks_run_in_spec_order():
    data = sample(tool_versions=None, files=None, warnings=None)

    assert _reason(dumps(data)) == "unexpected tool_versions"
    data["tool_versions"] = SAMPLE["tool_versions"]
    assert _reason(dumps(data)) == "files do not match the sent lines"
    data["files"] = SAMPLE["files"]
    assert _reason(dumps(data)) == "unexpected warnings"
