# Plan: release_image: refuse to re-push an existing image tag

Issue: [409-release-image-refuse-to-re-push-an-existing-image-tag.md](../../issues/409-release-image-refuse-to-re-push-an-existing-image-tag.md)

## Overview
Add a registry guard to `scripts/release_image.sh`: before `build`, `smoke-test`, `scan` and `publish` do any work, the script checks with `docker buildx imagetools inspect` whether `<image>:<tag>` is already published with every platform in `$PLATFORMS`. If it is, the subcommand prints a refusal and exits 0. If the tag is incomplete, it warns and goes on (repair). If the tag doesn't exist, it goes on. Any other lookup failure fails closed. There is no override, and no CircleCI change. The `product-owner` agent then records the guard in the agent-facing release docs.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)

## Shared contracts

- **Subcommands guarded**: `build`, `smoke-test`, `scan`, `publish`, for all four selectors (`linux`, `rubycritic`, `js_complexity`, `php_complexity`). `setup-builder` and `update-description` are not guarded.
- **Order inside each guarded subcommand**: (1) the existing linux change detection (`changed_since_previous`), (2) `verify_version_pin` where it already runs (`build`, `publish`), (3) the new guard, (4) the actual work.
- **Outcomes of the guard** (function name `already_published`, taking the image reference `<image>:<tag>`):
  - **Published and complete** (inspect succeeds and lists every platform in `$PLATFORMS`): print `<image>:<tag> is already published — refusing to re-push, skipping <subcommand>` on stdout and exit 0.
  - **Published but incomplete** (inspect succeeds, one or more platforms in `$PLATFORMS` missing): print `Warning: <image>:<tag> is published but missing platform(s): <list> — re-publishing to repair` on stderr and continue.
  - **Not found** (inspect fails with a "not found" error on stderr): continue silently.
  - **Any other inspect failure**: print `Could not determine whether <image>:<tag> is already published: <error>` on stderr and exit 1 (fail closed, nothing pushed).
- **No override**: no flag or env var bypasses the guard.
- **No CircleCI change**: `.circleci/config.yml` stays as it is.
