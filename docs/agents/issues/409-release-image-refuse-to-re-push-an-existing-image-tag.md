# Issue: release_image: refuse to re-push an existing image tag

## Description
Follow-up from #375 (module Docker image dependencies), part of the module design (parent #364).

#375 decides that a module may use a core image (`darthjee/tingle`, `darthjee/tingle_rubycritic`, `darthjee/tingle_js_complexity`, `darthjee/tingle_php_complexity`) only through an explicit, pinned release tag or digest. In return, tingle promises that a published `darthjee/*:<tag>` is never re-pushed or removed. Today that promise holds only by practice: `scripts/release_image.sh publish` pushes `<image>:<tag>` without checking whether the tag already exists on Docker Hub.

## Problem
Re-running a release job, or a manual `publish`, can silently overwrite a published tag. A module pinned to that tag (at run time or through `FROM`) would then run a different image than the one its author tested against.

## Expected Behavior
- `scripts/release_image.sh` checks whether `<image>:<tag>` already exists, complete, in the registry (with `docker buildx imagetools inspect`). If it does, it refuses to push it again: it prints a clear "already published, not re-pushing" message and skips with exit 0 (see *Decisions* below).
- There is no override (see *Decisions → Override policy*).
- The script's header documentation and the release docs record the guard.

## Solution
Responsible agent: `shell`.

### Override policy
- There is **no override** flag or env var. A tag that is already complete on the registry is never re-pushed. If a complete published image is broken, the fix is a new release (`X.Y.Z+1`), never a re-push.
- The only re-push allowed is the **repair of an incomplete publish** (see *Partial publish* below). It needs no flag, because no complete image ever existed under that tag.

### Where the check runs
- The check mirrors the existing linux change detection (`changed_since_previous`). A shared function (for example `already_published`) runs at the start of `build`, `smoke-test`, `scan` and `publish`. When the tag is already published and complete, each of these subcommands prints the refusal message and exits 0, so a rerun skips the multi-arch build entirely.
- For linux it is combined with the existing change detection: when `shell/linux/` is unchanged the job already skips, and nothing needs checking.
- In `cmd_publish` the check runs right before `docker buildx build --push`, so a manual `publish` is guarded too.
- No new subcommand and no CircleCI config change: a separate `check-tag` step exiting 0 would not stop the later steps of the job.

### Partial publish (push succeeded, platform verification failed)
- When `<image>:<tag>` exists **and** its manifest lists every platform in `$PLATFORMS`, the tag counts as published, and the guard applies.
- When it exists but is missing one or more platforms in `$PLATFORMS` (for example `verify_published_platforms` failed after a partial push), the tag counts as **incomplete**. the subcommands print a warning naming the missing platforms and go on with the push, so a plain rerun repairs it.

### Telling "not found" from other errors (fail closed)
- The existence check uses `docker buildx imagetools inspect <image>:<tag>`, the same tool `verify_published_platforms` already uses, so its output can be reused for the platform completeness check.
- Exit 0 → the tag exists, and its platforms are checked as above.
- Non-zero with a "not found" error on stderr → the tag does not exist, so the push goes ahead.
- Any other failure (network, auth, rate limit, registry error) → **fail closed**: exit non-zero with a message saying existence could not be determined, and do not push.

### Scope
- In scope: the shared check in `build`, `smoke-test`, `scan` and `publish` for all four images, the script header documentation, and the release docs (`docs/agents/tingle-linux-image.md`, `tingle-rubycritic-image.md`, `tingle-js-complexity-image.md`, `tingle-php-complexity-image.md`).
- Out of scope: removing or retagging already-published images; module-owned images; Docker Hub repository settings (see *Alternatives*).

### Alternative solutions
- **Docker Hub's repository-level tag immutability setting**: rejected as the primary mechanism. It lives outside the repo (not reviewable as code), it can't skip the CI job before the build, and it doesn't give a clear message. It can still be turned on manually later as a complement.
- **Docker Hub tags API (`GET /v2/namespaces/darthjee/repositories/<repo>/tags/<tag>`)**: rejected. It would give a clean 200/404, but it is Hub-specific and would duplicate the platform parsing that `imagetools inspect` already gives the script.

### Rerun behaviour
- When the tag is already published and complete, the job **skips cleanly with exit 0** (a clear "already published, not re-pushing" message). It never fails. Reruns of a released workflow stay green, the dependent `update-*-description` jobs still run, and nothing is ever overwritten. A manual `publish` behaves the same way.

### Backward compatibility
- New tags: no change in behaviour (a single extra registry lookup).
- Already-published tags: unaffected (nothing is removed or retagged).
- The only behaviour change is on reruns and manual re-publishes of an existing complete tag (see *Rerun behaviour*).

### Testing strategy
- The repo has no automated tests for `scripts/`, so verification is manual and recorded in the PR:
  - `build`/`publish` against an already-published complete tag (for example the current `darthjee/tingle` release) → skip with the refusal message, exit 0, no push.
  - `build` against a tag that doesn't exist → runs normally.
  - The check with the registry unreachable (for example no network) → fails closed with the "could not determine" message, exit non-zero.
  - `PLATFORMS` set to include a platform the existing tag lacks → treated as incomplete (warning, the build goes on), to simulate the partial-publish repair. Stop before `publish` to avoid pushing.

### Performance & security
- Cost: one anonymous `imagetools inspect` per subcommand (the images are public, so no login is needed before the check). This is negligible next to the build it can save.
- Security: failing closed means a registry outage can never cause an overwrite. No new credentials or secrets are introduced.

## Benefits
- Makes tingle's "a published `darthjee/*:<tag>` is never re-pushed" promise (#375) a property of the script rather than only of practice, so modules pinned to a core image tag always run the image their author tested.
- Reruns of an already-released workflow are cheap (no multi-arch build) and stay green.
- A registry outage or auth failure can never lead to an overwrite (fail closed).
