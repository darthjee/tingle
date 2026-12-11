# Wire pruning into remove and install --replace

**`module_remove_main`**, when `MODULE_PRUNE_IMAGES` is set:

1. After `module_remove_check_drift` passes, and before the dry-run exit,
   read the images from `$(module_folder_to_check "$root")/module.json`. When
   there is no folder half, or the key is absent, warn `<name> declares no
   images; no image was removed`. When the key is malformed, warn and treat it
   as no images.
2. If there is at least one entry, call `module_docker_preflight || exit 1`,
   then `module_plan_prune`.
3. Under `--check`: print the remove line, then `module_prune_images` (which
   prints the would-lines), and exit 0.
4. Otherwise remove the module exactly as today, then call
   `module_prune_images`. Exit 1 if it failed, else 0. This also applies when
   the trash was left behind: keep that warning and its exit status, and
   combine it with the prune result.

**`module_install_main`**, when `MODULE_PRUNE_IMAGES` is set (and so
`MODULE_REPLACE` is set; fail closed with `--prune-images requires --replace`
otherwise, mirroring the `--force` guard):

1. After `module_check_drift`, read the old images from the installed
   `vendor/<name>/module.json` (or the folder to check under a simulated
   recovery), and the new images from `$tree/module.json`.
2. If the old list has entries, run the preflight (`|| exit 1`, nothing
   written). Resolve the IDs of the new images, and call `module_plan_prune`
   with the old entries and those IDs as keep IDs (reason
   `still declared by the new version`).
3. Under `--check`, print the would-line, then the would-removes, and exit 0.
   Otherwise run `module_write`, the success line and the existing warnings,
   then `module_prune_images`, and exit with its status.

Without `--prune-images`, both paths must behave byte-for-byte as before and
must never run `docker`.

## Files to Change

- `install/module.sh` — `module_remove_main` and `module_install_main`.
