# Record the decision in README.md
Add the normative answer to `docs/agents/specs/module/README.md` and resolve the open question there.

1. **New section `### Version visibility`.** Place it next to `### Compatibility` (~line 387), since both are about module versions. State:
   - which value is the module's version (the recorded one) and why: tingle wrote it, and the declared one is self-declared;
   - the declared version's informational role: shown only by `show`, labelled, printed only when it is a string, sanitized, and never used for comparisons; its validation is left to #391, which must accept an optional string `version` key;
   - a mismatch is not a finding;
   - the per-surface table (`list` header, `show`, install/replace messages unchanged, remove unchanged) and the rules for path installs and a missing or corrupt record;
   - no new command or flag; the hub does not intercept `tingle <cmd> --version`;
   - update visibility is explicitly deferred (see product-owner.md Context), with a link to #378;
   - a core `tingle --version` is tracked by #428.
2. **`#### Version visibility alternatives`**, next to `#### Compatibility alternatives` (~line 772): the chosen option and the rejected ones from the issue (declared only; both in `list`; a fallback with a marker; a `tingle module version` command or `list --versions`; hub `--version` passthrough).
3. **Remove the inline marker** `> **Open question:** How does a user learn a module's version? (#378 …)` at ~line 385.
4. **`### tingle module show`** (~line 1465): replace "The version slot follows #378" with the concrete lines: `version: <recorded>` / `version: -`, and the declared line. Add tests to its Tests list: recorded and declared versions labelled; `-` for a path install; no declared line without `module.json`/`version`; a non-string declared version not printed; control characters sanitized; a mismatch prints both values with no finding.
5. **`### Deferred`** (~line 1543 `upgrade` row, ~line 1562 `outdated`): reword "Update visibility belongs to #378" to say update visibility is explicitly deferred by #378.
6. **Yanked/advisory flag note** (~line 1966): keep it deferred by #371; only make the #378 overlap point at the deferral.
7. **`## Open questions`**: remove the `Version visibility` row from `### With an issue` (~line 2499), and add a `### Resolved` row: "Version visibility | The recorded version (integrity record) is the module's version, shown by `list` and `show`; the `module.json` version is shown only by `show`, labelled as declared; update visibility is deferred. See [Version visibility](#version-visibility). | #378".

## Files to Change
- `docs/agents/specs/module/README.md` — new `### Version visibility` section and alternatives, `show` version slot and tests, Deferred wording, open question moved to Resolved, inline marker removed.
