# Plan: update: remove old core Docker image tags after tingle update

Issue: [473-update-remove-old-core-docker-image-tags-after-tingle-update.md](../../issues/473-update-remove-old-core-docker-image-tags-after-tingle-update.md)

## Overview
Add an opt-in `tingle update --prune-images` that removes local core image tags (`darthjee/tingle`, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity`, `darthjee/tingle_php_complexity`) whose tag is a release version other than the installed core tag (`shell/linux/VERSION`). It keeps images declared by installed modules (by image ID) and images used by any container. It reuses #410's Docker helpers, which are extracted from `install/module.sh` into a new shared `install/docker.sh`. Pruning runs after a successful update (web: the new release's `install/update.sh`; git: a new post-pull script), on the "already up to date" path, and as a read-only listing under `--check`.

## Agents involved

- [shell](shell.md)
- [cli](cli.md)
- [guide](guide.md)
- [product-owner](product-owner.md)

## Shared contracts

- **Flag**: `--prune-images`, accepted by `tingle update` in any position, at most meaningful once, combinable with `--check`, `--force` and `<version>`. Usage line: `usage: tingle update [--check] [--force] [--prune-images] [<version>]`.
- **Minimum target**: `PRUNE_IMAGES_MIN_VERSION=1.1.0` (the release that ships this feature, the next minor after 1.0.0). A pinned target below it with `--prune-images` is refused before any network call: `tingle update: --prune-images requires a target version 1.1.0 or later`, exit 1 (the executor's usage-error status, see Notes).
- **Handoff env var**: `TINGLE_UPDATE_PRUNE_IMAGES=1`, exported next to `TINGLE_UPDATE_FORCE` before `exec installer.sh` (unset otherwise). It is read by `install/update.sh` after `update_wire`.
- **Shared helper `install/docker.sh`**: sourced, sets no shell options, runs nothing, and is safe under `set -euo pipefail` and bash 3.2. Function names are prefixed `docker_`. Messages are emitted through caller-provided prefixes, so #410's text stays byte-identical:
  - `docker_preflight <who>`: the CLI check and `docker info` with a `DOCKER_TIMEOUT` (10) s watchdog. On failure it prints `<who>: --prune-images needs Docker, which is not installed; retry without --prune-images` (or `… not running; start it or retry without --prune-images`) and returns 1.
  - `docker_image_id <ref>`, `docker_read_images <module.json>` (status 0/1/2 as today), `docker_container_image_ids`: one `docker ps -a --no-trunc --format '{{.Image}}'` call resolved to IDs.
  - `docker_core_images`: one `docker image ls --no-trunc --format '{{.Repository}}\t{{.Tag}}\t{{.ID}}'` call. It prints `repo\ttag\tid` for the four exact core repositories, with `docker.io/` stripped.
  - `docker_remove_refs <who> <dry_run> <ref...>`: `Removed image <ref>` or `Would remove image <ref>` on stdout. On failure, `<who>: could not remove image <ref>; remove it with 'docker image rm <ref>'`, and it returns 1 if any removal failed.
- **Core prune entry point `install/core_images.sh`**: sourced, with `core_prune_images <install_root> <installed_tag> <dry_run>`. It returns 0 on success, 1 when the preflight fails or a removal fails. Keep lines go to stderr as `tingle update: kept image <ref> (<reason>)`, with reasons `used by module <name>` or `in use by a container`. When there is no candidate it prints `No old core image to remove` on stdout. A malformed module `images` list gives `tingle update: ignoring malformed images list of module <name>`.
- **Git checkout post-pull script**: `shell/update/after_pull.sh`. The executor execs it in place of `bin/tingle install` when `--prune-images` is given. It runs `bin/tingle install`, then `core_prune_images`.

## Notes
- The issue asks for status 2 for "target too old for --prune-images". `shell/update/executor.sh` exits 1 for every usage error today, so the plan uses 1 for consistency.
- The issue's keep rule "used by a container" is implemented with one `docker ps -a` call, not #410's per-ID filter. #410's own selection keeps its current calls, so its behaviour is unchanged.
- The git path cannot run anything after `git pull` in the old executor, and `bin/tingle install` never reaches `install/update.sh`. Hence the new `shell/update/after_pull.sh`.
- `install/*.sh` had no named owner. This plan assigns it to `shell` (see product-owner step 2).
