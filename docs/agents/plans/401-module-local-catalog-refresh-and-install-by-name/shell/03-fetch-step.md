# Fetch step and guard-chain hand-off

Add the fetch entry point (in `install/catalog.sh`, or a separate `install/fetch.sh` if `catalog.sh` grows too large). It implements the 9-row table in `catalog.md → Fetch step contract`:

1. Check the required tools: `curl`, `unzip`, `jq`, and `sha256sum` or `shasum`. Refuse with nothing written.
2. Look the name up (`catalog_lookup`). Then, **before any download**, refuse an already-installed name when `--replace` was not given, with the existing "already installed" message that suggests `--replace` (reuse the wording of `module_check_installed`). The guard chain still checks again as the final authority.
3. Create the work folder with `mktemp -d "${TMPDIR:-/tmp}/tingle-module.XXXXXX"`, and set an EXIT/INT/TERM trap that removes it during the fetch.
4. Download with `curl -q -fsSL --proto =https --proto-redir =https --connect-timeout 10 --speed-limit 1024 --speed-time 30 -o <work>/module.zip <url>`. On failure, refuse with "could not download" and suggest `refresh`.
5. Check the hash with `tingle_sha256`, as a full lowercase 64-hex comparison. On a mismatch, refuse, say the catalog may be stale, and do not retry.
6. Check the entries with `unzip -Z`: refuse an absolute path, a `..` component or a symlink.
7. Unpack into `<work>/tree/`.
8. Apply the zip root rule:
   - `commands.json` at the root wins;
   - otherwise use the single top-level folder that holds `commands.json`;
   - otherwise refuse with the exact spec text.
9. Hand off to the guard chain:
   - set `MODULE_ORIGIN` (`default` or the source name), `MODULE_ORIGIN_VERSION` and `MODULE_ORIGIN_SHA256`;
   - add the work folder to `MODULE_CLEANUP_PATHS`;
   - set the expected module name;
   - call `module_install_main <root> <chosen-tree>`, whose EXIT trap replaces the fetch trap.

Changes to `install/module.sh`:
- Add a `MODULE_EXPECTED_NAME` request global, documented in the header. When it is set, the name check (right after `module_check_map`/`module_check_names` read `MODULE_NAME`) refuses a mismatch between the catalog name and `module.json`'s `name`, with nothing written.
- Make sure check 0 accepts the work folder (it is outside the install root by construction).

`--check`: the fetch runs into the work folder, which is removed afterwards. Nothing is written under the install root, and the exit status equals the real run's (already true once `MODULE_DRY_RUN` is set).

The fetch, check 0 and the snapshot all run before `module_take_lock`. Do not move the lock.

## Files to Change
- `install/catalog.sh` (or the new `install/fetch.sh`): the fetch step.
- `install/module.sh`: the `MODULE_EXPECTED_NAME` global and its check, plus header docs. Nothing else changes in the pipeline.
- `shell/module/executor.sh`: call the fetch entry point in name mode (wired in step 01).
