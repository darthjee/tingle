# Move the bootstrap pin out of bump-version into release_cli pin-bootstrap

`scripts/bump-version.sh`:
- remove the `install/bootstrap.sh` edit and the `BOOTSTRAP` variable;
- update the header so it lists two places (README and `shell/linux/VERSION`) and says that bootstrap's pin moves with `scripts/release_cli.sh pin-bootstrap` after the release is published.

`scripts/release_cli.sh`:
- Add `cmd_pin_bootstrap`, implementing the contract in [plan.md](../plan.md#shared-contracts).
  - Reuse the existing tag resolution/validation helper, `verify_signature`, and the public-key resolution from `cmd_sign`/`cmd_publish` (`TINGLE_SIGNING_PUBLIC_KEY` or `DEFAULT_PUBLIC_KEY`).
  - Require `curl` and `ssh-keygen` (OpenSSH 8.0+), the same way `sign`/`publish` do.
  - Download into a `mktemp -d` folder removed on exit (trap), and capture the HTTP status with `curl -sS -L -o <file> -w '%{http_code}'`.
  - Rewrite the pin portably: write to a temp file with `sed` (no `-i`) and `mv` it over the original, preserving the file mode. Afterwards, check that the line `VERSION="${TINGLE_VERSION:-<tag>}"` is present exactly once, and fail otherwise.
- Wire `pin-bootstrap` into `main`'s `case`, and update the usage line and the header comment (usage block, and the "Release flow" paragraph listing `pin-bootstrap` as the last step).

## Files to Change
- `scripts/bump-version.sh` — drop the bootstrap edit; header.
- `scripts/release_cli.sh` — new `pin-bootstrap` subcommand, usage and header.
