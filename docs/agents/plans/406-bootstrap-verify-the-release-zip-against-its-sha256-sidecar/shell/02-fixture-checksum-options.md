# Let the signing fixture omit or corrupt the `.sha256`
`ReleaseServer.publish` in `python/tests/shell/support/signing.py` always writes a correct `.sha256` (computed last, after `tamper`). Add a keyword argument so tests can serve a missing or wrong sidecar, e.g. `checksum: str | None = ""`:

- `""` (default) — today's behavior: the correct digest, computed after signing/tampering.
- `None` — remove any existing `.sha256` (`unlink(missing_ok=True)`), so the download 404s.
- any other string — write it as the sidecar's content verbatim (lets a test serve a wrong hash or an empty file).

Also add a way to truncate the zip **after** the `.sha256` is computed (e.g. `truncate_after_checksum: bool = False`, cutting the zip to half its size), so a test can model a short download whose sidecar is correct but whose zip no longer matches. Update the docstring accordingly. Defaults must leave every existing test unchanged.

## Files to Change
- `python/tests/shell/support/signing.py` — `ReleaseServer.publish`: `checksum` and post-checksum truncation options, docstring.
