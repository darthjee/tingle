# Map reading contract in README.md
Update `docs/agents/specs/module/README.md`, section `## Map reading contract`
and `### Minimum jq version`, to the answers for NUL in a map, field types and
the raw NUL byte.

- Replace the `JQ_MAP_PROGRAM` and `read_command_map` blocks with the versions
  from the issue's Solution (stricter program with `isctl`, `hasctl`,
  `field`, `clean`; `read_command_map` with the builtin NUL pre-check).
- Rewrite the bullet list:
  - "A command value that is not an object produces three empty fields" becomes
    "makes the map not a valid command map".
  - "Field contents ... passed through unchanged" becomes the field rules:
    absent/`null` → `""`; other non-string types refuse the map; control
    characters in a name or `path` refuse the map; `short_help` and `long_help`
    sanitized as specified; extra keys ignored. State that therefore no field
    of the output ever holds a NUL, so the framing cannot shift.
  - The "no output at all" bullet drops the raw-NUL exception: a file holding a
    raw NUL byte produces no output on every supported `jq`, because of the
    pre-check.
  - Process count bullet: unchanged, and note the NUL check is a builtin.
- Remove the three `> **Open question:**` markers after the bullet list.
- In `### Minimum jq version`, replace the **Known limitation (deviation 22)**
  paragraph: the limitation is closed by the pre-check; keep the factual
  description of what `jq` below 1.8.2 does as the reason. Record the
  alternatives rejected: raising the minimum to 1.8.2, an external NUL check
  (extra process). State that the program needs no regex support.
- In `## Deviations from #364`, update row 22 to a resolved deviation: the
  pre-check refuses such a file on every version (#388).

## Files to Change
- `docs/agents/specs/module/README.md` — map reading contract, minimum `jq`
  version, deviation 22.
