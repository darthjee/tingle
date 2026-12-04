# README.md: naming, statuses, usage and completion
Update `docs/agents/specs/module/README.md`:

1. **Naming → Reserved names.** Add the hub verbs (`help`, `resolve`,
   `commands`) as reserved **module** names at install (check 3), next to core
   command names. They are a fixed list, and the loader does not skip a map
   whose file name is a hub verb. Remove the #389 open-question marker. Add the
   alternatives (allow it; encode it in `module_name_is_valid`) with reasons.
2. **Exit codes.** Add a status legend: 0 for success and `--help`, 1 for any
   refusal or failure, 2 for a usage error. Replace "non-zero" in the
   `tingle module` rows with the exact status (1). Add rows for usage errors
   (2) and `--help` (0). State that `module_install_main` and
   `module_remove_main` exit only 0 or 1, that `--check` keeps the real run's
   status, and that `check` uses 1 for every kind of finding. Record the
   alternatives (1 for everything; distinct codes per refusal, deferred and not
   reserved). Remove the marker.
3. **New subsection under "The `tingle module` surface": "Usage errors and
   help".** Add the invocation → output → status table from the issue's
   §3, the `--help`-wins rule (before `--` only), `tingle module help` being an
   unknown subcommand (no aliases), invalid names being refusals (1) and not
   usage errors, control characters in echoed words replaced with `?` (link
   [Untrusted text on the terminal](#untrusted-text-on-the-terminal)), usage
   errors detected by `shell/module/main.sh` before `install/module.sh` is
   sourced (no lock, no root access), and the rejected alternatives (bare
   `tingle module` printing help with 0; `help` as a synonym).
4. **Flag syntax.** Replace the "belongs to #389" sentence with a link to the
   new subsection: an unknown flag is a usage error (2).
5. **New subsection "Completion"** under the same surface section: the
   `shell/module/completion.sh` table from the issue's §4, where installed
   names come from (a glob of `commands/vendor/*.json` and `vendor/*/`, filtered
   by `module_name_is_valid`, sorted with `LC_ALL=C`, no file read), catalog
   and source names explicitly deferred to #400/#401, no `--help` suggestion,
   always exit 0, no `jq`, no hashing, no lock, no network. Add the
   alternatives (no `completion.sh`; read the maps with `jq`).
6. **`tingle module check` and `tingle module show` sections.** Add one line
   each pointing to their completion row and stating their usage errors.
7. **Backward compatibility.** Add the accepted divergence: usage status 2,
   while `tingle update` and `tingle linux` keep 1.
8. **Test harness / tests list**, if the README lists cross-cutting tests: add
   the usage-error table, `--help` precedence, and the completion rows, run in
   both bash lanes.
9. **Open questions.** Delete the three #389 rows from `### With an issue`. Add
   one `### Resolved` row, "CLI surface details", summarising: hub verbs
   refused at install (check 3), statuses 0/1/2 with the usage and `--help`
   table, `completion.sh` with subcommands, flags, `--path` files and installed
   names (catalog and source names deferred), and links to the new sections.

## Files to Change
- `docs/agents/specs/module/README.md` — Naming, Exit codes, Flag syntax, new "Usage errors and help" and "Completion" subsections, check/show sections, Backward compatibility, Open questions.
