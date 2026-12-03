# Open questions and sub-issue ordering
Record the question as resolved in `docs/agents/specs/module/README.md`.

1. In `## Open questions` → `### With an issue`, delete the
   "Failure isolation" row.
2. In `### Resolved`, append the row:

   ```markdown
   | Failure isolation | No quarantine: the hub `exec`s dispatched commands and never observes their outcome; rejected, not deferred, and reopened only by a proposal that first gives up `exec`. See [Failure policies](#failure-policies). | [#377](https://github.com/darthjee/tingle/issues/377) |
   ```

3. In the sub-issue ordering paragraph that starts "Non-blocking, each additive
   over the first version (local-directory install only):", remove `#377` from
   the list. Then add, next to the other "is resolved and adds no work"
   sentences: "Failure isolation (#377) is resolved and adds no work: the hub
   keeps `exec`ing."
4. Search the specs folder for any other mention of `#377` or "Failure
   isolation" (`grep -rn "377\|[Ff]ailure isolation" docs/agents/specs/module/`)
   and update anything that still calls it open.

## Files to Change
- `docs/agents/specs/module/README.md` — open-questions tables and the
  sub-issue ordering paragraph.
