# Update the specs README.md
Bring `docs/agents/specs/module/README.md` in line with the answer.

- **Overview and staging (line 44):**
  - Drop "acquiring a module from a remote source" from the out-of-scope list.
  - Say that distribution is answered by [catalog.md](catalog.md) (#369), with sources and the index in #400.
  - Integrity beyond the index `sha256`, curation and signing stay out of scope (#370, #371, #372).
- **Feature specs table:**
  - Add a `catalog.md` row: "Local catalog and install by name". Its sub-issue cell is filled in by step 04.
  - Reword the `module-install.md` summary to "Installing a module from a local directory (`--path`) …".
- **Merge order / Shared work / Dependencies:** add the catalog implementation after `tingle module install` (#395). It depends on:
  - #395;
  - #400 (spec and implementation);
  - #382.

  Remove #369 from the "Non-blocking" list. It is answered now, and its implementation is the new row.
- **Layout:** add the `sources/` folder to the tree:
  - `default.json` (release);
  - `vendor/<name>.json` (user);
  - `cache/<source>.json` (user).

  Add matching rows to the ownership table, and a note that `sources/` is owned by the `shell` agent.
- **Trust model (around line 564):** remove the `#369` marker and add:
  - adding a source means trusting it to run code as the user, and the index `sha256` pins only the zip;
  - the shared-install warning extends to `sources/vendor/` and `sources/cache/`;
  - the known limitations go to #372.
- **Backward compatibility:**
  - *Updater interaction:* `sources/default.json` is replaced by `tingle update`; `sources/vendor/` and `sources/cache/` are never hashed or pruned.
  - *Downgrading:* a release without catalog support prunes `sources/default.json` and leaves the user folders and installed modules untouched.
  - *Version control:* `.gitignore` gains `/sources/vendor/` and `/sources/cache/`.
  - *Updater and release tests:* `sources/vendor/` and `sources/cache/` stay out of the zip and the `MANIFEST`. Point at #392 for the release guard.
- **Documentation to be written:**
  - `docs/guides/module.md` gains install by name, `refresh`, `--path` and the source trust warning;
  - `docs/agents/folder-structure.md` gains `sources/`;
  - `AGENTS.md` gains `sources/` in the list of allowed non-code folders, and the `shell` agent's scope gains it too.
- **Open questions:**
  - Replace the Distribution row with a resolved entry that links #369 and summarizes the outcome in one line: "apt-like sources and a local catalog; see catalog.md".
  - Add rows for anything `catalog.md` marks as owned by #400 (the ambiguity rule, index versions, private-source authentication).

## Files to Change
- `docs/agents/specs/module/README.md`: scope, feature table, merge order and dependencies, layout, trust model, backward compatibility, documentation to be written, open questions.
