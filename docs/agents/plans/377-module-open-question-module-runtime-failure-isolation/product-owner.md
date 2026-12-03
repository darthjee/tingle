# Product Owner Plan: module: open question — module runtime failure isolation

Issue: [377-module-open-question-module-runtime-failure-isolation.md](../../issues/377-module-open-question-module-runtime-failure-isolation.md)

## Overview
Turn the answer to #377 into normative text in `docs/agents/specs/module/`.
The answer is no quarantine, rejected and not deferred: the hub `exec`s a
dispatched command and does not track, record or react to its runtime outcome.
Remove both open-question markers for #377, move the question to
`### Resolved`, and document the missing-`path` behaviour at dispatch,
which stays as it is today.

## Context
- `bin/tingle:131` runs `exec "$TINGLE_FOLDER/${command_paths[$index]}" "run" "$@"`.
  After dispatch the hub process no longer exists.
- The open question is marked in `README.md` (`## Failure policies`) and in
  `loader.md` (just before `` ## The `commands` verb ``), and listed in
  `README.md` `## Open questions` → `### With an issue`.
- `module-list.md` already specifies the **Missing file** finding (a map
  entry's `path` does not exist or is not executable).
- Measured on 2026-12-02: a missing `path` makes `exec` exit 126 on bash
  3.2.57 (macOS `/bin/bash`) and 127 on bash 5. A non-executable file exits
  126 on both. The shell's error names the path.

## Steps

- [01 — Failure policies and exit codes](product-owner/01-failure-policies-and-exit-codes.md)
- [02 — Open questions and sub-issue ordering](product-owner/02-open-questions-and-ordering.md)
- [03 — Loader: marker, dispatch and tests](product-owner/03-loader-dispatch-and-tests.md)

## Notes
- No code changes. `bin/tingle` stays as it is: no stat before `exec`, and no
  `shopt -s execfail`. The loader rule "never stats a vendor file" stays as
  written.
- No implementation issue is spawned.
- The issue mentions the `execfail` alternative only in the issue itself. Do
  not add it to the specs beyond the one-line rejection in step 03.
- Keep the specs' style: plain declarative sentences, tables for policies, and
  links to issues as `[#377](https://github.com/darthjee/tingle/issues/377)`.
