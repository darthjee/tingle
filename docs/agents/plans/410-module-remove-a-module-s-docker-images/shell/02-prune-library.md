# Image pruning library in install/module.sh

Add the functions that read declared images and pick what to remove. They
delete nothing on their own. Declare `MODULE_PRUNE_IMAGES=""` with the other
request globals.

- `module_read_images <module_json>`: prints the entries, NUL-separated, using
  one jq call. It returns 0 when the key is absent (nothing printed), 2 when
  the key is malformed (not an array, or any entry not a non-empty string),
  and 1 when the file cannot be read or is not an object (treat this as "no
  images"). A symlinked file is never read, the same rule as elsewhere.
- `module_docker_preflight`: runs `command -v docker`, then `docker info`
  under a 10 s watchdog. It calls `module_refuse` with the contract's
  "not installed" or "not running" message and returns 1 on failure.
- `module_image_id <ref>`: runs `docker image inspect --format '{{.Id}}' -- <ref>`
  and prints the ID, or returns 1.
- `module_core_image_ids`: from one `docker image ls --no-trunc --format
  '{{.Repository}}\t{{.ID}}'` call, prints the IDs whose repository (with any
  `docker.io/` prefix stripped) is `darthjee/tingle` or `darthjee/tingle_*`.
- `module_other_image_ids <root> <name>`: for every `vendor/<other>/` with a
  valid name other than `<name>` (no dot-prefixed folders, no symlinks),
  prints `<id>\t<other>` for each declared image that resolves to an ID.
- `module_container_uses <id>`: succeeds when `docker ps -a -q --filter
  ancestor=<id>` prints anything.
- `module_plan_prune <root> <name> <declared…> [-- <keep_ids…>]`: applies
  steps 3a–3e of the selection algorithm and warns `kept image …` for each
  image it keeps. It stores the refs to remove in the array
  `MODULE_PRUNE_REFS`, and skips `-`-prefixed entries with the contract's
  warning.
- `module_prune_images`: for each ref in `MODULE_PRUNE_REFS`, prints
  `Would remove image <ref>` under dry run. Otherwise it runs `docker image rm
  -- <ref>` and prints `Removed image <ref>`, or warns `could not remove image
  …` and records the failure. It returns 1 if any removal failed.

## Files to Change

- `install/module.sh` — new functions, the `MODULE_PRUNE_IMAGES` global, and
  header comments documenting the new functions and the `docker` dependency.
