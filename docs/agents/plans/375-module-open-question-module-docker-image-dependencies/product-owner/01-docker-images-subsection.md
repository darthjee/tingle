# Add the Docker images subsection

In `README.md → ## Runtime dependencies`, add a `### Docker images` subsection before `### Alternatives considered`. It holds the normative text from issue #375:

- **Permission (item 1).** A module may run one or more Docker images from its entry point, for native, per-platform or heavy dependencies. Docker is never required for pure-Python or pure-JavaScript libraries: bundling inside `vendor/<name>/` stays the primary route.
- **What tingle does (item 4).** tingle ignores Docker images at install, `list`, update, `remove` and run time. The module's entry point owns its preflight, pull and run. Whether a module may declare its images is decided with #374 and #391; any declaration stays optional and informational. A check on declared references was rejected, because a declaration does not bind what the entry point runs.
- **Namespace (item 2).** Default-source modules use only `darthjee/*` images, as a curation rule (link to *Curation*). Modules from added sources and `--path` may use any registry.
- **Tags and pins (item 3).** Default source: every reference is pinned (an explicit non-moving tag or a digest; never `latest`, an untagged reference or any other moving tag), and a module image published by the maintainer is tagged with the module's version. Other sources: pinning is recommended, by digest for third-party registries. tingle does not check it.
- **Core images (item 5).** A module may use `darthjee/tingle`, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity` or `darthjee/tingle_php_complexity` only through a pinned tag or digest, including as a `FROM` base. It must never derive the tag from the installed tingle. `shell/linux/VERSION` is not part of the module contract. Core helpers as public API are an open question (#408).
- **Hardening profile (item 7).** The 8-point `docker run` profile (`--rm` with list-form arguments; explicit pull then `--pull never`; `--network none` unless needed; `--security-opt no-new-privileges`; `--user <uid>:<gid>`; read-only, minimal mounts; never `--privileged`, `--network host`, `--pid host`, added capabilities or the Docker socket; a pinned reference). It is a review requirement for the default source, with any deviation justified and documented, and recommended for every other module.
- **Images left in the cache.** `remove` and update never delete Docker images (edge cases E5 and E6). Removing them is deferred to #410 and, if it comes, must be opt-in.
- **No Docker-in-Docker, no Docker replacement promised** (edge cases E8 and E9).

Then:
- Change the existing bullet "Native or per-platform dependencies … go through a Docker image ([#375]…). tingle does not check this." so it links to the new subsection.
- Remove the `> **Open question:** May a module require a Docker image…` marker under *Runtime dependencies*.
- Add an `### Alternatives considered` block for Docker images (or extend the existing one in a clearly separated list) with the rejected options from the issue: `darthjee/` for every module, any registry for the default source, unrestricted tags, digest only, version-matched tags required for every module, forbidding core images, tracking the installed tingle's version, and, for item 4, an informational declaration now (deferred), install-time checks, pre-pull at install, and tingle running the container. Keep the existing "Docker only" alternative as it is.

## Files to Change
- `docs/agents/specs/module/README.md` — new `### Docker images` subsection, the updated bullet, the removed marker and the Docker alternatives.
