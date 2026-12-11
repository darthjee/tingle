# Call the guard from build, smoke-test, scan and publish
Wire `already_published` into the four guarded subcommands, in the order the shared contracts fix: after the existing `changed_since_previous` check and after `verify_version_pin` (where it already runs), before any work.

```bash
if already_published "$IMAGE_NAME:$tag"; then
  echo "$IMAGE_NAME:$tag is already published — refusing to re-push, skipping <subcommand>"
  exit 0
fi
```

- `cmd_build`: after `verify_version_pin` and `tag=$(resolve_tag)`, before the per-platform `docker buildx build --load` loop. Message suffix `skipping build`.
- `cmd_smoke_test`: after `tag=$(resolve_tag)`, before the loop. Suffix `skipping smoke test`.
- `cmd_scan`: after `tag=$(resolve_tag)`, before the loop. Suffix `skipping scan`.
- `cmd_publish`: after `verify_version_pin` and `tag=$(resolve_tag)`, before `docker login` and the `--push` build. Suffix `skipping publish`. This also guards a manual `publish`.
- Don't touch `cmd_setup_builder`, `cmd_update_description` or `.circleci/config.yml`.
- A helper like `skip_if_published <subcommand>` that wraps the `if … exit 0` block is fine, as long as the messages stay exactly as specified.

## Files to Change
- `scripts/release_image.sh` — call the guard in `cmd_build`, `cmd_smoke_test`, `cmd_scan` and `cmd_publish`.
