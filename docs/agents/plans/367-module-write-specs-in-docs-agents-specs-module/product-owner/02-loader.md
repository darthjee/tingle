# Loader spec
Write `docs/agents/specs/module/loader.md`, covering `bin/tingle` and `completions/bash/tingle.sh`:
- the two loops and `core_count`
- `read_command_map` (one `jq` process per map)
- `register_core_map` (unchanged semantics, fatal on parse error)
- `register_vendor_map`, with its validation order (module name before `jq`, then the header, command name, collision against core or module, and the `path` rule), all-or-nothing registration, and the warning on every invocation
- `append_command`
- the `commands` verb, with completion calling it instead of reimplementing the loader, and suppressing warnings
- dispatch and `resolve` for vendor commands

It also lists the loader edge cases and tests from #364, with a `#382` open-question marker on the test list. Mark compatibility (#376), enable/disable (#380) and inter-module calls (#379) where they touch the loader.

## Files to Change
- `docs/agents/specs/module/loader.md` — new.
