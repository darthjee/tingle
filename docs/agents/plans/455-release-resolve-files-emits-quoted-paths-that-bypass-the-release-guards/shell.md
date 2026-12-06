# Shell Plan: release: resolve_files emits quoted paths that bypass the release guards

Main plan: [plan.md](plan.md)

## Shared contracts

- Guard order: unrepresentable paths, then sensitive files, then vendor paths, all before `dist/` is touched.
- Message: `release_cli.sh: refusing to package paths with control characters:`, then each offender on its own line via `printf '%q\n'`.
- Control character means a byte 0x01–0x1F or 0x7F (`[[:cntrl:]]` under `LC_ALL=C`). Anything else is packaged under its real name, subject to the existing guards.

## Implementation Steps

### Step 1 — List real paths and add the control-character guard
In `scripts/release_cli.sh`:

- Use `git ls-files -z -- $INCLUDES` as the source list. Bash variables cannot hold NUL bytes, so keep the raw NUL-separated list in a temp file or a process-substitution stream, not in a variable.
- Add `guard_unrepresentable_paths`. It reads the NUL-separated list with `while IFS= read -r -d '' f` (works in bash 3.2, which the harness also tests via `python/Dockerfile.bash32`), collects every path matching `*[[:cntrl:]]*` under `LC_ALL=C`, and, if any match, prints the message plus `printf '%q\n'` for each, then exits 1.
- Only after that guard passes, convert the list to newline-separated text (`tr '\0' '\n'`) and apply the existing `PRUNE_PATTERN` and `GITKEEP_PATTERN` filters and `LC_ALL=C sort`, as `resolve_files` does today. Keep `resolve_files` as the function that yields the final newline-separated list, so `cmd_build` still calls `guard_sensitive_files` and `guard_vendor_paths` on it unchanged.
- `cmd_build` order: list, then `guard_unrepresentable_paths`, then `guard_sensitive_files`, then `guard_vendor_paths`, then `mkdir -p dist` / `rm -f`, as today. Clean up any temp file on every exit path, refusals included. The `rm -rf "$tmp_dir"` pattern already exists further down; a `trap` is fine too.
- Do not change `SENSITIVE_PATTERN`, `VENDOR_PATTERN`, `PRUNE_PATTERN` or `GITKEEP_PATTERN`.
- Update the header comment's **Guards** paragraph: describe the new first guard and its message, and say that paths are listed with `git ls-files -z` and are never C-quoted.

### Step 2 — Harness tests
Add tests to `python/tests/shell/test_release_guard.py`, reusing `ReleaseRepo` and the `release_repo` fixture. Add a `CONTROL_MESSAGE` constant next to `VENDOR_MESSAGE`/`SENSITIVE_MESSAGE`.

- `commands/vendor/é.json` tracked: exit 1, `VENDOR_MESSAGE` in stderr with the real path `commands/vendor/é.json` (not `\303\251`), no dist zip. This is the reported bypass.
- `bin/é/.env` tracked: exit 1, `SENSITIVE_MESSAGE`.
- Parametrized `bin/é`, `bin/a"q`, `bin/b\s`, `bin/sp ace`: exit 0, the real name is in `zip_entries()` and in `manifest_paths()`, and the MANIFEST hash matches `hashlib.sha256` of the file content.
- Parametrized `bin/t\tab` and `bin/nl\nx`: exit 1, `CONTROL_MESSAGE` in stderr, the raw path bytes **not** in stderr, no dist zip.
- A control-character path in `commands/vendor/` prints only `CONTROL_MESSAGE`, not `VENDOR_MESSAGE` (guard order).
- Pre-existing `dist/` artifacts are byte-identical after a control-character refusal, mirroring `test_refusal_leaves_dist_untouched`.

## Files to Change
- `scripts/release_cli.sh` — list with `git ls-files -z`, add `guard_unrepresentable_paths` before the other guards, update the header comment.
- `python/tests/shell/test_release_guard.py` — the new cases above.

## CI Checks
- `python/tests/shell`: run the shell test harness the same way as for #452 (pytest in the `python/Dockerfile` and `python/Dockerfile.bash32` images; see `docs/agents/specs/module/README.md#test-harness`).

## Notes
- **Zip entry names**: Python's `zipfile` decodes a name as cp437 unless the entry's UTF-8 flag (0x800) is set, and Info-ZIP `zip` only sets that flag in a UTF-8 locale. If `zip_entries()` returns mojibake for `bin/é`, compare raw bytes instead (`info.filename.encode("cp437")` when the flag is unset), or run the build with a UTF-8 locale in the test. Do not change the script just to satisfy the test decoder.
- **Test writes**: `ReleaseRepo.write` uses `write_text`; names with `\n`/`\t` work on Linux, which the harness images are. Keep the tests in those images; macOS hosts are not targeted.
- **Normalization**: compare against the NFC literal `"é"`, which is what Python writes on Linux.
