# Guide Plan: Sign tingle releases (or pin the release key on first use)

Main plan: [plan.md](plan.md)

## Shared contracts

See [plan.md](plan.md#shared-contracts). User-facing names (env vars, messages) must match it exactly.

## Implementation Steps

### Step 1 — Document verification for users
In the install guide: the `ssh-keygen` requirement, the fingerprint shown in the prompt, how to compare it with `TINGLE_RELEASE_KEY_FINGERPRINT`, and that the first install is trust-on-first-use. In the update guide: replace "the download is verified first" with the checksum plus signature check, add the pin, rotation and rollback behavior, `TINGLE_ALLOW_UNSIGNED=1`, the bridge-release note, and the new error messages in troubleshooting (signature failure, missing signature, missing `ssh-keygen`).

## Files to Change
- `docs/guides/install.md` — requirements, fingerprint prompt, TOFU note.
- `docs/guides/update.md` — verification, pin, rotation, rollback, opt-out, troubleshooting.
- `docs/guides/README.md` — only if the index changes.

## Notes
- Keep the guide free of release-maintainer instructions; those live in `docs/agents/`.
