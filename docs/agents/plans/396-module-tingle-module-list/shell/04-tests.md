# Tests

Add `python/tests/shell/test_module_list.py`. It covers the spec's Tests section (`module-list.md` → Tests), minus the index-comparison tests, which move to #401, and runs in both lanes. It uses the existing fixtures: `tingle_env`, `run_tingle`, `make_module`, `write_map`, `installed`/`install_module`, `support/modules.py` (`write_record`, `integrity_record`, `write_entrypoint`) and `counting_jq` where call counts matter.

Cover at least:

- **Empty registry:**
  - the message alone;
  - the message, a blank line and `Other findings:` with an orphan folder, an orphan map (its commands listed under the finding) and leftovers;
  - exit 0 in every case.
- **Modules:**
  - one module with two commands, sorted, with the exact header;
  - several modules, sorted;
  - an installed module (origin `path`, no version);
  - a record with a source and a version (hand-written), showing the header version;
  - no `module.json` `description` or `version` is ever shown, and a `version` that differs from the record is not a finding.
- **One test per finding row:**
  - orphan folder, orphan map, interrupted replacement (with and without the old map), missing file and non-executable file;
  - each leftover form, including the staged map, both alone and next to an installed module (in that module's block);
  - unmanaged map stem, unmanaged directory and an invalid-name staging directory; `.DS_Store` and other files are ignored;
  - symlinked folder and symlinked map, dangling and pointing to another module (the target is unaffected, origin `unknown`);
  - missing and corrupt integrity records (each corrupt case);
  - invalid `module.json` (each reason, the one-line-per-reason order, the not-JSON/not-object exclusivity);
  - requires newer tingle (including the `0.10.0` vs `0.9.0` trap), invalid `min_tingle_version` (non-string, `v1.0.0`, `1.0`, `>=1.0.0`, control characters, sanitized);
  - no compatibility finding when the installed version is unknown or the key is absent.
- **Skipped maps:**
  - one fixture per row of the README's warning-text table, asserting that `list`'s reason equals the `commands --status` reason byte for byte;
  - a test that every reason prefix the loader can emit is a key of `list.sh`'s prefix table, so a change in the loader's text fails the test.
- **Remedies:** every remedy except "remove it by hand" names a module name that passes `module_name_is_valid`. The end-to-end check that `remove` accepts each remedy is added with #397.
- **`--force`/`--path`:** replace remedies carry `--force`; a `path` or `unknown` origin gets the `--path <dir>` form.
- **Sanitizing:** control characters in a `short_help`, a path or a reason come out as `?`.
- **Exit 1:** a faked `bin/tingle commands --status` that fails produces the one-line message on stderr, an empty stdout and exit 1.
- **Read-only:** a `tree_state` snapshot of the root is unchanged after `list`, including with leftovers present. No lock is taken, and `sources/cache/` is never read.
- **CLI** (extend `test_module_cli.py`):
  - `list --help` gives exit 0 and the usage on stdout;
  - `list x` gives exit 2 and `unexpected argument 'x'`;
  - `list --foo` gives exit 2 and `unknown option '--foo'`;
  - control characters in either word are replaced;
  - `tingle module --help` shows the new `list` line;
  - `test_hub_help_prints_the_long_help` still passes with the updated `long_help`.
- **Completion** (extend `test_module_completion.py`): `list` is offered at the first level, through `module_complete` and through the hub; nothing is offered after `list`.

## Files to Change
- `python/tests/shell/test_module_list.py` — new.
- `python/tests/shell/test_module_cli.py` — `list` usage, help and usage errors; the `module --help` text.
- `python/tests/shell/test_module_completion.py` — `list` at the first level, nothing after it.
- `python/tests/shell/support/modules.py` — only if a small helper is missing (for example writing a leftover or a symlinked entry).
