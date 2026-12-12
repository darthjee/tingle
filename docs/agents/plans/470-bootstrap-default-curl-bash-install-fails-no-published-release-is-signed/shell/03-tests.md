# Tests

Add or extend pytest tests under `python/tests/shell/`, reusing the `signing_kit`/`ReleaseServer` fixtures (`support/signing.py`) and the `repo` fixture style of `test_release_sign.py`.

- **Key consistency** (new, e.g. `test_release_key.py`): runs against the real repo files. It reads the `RELEASE_KEY="…"` line of `install/bootstrap.sh` and asserts it equals the stripped content of `install/release_key.pub`, and that the comment is `tingle-release`.
- **Bootstrap 404 hint** (`test_signing_bootstrap.py`): extend `test_missing_signature_is_refused` to assert the new full 404 message. Add a case where the `.sig` returns a non-404 failure (e.g. 500, if `ReleaseServer` can serve one; add that option if it can't) and assert there is no hint.
- **`pin-bootstrap`** (new, e.g. `test_release_pin_bootstrap.py`): a release repo with `install/release_key.pub` = key A and a bootstrap pinned to `0.10.0`, plus a `ReleaseServer` reached through `TINGLE_RELEASE_BASE_URL`:
  - signed by key A → the pin is rewritten to the tag, the rest of `bootstrap.sh` is byte-identical, exit 0;
  - running it again → same message, file unchanged;
  - `.sig` missing → exit 1 with the 404 message, file unchanged;
  - zip missing → exit 1, file unchanged;
  - signed by key B → exit 1 with the verification message, file unchanged;
  - invalid tag (`v1.0.0`) → exit 1 before any download.
- **bump-version no longer pins bootstrap** (static, since the script cannot run under GNU sed): assert that `scripts/bump-version.sh` contains no reference to `install/bootstrap.sh` or `TINGLE_VERSION`.

All tests must pass in both lanes (`make tests-main`, `make tests-bash32`).

## Files to Change
- `python/tests/shell/test_release_key.py` — new.
- `python/tests/shell/test_signing_bootstrap.py` — 404 hint assertions.
- `python/tests/shell/test_release_pin_bootstrap.py` — new.
- `python/tests/shell/support/signing.py` — only if a non-404 `.sig` failure option is needed.
