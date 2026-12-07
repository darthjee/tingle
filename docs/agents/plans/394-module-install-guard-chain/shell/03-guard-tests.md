# Tests: check 0, snapshot and checks 1 to 10

Cover the guard-chain bullets of `install-guard.md` *Tests*, each with its exact refusal text, asserting that nothing is written under the install root.

- **Check 0 (location).**
  - Refused, with nothing written: the install root itself; a source inside `vendor/<name>/`; inside a `.tingle-new` leftover; a parent of the root; a symlink into the root; a missing path; `""`.
  - A regular file (`foo.zip`) gets the unzip hint.
  - Accepted: a trailing slash, `.`, a relative path, a path with spaces, a symlinked `<dir>` argument.
- **Snapshot.**
  - Calls `module_snapshot` directly. A FIFO or an unreadable entry is refused.
  - A change to the source after the snapshot has no effect on what is checked or installed.
- **Check 1.** Invalid JSON, a map that is not an object, no command, an empty or missing `path` or `short_help`.
- **Check 2.**
  - Missing `module.json`; a root that is `[]`, `"x"` or `null`; a missing or non-string `name`.
  - A name failing the pattern; an invalid command name; a hub verb as a command name.
- **Checks 2a and 2b.** Every case listed under check 2a (#376) and check 2b (#391), in both lanes, `--check` included.
- **Check 3.** A core command name as the module name, and a hub verb as the module name (`module name '<name>' is reserved`), `--check` included.
- **Check 4.** Each row of the map/folder table, and the symlinked halves (#390), with a sentinel file in the link target left unchanged. The symlinked halves also run in the Alpine lane.
- **Check 5.** Collision with a core command. Collision with another installed module, allowed when replacing that same module. Names claimed by skipped maps, one fixture per skip reason (#390). An orphan map blocks a collision.
- **Check 6.** A `path` outside `vendor/<name>/`, and a `vendor/<x>/` folder that differs from `name`.
- **Check 7.** A referenced file that is missing, or not executable.
- **Check 8.** A symlink anywhere in the source tree.
- **Check 9.** A top-level `.tingle-integrity.json` or any other `.tingle-*` entry, named in the message. A newline in a file name or a folder name.
- **Check 10.** An unwritable install root is refused before the lock: no lock folder is created. Unwritable `vendor/` and `commands/vendor/`, and absent ones under an unwritable parent. These are non-root-guarded tests.

## Files to Change
- `python/tests/shell/test_module_guard_chain.py` — new: check 0, the snapshot and checks 1 to 10.
