# Executor: flag, preflight, min version, up-to-date and --check paths
In `shell/update/executor.sh`:

- Header usage (l.15), option docs and exit-code table (l.128-145): document `--prune-images` and `TINGLE_UPDATE_PRUNE_IMAGES`.
- `usage()` (l.167-169) and arg parsing (l.171-200): accept `--prune-images` (sets `PRUNE=1`).
- Source the installed `install/docker.sh` and `install/core_images.sh` next to manifest.sh/verify.sh (l.160-165).
- **Preflight first**: when `PRUNE=1`, run `docker_preflight "tingle update"` right after argument parsing, before the git/web dispatch and before any API call or download. On failure exit 1 with nothing changed.
- **Min version** (web): after a pin is validated (l.367-369) and after the resolved latest (l.436), refuse `PRUNE=1` with `version_lt "$TARGET" "$PRUNE_IMAGES_MIN_VERSION"`, with the shared-contract message, exit 1.
- **Already up to date** (web l.441-444, git l.313-317): after printing the up-to-date line, if `PRUNE=1` run `core_prune_images "$TINGLE_FOLDER" "$(cat "$TINGLE_FOLDER/shell/linux/VERSION")" 0` and exit with its status.
- **`--check`** (web l.459-483, git l.319-322): after the existing output, if `PRUNE=1` run `core_prune_images … 1`, using the target's tag for the web path (`$TARGET`, since release images are tagged with the tingle version) and the current `shell/linux/VERSION` for git. Exit 0 unless the listing itself failed.
- **Web handoff** (l.702-706): export `TINGLE_UPDATE_PRUNE_IMAGES=1` when `PRUNE=1`, else `unset` it, mirroring `TINGLE_UPDATE_FORCE`.
- **Git handoff** (l.333): when `PRUNE=1`, `exec "$TINGLE_FOLDER/shell/update/after_pull.sh"` instead of `bin/tingle install` (still the last statement; nothing runs between the pull and the exec).

## Files to Change
- `shell/update/executor.sh` — flag, preflight, version floor, prune on up-to-date/--check, handoff
