# Product-owner Plan: Add web version of code_check js_complexity

Main plan: [plan.md](plan.md)

## Shared contracts

See [plan.md](plan.md#shared-contracts): the `--html` argument, `/report` mount, `html_report` key and report folder layout; the shared `docker_check` report server and runner logic.

## Implementation Steps

### Step 1 — Update the image contract

In `docs/agents/tingle-js-complexity-image.md` document the `--html` argument, the writable `/report` mount (and that nothing else is written outside `/tmp`), the `html_report` key with its three states, the jscpd HTML copy and the staged-name rewrite (and its failure handling as a `jscpd` warning), and the jscpd 5.4.1 pin caveat. Follow the structure of the `--html` section of `docs/agents/tingle-rubycritic-image.md`.

### Step 2 — Update the architecture doc

In `docs/agents/architecture.md` describe the shared `docker_check/report_server.py` and the report-folder logic of `docker_check/docker_runner.py`, the rubycritic thin bindings, the js_complexity web flow (`web_report.py`, `--web`/`--port`, `html_report`), and the web-mode exit codes, next to the rubycritic web section added in #505.

## Files to Change

- `docs/agents/tingle-js-complexity-image.md` — `--html`, `/report`, `html_report`, name rewrite.
- `docs/agents/architecture.md` — shared server/runner, js_complexity web flow.

## Notes

- Do not edit the issue or plan files; do not touch `docs/guides/` (the guide agent's).
