# Agent scopes for `python/tests/shell/`
`python/tests/shell/` sits in the `python` agent's tree but belongs to the `shell` agent.

- `AGENTS.md`, `## Tools`: the `shell` line gains `python/tests/shell/` (the shell test harness), and the `python` line notes that `python/tests/shell/` belongs to `shell`.
- `.claude/agents/shell.md`, `## Your scope`: add `python/tests/shell/` (the shell test harness: pytest helpers, fixtures and tests that drive bash), linking `docs/agents/specs/module/README.md#test-harness`. Change the "Do NOT touch `python/` …" line to except `python/tests/shell/`, and `python/tests/conftest.py` for the `bash --version` report header only.
- `.claude/agents/python.md`: state that `python/tests/shell/` belongs to the `shell` agent.

## Files to Change
- `AGENTS.md` — the `shell` and `python` scope lines.
- `.claude/agents/shell.md` — scope and boundary exception.
- `.claude/agents/python.md` — the carve-out.
