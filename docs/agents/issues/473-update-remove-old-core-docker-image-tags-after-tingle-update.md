# Issue: update: remove old core Docker image tags after tingle update

## Description
Spun off from #410 (module: remove a module's Docker images).

Each `tingle update` moves the core to a new release, and the core commands then pull `darthjee/tingle*:<new version>` images (`darthjee/tingle`, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity`, `darthjee/tingle_php_complexity`). The images tagged with old versions stay in the local Docker cache for good. #410's `--prune-images` always keeps core images (any tag), so it doesn't cover this.

## Problem
Old core image tags pile up in the user's Docker cache after every update. Users must know the core repositories to clean them up with `docker image rm`.

## Expected Behavior
A new opt-in flag, `tingle update [--check] [--force] [--prune-images] [<version>]`. It is never the default: without the flag, `tingle update` behaves exactly as it does today. It follows the conventions #410 set for `tingle module install/remove --prune-images` (`docs/agents/specs/module/install-guard.md`, "Pruning images on replacement").

### Command shape
- A flag on `tingle update` rather than a separate command. Pruning still runs when the install is already up to date. So `tingle update --prune-images` also cleans up after an earlier update that ran without the flag, and no new hub command is needed.
- It is allowed on web installs and on git checkouts. Unlike `--force`, it is not refused on a git checkout, since core images pile up there too.

### What counts as an old tag (the candidates)
- The candidates are the local images whose repository is one of the four core repositories, matched exactly, with or without a `docker.io/` prefix (the same matching as `module_core_image_ids`), **and** whose tag is a tingle release version (`X.Y.Z` or `X.Y.Z-<suffix>`), **and** whose tag differs from the installed core tag.
- The installed core tag is the content of `shell/linux/VERSION` after the update, which is the tag core resolves its images from. Tags newer than the installed one (left behind by a downgrade) are candidates too. The rule is "every release tag except the installed one", with no semver comparison.
- Never candidates: untagged (`<none>`) images, which `docker image prune` handles; tags that are not release versions (for example a locally built `darthjee/tingle:dev`); and any image outside the four core repositories.

### Keep rules
A candidate is kept, with a `kept image <ref> (<reason>)` line on stderr, when:
- **an installed module declares it**: its image ID equals the ID of any image that an installed module lists in `images` in its `module.json` (#410). The comparison is by image ID, so a module that pins by digest (`darthjee/tingle@sha256:…`) or by tag keeps the matching local tag. A malformed `images` list is ignored with a warning, as in #410.
- **a container uses it** (running or stopped), the same rule as #410.

### Docker preflight
- When `--prune-images` is given, the #410 preflight (`command -v docker`, then `docker info` with a 10 s timeout) runs **before anything is downloaded or changed**.
- If Docker is missing or not running, the update is refused with status 1 and nothing is changed, using #410's wording adapted to `tingle update`, for example `--prune-images needs Docker, which is not running; start it or retry without --prune-images`. The user asked for pruning explicitly, so they get a refusal rather than a silent skip. This matches #410.

### Order and failure
- Images are removed only **after the update ends successfully**, so the new release is in place first. If the update is refused, aborted (for example by local edits without `--force`, or a signature failure) or fails, no image is removed.
- Each removal uses `docker image rm -- <ref>` on the tag reference, never on the image ID, so a tag that shares its ID with a kept tag is only untagged.
- Output is the same as #410's: `Removed image <ref>` on stdout, and `kept image <ref> (<reason>)` on stderr with the `tingle update: ` prefix. A failed `docker image rm` is reported with a hint (`remove it with 'docker image rm <ref>'`), and the run exits 1 at the end while the update stays applied.
- When nothing is a candidate, it prints `No old core image to remove`.

### `--check`
- `tingle update --check --prune-images` runs the preflight and the selection using only read-only Docker commands (`image ls`, `image inspect`, `ps`). It prints `Would remove image <ref>` and the `kept image …` lines, and never calls `docker image rm`.
- The selection assumes the target version's tag as the installed one, so the dry run lists what the real run would remove.

### Where it runs (implementation constraint)
- The running `executor.sh` hands off to the **new** release's installer (or, on a git checkout, `exec`s the pulled `bin/tingle install`), so it cannot prune after the update itself. The flag reaches the new installer as an environment variable (for example `TINGLE_UPDATE_PRUNE_IMAGES=1`, alongside `TINGLE_UPDATE_FORCE`), and the installer prunes after a successful replacement.
- On the "already up to date" path and under `--check`, nothing is handed off, so the executor prunes (or lists) itself.
- **Pinned target too old:** a target version whose installer predates this feature would ignore the variable without any message. The executor refuses `--prune-images` with such a target (status 2, `--prune-images requires a target version X.Y.Z or later`).
- **Old executors:** an install from before this feature rejects `--prune-images` as an unknown option. The guide documents that the first update to the version that ships the feature runs without the flag. After that, `tingle update --prune-images` (an up-to-date run) cleans up.

### Code reuse
- Move the Docker helpers from `install/module.sh` (`module_docker_preflight`, `module_image_id`, `module_core_image_ids`, the container-in-use check and the `docker image rm` loop) into a shared helper sourced by both `module.sh` and the update/installer code. Pass the refusal and warning prefixes in as parameters, so #410's messages stay the same.
- `module_read_images` is reused to gather the `images` lists of every installed module.

### Testing strategy
- Python tests in the style of `python/tests/shell/test_module_prune_images.py`, with a stubbed `docker` on `PATH` that records calls, covering:
  - candidate selection: other release tags removed; the installed tag, non-release tags, untagged images and non-core repositories left alone; the `docker.io/` prefix matched
  - keep rules: declared by a module by tag, by digest and by retag (same ID); used by a running or stopped container; a malformed `images` list (warning)
  - preflight: docker missing, `docker info` failing or timing out, and nothing downloaded or changed in each case
  - order: no removal when the update is refused or aborted; removal after success; up-to-date run; git checkout
  - `--check`: `Would remove` lines, no `image rm` call
  - failure: a failing `image rm`, giving exit 1 with the update kept
  - a pinned target older than the feature, refused
  - usage, help text and completion (`--prune-images` offered once)
- The ShellCheck lint (#420) covers the new helper.

### Performance & security
- One `docker image ls` and one `docker ps -a`, plus one `image inspect` per module-declared ref; no per-tag loop of Docker calls beyond the removals.
- Only exact core repository names and release-version tags are ever passed to `docker image rm`, always after `--`, with no shell interpolation. tingle never removes an image it does not own.

### Backward compatibility
- The flag is opt-in, so default `tingle update` behaviour, output and exit codes are unchanged.
- The refactor of the #410 helpers must keep `tingle module install/remove --prune-images` messages and behaviour byte-for-byte, and its existing tests must pass unchanged.

### Documentation
- `docs/guides/update.md`: the flag, an example, and the note about the first update to the version that ships it.
- The update usage/help text and bash completion.
### Out of scope
- Module-owned images (#410).
- Untagged/dangling images, and Docker build cache (`docker image prune`, `docker builder prune`).
- Non-core images, and core tags that are not release versions.
- A separate prune command, and pruning by default.
