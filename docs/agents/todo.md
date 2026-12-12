# TODO

Outstanding setup items to fill in once the repo has real scripts and tooling
in place.

## Lint/check commands per agent

Shell linting is already in place (`.shellcheckrc`,
`.claude/scripts/check_shell.sh`, `make lint-shell`). The remaining agents
still need their linters set up; once they are, wire each into a
`.claude/scripts/check_<agent-name>.sh`:

- `node` — `npx eslint node/`
- `cli` — check command for `bin/` entry points (TBD once conventions are set)
