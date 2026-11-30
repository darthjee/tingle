# Update docs to be written, dependencies and open questions

In `README.md`:

- **`## Documentation to be written`.** Extend the `docs/guides/module.md` row:
  - the trust section notes that modules from added sources or `--path` may pull and run images from any registry, while default-source modules use only `darthjee/*` images, and that `docker` access is root-equivalent on Linux;
  - author guidance covers the hardening profile, a Docker preflight (`command -v docker`, then `docker info` with a timeout; E1), an explicit pull with progress on stderr then `--pull never` (E2), multi-platform images (E3), digest pinning for third-party registries (E4), `--user` and read-only mounts (E7), and image clean-up with `docker image rm` / `docker image prune` (E5).
- **The *Dependencies* paragraph** that lists the non-blocking questions ("Non-blocking, each additive over the first version …"): remove #375 from the list and add a sentence that Docker dependencies (#375) are resolved and add no work, since tingle ignores images.
- **`## Open questions`.**
  - Remove the "Docker dependencies" row from *With an issue*. Add a row to *Resolved*, in the same shape as the #373 row: Topic "Docker dependencies"; Outcome a one-line summary (modules may run pinned images from their entry point and tingle ignores them; the default source uses only `darthjee/*` images and the hardening profile), with a link to *Docker images*; Issue [#375](https://github.com/darthjee/tingle/issues/375).
  - Add a row to *With an issue* for [#408](https://github.com/darthjee/tingle/issues/408): Topic "Core helpers", Question "May a module call core helpers (`docker_run.sh`, `DockerRunner`, …), and does that make them public API?", Affects "runtime dependencies, backward compatibility".

## Files to Change
- `docs/agents/specs/module/README.md` — *Documentation to be written*, the *Dependencies* paragraph and *Open questions*.
