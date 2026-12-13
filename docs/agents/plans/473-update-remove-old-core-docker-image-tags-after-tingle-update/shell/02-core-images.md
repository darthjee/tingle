# Core image selection and pruning (install/core_images.sh)
Create `install/core_images.sh` (sourced, sources `docker.sh` from its own folder) with `core_prune_images <install_root> <installed_tag> <dry_run>`:

1. `docker_preflight "tingle update"` → return 1 on failure.
2. Candidates: `docker_core_images` rows whose tag matches `^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$` and differs from `<installed_tag>`. The ref is `<repo>:<tag>` (without `docker.io/`). Untagged `<none>` rows and non-release tags are never candidates.
3. Keep set: for every `<install_root>/vendor/<name>/` (real dir, not symlink, valid module name, as in `module_other_image_ids`), `docker_read_images` its `module.json`. Status 2 prints the malformed-list warning; refs starting with `-` are skipped; each declared ref is resolved with `docker_image_id` into `<id>\t<name>`. Container set: `docker_container_image_ids`.
4. For each candidate (sorted, stable): if its ID is in the module set → `tingle update: kept image <ref> (used by module <name>)`; else if in the container set → `… (in use by a container)`; else add it to the removal list.
5. No candidates at all (before keep rules) → print `No old core image to remove`. Otherwise `docker_remove_refs "tingle update" <dry_run> <refs...>`; return its status.

## Files to Change
- `install/core_images.sh` — new: core selection, keep rules, removal
