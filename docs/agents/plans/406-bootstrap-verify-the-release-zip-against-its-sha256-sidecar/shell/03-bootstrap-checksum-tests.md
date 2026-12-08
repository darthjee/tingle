# Cover the checksum check in the bootstrap tests
Add a new test module `python/tests/shell/test_bootstrap_checksum.py` (same style as `test_signing_bootstrap.py`: `signing_kit` fixture, `VERSION = "1.0.0"`, `assert_not_installed`), asserting the exact messages from [plan.md → Shared contracts](../plan.md#shared-contracts):

- **valid checksum, signed** → installs (sanity; `signing_kit.install`).
- **checksum mismatch, signed** (`checksum="0"*64 + "  tingle-1.0.0.zip\n"`) → exit 1, mismatch message, no `Signature verified` in stdout (the check runs before the signature), not installed.
- **checksum mismatch, unsigned opt-out** (`signed_by=None`, `TINGLE_ALLOW_UNSIGNED=1`) → exit 1, mismatch message, not installed.
- **missing `.sha256`, signed** (`checksum=None`) → exit 1, `could not download the checksum <base_url>/1.0.0/tingle-1.0.0.zip.sha256 (HTTP 404); nothing was changed`, not installed.
- **missing `.sha256`, unsigned opt-out** → same refusal (the opt-out does not cover it).
- **empty `.sha256`** (`checksum=""` is the default, so use e.g. `checksum="\n"`) → mismatch message with `expected ''`.
- **truncated download** (post-checksum truncation option) → mismatch message, **not** the signature-failure message.
- **no hash tool** → `env={"PATH": path_without(signing_kit.layout, "sha256sum", "shasum")}` → exit 1, tool-missing message, nothing installed and no download attempted (e.g. stdout lacks the "This will download" banner).

Check that the existing `test_signing_bootstrap.py` and `test_signing_update.py` still pass unchanged.

## Files to Change
- `python/tests/shell/test_bootstrap_checksum.py` — new: the cases above.
