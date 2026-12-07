# Run the jq matrix once

As #393 did (`technical-checks.md` section L1), run the test files added by this issue once by hand on `jq` 1.6, 1.7.1, 1.8.1 and 1.8.2, with each `jq` bound over `/usr/local/bin/jq`, in both lanes (Debian with bash 5.2, Alpine with bash 3.2.57). Also run them once on native macOS (`/bin/bash` 3.2.57, the system or Homebrew `jq`).

- Don't add per-version `jq` lanes to CI.
- Note every skip and its reason, and anything flaky (rerun it and say so).
- Hand the table of pass and skip counts per cell, and the notes, to product-owner, who records them. Fix any failure before handing over, or report it as a blocker.

## Files to Change
- None. This step produces results for `docs/agents/specs/module/technical-checks.md`, which product-owner owns.
