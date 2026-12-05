"""Helpers shared by the rubycritic reporter tests."""

from __future__ import annotations

import io

from code_check.file_size.file_analyzer import FileAnalyzer
from code_check.palette import Palette
from code_check.rubycritic.output_parser import ParsedOutput
from code_check.rubycritic.reporter import Reporter

# The report header f-string (as in file_size's reporter).
HEADER = (
    f"{'Status':<16} {'Complexity':>10}  {'Rating':<6}  {'Smells':>6}  {'Duplication':>11}  File"
)


def _reporter(target, root=None, palette=None):
    analyzer = FileAnalyzer(10, 50, 100)
    root = target if root is None else root
    return Reporter(analyzer, target, root, palette or Palette(io.StringIO()))


def _parsed(results=None, parse_errors=None, score=83.23):
    return ParsedOutput(results or {}, parse_errors or {}, score)
