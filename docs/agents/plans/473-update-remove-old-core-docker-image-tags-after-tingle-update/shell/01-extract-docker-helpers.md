# Extract Docker helpers into install/docker.sh
Create `install/docker.sh` (sourced; sets no shell options; runs nothing; safe to source twice; bash 3.2; safe under `set -euo pipefail`). Move the generic parts of #410's helpers out of `install/module.sh` (l.1484-1602, l.1762-1775) into it, with the names and signatures in [plan.md#shared-contracts](../plan.md#shared-contracts):

- `module_read_images` → `docker_read_images`
- `module_docker_preflight` → `docker_preflight <who>`. The refusal text is built from `<who>` so module.sh passes `tingle module $MODULE_VERB` and gets the same bytes as today; the sanitisation `module_sanitize` applies goes into a local `docker_sanitize`.
- `module_image_id` → `docker_image_id`
- the `docker image rm` loop of `module_prune_images` → `docker_remove_refs <who> <dry_run> <ref...>`
- new: `docker_core_images` (Repository/Tag/ID listing, exact four repos) and `docker_container_image_ids` (one `docker ps -a` call)

Keep thin wrappers (or direct call-site changes) in `install/module.sh` so `module_plan_prune`, `module_prune_images`, `module_core_image_ids` and `module_container_uses` behave exactly as before. `module.sh` sources `docker.sh` from its own folder, as it does `manifest.sh`/`lock.sh` (l.116-119). Update module.sh's header (l.95-110) to point to docker.sh.

## Files to Change
- `install/docker.sh` — new shared helper
- `install/module.sh` — source docker.sh; delegate to it; header doc
