# Product-owner Plan: update: remove old core Docker image tags after tingle update

Main plan: [plan.md](plan.md)

## Shared contracts

Relies on `install/docker.sh`, `install/core_images.sh`, `shell/update/after_pull.sh` and `TINGLE_UPDATE_PRUNE_IMAGES` from [plan.md#shared-contracts](plan.md#shared-contracts).

## Implementation Steps

### Step 1 — Agent docs for the new files and flow
- `docs/agents/folder-structure.md` (l.9): list `install/docker.sh` (shared Docker helpers, sourced by module.sh, core_images.sh, the update executor and the installer), `install/core_images.sh` and `shell/update/after_pull.sh`. Fix the statement that only module.sh is never sourced by the installer.
- `docs/agents/architecture.md` (install section) and `docs/agents/tingle-release-zip.md` (update flow l.73-134, l.263-287): the `TINGLE_UPDATE_PRUNE_IMAGES` handoff, the prune after `update_wire`, the git post-pull script, and the exit status.
- `docs/agents/specs/module/install-guard.md` (l.788) and `module-remove.md` (l.257): one line saying that the Docker preflight and removal helpers now live in `install/docker.sh`, shared with `tingle update --prune-images` (#473); the behaviour is unchanged.

### Step 2 — Ownership of install/
Record in `AGENTS.md` / `.claude/agents/shell.md` that `install/*.sh` belongs to the `shell` agent, closing the ownership gap found while planning.

## Files to Change
- `docs/agents/folder-structure.md`, `docs/agents/architecture.md`, `docs/agents/tingle-release-zip.md` — new files and flow
- `docs/agents/specs/module/install-guard.md`, `docs/agents/specs/module/module-remove.md` — pointer to the shared helper
- `AGENTS.md`, `.claude/agents/shell.md` — install/ ownership
