# `source list|add|remove` bodies
Add `sources_list_main`, `sources_add_main` and `sources_remove_main` to `install/sources.sh`, printing exactly the messages in the shared contract.

- `list`: use `sources_read`. For each source, read `fetched_at` from `sources/cache/<name>.json` with `jq -r 'if type=="object" and (.fetched_at|type)=="string" then .fetched_at else empty end'`. Print `never` when the file is missing, unreadable, invalid JSON or has no string `fetched_at`, and print no warning about the cache. Print the value through `module_sanitize`-equivalent sanitising.
- `add`, with checks in this order: name pattern → reserved → URL → already exists. A file `sources/vendor/<name>.json` that exists, valid or not, counts as existing. Then `mkdir -p sources/vendor` (a failure refuses with exit 1). Write `{ "format": 1, "url": <url> }` with `jq -n --arg` to a temporary file created with `mktemp` inside `sources/vendor/` (a `.tingle-*` name, so readers skip it), then `mv` it into place. Remove the temporary file on any failure. Then print the trust notice and the hint.
- `remove`: `default` is refused, then the name pattern (an invalid name is reported as an unknown source), then a missing `sources/vendor/<name>.json` is refused as unknown. Then delete `sources/vendor/<name>.json` and `sources/cache/<name>.json` (`rm -f`), whether or not the vendor file is valid, so a broken hand-edited file can be cleaned up. Installed modules are not touched.
- Make sure `sources_read` skips `.tingle-*` temporary files.

Tests, new file `python/tests/shell/test_module_source.py`, end-to-end through `run_tingle` on the copied root:
- success paths for all three verbs, and `list`'s exact stdout (with and without a hand-placed cache file, and with a corrupt cache file showing `never`);
- every row of the sources.md edge-case table that applies here, and the additions in the issue;
- the trust notice appears exactly once on stderr for `add`;
- `fake_command(layout, "curl", mode="spy")`, then `calls(layout, "curl") == []` after each verb;
- no temporary file is left after `add` succeeds, nor after `add` fails on an unwritable `sources/vendor/` (skipped when running as root);
- `remove` of a source with an installed module leaves `vendor/` and `commands/vendor/` untouched (use a `--path` install fixture).

## Files to Change
- `install/sources.sh` — the three subcommand bodies.
- `python/tests/shell/test_module_source.py` — new end-to-end tests.
