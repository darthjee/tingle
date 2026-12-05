"""Fakes for git, file selection and file collection shared by the code_check executor tests."""

from __future__ import annotations

from code_check.docker_check.selection import Selection
from code_check.file_size.file_collector import FileCollector
from code_check.file_size.git_ignore import GitIgnore


def stub_git_ignore(monkeypatch, result=None) -> dict:
    """Stub `GitIgnore.ignored_paths` (no real git); return `{"result", "calls"}` state."""
    state = {"calls": [], "result": result}

    def ignored_paths(root):
        state["calls"].append(root)
        return state["result"]

    monkeypatch.setattr(GitIgnore, "ignored_paths", staticmethod(ignored_paths))
    return state


def spy_file_collector(monkeypatch) -> dict:
    """Record what `FileCollector` is built with; collection still runs for real.

    The returned dict holds `excludes`, `extensions` and every keyword argument
    (`ignore`, `include`, `gitignore`, ...).
    """
    seen = {}
    real_init = FileCollector.__init__

    def spy_init(self, excludes, extensions, **kwargs):
        seen.update(kwargs, excludes=excludes, extensions=extensions)
        real_init(self, excludes, extensions, **kwargs)

    monkeypatch.setattr(FileCollector, "__init__", spy_init)
    return seen


class SelectionSpy:
    """Stand-in for `select_files`: selects nothing and records the kwargs it received."""

    def __init__(self):
        self.seen = {}

    def __call__(self, target, root, **kwargs):
        self.seen.update(kwargs)
        return Selection(root, [], [])

    def install(self, monkeypatch, module) -> dict:
        """Replace `module.select_files` with this spy; return the recorded kwargs."""
        monkeypatch.setattr(module, "select_files", self)
        return self.seen
