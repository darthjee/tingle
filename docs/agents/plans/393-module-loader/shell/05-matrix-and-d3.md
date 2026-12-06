# One-off `jq`/bash matrix and D3 check
Not part of CI. Run it once before the PR is marked ready, and give the results to `product-owner`.

- **Matrix:** run the map-reading tests (step 02) and the reader rows of technical-checks.md "R" against `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2 (static Linux binaries placed first on `PATH`), on bash 3.2 and 5.2. Explicitly confirm `index([$c])` on arrays works on `jq` 1.6. Use a scratch script outside the repository, or a temporary pytest option, but commit no `jq` binaries and no matrix CI job.
- **D3:** on this Mac (`/bin/bash` 3.2.57, `LANG=en_US.UTF-8`), run the upper-case/accented-name test and the two name checks, and confirm that they reject those names.
- **`[[:cntrl:]]` replacement:** confirm the spelling used by `cli` on both bash versions under UTF-8.

Hand over: `jq` version, bash version, platform, and pass/fail per row.

## Files to Change
- None committed. The results go into `product-owner`'s update of `docs/agents/specs/module/technical-checks.md`.
