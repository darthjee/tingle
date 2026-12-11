# Guide Plan: module: remove a module's Docker images

Main plan: [plan.md](plan.md)

## Shared contracts

The CLI surface, help lines, messages and exit codes in
[plan.md](plan.md#shared-contracts). Document the behaviour as the spec
(`docs/agents/specs/module/module-remove.md`, "Pruning images") states it.

## Implementation Steps

### Step 1 — Users: `--prune-images`

In `docs/guides/module.md`:

- Add `--prune-images` to the `remove` and `install` usage blocks and option
  lists.
- Replace the advice "remove and update leave images in the cache; run
  `docker image rm` / `docker image prune` yourself" with a short
  **Removing a module's images** section. It should cover:
  - what is removed and what is always kept (core images, images used by other
    modules, images used by containers);
  - that Docker must be running, otherwise nothing is removed;
  - previewing with `--check`;
  - the accepted risk: a module can list an image you also use outside tingle,
    so check the `--check` output first;
  - that old core tags after `tingle update` are not covered (#473).
- Add the new messages to the troubleshooting table: Docker not installed or
  not running, and `could not remove image`.

### Step 2 — Module authors: the `images` key

In the module-author section of `docs/guides/module.md`, document the optional
`images` key with an example. Declare every image your entry point pulls,
pinned as you run it. tingle never checks the key and only uses it for
`--prune-images` and `show`. Keep the existing Docker guidance (preflight,
pull, pins) and link it from there.

## Files to Change

- `docs/guides/module.md` — new flag, the pruning section, troubleshooting rows, and the `images` key for authors.

## Notes

- `docs/guides/README.md` needs no change, because the command list is
  unchanged.
