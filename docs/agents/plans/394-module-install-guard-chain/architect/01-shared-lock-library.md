# Extract the shared lock library

The specs (`install-guard.md` *Lock*, `README.md` *Write lock*) move the lock protocol out of `install/update.sh` into a shared library, so `tingle update`, `module install` and (later) `module remove` keep one copy of it. Keep the lock path `<root>/.tingle-update.lock/`, so an already-released `tingle update` still serializes against module writes.

- Create `install/lock.sh` with `tingle_lock_take <root>`, `tingle_lock_release` and the optional `tingle_lock_on_stale` hook, as defined in [plan.md](../plan.md#shared-contracts).
- Stale-lock rule: a lock is stale when it has no pid file, its `pid` is not all digits, or the pid's process is gone (`kill -0`). Clear it by an atomic `mv <lock> <lock>.stale.$$`, then `rm -rf`, then retry the `mkdir`. Only one of two racing clearers wins the rename; the loser just retries. Remove leftover `<lock>.stale.*` folders. This also fixes the same race in `tingle update`, as the spec says.
- Refactor `update_take_lock` and `update_on_exit` in `install/update.sh` to source `lock.sh` from their own folder (`${BASH_SOURCE[0]}`) and call the helper. Map return 1 and return 2 to the existing `update_die` texts, and the stale hook to the existing `update_warn` text, so `tingle update`'s output doesn't change.
- `install/installer.sh`: add `lock.sh` to `for helper in manifest.sh update.sh verify.sh`, and mention it in the header comment.
- Check how `shell/update/executor.sh` and `install/bootstrap.sh` reach `update.sh`. Make sure every path that sources the new `update.sh` also finds `lock.sh` beside it, including an update run from an older release. The `install/` folder is already in the release allowlist.

## Files to Change
- `install/lock.sh` — new shared lock helper.
- `install/update.sh` — use the shared helper; same texts.
- `install/installer.sh` — add `lock.sh` to the helper list and header.
