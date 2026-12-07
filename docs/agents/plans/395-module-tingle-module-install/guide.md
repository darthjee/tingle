# Guide Plan: module: `tingle module install`

Main plan: [plan.md](plan.md)

## Shared contracts

- The usage, flags, trust notice and downgrade behaviour in [plan.md → Texts and behaviour the docs describe](plan.md#texts-and-behaviour-the-docs-describe).
- The guide is created here and extended later by `list` (#396), `remove` (#397), the catalog (#401), `check` (#414), `show` (#415) and compatibility (#424). Structure it so that those can add sections without restructuring it.

## Implementation Steps

### Step 1 — `docs/guides/module.md`

Create the guide in the style of `docs/guides/update.md`:

- **What a module is**: extra `tingle` commands installed into the tingle folder (`vendor/<name>/` and `commands/vendor/<name>.json`). After an install, its commands appear in `tingle --help` under `Modules:` and complete with TAB.
- **Trust warning**, prominent and near the top: a module runs as you, with no sandbox. Only install from a folder you would trust to run a script. The `--path` notice is printed on every run.
- **`tingle module install --path <dir>`**: what `<dir>` must hold (`commands.json` and `module.json` with a `name` at its root), and that it is copied as is. Only directories are accepted (no zip). Install by name is not available yet.
- **Flags**: `--check` (dry run), `--replace` (replace, or plain install when absent), `--force` (over local edits, only with `--replace`), with examples.
- **Replacing and downgrading**: `--replace` installs whatever version is in `<dir>`, including an older one. There is no prompt. `--replace --force` repairs a drifted module.
- **When an install is refused**: the main refusals in one line each (already installed, a name or command collision, an interrupted install that needs `--replace`, a lock held by another install, remove or update) and what to do about each.
- Placeholder headings are not needed for later subcommands: those issues add their own sections.

### Step 2 — Index

Add `- [`module`](module.md) — Install extra tingle commands (modules) from a local folder.` to `docs/guides/README.md`, after `linux`, matching the `short_help` the coordinator writes in `commands/shell.json`.

## Files to Change
- `docs/guides/module.md` (new): the end-user guide for `tingle module install`.
- `docs/guides/README.md`: the index entry.

## Notes
- Use fictional paths only (for example `~/src/my-module`).
