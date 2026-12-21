# Product Owner Plan: Add web version of code_check rubycritic

Main plan: [plan.md](plan.md)

## Shared contracts

Document the **Container invocation** and **JSON key** contracts of [plan.md](plan.md#shared-contracts) exactly as written there.

## Implementation Steps

### Step 1 — Image document

In `docs/agents/tingle-rubycritic-image.md`:

- **Contract**: keep the canonical batch line and add the web-mode line next to it. Replace "The entrypoint takes no arguments" with the `--html` argument, and describe the `/report` mount and why the report is generated in `/tmp/out` and then copied.
- **RubyCritic JSON contract**: add `html_report` to the fields and to the checks (`unexpected html_report`), and explain what an absent key means.
- **Runtime user and hardening**: `/report` is the only writable host path, in web mode only; the network stays off in both modes.
- **Smoke test**: the new `--html` cases.

### Step 2 — Architecture document

In `docs/agents/architecture.md`, in the `python/code_check/rubycritic/` list: add `report_server.py`, and update the `executor.py`, `docker_runner.py` and `output_parser.py` entries for web mode. State that `docker_check` is not involved.

## Files to Change

- `docs/agents/tingle-rubycritic-image.md` — the `--html` contract.
- `docs/agents/architecture.md` — module list.

## Notes

- Check the final code before writing: names in the plan are suggestions, except the contracts.
