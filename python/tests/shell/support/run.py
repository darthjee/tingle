"""Runners for the shell under test: ``run_tingle`` and ``call_fn``."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from tests.shell.support.env import base_env

if TYPE_CHECKING:
    from tests.shell.support.root import ShellEnv

DEFAULT_TIMEOUT = 30


@dataclass(frozen=True)
class Result:
    """Exit code and captured output of a run."""

    code: int
    stdout: str
    stderr: str


def _run(command, layout, env, timeout, cwd) -> Result:
    """Run ``command`` in the sandbox, with the empty base environment plus ``env``."""
    full_env = {**base_env(layout), **(env or {})}
    completed = subprocess.run(
        command,
        env=full_env,
        cwd=str(cwd or layout.tmp),
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return Result(completed.returncode, completed.stdout, completed.stderr)


def run_tingle(layout, args, root=None, env=None, timeout=DEFAULT_TIMEOUT, cwd=None) -> Result:
    """Run ``<root>/bin/tingle`` (the layout's copied root by default) with ``args``."""
    tingle = Path(root or layout.root) / "bin" / "tingle"
    return _run([str(tingle), *args], layout, env, timeout, cwd)


def call_fn(
    layout: ShellEnv, script, fn, *args, env=None, timeout=DEFAULT_TIMEOUT, cwd=None
) -> Result:
    """Source ``script`` in a fresh bash and call ``fn`` with ``args``."""
    command = [
        "bash",
        "-c",
        'source "$1"; shift; "$@"',
        "call_fn",
        str(script),
        fn,
        *map(str, args),
    ]
    return _run(command, layout, env, timeout, cwd)


def run_script(layout, script, *args, env=None, timeout=DEFAULT_TIMEOUT, cwd=None) -> Result:
    """Run the executable ``script`` directly with ``args``, in the sandbox."""
    return _run([str(script), *map(str, args)], layout, env, timeout, cwd)
