# module-list.md: output format and tests

1. **Usage**:
   - remove the `#381` marker and "That question decides the output format…";
   - add a new `## Output format` section with the issue's example block;
   - the rules: one block per module, separated by a blank line; a header line with the name and the origin in parentheses; the version slot owned by #378 and the metadata placement owned by #391 (keep or add their markers);
   - commands indented two spaces, with aligned `short_help` columns like `tingle help`;
   - `! <finding>: <detail>` and `→ <recovery>` lines;
   - an `Other findings:` section only when it has entries;
   - everything on stdout, with stderr only for loader warnings and real errors;
   - `LC_ALL=C` order of modules, commands and other findings;
   - untrusted text sanitised (link README).
2. **Installed modules**: replace "The layout of the output belongs to #381" with a link to the new section.
3. **Findings table**: the recovery texts that replace a module (missing file, missing or corrupt integrity record, index changed) become `tingle module install --replace --force …`, because the drift guard would refuse plain `--replace`.
4. **Integrity findings**: replace "Only the explicit check does, whose command line belongs to #381" with `tingle module check` (link README).
5. **Empty registry**: the message goes to stdout. Keep the #390 marker.
6. **Tests**: add the `module-list.md` part of the issue's *Testing strategy* and the escape-sequence case.

## Files to Change
- `docs/agents/specs/module/module-list.md` — Usage, the new Output format section, the findings recovery texts, the integrity findings and tests; the `#381` marker removed.
