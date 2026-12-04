# Install guard
Apply topics 1, 4 and 6 to `install-guard.md` and remove their markers.

- **Check 5 (topic 1).** Count the command names of every installed map, whether
  or not the loader skips it. Ignore names that fail `command_name_is_valid`;
  an unparsable map claims nothing. Keep "the commands of the module being
  replaced never count". The refusal names the owner module and points to
  `tingle module list`. Add the rationale (an install never creates a collision
  that a later change can flip) and the rejected alternatives. Remove the #390
  marker under check 5.
- **Recovery step (topic 4).** Add `commands/vendor/.<name>.json.tingle-new` to
  what the recovery step deletes, next to `.tingle-new` and `.tingle-trash`
  (update the table, "Planted staging entries" and the `--check` simulation).
- **Check 4 (topic 6).** Add a refusal for a name whose map or folder is a
  symlink, with no flag to override it, pointing to `tingle module remove
  <name>`, which unlinks it. Update the table and the cross-references in
  "Planted staging entries" ("Symlinked vendor entries … belong to #390") and in
  the symlink-swap alternative.
- **Tests.** Add: a module colliding with a skipped map's command is refused
  (several skip reasons) and `--replace` of the broken module is accepted;
  `install --replace` over a symlinked folder or map is refused and writes
  nothing; the staged map alone is cleaned by the recovery step.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — check 4 row, check 5 rule and marker, recovery step, planted staging entries, tests.
