"""Helpers and sample data shared by the js_complexity reporter tests."""

from __future__ import annotations

import io

from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.js_complexity.output_parser import FileResult, ParsedOutput
from code_check.js_complexity.reporter import Reporter
from code_check.palette import Palette


def _r(line, score, cyclo=2, lines=6, assessment="OK", dup=None):
    duplication = None if dup is None else {"lines": dup}
    return FileResult(line, score, cyclo, lines, assessment, duplication)


def _reporter(target, root=None, palette=None, thresholds=(50, 60, 75)):
    analyzer = FileAnalyzer(*thresholds)
    root = target if root is None else root
    return Reporter(analyzer, target, root, palette or Palette(io.StringIO()))


def _parsed(*results, parse_errors=None):
    return ParsedOutput(
        results={r.line: r for r in results}, parse_errors=dict(parse_errors or {})
    )
