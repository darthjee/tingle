# Guide Plan: update: remove old core Docker image tags after tingle update

Main plan: [plan.md](plan.md)

## Shared contracts

Relies on the flag, messages and minimum version (1.1.0) in [plan.md#shared-contracts](plan.md#shared-contracts).

## Implementation Steps

### Step 1 — Document --prune-images in the update guide
In `docs/guides/update.md`:
- Usage (l.49) and Options (l.119): add `--prune-images`.
- New section "Removing old core images": what is removed (release tags of the four core repositories other than the installed one, including newer tags left by a downgrade); what is kept (module-declared images, images used by containers, untagged images, non-release tags); the Docker requirement and its refusal; that removal happens only after a successful update, also when already up to date; `--check` output; exit 1 when a removal fails while the update stays.
- Note that the flag is available from 1.1.0: the first update from an older install runs without it, then `tingle update --prune-images` cleans up.
- Examples (l.311): `tingle update --prune-images`, `tingle update --check --prune-images`.
- Troubleshooting (l.641): the "needs Docker" refusals and the "could not remove image" warning.

## Files to Change
- `docs/guides/update.md` — flag, new section, examples, troubleshooting
