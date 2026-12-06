# Architect Plan: module: shell test harness

Main plan: [plan.md](plan.md)

## Shared contracts

The architect **produces** everything in the main plan's [Shared contracts](plan.md#shared-contracts): both compose services and their mounts, environment and `user:`, the system path and the required tools in both images, the Makefile variables, and the CI coverage path. The `shell` agent relies on all of it: `TINGLE_REPO_ROOT=/repo`, a read-only `/repo`, working directory `/app`, the required tools on the system path, and no `git`/`wget`/`docker` needed.

## Steps

- [01 — Main-lane image and compose service](architect/01-main-lane-image.md)
- [02 — bash 3.2 lane image and compose service](architect/02-bash32-lane-image.md)
- [03 — Makefile targets](architect/03-makefile.md)
- [04 — CircleCI jobs](architect/04-circleci.md)
- [05 — Agent scopes for `python/tests/shell/`](architect/05-agent-scopes.md)

## CI Checks
- `python/`: `make tests` (CI jobs: `tests`, `tests-bash32`)
- `python/`: `ruff check .` (CI job: `lint`)

## Notes
- `docker compose` (v2) replaces `docker-compose` (v1). The `*-image` targets use `docker build` and stay unchanged.
- If the CircleCI machine user's uid is 1000, the `user:` override is a no-op. It still matters for developers whose uid is not 1000, on Linux.
- The `bash:3.2` digest is pinned by hand, as the existing `docker/*` images do. Record the tag, the digest's date and the refresh command in a comment above `FROM`.
