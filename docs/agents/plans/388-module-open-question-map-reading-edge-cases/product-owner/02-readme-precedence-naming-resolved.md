# Precedence, naming, untrusted text and open questions in README.md
Update the rest of `docs/agents/specs/module/README.md`.

- **Precedence** (around the "comment on #388" paragraph): state that both
  loops sort with `LC_ALL=C`, so the first map in byte order of the file names
  (`.json` included) wins a collision on every machine. Keep the link to check
  S as evidence. Remove the two `> **Open question:**` markers (sort locale,
  newline in a file name) and say that invalid module names are filtered before
  the sort (link to `loader.md#the-two-loops`).
- **Naming**: add that both patterns match ASCII only, whatever the locale (a
  bracket range in `=~` follows the libc locale, so the implementation must make
  this hold, for example with `LC_ALL=C` or explicit character lists).
- **Untrusted text on the terminal**: replace "The text of map fields
  (`short_help`) follows the field-type decision of #388" with the rule: map
  help texts are sanitized at read time by the map program (`short_help`: every
  control character → `?`; `long_help`: all but newline and tab), and names and
  paths with control characters are refused; link to the map reading contract.
- **Deviations**: update row 23 to resolved: invalid names are filtered before
  the sort, so a newline cannot reach it (#388).
- **Open questions**: remove the five #388 rows from `### With an issue` and add
  one `### Resolved` row "Map reading edge cases" summarising all five answers,
  with links to the sections above and to #388.
- **Sub-issue order** paragraph ("The loader can start as soon as ... (#388) is
  resolved"): state that Map reading edge cases (#388) is resolved and is an
  input of #393 and #394, like the other resolved questions; keep the
  dependency table rows.

## Files to Change
- `docs/agents/specs/module/README.md` — precedence, naming, untrusted text,
  deviation 23, open questions tables, sub-issue order text.
