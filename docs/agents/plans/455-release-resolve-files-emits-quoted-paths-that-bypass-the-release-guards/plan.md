# Plan: release: resolve_files emits quoted paths that bypass the release guards

Issue: [455-release-resolve-files-emits-quoted-paths-that-bypass-the-release-guards.md](../../issues/455-release-resolve-files-emits-quoted-paths-that-bypass-the-release-guards.md)

## Overview
`scripts/release_cli.sh build` switches to `git ls-files -z`, so every later stage sees real, unquoted paths. A new first guard refuses any path containing a control character before `dist/` is touched. All other paths become ordinary newline-separated real paths for the existing prune, sort, guard, hash, MANIFEST and zip stages. The `shell` agent changes the script and adds harness tests, following the precedent of #452. The `product-owner` agent updates the release zip contract doc.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)

## Shared contracts

- **Guard order in `cmd_build`**: unrepresentable paths, then sensitive files, then vendor paths. All three run before `mkdir -p dist` and `rm -f`. A path matching several guards prints only the first message.
- **New refusal message** (stderr, exit 1), exactly:
  `release_cli.sh: refusing to package paths with control characters:`
  followed by one line per offending path, shell-escaped with bash `printf '%q\n'` (e.g. `$'bin/t\tab'`). Raw control bytes are never written to the terminal.
- **"Control character"**: any byte 0x01–0x1F or 0x7F (`[[:cntrl:]]` under `LC_ALL=C`), newline and tab included. Everything else is packaged normally under its real name, subject to the existing guards: non-ASCII/UTF-8, space, `"`, `\`, `[`, `]`, `*`.
- **MANIFEST and zip**: format unchanged. Entries carry the real path bytes exactly as git lists them with `-z`.
