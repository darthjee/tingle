# Run the prune after a successful update (web and git)
**Web install.** In `install/update.sh`, after `update_wire` (l.370-380; lock already released, success message printed), when `TINGLE_UPDATE_PRUNE_IMAGES=1`: source `core_images.sh` from the new tree's install folder and run `core_prune_images "$UPDATE_TARGET" "$(cat "$UPDATE_TARGET/shell/linux/VERSION")" 0`. Make `update_main` return its status, and change `install/installer.sh` update mode (l.258-266) to `exit` with that status instead of `exit 0`, so a failed removal exits 1 with the update kept. Add `docker.sh` and `core_images.sh` to the installer's helper presence check (l.181-188), and document `TINGLE_UPDATE_PRUNE_IMAGES` in its env-var header (l.143-165). Nothing is pruned on any earlier failure, since `update_main` dies before reaching this point.

**Git checkout.** New `shell/update/after_pull.sh` (`set -euo pipefail`): run `"$TINGLE_FOLDER/bin/tingle" install` as a child (fail → exit with its status, no prune), then source `install/core_images.sh` and run `core_prune_images "$TINGLE_FOLDER" "$(cat shell/linux/VERSION)" 0`, then exit with its status.

## Files to Change
- `install/update.sh` — prune after `update_wire` when requested; return status
- `install/installer.sh` — helper list, env doc, propagate update status
- `shell/update/after_pull.sh` — new git-checkout post-pull script
