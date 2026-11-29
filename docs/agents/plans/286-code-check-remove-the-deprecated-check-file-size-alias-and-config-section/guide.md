# Guide Plan: code_check: remove the deprecated check_file_size alias and config section

Main plan: [plan.md](plan.md)

## Shared contracts

- `docs/guides/check_file_size.md` is deleted; no guide may link to it.
- `docs/guides/code_check.md` keeps the heading `## Migrating from \`check_file_size\`` (anchor `#migrating-from-check_file_size`, linked from `file_size.md:8`).
- `docs/guides/code_check/file_size.md`: `### Legacy \`check_file_size\` section` becomes `### Leftover \`check_file_size\` section` (anchor `#leftover-check_file_size-section`). Every link to `#legacy-check_file_size-section` is updated or removed.
- Behaviour to describe (from python/cli): the old command fails with `Error: command 'check_file_size' not found.`, exit status `1`. A `check_file_size` config section is never read, prints nothing and causes no error; options that lived only there (thresholds, `exclude`/`ignore`/`include`/`ext`, `fail_on`, `min_level`, ...) no longer apply. Wording: "removed after 0.9.0" (deprecated since 0.5.0).
- These messages no longer exist and must not be shown in any guide: the two deprecation warnings and the "both sections are set" error.

## Steps

- [01 — Delete the deprecated guide and its index entry](guide/01-delete-deprecated-guide.md)
- [02 — Shrink the Migrating section in code_check.md](guide/02-shrink-migrating-section.md)
- [03 — Rewrite the legacy-section docs in file_size.md](guide/03-rewrite-file-size-legacy-docs.md)

## Notes
- After the three steps, `grep -n check_file_size docs/guides -r` must match only the shortened Migrating section in `code_check.md` and the intro and Leftover note in `code_check/file_size.md`.
- `README.md` (root) is changed by the architect, not by this agent.
