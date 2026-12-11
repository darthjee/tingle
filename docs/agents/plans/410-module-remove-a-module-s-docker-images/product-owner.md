# Product-owner Plan: module: remove a module's Docker images

Main plan: [plan.md](plan.md)

## Shared contracts

Write into the spec exactly what [plan.md](plan.md#shared-contracts) defines:
the `images` key row, the CLI surface and help text, the message table, the
exit-code additions and the selection algorithm. The executor protocol and
`MODULE_PRUNE_IMAGES` are implementation details. Mention them only where the
spec already documents the executor protocol (`module-install.md`, "The
`tingle module` command").

## Implementation Steps

### Step 1 — Update `docs/agents/specs/module/README.md`

- **Module metadata:** add the `images` row to the known-keys table, and add
  `images` to the "who reads which key" table: read by `remove --prune-images`
  and `install --replace --prune-images`, displayed by `show`. Update the
  `tingle module show` row so it also displays `images` as declared by the
  module author, one per line, with nothing shown when the key is absent or
  malformed. #415 implements `show`, so state that its implementation follows
  this spec.
- **Docker images → What tingle does:** replace "tingle neither knows nor checks
  which images a module uses" and "A module does not declare its images in the
  first version" with the #410 rule. Modules may declare `images`, the list is
  read only by opt-in pruning (and shown by `show`), and it is never checked.
  Keep the "check on declared image references was rejected" bullet, and add
  that the declaration failing safe (too few images listed → left in the cache)
  is why pruning may use an unchecked list.
- **Images left in the cache:** rewrite it. The default still never deletes
  images. `--prune-images` deletes declared images, using the selection
  algorithm and the guards. Old core tags are tracked in #473. Add the accepted
  risk: a module can declare an image the user uses outside tingle, with no
  container attached. The flag is opt-in, `--check` previews, and every removed
  ref is printed.
- **Dependency declaration alternatives:** add one line saying an `images` list
  was later adopted for pruning only (#410), and that `requires` stays deferred.
- **The `tingle module` surface:** update the usage block.
- **Exit codes:** add the rows from the contract.

### Step 2 — Update `module-remove.md` and `install-guard.md`

- `module-remove.md`: update the usage line and the flag table (add
  `--prune-images`). Add a section **Pruning images**, placed after the removal
  order, covering: when the list is read (after the drift guard, before
  deletion), the Docker preflight, the selection algorithm, the order (module
  first, then images), the output and messages, `--check` behaviour, and orphan
  or broken modules (no folder → `declares no images`). Replace the "never
  deletes Docker images … deferred to #410" paragraph with a link to that
  section, keeping "never by default".
- `install-guard.md` (replacement and the drift guard): add
  `--prune-images` on `--replace`. Old minus new by image ID, read before the
  write, Docker preflight before the write, images removed after a successful
  write, and the usage error without `--replace`.
- `module-install.md`: update the executor protocol lines if it lists them.

## Files to Change

- `docs/agents/specs/module/README.md` — metadata key, Docker images rules, images left in the cache, surface, exit codes, alternatives.
- `docs/agents/specs/module/module-remove.md` — usage, flag, new "Pruning images" section.
- `docs/agents/specs/module/install-guard.md` — `--replace --prune-images`.
- `docs/agents/specs/module/module-install.md` — executor protocol, if listed there.

## Notes

- Keep #375's wording that tingle never pulls or runs a module's images. #410
  only deletes, and only on request.
- `docs/agents/specs/module/` is temporary (#398 removes it). Nothing else under
  `docs/agents/` needs to change.
