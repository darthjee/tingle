# Tests
Add `python/tests/shell/test_update_prune_images.py`, reusing the `DockerFake` from `test_module_prune_images.py`. Move `DockerFake` into `python/tests/shell/support/docker.py` and extend its `image ls` output with a Tag column and its `ps -a` output with image references, keeping the #410 tests green. Use `signing_kit`/`installed_root` for web installs, and rewrite `shell/linux/VERSION` per published test release.

Cover:
- Selection: other release tags of the four repos are removed. Left alone: the installed tag, `:dev`, `<none>`, `darthjee/other`, and `docker.io/` prefixed rows (matched).
- Keep rules: declared by a module by tag, by digest and by a retag with the same ID; used by a running or stopped container; a malformed module `images` list (warning).
- Preflight: docker missing, `docker info` failing, and the watchdog timeout. Each refuses with exit 1, with no download and no file changed.
- Order: no removal when the update is refused (local edits without `--force`, bad signature); removal after success; the up-to-date run; a git checkout (pull, then `after_pull.sh`).
- `--check --prune-images`: `Would remove image` lines and no `image rm` call (web and git).
- A failing `docker image rm`: exit 1, with the new version installed.
- A pinned target below 1.1.0 with `--prune-images`: refused before any network call.
- Usage: an unknown option still errors; `--prune-images` appears in the usage line. Completion: `--prune-images` offered once (extend `test_completion.py`).
- The #410 tests pass unchanged after the extraction.

## Files to Change
- `python/tests/shell/support/docker.py` — shared DockerFake (moved and extended)
- `python/tests/shell/test_module_prune_images.py` — import DockerFake from support
- `python/tests/shell/test_update_prune_images.py` — new
- `python/tests/shell/test_completion.py` — update completion cases
