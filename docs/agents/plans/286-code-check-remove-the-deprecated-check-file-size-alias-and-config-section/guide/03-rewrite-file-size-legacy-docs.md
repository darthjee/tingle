# Rewrite the legacy-section docs in file_size.md
Make the file_size guide describe the post-removal behaviour, and warn users clearly that a leftover legacy section is silently ignored.

- **Intro (lines 5–8):** replace "It was previously called `tingle check_file_size`; that name still works but is deprecated and prints a warning (see [Migrating from `check_file_size`](../code_check.md#migrating-from-check_file_size))." with something like: "It was previously called `tingle check_file_size`; that name was removed after 0.9.0 (see [Migrating from `check_file_size`](../code_check.md#migrating-from-check_file_size))."
- **`### Legacy \`check_file_size\` section` (lines 377–412):** replace it with `### Leftover \`check_file_size\` section`, a short note saying:
  - before this command became `tingle code_check file_size`, its section was called `check_file_size`. That section is no longer read: it is ignored like any other key that does not belong to this command, and nothing is printed about it (no warning, no error, even if it is invalid);
  - **so options kept only there no longer apply**: the thresholds, the filters, `min_level` and `fail_on` fall back to the defaults, and a CI job that relied on a `fail_on` from that section stops failing;
  - to keep the options, rename the key to `file_size` without changing its contents, using the existing JSON example.
  Remove the deprecation-warning block, the "both sections" error block, and the "will be removed in a future release" / `--no-config` sentences about the legacy section.
- **"How the config and the command line combine" (line ~461):** "When a `file_size` section, or a legacy `check_file_size` section, was loaded, even an empty one, ..." → "When a `file_size` section was loaded, even an empty one, ...".
- **"Config errors" (lines ~492–498):** "the top level, or the `file_size` section (or the legacy `check_file_size` section), is not a JSON object" → "the top level, or the `file_size` section, is not a JSON object". Delete the "both the `file_size` and the legacy `check_file_size` sections are set" bullet and its link.
- **"Header" (line ~556–558):** "It only appears when the file has a `file_size` section, or a legacy `check_file_size` section (even an empty one), and never with `--no-config`" → "It only appears when the file has a `file_size` section (even an empty one), and never with `--no-config`".

## Files to Change
- `docs/guides/code_check/file_size.md` — the intro, the Leftover section replacing Legacy, and the three remaining legacy mentions.
