# Shell Plan: bootstrap: default curl | bash install fails — no published release is signed

Main plan: [plan.md](plan.md)

## Shared contracts

Produces every contract in [plan.md](plan.md#shared-contracts): the key line, the bootstrap 404 message, the `pin-bootstrap` subcommand and its messages, and `bump-version.sh` no longer editing bootstrap.

## Steps

- [01 — Rename the key comment and add the 404 hint](shell/01-bootstrap-key-and-hint.md)
- [02 — Move the bootstrap pin out of bump-version into release_cli pin-bootstrap](shell/02-pin-bootstrap.md)
- [03 — Tests](shell/03-tests.md)

## CI Checks
- `python/tests/shell`: `make tests-main` and `make tests-bash32` (CI jobs running those make targets)
- shell files: `make lint-shell` (ShellCheck)

## Notes
- Do **not** change the pinned `TINGLE_VERSION` default (`0.10.0`) in this PR. It moves only through `pin-bootstrap` after the maintainer publishes the signed `0.11.0` (Part B of the issue).
- `scripts/bump-version.sh` uses BSD `sed -i ''`, which fails under GNU sed in the Debian test image. So do not execute it in tests. Its test is static (see step 03). Making it portable is out of scope.
