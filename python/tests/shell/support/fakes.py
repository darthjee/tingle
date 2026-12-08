"""Fake external commands: POSIX ``sh`` shims on ``PATH``, a call log and guards."""

from __future__ import annotations

import os
import re
import shlex
import shutil
from dataclasses import dataclass
from typing import TYPE_CHECKING

import pytest

from tests.shell.support.env import SYSTEM_PATH

if TYPE_CHECKING:
    from tests.shell.support.root import ShellEnv

MODES = ("spy", "rules", "replace")

# Commands that no test may call by accident (no network, no real repository).
GUARDED_COMMANDS = ("curl", "wget", "docker", "git")

# The tools the module write procedure calls through ``PATH`` (install-guard
# "Write procedure"): the only way a test injects a failure or an interruption
# between two write steps.
WRITE_TOOLS = ("mv", "cp", "rm")


@dataclass(frozen=True)
class Rule:
    """One behaviour of a fake, applied when the arguments match ``match``.

    ``match`` is a ``case`` glob over the arguments joined by single spaces:
    ``*`` and ``?`` are wildcards and every other character is literal. The
    actions run in order: write ``stderr``, ``kill -<signal> $PPID`` (TERM by
    default), ``sleep`` (seconds), then ``exit``. Without ``exit`` the call
    falls through to the real tool (spy and rules modes) or exits 0 (replace
    mode).
    """

    match: str
    exit: int | None = None
    stderr: str | None = None
    kill_parent: bool = False
    sleep: float | None = None
    signal: str = "TERM"


def _glob(pattern: str) -> str:
    """Quote ``pattern`` for a ``case`` label, keeping only ``*`` and ``?`` as wildcards."""
    parts = re.split(r"([*?])", pattern)
    return "".join(part if part in ("*", "?") else shlex.quote(part) for part in parts if part)


def _rule_lines(rule: Rule) -> list[str]:
    """Return the shell lines of one ``case`` branch."""
    lines = [f"  {_glob(rule.match) or chr(39) * 2})"]
    if rule.stderr is not None:
        lines.append(f"    printf '%s\\n' {shlex.quote(rule.stderr)} >&2")
    if rule.kill_parent:
        lines.append(f"    kill -{rule.signal} $PPID")
    if rule.sleep is not None:
        lines.append(f"    sleep {rule.sleep}")
    if rule.exit is not None:
        lines.append(f"    exit {int(rule.exit)}")
    lines.append("    ;;")
    return lines


def render_shim(
    layout: ShellEnv, name: str, mode: str, rules, real: str | None, body: str | None = None
) -> str:
    """Return the text of the ``sh`` shim of ``name``.

    ``body`` (replace mode only) is ``sh`` text run after the rules, in place
    of the final ``exit 0``: the behaviour of a fake that serves something.
    """
    log = layout.calls_dir / name
    lines = [
        "#!/bin/sh",
        f"printf '%s\\0' \"$#\" \"$@\" >> {shlex.quote(str(log))}",
    ]
    if rules:
        lines.append('case "$*" in')
        for rule in rules:
            lines.extend(_rule_lines(rule))
        lines.append("esac")
    if real:
        lines.append(f'exec {shlex.quote(real)} "$@"')
    elif body is not None:
        lines.append(body.rstrip("\n"))
    else:
        lines.append("exit 0")
    return "\n".join(lines) + "\n"


def fake_command(
    layout: ShellEnv, name: str, mode: str = "spy", rules=(), body: str | None = None
) -> str:
    """Write the shim of ``name`` into ``<tmp>/fakebin/`` (first on ``PATH``).

    ``spy`` logs the call, then runs the real tool; ``rules`` also applies
    ``rules`` first; ``replace`` has no real tool behind it: it runs ``body``
    (``sh`` text) when given, else exits 0. Returns the shim path.
    """
    if mode not in MODES:
        raise ValueError(f"unknown fake mode {mode!r}, expected one of {MODES}")
    if body is not None and mode != "replace":
        raise ValueError("a fake body needs replace mode")
    real = None
    if mode != "replace":
        real = shutil.which(name, path=SYSTEM_PATH)
        if not real:
            pytest.fail(
                f"cannot fake {name!r} in {mode} mode: no real {name} on {SYSTEM_PATH}",
                pytrace=False,
            )
    shim = layout.fakebin / name
    shim.write_text(render_shim(layout, name, mode, tuple(rules), real, body))
    shim.chmod(0o755)
    return str(shim)


def fail_on(match: str, status: int = 1, stderr: str | None = None) -> Rule:
    """Return a rule that makes the call fail with ``status`` when its arguments match."""
    return Rule(match, exit=status, stderr=stderr)


def term_parent_on(match: str) -> Rule:
    """Return a rule that sends TERM to the caller, then runs the real tool, on a match.

    The shim's parent is the shell that ran the tool, so a step of a write
    procedure run from the main shell is interrupted right there.
    """
    return Rule(match, kill_parent=True)


def kill_parent_on(match: str, signal: str = "KILL") -> Rule:
    """Return a rule that kills the caller with ``signal`` on a match, the tool not run.

    With ``KILL`` this is a crash between two write steps: no trap runs.
    """
    return Rule(match, kill_parent=True, signal=signal, exit=1)


def tool_rules(layout: ShellEnv, name: str, *rules: Rule) -> str:
    """Fake ``mv``, ``cp`` or ``rm`` with ``rules``; other calls run the real tool.

    Every call is logged (see ``calls``). The first matching rule wins, and a
    rule without ``exit`` falls through to the real tool. Returns the shim path.
    """
    if name not in WRITE_TOOLS:
        raise ValueError(f"tool_rules fakes only {WRITE_TOOLS}, not {name!r}")
    return fake_command(layout, name, "rules", rules)


def install_guards(layout: ShellEnv) -> None:
    """Replace the guarded commands with shims that fail with exit 127."""
    for name in GUARDED_COMMANDS:
        message = f"unexpected call to {name} in a test"
        fake_command(layout, name, "replace", [Rule("*", exit=127, stderr=message)])


def allow_command(layout: ShellEnv, name: str) -> None:
    """Remove the fake (typically a guard) of ``name`` so the real tool runs."""
    (layout.fakebin / name).unlink(missing_ok=True)


def calls(layout: ShellEnv, name: str) -> list[list[str]]:
    """Return the logged calls of ``name``, each as its exact list of arguments."""
    log = layout.calls_dir / name
    if not log.exists():
        return []
    tokens = [os.fsdecode(token) for token in log.read_bytes().split(b"\0")[:-1]]
    records, index = [], 0
    while index < len(tokens):
        argc = int(tokens[index])
        records.append(tokens[index + 1 : index + 1 + argc])
        index += 1 + argc
    return records
