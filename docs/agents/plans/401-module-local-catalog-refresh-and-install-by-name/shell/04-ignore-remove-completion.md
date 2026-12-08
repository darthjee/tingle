# Ignore rule, `source remove` and completion

- `.gitignore`: add `/sources/cache/`, next to #467's `/sources/vendor/`.
- `tingle module source remove <name>` (from #467): also delete `sources/cache/<name>.json` if it exists ("Removing a source deletes its file").
- `shell/module/completion.sh`: add `refresh` to `SUBCOMMANDS`. After `refresh`, offer nothing: source names in completion are deferred by `sources.md`. After `install`, the positional is not completed either. Update the header comment.
- Confirm that `scripts/release_cli.sh build` already refuses `sources/cache/` (#452) and that `sources/cache/` is outside the update manifest. Do not change either; step 05 tests it.

## Files to Change
- `.gitignore`: `/sources/cache/`.
- #467's `source remove` code: delete the matching cache file.
- `shell/module/completion.sh`: the `refresh` subcommand.
