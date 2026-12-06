"""Bash completion driver: sources a root's completion scripts and reads ``COMPREPLY``.

``complete(layout, words, root=None)`` runs a fresh bash that sources
``completions/bash/tingle.sh`` and ``completions/bash/commands.sh`` of the root,
sets ``COMP_WORDS`` to ``tingle <words...>`` and ``COMP_CWORD`` to the last
word, calls the level-one function (one word) or the level-two function (more
words), and prints ``COMPREPLY`` one entry per line.
"""

from __future__ import annotations

import shlex
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from tests.shell.support import run

if TYPE_CHECKING:
    from tests.shell.support.root import ShellEnv

DRIVER = """#!/usr/bin/env bash
source {root}/completions/bash/tingle.sh
source {root}/completions/bash/commands.sh

complete_words() {{
    COMP_WORDS=(tingle "$@")
    COMP_CWORD=$#
    COMPREPLY=()
    if [ $# -eq 1 ]; then
        _tingle_complete_command_names
    else
        _tingle_complete_command_args
    fi
    [ ${{#COMPREPLY[@]}} -eq 0 ] || printf '%s\\n' "${{COMPREPLY[@]}}"
}}
"""


@dataclass(frozen=True)
class Completion:
    """The suggestions of one completion, its exit code and what it wrote on stderr."""

    code: int
    words: tuple[str, ...]
    stderr: str


def driver(layout: ShellEnv, root: Path | None = None) -> Path:
    """Write the completion driver for ``root`` (the copied root by default) and return it."""
    root = Path(root or layout.root)
    path = layout.tmp / f"complete_{abs(hash(str(root)))}.sh"
    path.write_text(DRIVER.format(root=shlex.quote(str(root))))
    return path


def complete(layout: ShellEnv, *words: str, root: Path | None = None, env=None) -> Completion:
    """Complete ``tingle <words...>`` (the last word is the one being completed)."""
    result = run.call_fn(layout, driver(layout, root), "complete_words", *words, env=env)
    return Completion(result.code, tuple(result.stdout.splitlines()), result.stderr)
