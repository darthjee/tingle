# module-install.md, module-remove.md, loader.md

1. **`module-install.md`.**
   - Backward compatibility: replace the #370 marker with normative text — an install by name is pinned by the index `sha256` and an exact version (never `latest`); `--path` gets no checksum (whoever supplies the folder is trusted) but still gets an integrity record. Link README.md's Integrity subsection.
   - Behaviour / Edge cases: reinstalling the same version and zip hash follows the normal "already installed" rule (refused unless a replacement is requested). An optional `--sha256` for `--path` and a zip accepted by `--path` are **deferred** to #385 (what `--path` accepts) and #381 (flags).
   - Tests: `--path` install writes a record with `source: "path"`.
2. **`module-remove.md`.** Removal order / edge cases: the integrity record lives inside `vendor/<name>/` and is deleted with the folder; `remove` never reads it, and there is no orphan-record state.
3. **`loader.md`.** Scope or Edge cases: the loader, `--help` and completion never read or hash `.tingle-integrity.json`. Tests: deleting or corrupting the record changes nothing in dispatch, `--help` or completion.

## Files to Change
- `docs/agents/specs/module/module-install.md` — normative integrity text, deferral note, test.
- `docs/agents/specs/module/module-remove.md` — record removed with the folder.
- `docs/agents/specs/module/loader.md` — never-read rule and test.
