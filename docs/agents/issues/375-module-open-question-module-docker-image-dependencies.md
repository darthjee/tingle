# Issue: module: open question — module Docker image dependencies

## Description
Resolve one of the open questions of the module design (parent #364): **docker dependencies**.

Whether a module may require a Docker image, and whether that image must sit under the `darthjee/` namespace for the version-matched tag convention to hold.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

### In scope
This issue decides the Docker-specific parts of module dependencies:

1. **Permission.** Whether a module may require a Docker image. [#373](https://github.com/darthjee/tingle/issues/373) already routes native or heavy dependencies through Docker; this issue turns that into normative text.
2. **Namespace.** Whether a module image must sit under `darthjee/`, or any registry or namespace is allowed.
3. **Tag and pin convention.** What a module's image reference must look like (version tag, digest pin, or unrestricted), and whether the core rule (tag = tingle release version, from `shell/linux/VERSION`) applies to modules at all.
4. **What tingle does about it.** Whether tingle checks for Docker, pulls the image, or knows about it at install, `list` or run time, or ignores it entirely (the module's entry point calls `docker` itself).
5. **Use of core images.** Whether a module may pull and run the core images (`darthjee/tingle`, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity`, `darthjee/tingle_php_complexity`).
6. **Trust wording.** Whether the trust notices or the guide mention that a module can pull and run third-party images.
7. **Run hardening** (`--network none`, `--user <uid>:<gid>`, `--security-opt no-new-privileges`, read-only mounts). Covered as recommended practice for module authors, not enforced by tingle. Item 4 settles that tingle never runs the container, so hardening is never enforced by tingle.

### Out of scope
- Any code change. If the answer needs code, a separate implementation issue is spawned under #364.
- **The `module.json` field.** The exact field name and schema for declaring an image belong to [#391](https://github.com/darthjee/tingle/issues/391). This issue decides only whether a declaration exists and what it means.
- **Dependencies in general.** Whether tingle resolves any declared runtime dependency belongs to [#374](https://github.com/darthjee/tingle/issues/374). This issue covers only the Docker case.
- **Signing and verifying images.** That belongs to [#372](https://github.com/darthjee/tingle/issues/372) and [#370](https://github.com/darthjee/tingle/issues/370), and only if this issue decides tingle verifies anything.
- **Interpreter and library versions**, inside or outside the image, belong to [#403](https://github.com/darthjee/tingle/issues/403).
- **Building and publishing module images.** That is the module author's job. `scripts/release_image.sh` stays untouched.
- **Core helpers as public API.** Whether a module may call `shell/linux/docker_run.sh`, the Python `DockerRunner` / `resolve_image` and other core helpers is split out to [#408](https://github.com/darthjee/tingle/issues/408).
- The other open questions, each of which has its own issue under #364.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the trust model and module metadata.

## Expected Behavior
The question is answered (see Solution). This issue changes only `docs/agents/specs/module/`. No implementation issue is needed: the related code work is already filed as [#409](https://github.com/darthjee/tingle/issues/409) (release guard) and [#410](https://github.com/darthjee/tingle/issues/410) (removing a module's images, deferred).

The specs are updated as follows:

- **`README.md` → `## Runtime dependencies`:** a new `### Docker images` subsection holds the normative text for items 1–5 and 7: permission, namespace split by origin, pinned references with the version-matched tag for default-source module images, tingle ignoring images at every stage, pinned use of core images, and the 8-point hardening profile with who it binds. The existing bullet "Native or per-platform dependencies … go through a Docker image" links to it. The `> **Open question:**` marker for #375 is removed. The "Docker only" alternative stays as it is.
- **`README.md` → `## Trust model`:** the trust notice text is unchanged. The `> **Open question:**` marker for #375 under *Trust notices* is removed and replaced by a short note that images are covered by "run code as you", with a link to the new subsection.
- **`README.md` → `### Curation`:** the default-source review rules are added: only `darthjee/*` images, pinned references (no `latest`, no untagged reference, no other moving tag), images published by the maintainer for a module tagged with the module's version, and the hardening profile as a review requirement with justified, documented deviations.
- **`README.md` → `## Backward compatibility`:** decisions B1 (no change to core image resolution or contents) and B2 (the never-re-push / never-remove promise for `darthjee/*` tags covers tags from the first release that ships the module system onward, enforced by #409) are added.
- **`README.md` → `## Documentation to be written`:** the guide content is listed. The trust section covers images from any registry for non-default sources, and `docker` access being root-equivalent on Linux. Author guidance covers the hardening profile, preflight, explicit pull, multi-platform images, digest pinning for third-party registries, and image clean-up with `docker image rm` / `prune`.
- **`README.md` → `## Open questions`:** the "Docker dependencies" row is replaced by a link to #375 and a one-line outcome.
- **`module-list.md` → `### Metadata`:** the `> **Open question:**` marker for #375 is removed. The text states that tingle does not read or show a module's images today. Whether a module may declare its images is decided with #374 and #391; any declaration stays optional and informational.
- **`install-guard.md` → `### Guards that depend on open questions`:** the `> **Open question:**` marker for #375 is removed. The text states that no guard exists for Docker images (item 4), and that a check on declared image references was rejected because a declaration does not bind what the entry point runs.
- **`module-remove.md`:** it states that `remove` never deletes Docker images (edge case E5). Removing them is explicitly deferred to #410 and, if it comes, must be opt-in (B3).
- **Edge cases E1–E9** are recorded where they belong: as author guidance in `## Documentation to be written`, and E5 in `module-remove.md`.

**Verification:**
- `grep -rn '#375' docs/agents/specs/module/` shows no remaining `> **Open question:**` line for #375. Every remaining reference to #375 is a link to an outcome or a "deferred" note.
- Every cross-reference added (#370, #372, #374, #378, #391, #403, #408, #409, #410) points to an existing issue.
- The other open questions' markers are untouched.

## Solution

### Permission and namespace (items 1–2)

**Permission (item 1): allowed.** A module may run one or more Docker images from its entry point, for native, per-platform or heavy dependencies. This makes normative what [#373](https://github.com/darthjee/tingle/issues/373) already set. Docker is never required for pure-Python or pure-JavaScript libraries: bundling inside `vendor/<name>/` stays the primary route.

**Namespace (item 2): split by origin.**
- A module in the **default source** (curated as in [Curation](https://github.com/darthjee/tingle/issues/371): written and maintained by tingle's maintainer) may use only `darthjee/*` images, whether core images (pinned, see item 5) or module images published by the maintainer. This is a curation rule, checked when the module is reviewed into the default source, not by tingle's code.
- A module from an **added source** or from `--path` may use images from any registry or namespace. Installing such a module already means trusting it to run code as you (see the trust notices), and an image it pulls is more of that code. Whether the notice wording should mention images is item 6.
- The original tie between `darthjee/` and the version-matched tag convention no longer applies: module images never follow tingle's release version (see item 5), so the namespace question is only about trust.
- Out of scope here: a release path for publishing module images under `darthjee/`. A future default-source module with native needs raises that in its own issue.

**Alternatives considered:**
- **Every module image under `darthjee/`.** **Rejected:** it blocks third-party authors from shipping native modules unless the maintainer publishes images for them, and tingle cannot enforce it because it never sees what a module's entry point runs.
- **Any registry for every module, default source included.** **Rejected:** default-source modules, which tingle vouches for, could then run images tingle's maintainer does not control.

### Tag and pin convention for module images (item 3)

This covers images a module owns and third-party images it uses. Core images are covered by item 5.

**Decision: pinned references, with a version-matched tag for default-source module images.**
- **Default source** (a curation rule, checked when the module is reviewed in, not by tingle's code):
  - every image reference is pinned: an explicit, non-moving tag or a digest. `latest`, an untagged reference or any other moving tag is refused in review;
  - a module image published by tingle's maintainer is tagged with the module's version (`<image>:<module version>`). This carries the core convention (tag = tingle release version) to module level: the module and its image move together, and the image's version can be read from the module's version ([#378](https://github.com/darthjee/tingle/issues/378), [#391](https://github.com/darthjee/tingle/issues/391)).
- **Added sources and `--path`:** the author guide strongly recommends pinning, and pinning by digest for third-party registries (see edge case E4). tingle does not check it: the reference lives in the module's entry point, which tingle never reads.
- **No install-time check:** a check on declared image references was considered and rejected under item 4, because a declaration does not bind what the entry point runs.
- Keep consistent with [#370](https://github.com/darthjee/tingle/issues/370), which asks whether a `latest` target is ever allowed for module zips.

**Alternatives considered:**
- **Unrestricted** (author's call, `latest` included). **Rejected:** a module could change behaviour with no update, and the same module version could run different code on two machines.
- **Digest only.** **Rejected as the rule:** hard to read and to bump. Its benefit, protection against re-pushed tags on third-party registries, is kept as guidance (E4).
- **Version-matched tag required for every module.** **Rejected:** tingle cannot check it for third-party modules, and it would force a release discipline on outside authors. It stays the convention for default-source module images.

### What tingle does about it (item 4)

**Decision: tingle ignores Docker images.** At install, `list`, update, `remove` and run time, tingle neither knows nor checks which images a module uses. The module's entry point owns its Docker preflight, pull and run (edge cases E1–E3, profile in item 7). This matches [#373](https://github.com/darthjee/tingle/issues/373), where tingle does not check for interpreters either.

- **Declaration deferred.** Whether a module may declare its images, and whether tingle reads that declaration, is decided together with [#374](https://github.com/darthjee/tingle/issues/374) (runtime dependencies in general) and [#391](https://github.com/darthjee/tingle/issues/391) (`module.json` schema), not here. If it comes, it is optional and informational (B4). [#410](https://github.com/darthjee/tingle/issues/410) depends on it.
- **Revisit points from other items, now settled:**
  - install-time pin check (item 3): **rejected**. A self-declared declaration does not bind what the entry point actually runs, so pinning stays a review rule (default source) and author guidance (others);
  - conditional trust notice (item 6): stays **deferred** until a declaration exists;
  - enforced run hardening (scope item 7): **closed**. tingle never runs the container, so the profile stays a review requirement and guidance.
- **No implementation issue** is needed for #375: the outcome is spec text only. The related code work is already filed as [#409](https://github.com/darthjee/tingle/issues/409) and [#410](https://github.com/darthjee/tingle/issues/410).

**Alternatives considered:**
- **Informational declaration now.** **Deferred** to #374 and #391, which own declarations and the `module.json` schema.
- **Install-time checks on a declaration** (refuse `latest`, warn when Docker is missing). **Rejected:** the pin check proves nothing about what the entry point runs, and a Docker check at install is wrong because the user may install Docker later. #373 does not check interpreters at install either.
- **Pre-pull at install.** **Rejected:** install would need network and Docker, become slow, and need a new guard-chain step with rollback. These are the same reasons #373 deferred running `pip` and `npm` at install.
- **tingle runs the container** (the hub runs `docker run` from a declared image and command, with hardening enforced). **Rejected:** a large new public API in the hub, and it only constrains modules that opt in, since a module can still call `docker` itself.

### Use of core images (item 5)

**Decision: allowed, pinned.** A module may use a core image (`darthjee/tingle`, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity`, `darthjee/tingle_php_complexity`) only through an explicit, pinned reference: a release tag (`darthjee/tingle:1.4.0`) or a digest. It must never use a version derived from the installed tingle. The same rule covers using a core image as a base (`FROM darthjee/tingle:<tag>`) in a module's own image.

- **tingle promises:** a published `darthjee/*:<tag>` is never re-pushed or removed, and no `latest` or other moving tag is offered for modules. `scripts/release_image.sh` already publishes only `<image>:<tingle version>`, with no `latest`.
- **tingle does not promise:** the contents of the next release's image (tool set, user, entrypoint, hardening). Moving to a newer tag is the module author's call. The contents of each tag stay documented in `docs/agents/tingle-*-image.md`.
- **Not part of the module contract:** `shell/linux/VERSION`. Core uses it to resolve its own image; modules must not read it. Whether any other core file or helper is public API for modules is left to [#408](https://github.com/darthjee/tingle/issues/408).
- **Where the promise is written:** in the module specs (`docs/agents/specs/module/`) only. Enforcing it in the release script is spun off as [#409](https://github.com/darthjee/tingle/issues/409).

**Alternatives considered:**
- **Forbidden** (modules must ship their own images). **Rejected:** it duplicates work for modules that only need the GNU tools core already ships, and tingle cannot enforce it because it never sees what a module's entry point runs.
- **Tracking the installed tingle** (the module resolves the tag from `shell/linux/VERSION`, as core does). **Rejected:** it turns every image's contents into a public API across releases, so any image change in a release can break modules, and it ties modules to a core file path.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

### Trust wording (item 6)

**Decision: the trust notice is unchanged; images are covered in the guide.**
- The notice stays: `<source or path> is not maintained by tingle; installing from it means trusting it to run code as you.` "Run code as you" is already accurate: any module's code, Docker or not, can call `docker` if the user can.
- The module guide's trust section (under `docs/guides/`, when it is written) adds:
  - a module from an added source or `--path` may pull and run Docker images from any registry; default-source modules use only `darthjee/*` images (item 2);
  - if the user can run `docker`, a module can do anything Docker can. On Linux, membership of the `docker` group is root-equivalent.
- **Deferred:** a conditional notice when a module declares an image waits for a declaration (item 4, #374, #391).

**Alternatives considered:**
- **Adding images to the notice** ("…to run code and Docker images as you"). **Rejected:** tingle does not know whether a module uses images, so it would print for every module, and it would suggest images are a separate risk tier when they are not.
- **A conditional notice for modules that declare an image.** **Deferred:** it needs a declaration tingle reads (item 4, #391).

### Run hardening (item 7)

**Decision: a recommended `docker run` profile, required in review for the default source.** It mirrors what core's `docker_check` already does:

1. `--rm`, with list-form arguments only (never built through a shell string);
2. an explicit `docker pull` with progress on stderr, then `--pull never` at run time (edge case E2);
3. `--network none` unless the module truly needs the network;
4. `--security-opt no-new-privileges`;
5. `--user <uid>:<gid>` of the calling user (edge case E7);
6. host paths mounted read-only (`:ro`) unless the module must write, and only the paths it needs;
7. never `--privileged`, `--network host`, `--pid host`, added capabilities, or a mount of the Docker socket;
8. a pinned image reference (item 3).

**Who it binds:**
- **Default source:** a review requirement. A deviation (for example a module that needs the network) is justified in the module's review and documented in its guide.
- **Added sources and `--path`:** recommended in the author guide. tingle does not check it.

**Where it lives:** the normative rule in `docs/agents/specs/module/README.md`, as a new *Docker images* subsection of *Runtime dependencies*. The user-facing trust points go in the module guide under `docs/guides/`.

### Edge cases

These follow item 4: tingle ignores the image, and the module's entry point runs `docker` itself. Unless stated otherwise, each handling below is **author guidance**, not something tingle checks.

| # | Edge case | Handling |
|---|---|---|
| E1 | Docker not installed, or the daemon not running (for example Docker Desktop stopped on macOS) | `install` and `list` do not check it. The module command fails at run time. Guidance: do a preflight as core does (`command -v docker`, then `docker info` with a timeout) and print a clear message to stderr. |
| E2 | Image missing locally, or the pull fails (offline, Docker Hub rate limit, private registry needing `docker login`) | The module handles it. Guidance: pull explicitly with progress on stderr, then `docker run --pull never`, as core's `ensure_image` does, so stdout stays clean. Registry login is the user's business. tingle never handles registry credentials. |
| E3 | Platform mismatch (an amd64-only image on an arm64 Mac) | Not checked. Guidance: publish multi-platform images (`linux/amd64` and `linux/arm64`, as core does). |
| E4 | A pinned third-party tag is deleted or re-pushed upstream | The never-removed, never-re-pushed promise covers only `darthjee/*` core images ([#409](https://github.com/darthjee/tingle/issues/409)). For other images, guidance: pin by digest when reproducibility matters. |
| E5 | The module is removed or updated | **Accepted for now, to be handled in the future:** `tingle module remove` and module update never delete Docker images from the local cache, as `~/.tingle/<name>/` is left in place. Another module may share the image, and tingle does not know which images a module used. The guide tells users to run `docker image rm` / `docker image prune` themselves. Removing a module's images (for example through a declared image list and an opt-in `remove` option) is explicitly deferred to future work, tracked by [#410](https://github.com/darthjee/tingle/issues/410). The specs record it as deferred, not open. |
| E6 | Two modules pin the same image | Fine. The local Docker cache is shared, which is one more reason E5 deletes nothing. |
| E7 | Files written by the container end up owned by root on the host | Guidance: `--user <uid>:<gid>` and read-only mounts unless the module needs to write (see item 7, run hardening). |
| E8 | tingle itself runs inside a container | No Docker-in-Docker, as in core: module images assume the host's `docker`. Without one, the command fails as in E1. |
| E9 | A Docker replacement (Podman, a `docker` alias or shim) | Not supported or promised. Whatever answers to `docker` on `PATH` is used, as in core. |

### Backward compatibility

The module system is not implemented yet: there are no installed modules to stay compatible with. Compatibility concerns existing core behaviour and constraints on future work.

| # | Area | Decision |
|---|---|---|
| B1 | Existing core commands (`linux`, `code_check` rubycritic / js_complexity / php_complexity) | No change. Core still resolves `<repo>:<VERSION>` from `shell/linux/VERSION`, `--image` is unchanged, and core image contents stay free to change (item 5 promises nothing about them). The spec states this explicitly. |
| B2 | The never-re-push / never-remove promise for `darthjee/*` tags | Covers every tag published **from the first release that ships the module system** onward. Older tags are kept in practice but not promised. Enforcement is [#409](https://github.com/darthjee/tingle/issues/409). |
| B3 | Future removal of images (edge case E5, deferred to [#410](https://github.com/darthjee/tingle/issues/410)) | Any future feature that deletes a module's images must be **opt-in** (for example a flag), never the default behaviour of `tingle module remove`. |
| B4 | A future image declaration (item 4, deferred to #374 and #391) | Any image declaration stays **optional**, as `module.json` itself is. A module without one is never refused for that reason. |
| B5 | Trust notice wording (item 6) | Settle the wording before the module system ships. After that, the stderr lines are stable in meaning but their exact text is not a machine-readable contract. |
| B6 | Default-source curation rules (namespace, pinning) | Nothing to grandfather: the default source holds no modules yet. If the rules change later, modules already in the default source are re-reviewed, not grandfathered. |

## Benefits
- Module authors get a clear, reviewable rule for native and heavy dependencies without tingle growing a Docker layer: zero code in the hub, the loader or the installer.
- The default source stays fully under tingle's control (only `darthjee/*` images, pinned and hardened), while third-party authors are not restricted.
- Core images can keep evolving freely: modules pin a tag, and tingle promises only that a published tag never changes.
