# Guide Plan: Add web version of code_check rubycritic

Main plan: [plan.md](plan.md)

## Shared contracts

Document the **User-facing surface** table of [plan.md](plan.md#shared-contracts): flags, output line, messages and exit statuses, word for word.

## Implementation Steps

### Step 1 — Document `--web` and `--port`

In `docs/guides/code_check/rubycritic.md`:

- **Options**: the two flags, plus a new `### --web and --port` section: what it shows, the URL, `Ctrl+C` to stop, loopback only, one analysis with no live reload, and that `--min-level`, `--top` and `--details` affect only the terminal table.
- **`--fail-on`** and **How the config and the command line combine**: rejected on the command line with `--web`, ignored from the config. `web` and `port` are not config keys.
- **Requirements**: the paragraph on the sandbox says the container cannot change your files; add that in web mode it also writes to one temporary folder, deleted on exit, and that Docker must be able to share that folder (`TMPDIR` for setups such as Colima).
- **Examples**, **Exit status and errors**, **Limitations** and **Quick help**: the new flags, the messages of the table, and that files which cannot be parsed are not in the browser report.

## Files to Change

- `docs/guides/code_check/rubycritic.md` — web mode.

## Notes

- Copy the **Quick help** text from the real `--help` output, once the `python` work is in.
