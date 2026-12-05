"""Helpers and sample data shared by the php_complexity reporter tests."""

from __future__ import annotations

import io

from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.palette import Palette
from code_check.php_complexity.output_parser import FileResult, ParsedOutput
from code_check.php_complexity.reporter import Reporter


def _r(
    line, ccn, max_ccn=2, max_npath=4, min_mi=66.0, lloc=6, functions=None, duplication=None
):
    return FileResult(
        line, ccn, max_ccn, max_npath, min_mi, lloc, True,
        duplication=duplication, functions=functions,
    )


def _fn(name, line, ccn, npath=1):
    return {"name": name, "line": line, "ccn": ccn, "npath": npath}


def _unit(name, path, line, ccn, npath=1):
    return f"{'':<16} ccn {ccn:>3}  npath {npath:>7}  {name}  ({path}:{line})"


def _reporter(target, root=None, palette=None, thresholds=(20, 40, 60)):
    analyzer = FileAnalyzer(*thresholds)
    root = target if root is None else root
    return Reporter(analyzer, target, root, palette or Palette(io.StringIO()))


def _parsed(*results, parse_errors=None):
    return ParsedOutput(
        results={r.line: r for r in results}, parse_errors=dict(parse_errors or {})
    )
