"""A minimal fake Docker-backed check used to drive code_check.docker_check.executor.DockerCheck.

No Docker, no config file outside HOME and no git: the hooks return canned data. Tests reset
the mutable class state through the `reset_fake` fixture in this directory's conftest.py.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import ClassVar

from code_check.config import ConfigError
from code_check.docker_check.errors import DockerCheckError
from code_check.docker_check.executor import DockerCheck
from code_check.docker_check.selection import Selection
from code_check.file_size.file_analyzer import FileAnalyzer


class FakeError(DockerCheckError):
    """The fake check's error class."""


FLAGS: list[dict] = [
    {"name": "path", "type": str, "help": "file or directory"},
    {"name": "--warn", "type": float, "default": None, "help": "warn"},
    {"name": "--error", "type": float, "default": None, "help": "error"},
    {"name": "--critical", "type": float, "default": None, "help": "critical"},
    {"name": "--top", "type": int, "default": None, "help": "top"},
    {
        "name": "--fail-on", "type": str, "choices": ["warn", "error", "critical"],
        "default": None, "help": "gate",
    },
    {"name": "--image", "type": str, "default": None, "help": "image"},
    {"name": "--exclude", "type": str, "default": None, "help": "exclude"},
    {"name": "--no-default-excludes", "action": "store_true", "help": "no defaults"},
    {"name": "--no-gitignore", "action": "store_true", "help": "no gitignore"},
    {"name": "--ignore", "type": str, "action": "append", "default": None, "help": "ignore"},
    {"name": "--include", "type": str, "action": "append", "default": None, "help": "include"},
    {"name": "--no-config", "action": "store_true", "help": "no config"},
]


class FakeCheck(DockerCheck):
    """A minimal Docker-backed check: no `details` option, canned selection and results."""

    PROG = "tingle code_check fake"
    FLAGS = FLAGS
    CONFIG_SECTION = "fake"
    SINGLE_DEFAULTS: ClassVar[dict] = {
        "warn": 10, "error": 20, "critical": 40, "top": 0, "fail_on": None, "image": None,
    }
    LIST_KEYS = ("ignore", "include")
    THRESHOLD_KEYS = ("warn", "error", "critical")
    DEFAULT_EXCLUDES: ClassVar[list[str]] = ["node_modules", "dist"]
    NO_FILES_MESSAGE = "No fake files found for analysis."
    error_class = FakeError

    lines: ClassVar[list[str]] = ["a.js"]
    scores: ClassVar[list[float]] = [5]
    calls: ClassVar[list] = []

    @staticmethod
    def validate_config(section, path):
        if not isinstance(section, dict):
            raise ConfigError(f"{path}: 'fake' must be an object")
        return section

    @classmethod
    def _select_files(cls, target, root, **kwargs):
        cls.calls.append(("select", target, root, kwargs))
        return Selection(root, list(cls.lines), [])

    @staticmethod
    def _gate_value(result):
        return result.score

    def _execute(self, options, config_file=None):
        target, root = self._resolve_target(options["path"])
        out = SimpleNamespace(CYAN="", BOLD="", RESET="", DIM="", YELLOW="")
        self._print_header(out, target, options, options["image"] or "fake:1", config_file)
        self._select(out, target, root, options)
        analyzer = FileAnalyzer(options["warn"], options["error"], options["critical"])
        results = [SimpleNamespace(score=s) for s in self.scores]
        return 2 if self._gate_failed(analyzer, results, options["fail_on"]) else 0


class DetailsCheck(FakeCheck):
    """The fake check with a `details` option."""

    SINGLE_DEFAULTS: ClassVar[dict] = {**FakeCheck.SINGLE_DEFAULTS, "details": None}



def resolved_options(**overrides) -> dict:
    """Return a resolved-options dict (as `_merge` produces) with `overrides` applied."""
    options = {"warn": 1, "error": 2, "critical": 3, "top": 0, "image": None}
    options.update(overrides)
    return options


class WebCheck(FakeCheck):
    """The fake check with the command-line-only `--web` and `--port` options."""

    WEB = True
