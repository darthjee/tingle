# Sign and publish in release_cli.sh
Add a `sign [<tag>]` subcommand to `scripts/release_cli.sh`: it requires `dist/tingle-<tag>.zip` and `TINGLE_SIGNING_KEY`, runs `ssh-keygen -Y sign -n tingle-release -f "$TINGLE_SIGNING_KEY"` on the zip (producing `dist/tingle-<tag>.zip.sig`), and immediately verifies the result against `install/release_key.pub`. `build` also writes a `VERSION` file (the tag) at the zip root. `build` stays signature-free. `publish` uploads the `.sig` as a third asset (replacing an existing one) and refuses to publish when the `.sig` is missing, including in `--dry-run` output. Update the header comment and the dry-run output. Remove or reduce the CI publish step in `.circleci/config.yml` per the plan's release-flow note.

## Files to Change
- `scripts/release_cli.sh` — `sign` subcommand, `VERSION` file in the zip, three-asset `publish`, header docs.
- `install/release_key.pub` — the public key (placeholder until the maintainer generates the real pair).
- `.circleci/config.yml` — drop or reduce the `build-and-publish-release` publish step.
