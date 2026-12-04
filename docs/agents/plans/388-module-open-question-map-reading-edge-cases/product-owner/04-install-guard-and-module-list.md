# install-guard.md and module-list.md
Bring the install side in line with the shared reader.

- `install-guard.md`, `### The map reading program`: say the copy in
  `install/module.sh` includes the NUL pre-check in `read_command_map`, still
  byte-identical to the hub's.
- `install-guard.md`, check details (around the three markers): remove the
  three `> **Open question:**` markers and state the outcome for install: a
  map refused by the reader (non-object value, non-string field, control
  character in a name or `path`, raw NUL byte) is refused at install with the
  existing "not a valid command map" refusal; sanitized help texts are not a
  refusal.
- `install-guard.md`, `## Tests`: add install-side cases for the same refusals.
- `module-list.md` line 76: replace "The text of `short_help` follows #388"
  with: `short_help` is already sanitized by the map reader (link to the map
  reading contract).

## Files to Change
- `docs/agents/specs/module/install-guard.md` — map reading program, check
  details, tests.
- `docs/agents/specs/module/module-list.md` — untrusted text bullet.
