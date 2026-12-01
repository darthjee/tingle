# install-guard.md: replacement request, drift guard, dry run

1. **Inputs table**: the *replacement request* row becomes `--replace`. Add a *force* row ("`--force`: proceed over drift; only with `--replace`") and a *dry run* row ("`--check`: run every check, write nothing"). Replace the `#381` marker paragraph (line 53 and the "That question decides how a replacement is requested" sentence) with a link to `README.md#the-tingle-module-surface`. Keep the #385 and #387 markers.
2. **Guard chain**: add a **drift guard** step that runs only for a replacement of an installed module, before anything is written:
   - re-hash `vendor/<name>/` against its record, using the shared re-hash routine (introduced by #395);
   - a changed or missing recorded file, or a missing, corrupt, unknown-`format` or unsafe-path record, refuses the replacement unless `--force` is given;
   - the drifted files are listed on stderr in the issue's drift-guard message format;
   - extra files are not drift.
   State where it sits in the order (after the name and collision checks, before staging) and that it is fail closed. Add `--force` without `--replace` as a refusal.
3. **Dry run**: add a short section stating that with `--check` the chain runs to completion, including the fetch step into a `mktemp -d` that is removed afterwards. Nothing is written under the install root, the catalog is not refreshed, the trust notice is printed, and the exit status equals the real run's.
4. **Edge cases**: the rows for "installed module name installed again without a replacement request" stay. Add edge cases 1–6 from the issue's table that concern install.
5. **Tests**: add the install-guard part of the issue's *Testing strategy* (drift refusal and `--force`, missing or corrupt record, extra file only, `--force` without `--replace`, `--check` byte-identical root) and the unsafe-record-path case.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — Inputs, the drift guard step, the dry run, edge cases and tests; the `#381` marker removed.
