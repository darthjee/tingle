# Issue: module: remove a module's Docker images

## Description
Follow-up from #375 (module Docker image dependencies), part of the module design (parent #364).

#375 decided that `tingle module remove` and module update never delete Docker images from the local Docker cache (edge case E5), the same way `~/.tingle/<name>/` is left in place. Users clean up with `docker image rm` / `docker image prune` themselves. This was accepted then and explicitly deferred to future work (`docs/agents/specs/module/README.md`, **Images left in the cache**; `module-remove.md`). This issue is that future work.

Responsible agent: `product-owner` (specs) and `shell` (implementation under `shell/module/`), with input from `cli` (flags, usage and exit codes) and `guide` (`docs/guides/module.md`).

## Problem
Modules that run Docker images leave those images in the user's local cache after the module is removed or updated to a new image tag. Images can be large, and the user has to know which images a module used in order to clean them up. Today tingle has no way to know either: a module never declares its images.

## Expected Behavior
- A module can declare the images its entry point uses, in an optional `images` list in `module.json`, and `tingle module show` displays them.
- `tingle module remove --prune-images <name>` removes the module and then the images it declared, keeping every image that core or another installed module still uses.
- `tingle module install --replace --prune-images <name>` (module update) removes the images that the old version declared and the new version no longer does.
- Without `--prune-images`, nothing changes: images are never deleted by default.
- When Docker is unavailable, `--prune-images` refuses before deleting anything.

## Solution
### How tingle learns a module's images

**Chosen: an optional `images` key in `vendor/<name>/module.json`**, a list of
image reference strings, for example `["darthjee/tingle_foo:1.2.0",
"ghcr.io/acme/tool@sha256:…"]`. It is used **only** by opt-in pruning. It is
never checked at install, `list`, load or run time, so the
[#375](https://github.com/darthjee/tingle/issues/375) rejection of checks on
declared images still holds, and a module without the key is never refused. This
revives, for images only, the informational declaration that
[#374](https://github.com/darthjee/tingle/issues/374) deferred, and the key is
added to the `module.json` schema
([#391](https://github.com/darthjee/tingle/issues/391)).

Alternatives considered:

- **Docker labels** (`LABEL tingle.module=<name>`, found with
  `docker image ls --filter label=…`). **Rejected:** they only work for images the
  module author builds. Third-party images, which are a large part of the cache,
  and core images carry no such label.
- **tingle records what it pulls.** **Rejected:** tingle never pulls or runs a
  module's images. The entry point does both (#375), so tingle has nothing to
  record.
- **A module-shipped cleanup hook** (for example `vendor/<name>/uninstall`).
  **Rejected:** it runs module code at remove time for a job that a list can
  describe, and it invites scope creep into `~/.tingle/<name>/` cleanup, which is
  out of scope.
- **Only printing the `docker image rm` commands.** **Rejected** as the whole
  solution, because the issue asks for removal. Pruning still prints what it
  removes (see [Output](#output)).

A declaration does not bind what the entry point really runs. That fails safe
when a module declares too few images: some are left in the cache, which is
today's behaviour. A module that declares too much is covered under
[Safety](#safety).

### `tingle module show`

`tingle module show <name>` prints the declared images, one per line, labelled
as declared by the module author (`declared images (module.json, set by the
module author):`). It prints nothing when the key is missing or malformed.
`list` does not change. This lets users see what `--prune-images` would act on
without running `--check`.

### Opt-in flag

- A new flag, `--prune-images`, on `tingle module remove` and on
  `tingle module install --replace` (module update). The default behaviour of
  both stays unchanged: images are never deleted without the flag.
- `--prune-images` on `install` without `--replace` is a usage error (exit 2).
- It works with `--check`, which lists the images that would be removed and
  the ones that would be kept (with the reason) and deletes nothing.
- There are no prompts. `tingle module` is designed for scripted use (see the
  exit-code rationale in `README.md`).

### Which images are removed

1. Read the module's `images` list **before** anything is deleted, because the
   list lives inside the folder that `remove` deletes. It is read after the
   drift guard has passed (or `--force` was given).
2. Drop every image that is still needed:
   - **Core images:** any tag of a core repository (`darthjee/tingle`,
     `darthjee/tingle_*`), whatever its tag. Old core tags left over by a
     `tingle update` are not this issue's concern (see
     [Out of scope](#out-of-scope)).
   - **Images used by another installed module:** images declared in another
     installed module's `module.json`. Images are compared by image ID
     (`docker image inspect --format '{{.Id}}'`), not by reference text, so
     `foo:1`, `docker.io/library/foo:1` and a digest pointing at the same image
     all match.
   - **Update:** with `install --replace --prune-images`, the images that the
     new version also declares.
3. Remove each image that is left with `docker image rm -- <ref>`. tingle
   **never** uses `-f` and never runs `docker image prune`. If Docker refuses
   because a container (running or stopped) uses the image, the image is kept
   and reported, and this is not an error. If the reference has other tags,
   Docker only removes the tag, which is the intended result.

### Update

`tingle module install --replace --prune-images <name>` removes the images that
the old version declared and the new version does not, after the new version is
in place and with the same guards. Without the flag, an update keeps every image,
and tingle prints no note on stdout.

### Docker unavailable

- `--prune-images` checks Docker **before anything is deleted**
  (`command -v docker`, then `docker info` with a timeout, the same preflight
  core uses). If Docker is missing or its daemon is not running, the command
  refuses, removes nothing (module included) and exits 1 with a message on
  stderr. The user can then retry with Docker up, or run without
  `--prune-images`.
- Rejected: removing the module and only warning about the images. The `images`
  list is gone with the folder, so a later retry could not find the images
  again.
- Without `--prune-images`, Docker is never touched, as today.

### Output

- Every removed image goes on stdout, and every kept image on stderr with its
  reason (`used by module <x>`, `core image`, `in use by a container`,
  `not present`).
- Exit 0 when the module was removed and every image was either removed or kept
  for one of those reasons. Exit 1 when `docker image rm` fails for any other
  reason. The module stays removed, and stderr lists the image refs to clean up
  by hand.

### Backward compatibility

- The default behaviour of `remove` and `install --replace` does not change.
- A module without `images` (or an orphan or broken module whose folder is
  missing) makes `--prune-images` a no-op, with a note on stderr
  (`<name> declares no images`).
- An `images` value that is not a list of non-empty strings is ignored by
  pruning, with a warning on stderr. It never makes `install`, `list` or `check`
  fail. An entry that starts with `-` is skipped, so that it cannot be taken
  as a Docker option. References are also passed after `--`.
- The spec sections to update are `README.md` (**What tingle does** and
  **Images left in the cache**), `module-remove.md` (usage, flags and exit
  codes), the `install --replace` section, the `module.json` schema (#391) and
  the `docs/guides/module.md` guidance for module authors (declare every image
  your entry point pulls), and the `tingle module show` spec.

### Testing strategy

- Shell tests use a fake `docker` on `PATH`, following the existing fakes in
  `python/tests/shell/support/fakes.py`. The fake records the calls it gets
  and plays back the `inspect`, `info` and `image rm` results each scenario
  needs: an image in use, a missing image, a failure, the daemon down, a
  missing binary.
- Cases to cover: no `images` key; a malformed key; an image shared with
  another module (the same ID under a different ref); a core image; an update
  that keeps some images and drops others; `--check`; Docker unavailable
  (nothing deleted); a `-`-prefixed entry; and `--prune-images` on a plain
  `install` (exit 2).
- No test needs a real Docker daemon.

### Safety

- tingle never uses `-f`, never prunes, and runs no module code during removal.
- Core repositories and images used by other modules are always kept.
- Docker itself refuses to delete an image that any container uses.
- Remaining risk: a module (from any source) can declare an image that the user
  uses **outside** tingle, with no container attached, for example a
  `postgres:16` the user pulled themselves. tingle cannot detect this.
  **Accepted:** the flag is opt-in, `--check` previews the list and every
  removed ref is printed. The user guide documents the risk. Limiting pruning
  to default-source modules or to a namespace tied to the module was rejected:
  the first makes the flag useless for most modules, and the second cannot be
  defined for third-party images.

### Scope

A single issue, not an Epic. Every piece shares one code path (resolve the
images, apply the guards, run `docker image rm`). The plan can still split the
work across the `shell`, `cli`, `product-owner` and `guide` agents.

### Out of scope
- Any change to the default behaviour of `tingle module remove`, which keeps never deleting images.
- Removing `~/.tingle/<name>/` state (a separate `purge`-like concern).
- Old core image tags (`darthjee/tingle*:<old version>`) left in the cache by
  `tingle update`. Core images are always kept by `--prune-images`. Cleaning
  them up is tracked in [#473](https://github.com/darthjee/tingle/issues/473).

## Benefits
- Users can reclaim disk space from removed or updated modules without having to know which images each module pulled.
- It is safe by default: opt-in, never `-f`, and core images and images used by other modules or by containers are always kept.
- It gives module authors one small, optional `module.json` key to fill in, with no install-time checks.
