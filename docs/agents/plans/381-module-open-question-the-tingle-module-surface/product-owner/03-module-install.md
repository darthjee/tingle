# module-install.md: usage, replacement, messages, tests

1. **The `tingle module` command**:
   - extend the usage block to the full surface, or link the README section and list the subcommands;
   - remove the `#381` marker at line 48;
   - keep the #389 completion marker, and note that completion now also covers `--replace`, `--force`, `--check`, `check` and `show`, still owned by #389.
2. **Usage**: add `--check`, `--replace` and `--force` to the forms (keeping the first-version rule that only `--path` is accepted until the catalog ships).
3. **Replacement**:
   - replace "That question decides how a replacement is requested" and the marker at line 140 with the `--replace` contract;
   - add the drift guard (link install-guard.md);
   - `--replace` on a missing module is a plain install;
   - downgrades are allowed;
   - the same version and hash is a reinstall;
   - the origin change between `--path` and by name is already specified.
   Keep the #385 and #386 markers.
4. **Messages**:
   - replace the marker at line 157 and "That question decides the other message texts" with the issue's tables;
   - install success lines (`Installed …` by name and `--path`, `Replaced … → …`);
   - `Would …` under `--check`;
   - the refusals: already installed, `--force` requires `--replace`, reserved name, command collision, drift guard, invalid name.
   Messages must be exact.
5. **Exit codes**: add the drift guard refusal and `--check` (same as the real run). Keep the #389 marker.
6. **Edge cases**: add the install rows of the issue's edge cases (1–6).
7. **Tests**: add the `module-install.md` part of the issue's *Testing strategy*.

## Files to Change
- `docs/agents/specs/module/module-install.md` — the command section, usage, replacement, messages, exit codes, edge cases and tests; three `#381` markers removed.
