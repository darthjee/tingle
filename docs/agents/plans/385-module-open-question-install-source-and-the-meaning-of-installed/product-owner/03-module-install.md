# `tingle module install`
Update `docs/agents/specs/module/module-install.md`:

- **§ Usage:** replace the two #385 markers with normative text.
  - `<dir>` is the module source tree, with `commands.json` and `module.json` at its root.
  - It is resolved with `pwd -P`.
  - It must not overlap the install root (link to check 0).
- **§ Behaviour:**
  - Mention the snapshot step: the guard chain and the write procedure never read `<dir>` again after the copy.
  - In the integrity bullet list, replace "`--path` accepting a zip … is deferred: what `--path` accepts belongs to #385" with: **explicitly deferred** by [#385](https://github.com/darthjee/tingle/issues/385). `--path` takes only a directory, and a zip is refused with the unzip hint. Add the intended future shape (unpack like the fetch step, apply the zip root rule, record `zip_sha256` unchecked).
- **§ Replacement:**
  - Add `--replace` over orphan halves, and that retrying an interrupted fresh install needs `--replace`.
  - Remove the #385 marker. Keep the #386 marker.
- **§ Messages:** add the refusal rows:
  - orphan map: `tingle module install: <name> has an orphan map; use --replace to replace it, or tingle module remove <name>`
  - orphan folder: `tingle module install: <name> has an orphan folder vendor/<name>/; use --replace to replace it, or tingle module remove <name>`
  - overlap: `tingle module install: <dir> overlaps the install root <root>; use a folder outside it`
  - not a directory: `tingle module install: <dir> is not a directory`
  - regular file: `tingle module install: <dir> is not a directory; unzip it and pass the folder`
  - unreadable: `tingle module install: <entry> is not readable; fix its permissions`
  - special file: `tingle module install: <entry> is not a regular file or folder`
- **§ Edge cases:** add `--path foo.zip`, the orphan map and orphan folder without and with `--replace`, and the source inside or containing the install root.
- **§ Tests:** add the command-level cases from the issue's Testing strategy table (exact refusal texts, orphan handling, zip refusal, the temp folder removed after success, refusal and `--check`, a setuid bit stripped).

## Files to Change
- `docs/agents/specs/module/module-install.md` — usage, behaviour (zip deferred, snapshot), replacement over orphans, messages, edge cases, tests, #385 markers removed.
