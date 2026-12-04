# Subcommand specs: install, list, remove
Replace the remaining #389 markers and align each subcommand spec with the
README's new sections.

- **`module-install.md`**
  - "The `tingle module` command": `shell/module/completion.sh` is **shipped**
    (drop "if the command has any"). Remove the open-question marker and the
    "stays owned by #389" paragraph, and link to README "Completion". State that
    #395 creates `main.sh` with the full parser skeleton (no subcommand,
    unknown subcommand, top-level `--help`) and `completion.sh` with the
    subcommand level and the `install` rows. Later subcommand issues add their
    own rows.
  - "Usage": add the `install` usage errors (missing `--path` value or name,
    an extra positional, `--path` together with a name, `--force` without
    `--replace`, an unknown option), each with status 2. "install by name is not
    supported yet" (first version) also exits 2.
  - "Exit codes": 0, 1 for every guard refusal, 2 for usage. "Edge cases" and
    "Tests": add the corresponding rows.
- **`module-list.md`**
  - "Exit codes": remove the marker. `list` exits 0 for every result and 2 for a
    usage error (`list x`, an unknown option). `list --help` exits 0.
  - "Completion": remove the marker. `list` gets no suggestions. Link README
    "Completion". "Tests": add the usage rows.
- **`module-remove.md`**
  - "Exit codes": 1 for refusals (unknown or invalid name, drift), 2 for usage
    (missing name, extra positional, unknown option). `remove -- --x` is a
    refusal (1), not a usage error.
  - "Completion": remove the marker. Suggest `--check`, `--force` (not
    repeated) and installed names, including orphan halves. Link README
    "Completion". "Edge cases" and "Tests": add the rows.

## Files to Change
- `docs/agents/specs/module/module-install.md` — command tree, Usage, Exit codes, Edge cases, Tests.
- `docs/agents/specs/module/module-list.md` — Exit codes, Completion, Tests.
- `docs/agents/specs/module/module-remove.md` — Exit codes, Completion, Edge cases, Tests.
