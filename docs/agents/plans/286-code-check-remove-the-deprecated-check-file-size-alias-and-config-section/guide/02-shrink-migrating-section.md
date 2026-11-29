# Shrink the Migrating section in code_check.md
Keep the `## Migrating from \`check_file_size\`` heading (other pages link to its anchor), but replace the body (lines ~116–149), which describes a still-working alias, deprecation warnings and the "both sections" error, with a short note on the removal:

- `tingle check_file_size` was renamed to `tingle code_check file_size` in 0.5.0. The old name and its `check_file_size` config section were deprecated since then and **removed after 0.9.0**.
- Calling the old name now fails like any unknown command, with exit status `1`:
  ```
  Error: command 'check_file_size' not found.
  ```
  Update scripts and CI jobs. Keep the existing before/after example:
  ```
  # Before
  tingle check_file_size --fail-on error .

  # After
  tingle code_check file_size --fail-on error .
  ```
- In `~/.tingle/code_check/config.json`, a `check_file_size` section is no longer read and nothing is printed about it. Rename the key to `file_size` to keep its options. See [Leftover `check_file_size` section](code_check/file_size.md#leftover-check_file_size-section).

Remove the two `Warning: ...` blocks and the "Having both sections in the file is a config error" paragraph.

## Files to Change
- `docs/guides/code_check.md` — rewrite the body of "Migrating from `check_file_size`" and update the link at line 148 to the new anchor.
