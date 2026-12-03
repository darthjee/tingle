# Loader: marker, dispatch and tests
Update `docs/agents/specs/module/loader.md`.

1. Remove the line
   `> **Open question:** Is a module that fails at runtime quarantined, beyond the loader's skip-at-load behaviour? (#377, see README.md#open-questions)`
   (just before `` ## The `commands` verb ``). Leave the #379 and #390 markers
   next to it in place.
2. In `` ## Dispatch and `resolve` ``, add a bullet after the `exec` bullet:
   - When a vendor command's `path` is missing or not executable, the hub
     `exec`s it as usual. The shell prints its own error naming the path, and
     the status is the shell's: 126 or 127, depending on the bash version (a
     missing file gives 126 on bash 3.2 and 127 on bash 5). The hub does not
     stat `path` before dispatch: no pre-`exec` check and no tingle-specific
     message. [`tingle module list`](module-list.md#findings) reports the
     state as **Missing file**. See
     [Failure policies](README.md#failure-policies).
   - Also say in one sentence that the hub keeps no record of a dispatched
     command's outcome
     ([#377](https://github.com/darthjee/tingle/issues/377)).
3. In `## Tests` → "Help, verbs, dispatch and `resolve`", replace
   "A vendor command's exit status propagates." with:
   - "A vendor command that exits with status N makes `tingle <cmd>` exit with
     N, and the run creates no file under the install root."
   - "A vendor command whose `path` is missing exits non-zero, and stderr names
     the path. The test does not pin 126 or 127, because the status depends on
     the bash version."

## Files to Change
- `docs/agents/specs/module/loader.md` — remove the #377 marker; add a
  missing-`path` dispatch bullet; extend the dispatch tests.
