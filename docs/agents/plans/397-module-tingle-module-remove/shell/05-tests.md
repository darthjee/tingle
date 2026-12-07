# Tests in the shell harness

Cover the spec's "Tests" list item by item, on both lanes (`make tests`).
Follow the style of `test_module_replace.py` and `test_module_list.py`, with
the `tingle_env`, `run_tingle`, `call_fn`, `fake_command` and `non_root`
fixtures, and the `support/install.py` / `support/modules.py` helpers.

- **New `python/tests/shell/test_module_remove.py`:**
  - both halves are removed, the map first (assert the order with
    `fake_command` call logs for `rm`/`mv`, or with a `mv` shim that checks the
    map is already gone);
  - orphan map, orphan folder, an unknown name, an invalid name (including
    with a hand-placed `My_Mod.json` / `Bad/`) and `remove -- --x` → 1;
  - leftovers: `.tingle-new`, `.tingle-trash`, a lone staged map → `Removed
    leftovers of <name>`. A lone `.tingle-old` → the orphan folder line.
    `--check` → `Would remove leftovers of <name>`, with the tree unchanged. A
    staged map beside an installed module → both are removed. A name with
    nothing to clean → not installed;
  - symlinks: a folder link and a map link are unlinked, and the target and a
    sentinel file in it are intact. A dangling link is unlinked. With
    `vendor/b` → `vendor/a`, `remove b` leaves `vendor/a` and its record
    intact. No `--force` is needed, and the line is `(commands: )` for a linked
    map;
  - drift: a changed or missing recorded file → the exact refusal text,
    nothing deleted; `--force` → removed. A missing, corrupt or unsafe-path
    record → removed without `--force` (an unsafe path pointing at a FIFO
    outside, as in `test_module_replace.py`, proves it is never opened). Only
    extra files → removed. `--force` on an orphan map → removed;
  - `--check`: the halves, drift and exit status, with the tree byte-identical
    (`tree_state`), no lock directory created, a live lock reported, and the
    `Would recover …` line;
  - write robustness: a step-3 `rm` shim fails → exit 0, success line, exact
    warning, and the next run deletes the trash. A step-2 `mv` shim fails →
    exit 1, an orphan folder with a matching record, and a retry without
    `--force` succeeds. Interrupted states built on disk;
  - lock: the live-pid busy text, exit 1; a stale lock is cleared with a
    message;
  - writability (`non_root`): the install root, `vendor/` and
    `commands/vendor/` → the exact text, nothing deleted;
  - a module shipping a `0555` folder is removed;
  - after removal, the commands are gone from `tingle --help` and dispatch;
  - no tty: run with stdin closed, and `TINGLE_ASSUME_YES` is ignored.
- **`test_module_cli.py`:** drop `remove` from the unknown-subcommand words
  (line ~78). Add the `remove` usage errors (no name, two names, unknown
  option → exit 2, with the exact first line and the `remove` usage on
  stderr), `remove --help` (also with an unknown option or no name → exit 0,
  stdout), and `tingle module --help` listing `remove`. Add a
  `remove_usage_error` helper to `support/install.py` next to
  `list_usage_error`.
- **`test_module_completion.py`:** replace the `["remove", ""]`
  unknown-subcommand case (line ~86). Add: the subcommand list includes
  `remove`; flags are not repeated; names include an orphan map and an orphan
  folder; `.tingle-*` and invalid names are hidden; absent vendor folders give
  no names; nothing after a name or after `--`; exit 0 always.
- **`test_module_interface.py`:** add `module_remove_main` to
  `PUBLIC_FUNCTIONS`, and add the completion copy of `module_name_is_valid` to
  the copy-equality check if one was added in step 04.
- **Existing `install --replace` drift tests** must still pass unchanged, which
  guards the `module_print_drift` extraction.

## Files to Change
- `python/tests/shell/test_module_remove.py` (new)
- `python/tests/shell/test_module_cli.py`
- `python/tests/shell/test_module_completion.py`
- `python/tests/shell/test_module_interface.py`
- `python/tests/shell/support/install.py`
