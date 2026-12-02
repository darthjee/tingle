# Layout, metadata and backward compatibility

In `docs/agents/specs/module/README.md`, write the normative text for the declaration:

- **Layout**, in the bullets about `vendor/<name>/module.json`: add a short `### Compatibility` subsection (or bullets under Layout, whichever reads better), linked from the other specs as `README.md#compatibility`. It defines:
  - the optional `min_tingle_version` key: its format, minimum only, and that a missing key means compatible;
  - where the installed version comes from (`tingle.json` → `version`) and the numeric per-component comparison;
  - the unknown-version case (warn and proceed);
  - who validates: the guard chain refuses, the loader never reads the key, `list` reports, `show` displays, `update` does nothing;
  - that the key never goes in the command map or in the integrity record;
  - the agreed constraint on [#391](https://github.com/darthjee/tingle/issues/391): unknown `module.json` keys must not make a module-capable tingle refuse the file.
- **Backward compatibility** (`## Backward compatibility` → `### Module commands across releases`): replace the `#376` open-question marker with a bullet:
  - The key is optional and additive.
  - The check ships in the first module-capable release, because tingle releases the module system only once the epic is done, so no module-capable release ignores the key.
  - It is part of the stable module format that `docs/guides/module.md` (#398) documents.
  - A downgrade to a module-capable release below a module's minimum keeps the module registered, and `list` reports it.

## Files to Change
- `docs/agents/specs/module/README.md` — new Compatibility text; Backward compatibility bullet in place of the #376 marker.
