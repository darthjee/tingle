"""Unit tests for code_check.js_complexity.output_parser (rejection reasons)."""

from __future__ import annotations

import copy

import pytest

from code_check.js_complexity.output_parser import (
    OutputFormatError,
    parse,
)
from tests.code_check.js_complexity.sample_output import (
    LINES,
    SAMPLE,
    dumps,
    sample,
)


def _reason(stdout, lines=LINES):
    with pytest.raises(OutputFormatError) as exc_info:
        parse(stdout, lines)
    return exc_info.value.reason


def _with_file(index, **changes):
    data = copy.deepcopy(SAMPLE)
    data["files"][index].update(changes)
    return dumps(data)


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
        {"fta": None, "jscpd": None, "escomplex": None},
        {"fta": 3, "jscpd": None, "escomplex": None},
        {"fta": "3.1.0", "escomplex": None},
        {"fta": "3.1.0", "jscpd": None},
        {"fta": "3.1.0", "jscpd": 5, "escomplex": None},
        {"fta": "3.1.0", "jscpd": None, "escomplex": False},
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
    assert _reason(dumps(), LINES + ["extra.js"]) == "files do not match the sent lines"


def test_files_too_long():
    assert _reason(dumps(), LINES[:-1]) == "files do not match the sent lines"


def test_files_path_mismatch():
    lines = list(LINES)
    lines[1], lines[0] = lines[0], lines[1]

    assert _reason(dumps(), lines) == "unexpected files entry: 0"


@pytest.mark.parametrize(
    ("index", "changes"),
    [
        (1, {"path": 3}),
        (1, {"parse_error": None}),
        (1, {"parse_error": 0}),
        (1, {"fta": []}),
        (1, {"fta": {"score": True, "cyclo": 1, "lines": 6, "assessment": "OK"}}),
        (1, {"fta": {"score": "7", "cyclo": 1, "lines": 6, "assessment": "OK"}}),
        (1, {"fta": {"score": 7, "cyclo": True, "lines": 6, "assessment": "OK"}}),
        (1, {"fta": {"score": 7, "cyclo": 1.0, "lines": 6, "assessment": "OK"}}),
        (1, {"fta": {"score": 7, "cyclo": -1, "lines": 6, "assessment": "OK"}}),
        (1, {"fta": {"score": 7, "cyclo": 1, "lines": False, "assessment": "OK"}}),
        (1, {"fta": {"score": 7, "cyclo": 1, "lines": -1, "assessment": "OK"}}),
        (1, {"fta": {"score": 7, "cyclo": 1, "lines": 6, "assessment": None}}),
        (1, {"fta": {"score": 7, "cyclo": 1, "lines": 6}}),
        (1, {"duplication": 0}),
        (1, {"duplication": {}}),
        (1, {"duplication": {"lines": -1}}),
        (1, {"duplication": {"lines": True}}),
        (1, {"duplication": {"lines": 1.5}}),
        (1, {"functions": {}}),
        (1, {"functions": [1]}),
        (1, {"functions": [{"name": 1, "line": 1, "cyclo": 1, "sloc": 1}]}),
        (1, {"functions": [{"name": "f", "line": 0, "cyclo": 1, "sloc": 1}]}),
        (1, {"functions": [{"name": "f", "line": 1, "cyclo": True, "sloc": 1}]}),
        (1, {"functions": [{"name": "f", "line": 1, "cyclo": 1}]}),
        (2, {"fta": {"score": 7, "cyclo": 1, "lines": 6, "assessment": "OK"}}),
        (2, {"duplication": {"lines": 0}}),
        (2, {"functions": []}),
    ],
)
def test_unexpected_files_entry(index, changes):
    assert _reason(_with_file(index, **changes)) == f"unexpected files entry: {index}"


def test_files_entry_not_an_object():
    data = sample()
    data["files"][3] = "latin1.js"

    assert _reason(dumps(data)) == "unexpected files entry: 3"


def test_missing_parse_error_key():
    data = sample()
    del data["files"][4]["parse_error"]

    assert _reason(dumps(data)) == "unexpected files entry: 4"


def test_first_bad_entry_is_reported():
    data = sample()
    data["files"][4]["fta"] = 1
    data["files"][1]["fta"] = 1

    assert _reason(dumps(data)) == "unexpected files entry: 1"


@pytest.mark.parametrize(
    "warnings",
    [
        None,
        {},
        ["x"],
        [{"tool": "eslint", "message": "m"}],
        [{"tool": "fta"}],
        [{"tool": "fta", "message": 1}],
        [{"tool": "fta", "message": "m", "path": None}],
        [{"message": "m"}],
    ],
)
def test_unexpected_warnings(warnings):
    assert _reason(dumps(sample(warnings=warnings))) == "unexpected warnings"


def test_missing_warnings():
    data = sample()
    del data["warnings"]

    assert _reason(dumps(data)) == "unexpected warnings"


@pytest.mark.parametrize("value", [None, 1, 0, "true", [], {}])
def test_bad_html_report(value):
    assert _reason(dumps(sample(html_report=value))) == "unexpected html_report"


def test_checks_run_in_spec_order():
    data = sample(tool_versions=None, files=None, warnings=None)

    assert _reason(dumps(data)) == "unexpected tool_versions"
    data["tool_versions"] = SAMPLE["tool_versions"]
    assert _reason(dumps(data)) == "files do not match the sent lines"
    data["files"] = SAMPLE["files"]
    assert _reason(dumps(data)) == "unexpected warnings"
    data["warnings"] = SAMPLE["warnings"]
    data["html_report"] = "yes"
    assert _reason(dumps(data)) == "unexpected html_report"
