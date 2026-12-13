# Issue: module: remove docs/agents/specs/module/

## Description
Fold the temporary module specs (parent #364) into durable documentation, then remove them. This is the last sub-issue of the split.

Specs: [`docs/agents/specs/module/`](https://github.com/darthjee/tingle/tree/main/docs/agents/specs/module) (`README.md` plus `catalog.md`, `install-guard.md`, `loader.md`, `module-install.md`, `module-list.md`, `module-remove.md`, `sources.md`, `technical-checks.md`).

## Depends on
- #393 (loader)
- #394 (install guard chain)
- #395 (`tingle module install`)
- #396 (`tingle module list`)
- #397 (`tingle module remove`)

All dependencies, and every other `module` sub-issue listed in `docs/agents/specs.md`, are closed.

## Problem
The spec folder is about 10.6k lines. The user guide `docs/guides/module.md` covers only user-facing behaviour. Agent-facing contracts (trust model, test harness, install lock, release guard and release mechanism, core images, technical checks, the loader contract) exist only in the spec. Deleting the folder as is would lose them.

Five permanent files also link into the folder (14 links), and those links would break:
- `docs/agents/architecture.md` (8 links)
- `docs/agents/tingle-release-zip.md` (2)
- `docs/agents/tingle-linux-image.md` (1)
- `docs/agents/folder-structure.md` (1)
- `.claude/agents/shell.md` (2)

## Expected Behavior
1. Check every normative point of the specs against `docs/guides/module.md`, the agent docs and the code.
2. User-facing points the guide is missing are added to `docs/guides/module.md`.
3. Agent-facing points that are still durable are folded into a new `docs/agents/module.md`. Small additions go into `docs/agents/architecture.md` where that file already owns the topic. Spec material that only described the process (merge order, sub-issue lists, resolved open questions) is dropped.
4. Every link into `docs/agents/specs/module/` from permanent files is repointed to where its content now lives: the guide, `docs/agents/module.md` or `architecture.md`.
5. `docs/agents/specs/module/` is removed.
6. The `module` row of `docs/agents/specs.md` is removed.
7. `docs/agents/module.md` is linked from the documentation index in `AGENTS.md` and `docs/agents/folder-structure.md` where agent docs are listed.
8. After the change, `grep -r "specs/module"` finds nothing outside `docs/agents/issues/` and `docs/agents/plans/`, whose historical files are not edited.

### Code divergences
When the code does not match the spec (a behaviour gap, not a documentation gap), this issue does not change the code. It opens one follow-up issue per divergence and documents the behaviour the code actually has. The removal is not blocked by these divergences.

## Out of scope
- Any code change: divergences go to follow-up issues.
- Editing historical files under `docs/agents/issues/` and `docs/agents/plans/`.

Responsible agent: `product-owner` (plus `architect` for the `.claude/agents/shell.md` and `AGENTS.md` link updates).
