# module-list.md: origin shown by `list`
Fold the #371 requirements for `tingle module list` (#396) into
`docs/agents/specs/module/module-list.md`.

- **`## Installed modules`**: add the module's origin (`default`,
  `<source name>`, `path`) to what `list` shows, read from the record tingle
  wrote at install, as a plain value with no "official"/"verified" badge;
  `unknown` when the record is missing. Layout belongs to #381 (cross-link).
- **`### Metadata`**: state that a `source` field in the author-written
  `module.json` is self-declared and never used as the origin (cross-link
  #391).
- **`## Tests`**: `list` shows the recorded origin; a `module.json` `source`
  claiming `default` is ignored; a missing record shows `unknown`.

## Files to Change
- `docs/agents/specs/module/module-list.md` — origin in the installed-module output, metadata note and tests.
