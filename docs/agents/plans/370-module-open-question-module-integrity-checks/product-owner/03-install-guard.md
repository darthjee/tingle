# install-guard.md: reserved `.tingle-*` check and the record in the write procedure

1. **Guard chain table.** Insert a new check after 8 (Symlinks): **9 · Reserved entries** — refused when a top-level entry of the module source tree has a name starting with `.tingle-`, or when any file name in the tree holds a newline. Renumber Writability to 10 and update every reference to the old numbers in this file and elsewhere in the module specs.
2. **Check details.** Add **9. Reserved entries**: tingle writes `.tingle-integrity.json` into `vendor/<name>/`, so a module may not ship it or any `.tingle-*` top-level entry; the refusal names the entry and nothing is overwritten. A newline in a file name is refused because the record (and the release `MANIFEST`) cannot represent it; spaces are fine.
3. **Guards that depend on open questions.** Delete the #370 marker; the section keeps the remaining markers (#372, #375, #376).
4. **Write procedure, step 2.** Extend: after the copy into `vendor/.<name>.tingle-new/`, hash every regular file of the staged copy with `tingle_sha256` and write `.tingle-integrity.json` last inside the staged folder (fields from the fetch step, or `source: "path"` with `version`/`zip_sha256` `null` for `--path`). Link the format to README.md's Integrity subsection. Add a bullet: the record is part of the staged folder, so step 4's rename installs code and record together and a replacement swaps them together — no field of the old record survives.
5. **Interruption guarantee.** Add a sentence: a run cut off between steps 4 and 5 leaves an orphan folder whose record matches its files.
6. **Edge cases.** Add rows: source tree holding `.tingle-integrity.json` or another `.tingle-*` top-level entry → refused, nothing written; file name with a newline → refused; replacement switching between `--path` and install by name → the new record replaces the old one entirely.
7. **Tests.** Add: `.tingle-*` top-level entry refused and named; a valid install writes the record (`format: 1`, one entry per regular file, `LC_ALL=C` order, hashes matching `tingle_sha256`, no entry for itself); `--path` records `source: "path"` with `null` `version`/`zip_sha256`; record present inside the staged folder before the rename; replacement swaps the record; newline in a file name refused, spaces recorded correctly.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — all of the above.
- Any other `docs/agents/specs/module/*.md` that cites guard-chain check numbers — renumbering only.
