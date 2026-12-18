# Issue: module: install by name does not roll back an interrupted replacement without --replace

## Description
`tingle module install <name>` without `--replace` does not roll back an interrupted replacement. The module stays broken (its map points at a missing folder) until `install --replace` or `remove`.

Found while folding the module specs into the agent docs (#398, parent #364).

## Problem
When a replacement is cut off after the old folder is moved aside, `commands/vendor/<name>.json` exists, `vendor/<name>/` does not, and the old code is only in `vendor/.<name>.tingle-old/`. From there:

| Command | Result |
|---|---|
| `install --path <dir>` | rolls back, then refuses: `<name> is already installed; use --replace to replace it` |
| `install <name>` | refuses with the orphan-map text; `.tingle-old` stays, the module stays broken |
| `install <name> --replace` | rolls back, then replaces |
| `remove <name>` | rolls back, then removes |

Cause: `catalog_install` (`install/sources.sh`) runs `module_check_installed` as a pre-check before the download, without the lock or the recovery step. `module_recover` only runs later, in `module_install_main`, which is never reached.

The current refusal is not the intended behaviour:

- `docs/guides/module.md` promises that a replacement "is rolled back to the old module by the next `tingle module install` of the same name".
- The *Interruption guarantee* table in `docs/agents/module.md` says the same. Only the last bullet of its *Recovery step* section records the exception.
- The removed specs (`module-install.md`, `install-guard.md`, `catalog.md`; see the git history of `docs/agents/specs/module/`) asked for the roll back, and for an "already installed" refusal before the download.

## Expected Behavior
In that state, `install <name>` without `--replace` rolls `.tingle-old` back, then refuses with `<name> is already installed; use --replace to replace it`, exit 1, without downloading anything. This is what `--path` already does.

## Solution
In `catalog_install`, after the lookup and before the installed pre-check, run the recovery step when all of these hold:

- `--replace` was not given;
- `vendor/.<name>.tingle-old` is present (a symlink or a wrong type included, so that `module_recover` refuses it);
- `vendor/<name>` is not present (a dangling symlink counts as present).

The step reuses the functions of `install/module.sh`, which stays the only implementation of the write paths:

1. `module_check_root_writable`, then `module_take_lock`.
2. `module_recover <root> <name>`, with `--dry-run` under `--check`.
3. `module_check_installed`, still under the lock. It normally refuses here.
4. `tingle_lock_release`, and reset `MODULE_SIM_RECOVER` with the other globals, when the check passes (another process removed the module in between). The install then goes on as usual.

The fetch step's EXIT, INT and TERM traps are set before the lock is taken, and `catalog_fetch_cleanup` also calls `tingle_lock_release`, so no exit path leaves the lock behind. The lock is never held during the download.

### Alternatives rejected
- **Skip the pre-check in this state and let the guard chain recover**: less code, but it downloads a zip only to refuse, and fails offline or with a dead URL, leaving the module broken.
- **Keep the refusal and fix the docs**: leaves the module broken and install by name inconsistent with `--path`.

## Scope
In scope: the lone `.tingle-old` state above, for install by name without `--replace`, and the docs.

Out of scope:

- Leftovers beside a present `vendor/<name>/` (`.tingle-old`, `.tingle-new`, `.tingle-trash`, the staged map). The refusal still leaves them, `list` reports them, and `install --replace` or `remove` cleans them up.
- `install --path`, `install --replace` and `remove`, which already recover.
- The wording of existing messages.

## Edge cases

| Case | Behaviour |
|---|---|
| `--check` | prints `Would recover <name> from an interrupted replacement`, then the "already installed" refusal; exit 1; no lock, no write |
| `--replace` | unchanged: recovery stays in the guard chain, so it runs once and prints once |
| Lone `.tingle-old` with no map | rolled back, then refused with the orphan-folder text, before the download (today it downloads first) |
| Lock held by a live process, for example a replacement in flight | the existing "another tingle operation is in progress" refusal, instead of a false orphan-map one |
| Stale lock | cleared with the existing warning |
| `.tingle-old`, or another staging entry of the name, is a symlink or of the wrong type | `module_recover`'s refusal; nothing is deleted |
| The rename back fails, or the install root is not writable | the existing refusals; `.tingle-old` is kept |
| True orphan map (no `.tingle-old`) | unchanged: the orphan-map refusal, no lock, no download |
| The name is not in the catalog | unchanged: the lookup refuses first and nothing is recovered |

## Backward compatibility
- The exit status stays 1. Only the message changes in this state, from the orphan-map text to "already installed".
- A refused install by name can now write under `vendor/`. `--path` already does, and the write only restores the module's own old folder.
- A real run prints nothing about the roll back, as in the other commands.

## Testing
In `python/tests/shell/test_module_install_by_name.py`, asserting no zip download in each case:

- Interrupted replacement: rolled back, the "already installed" refusal, the old command runs again, no leftovers, no lock left.
- The same under `--check`: both messages, and the tree unchanged.
- Lone `.tingle-old` with no map: the orphan-folder refusal.
- Live lock: the busy refusal, and `.tingle-old` untouched.
- Symlinked `.tingle-old`: refused, and nothing deleted.
- A failed rename back: refused, `.tingle-old` kept, and the lock released.
- `--replace` over the interrupted state: recovered and replaced.
- `test_an_orphan_map_fails_before_downloading` keeps passing unchanged.

## Performance and security
- The normal path gains only file tests: no lock and no extra process.
- The name is validated by `module_name_is_valid` before it is used in a path, and `module_recover` follows no symlink.
- The restored folder is not re-hashed, as in the other commands; `tingle module check` covers that.

## Documentation
- `docs/agents/module.md`: remove the exception bullet from *Recovery step* and state where install by name recovers; update step 2 of *Fetch step contract*, and the text on the traps set before an orchestrator.
- `docs/guides/module.md`: in *When an install is refused*, qualify "A refused install writes nothing" with the roll back; in the interruption notes, say that without `--replace` the install then refuses as already installed; in the `interrupted install` finding, say that cleaning up by name over an installed module needs `--replace`.
- The header comments of `install/sources.sh` (`catalog_install`, `catalog_fetch_cleanup`).

## Benefits
- An interrupted replacement repairs itself on the next install by name, offline included.
- Install by name and `--path` behave the same, and the documented interruption guarantee holds for both.
