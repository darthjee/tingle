# Update open questions, merge order, dependencies, shared work and documentation

In `docs/agents/specs/module/README.md`:

- **`## Open questions`**: delete the "Shell test harness" row from
  `### With an issue`, and add a row to `### Resolved`, e.g.
  "Shell test harness | pytest driving bash under `python/tests/shell/`, a
  Debian bash 5 lane and an Alpine bash 3.2 lane, both in CI; the base harness
  is its own sub-issue (`<H>`). See [Test harness](#test-harness). | #382".
- **`## Merge order`**: before the numbered list, state that the Shell test
  harness sub-issue (`<H>`) merges first, before 1. Loader. Do not renumber the
  list.
- **`### Dependencies`**:
  - the prose "Every feature sub-issue depends on #382" becomes: every feature
    sub-issue depends on the harness sub-issue `<H>`, which depends only on
    #382;
  - in the table, replace `#382` with `<H>` in every row and add a row
    "Shell test harness (`<H>`) | #382";
  - "The loader can start first, as soon as #382 and ... (#388) are resolved"
    becomes: the harness can start as soon as #382 is resolved; the loader as
    soon as the harness has merged and #388 is resolved.
- **`### Shared work`**: add rows for the per-feature fixtures:
  module-tree fixtures, the `jq` counter and `installed_root` → 1. Loader;
  the non-root check and the `mv`/`cp`/`rm` rules → 2. Install guard chain;
  the TLS server, the zip builder and the fake `curl`'s behaviour → Catalog.
- **`## Documentation to be written`**: add rows for
  `docs/agents/architecture.md` ("Test folder location" gains
  `python/tests/shell/`), and `AGENTS.md` plus `.claude/agents/shell.md`
  (the `shell` agent owns `python/tests/shell/`). These are written by the
  harness sub-issue `<H>`; say so in the Shared work table too
  ("`<H>` Shell test harness" as owner).

Afterwards, `grep -n 382 docs/agents/specs/module/` should only show links in
the `### Resolved` row, the Dependencies row for `<H>`, and the Test harness
section's link to the discussion.

## Files to Change
- `docs/agents/specs/module/README.md` — open questions, merge order, dependencies, shared work, documentation tables.
