# Fill the version slot in module-list.md
Make `tingle module list`'s spec normative about the version.

1. **Output format, header line** (~line 47–51): replace "The version slot between them is filled as #378 decides" with this rule: the recorded version from the integrity record sits between the name and the origin, and it is omitted when the version is `null` or the record is missing or corrupt. The existing example (`foo  1.2.0  (default)`, `bar  (path)`) already matches. Add a `baz  (unknown)` case to the text if it reads naturally.
2. **`### Metadata`** (~lines 140–148): replace "Which value `list` shows as a module's version is not set here…" with: `list` shows only the recorded version, never the `module.json` `version`, with a link to README `#version-visibility`. Remove the `> **Open question:** How does a user learn a module's version? (#378 …)` marker.
3. **Alternatives** (~line 79): the existing "compact table (`NAME VERSION ORIGIN COMMANDS`)" entry stays. Optionally add "showing the declared version in `list`" as rejected, with a link to README.
4. **Edge cases / tests:** add these:
   - a source install shows its recorded version in the header;
   - a path install shows no version;
   - a missing or corrupt record shows `(unknown)` with no version;
   - a `module.json` `version` that differs from the record changes nothing in `list` and produces no finding.

## Files to Change
- `docs/agents/specs/module/module-list.md` — header version rule, Metadata paragraph, inline marker removed, edge cases and tests.
