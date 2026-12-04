# loader.md
Update `docs/agents/specs/module/loader.md`.

- **The two loops**: change the code block so the vendor loop validates every
  module name before the sort (warning with the file name sanitized, same
  warning text as today) and both sorts run as `LC_ALL=C sort`. Use the shape
  verified in the issue (Solution, item 5). Replace the "one known exception"
  bullet about newlines with: invalid names are warned and dropped before the
  sort, so a sort line is always a whole valid file name and nothing is read
  from the current working directory. Note that invalid-name warnings come out
  before the sort, in glob order. Remove both `> **Open question:**` markers.
- **`read_command_map`**: update the short summary (builtin NUL pre-check; no
  raw-NUL exception; field rules) and remove its two markers.
- **`register_core_map`**: replace the field-type marker with the outcome for
  core maps: same rules, a refused core map is fatal with the unchanged message.
- **`register_vendor_map`**: drop step 1 (Module name) from the validation
  order, since the loop now does it, and renumber. The loop is the only
  module-name check: remove it from the function's code block and state that
  the function receives only valid module names.
- **Edge cases**: add rows for a `\u0000` in a key / `path` / help, a
  non-string field, a non-object value, ESC in `short_help`, a raw NUL byte, a
  vendor file name with a newline, and a collision under `en_US.UTF-8`.
- **Tests**: add the test cases from the issue's Testing strategy that concern
  the loader (reader rows across `jq` 1.6–1.8.2, raw NUL probes X01–X04 on
  bash 3.2 and 5.2, `LC_ALL=C` order under glibc `en_US.UTF-8`, ASCII-only name
  checks, newline file name with a planted map in the working directory,
  unchanged process count, released core maps unchanged).

## Files to Change
- `docs/agents/specs/module/loader.md` — the two loops, `read_command_map`,
  `register_core_map`, `register_vendor_map`, edge cases, tests.
