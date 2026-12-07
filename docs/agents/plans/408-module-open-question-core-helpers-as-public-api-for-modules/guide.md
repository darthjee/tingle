# Guide Plan: module: open question — core helpers as public API for modules

Main plan: [plan.md](plan.md)

## Shared contracts

- Write `### Core helpers` (anchor `#core-helpers`) in `docs/guides/module.md`, under `## \`tingle module install\``, after `### Interpreter version` and before `### Install a module`.
- Use the rule wording from [plan.md](plan.md#shared-contracts). The spec's normative text is `docs/agents/specs/module/README.md#core-helpers`, which `product-owner` writes.

## Implementation Steps

### Step 1 — Add the Core helpers section for module authors

Add a short section in the style of `### Interpreter version`. Open with "This part is for module authors." Then cover:

- tingle's own files (its shell scripts and Python packages such as `docker_run.sh`, `DockerRunner` and `common.arg_parser`, `commands/*.json`, `shell/linux/VERSION`, and the layout of the tingle folder) are internal. They can change or disappear in any release, and a module that sources, imports or reads them may break after `tingle update`. tingle does not stop a module from doing it, but this is not supported.
- To reuse a helper, copy it into the module folder (Python under `lib/`, under the module's own package name) and treat the copy as the module's own code.
- In a copied helper that runs a Docker image, replace the image lookup with a pinned reference (`darthjee/tingle:<tag>` or a digest). Never read tingle's `VERSION` file.
- Keep a comment at the top of the copy that names the file it came from and the tingle release, so that you can check for later fixes. Fixes to tingle's copy do not reach yours.
- What a module can rely on: running `tingle <cmd>` (see the existing inter-module guidance, if present in the guide), the `run`/`complete` arguments described above, `module.json`/`commands.json`, and `~/.tingle/<name>/` for state.

Keep it short (about 15–25 lines), with no code snippet.

## Files to Change

- `docs/guides/module.md`: the new `### Core helpers` section.

## Notes

- `docs/guides/README.md` indexes guides, not sections, so it needs no change.
- Follow the guide's existing tone: second person, no spec jargon (no "normative", no issue numbers).
