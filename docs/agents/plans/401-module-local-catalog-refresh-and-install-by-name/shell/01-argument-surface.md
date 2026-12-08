# Argument surface: `refresh` and install by name

In `shell/module/main.sh`:
- **`install`**: replace the `install by name is not supported yet` refusal. A single positional (without `--path`) is the install target. Refuse, in this order:
  - a URL (`https://`, `http://`, `git@`, or any `<scheme>://`), with a message pointing to `tingle module source add`;
  - anything holding `@`, with "pinning is not supported yet";
  - anything that is neither `<name>` nor `<source>/<name>` under the module name pattern.

  Two positionals, or a positional with `--path`, keep their current "unexpected argument" errors. `--force` without `--replace` keeps its error.
- **`refresh`**: a new `run_refresh` subcommand. It takes `--help`, an optional single `<source>` (validated against the name pattern) and `--`, and gives usage errors with exit 2, following the `list`/`remove` style. Add `refresh_usage`, and list `refresh` in `module_usage` and in the header comment.
- **`install_usage`**: add the `<name>` and `<source>/<name>` forms.

In `shell/module/executor.sh`:
- add a `refresh [<source>]` form that sources the catalog code and runs refresh;
- extend the `install` form with a mode argument (`path <dir>` or `name <source-or-empty> <name>`), so the executor can tell them apart. Keep the internal-error exit 2 for anything malformed. In name mode it sources `install/module.sh` and the catalog code and calls the fetch entry point (step 03) instead of setting `MODULE_ORIGIN=path`.

## Files to Change
- `shell/module/main.sh`: the `install` positional handling, `run_refresh`, the usage texts.
- `shell/module/executor.sh`: the `refresh` and install-by-name dispatch.
