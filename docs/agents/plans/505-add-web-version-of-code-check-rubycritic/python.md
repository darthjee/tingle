# Python Plan: Add web version of code_check rubycritic

Main plan: [plan.md](plan.md)

## Shared contracts

- Call the image exactly as in the **Container invocation** contract of [plan.md](plan.md#shared-contracts). The batch argument list must not change.
- Read `html_report` as in the **JSON key** contract.
- Produce the flags, messages and exit statuses of the **User-facing surface** table, word for word.

## Steps

- [01 — Flags and option rules](python/01-flags-and-option-rules.md)
- [02 — Runner and output parser](python/02-runner-and-output-parser.md)
- [03 — Report server](python/03-report-server.md)
- [04 — Web flow in the executor](python/04-web-flow-in-the-executor.md)

## CI Checks

- `python`: `ruff check .` (CI job: `lint`)
- `python`: `make tests-main` (CI job: `tests`)

## Notes

- `python/code_check/docker_check/` and `python/code_check/rubycritic/config.py` do not change. The `docker_check`, `js_complexity` and `php_complexity` suites must stay green without edits.
- Standard library only.
- End-to-end check, once the `shell` work is in: `make rubycritic-image`, then `tingle code_check rubycritic docker/rubycritic/fixture --web --image tingle_rubycritic:dev`. Open the URL, press `Ctrl+C`, and check exit `0`, no container in `docker ps` and no leftover temporary folder. Repeat with `Ctrl+C` during the analysis, and once with `--image darthjee/tingle_rubycritic:1.0.0` for the old-image error.
- `Ctrl+C` during the analysis relies on the `docker` client forwarding the signal to the container. If the manual check shows a container that keeps running, stop it explicitly from the runner.
- With rootless Docker on Linux the container may not be able to write to the temporary folder. The run then fails with the image's own error. This is an accepted limitation.
