# README: surface section, integrity record, resolved row

Make `README.md` hold the shared contracts of the `tingle module` surface, and close #381 in the open-questions tables.

1. **New section `## The tingle module surface`**, placed after `## Exit codes` and before `## Trust model`. It holds:
   - the full usage block from the issue's *Subcommands* section (`list`, `install [--check] [--replace [--force]] …`, `remove [--check] [--force] <name>`, `check [<name>...]`, `show <name> | <source>/<name>`, `refresh`, `source …`);
   - flag syntax: flags belong to the subcommand, any order, `--` ends parsing, long forms only, unknown flag left to #389;
   - `### Replacement and the drift guard`: `--replace` semantics, `--force` meaning (same as `tingle update --force`), no prompt, `TINGLE_ASSUME_YES` unused, and the drift definition (changed or missing recorded file; extra files are not drift). Missing, corrupt or unknown-`format` record: `--replace` needs `--force`, `remove` does not;
   - `### Dry run (--check)`: the rules from the issue, including the note on `install --check` vs `tingle module check`;
   - `### tingle module check`: behaviour, exit status (0 vs non-zero, numbers to #389), read-only, and implementation by #414;
   - `### tingle module show`: behaviour, edge case 12, and implementation by #415;
   - `### Output and message conventions`: stdout vs stderr, the `tingle module <sub>: ` prefix, `!` and `→`, `LC_ALL=C` order, `Would …` lines, the human format not being a stable interface;
   - `### Untrusted text on the terminal`: control characters (C0, DEL, C1) replaced with `?`; map fields follow #388;
   - `### Deferred`: `search`, `upgrade`, `--json`, `--quiet`, aliases, each with its reason;
   - `### Alternatives considered`: the whole-surface alternatives from the issue.
2. **Exit codes table**: add rows for `install --check` and `remove --check` (the status of the real run), `install` refused by the drift guard, `remove` refused by the drift guard, and `check` and `show` (0 or non-zero). Keep the #389 marker.
3. **`### Integrity record`**:
   - *Who reads it*: replace "An explicit check, whose command line belongs to #381" with `tingle module check`, linking the new section. Add that `install --replace` and `remove` read it for the drift guard, and change "`remove` does not read it".
   - Recovery text: "install the module again as a replacement" becomes `tingle module install --replace --force`, including the downgrade case.
   - Add the path-safety rule: an empty, absolute or `..` path, or one through a symlinked folder outside `vendor/<name>/`, makes the whole record corrupt, and nothing outside `vendor/<name>/` is read. Re-hashing is batched (one hashing process per module), with no cache and no size limit. Symlinks are never followed. `--force` is not a security boundary.
4. **Feature specs and merge order**:
   - add a sentence under the feature table that `check` and `show` are specified in the README section, with no spec file of their own, and implemented by #414 and #415;
   - add to *Merge order* that #414 merges after #395, and #415 after #395 and #401, both outside the numbered chain;
   - add that #398 also comes after #414 and #415.
5. **Open questions**:
   - remove the `tingle module` surface row from *With an issue*;
   - add a *Resolved* row: `tingle module` surface → "`--replace` with a `--force` drift guard, `--check` dry run, `check` and `show` subcommands, no prompts; see [The `tingle module` surface](#the-tingle-module-surface)." with a link to #381.
   - In the *Enable and disable* row's "Affects", keep "`tingle module` surface" but point it to the new section.
6. **Documentation to be written**: if that section lists guide topics, add `check`, `show`, `--replace`/`--force` and `--check`.

## Files to Change
- `docs/agents/specs/module/README.md` — the new surface section, exit codes, integrity record, feature and merge notes, the open-questions tables.
