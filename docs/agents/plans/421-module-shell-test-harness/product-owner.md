# Product-owner Plan: module: shell test harness

Main plan: [plan.md](plan.md)

## Shared contracts

Relies on the layout and lanes in [plan.md](plan.md#shared-contracts): `python/tests/shell/`, the two compose services, `make tests` / `tests-main` / `tests-bash32`, and `TINGLE_REPO_ROOT`.

## Implementation Steps

### Step 1 — Document the shell test folder
In `docs/agents/architecture.md`, "Test folder location", add a paragraph:
- `python/tests/shell/` holds the shell test harness: pytest driving `bin/tingle`, `install/` and sourced scripts through `subprocess`. It is owned by the `shell` agent although it sits under `python/`.
- It runs in two lanes: `make tests-main` (Debian, bash 5, the whole suite) and `make tests-bash32` (Alpine, bash 3.2.57, busybox, `tests/shell` only). `make tests` runs both.
- It needs `TINGLE_REPO_ROOT`, set only by the compose services, so the shell tests error when run outside the images.
- Link `docs/agents/specs/module/README.md#test-harness` for the normative rules and the alternatives.

## Files to Change
- `docs/agents/architecture.md` — the "Test folder location" paragraph.

## Notes
- Keep it short: the spec is the normative source, and this paragraph only locates the folder and the commands.
