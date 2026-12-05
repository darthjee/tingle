"""Helpers shared by the rubycritic output-parser tests."""

from __future__ import annotations

import pytest

from code_check.rubycritic.output_parser import (
    OutputFormatError,
    parse,
)
from tests.code_check.rubycritic.sample_output import SENT


def _module(path, complexity=1.0, **extra):
    entry = {"path": path, "complexity": complexity, "rating": "A", "smells": [],
             "duplication": 0}
    entry.update(extra)
    return entry


def _reason(stdout, sent=SENT):
    with pytest.raises(OutputFormatError) as exc_info:
        parse(stdout, sent)
    return exc_info.value.reason
