# Shell Plan: release_image: refuse to re-push an existing image tag

Main plan: [plan.md](plan.md)

## Shared contracts

The `shell` agent **produces** the guard described in [plan.md → Shared contracts](plan.md#shared-contracts):

- Function `already_published <image>:<tag>`. It returns 0 when the tag is published and complete (the caller skips), and 1 when the tag is absent or incomplete (the caller proceeds; the incomplete case also prints the warning). On any other `imagetools inspect` failure it prints the "Could not determine…" message and `exit 1`s.
- The exact messages listed in the shared contracts.
- The guard runs in `build`, `smoke-test`, `scan` and `publish` for every selector, after change detection and `verify_version_pin` and before any work. There is no override and `.circleci/config.yml` doesn't change.

## Steps

- [01 — Add the already_published guard function](shell/01-add-already-published-guard.md)
- [02 — Call the guard from build, smoke-test, scan and publish](shell/02-call-guard-from-subcommands.md)
- [03 — Document the guard in the script header](shell/03-document-guard-in-header.md)

## CI Checks
- There is no CI job that lints or tests `scripts/`. The release jobs (`build-and-publish-*-image`) only run on semver tags. Run `bash -n scripts/release_image.sh` locally, and `shellcheck scripts/release_image.sh` if it is available.

## Notes
- Manual verification, to record in the PR (see the issue's *Testing strategy*):
  - `scripts/release_image.sh build` with `shell/linux/VERSION` / `CIRCLE_TAG` set to an already-published release (for example via `CIRCLE_TAG=<existing tag>` and a matching `VERSION`; use the `rubycritic` selector to avoid linux change detection) → skip message, exit 0, no build.
  - The same with a tag that doesn't exist (for example `CIRCLE_TAG=0.0.0-nonexistent` plus a matching `VERSION`, in a throwaway checkout) → the guard passes. Interrupt the build.
  - The registry unreachable (no network) → "Could not determine…", exit 1.
  - `PLATFORMS="linux/amd64 linux/arm64 linux/s390x"` against an existing tag → incomplete warning, proceeds. Don't run `publish`.
- `docker buildx imagetools inspect` works anonymously for these public images, and it runs before `docker login` in `publish`, so no credentials are needed for the check. It also works before `setup-builder` (it doesn't need the `tingle-builder` builder).
- Docker Hub rate limits or outages make the release job fail rather than push. That is intended (fail closed).
- Match the "not found" case on the inspect stderr case-insensitively (`not found`). Keep the matched error text in the "Could not determine…" message for the other cases.
