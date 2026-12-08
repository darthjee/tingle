# Write sources.md

Create `docs/agents/specs/module/sources.md`, the feature spec for sources, transcribing the issue's `## Solution` into normative spec text:

- **Header:** part of [`tingle module`](README.md) (parent #364). Spec issue: #400. Implementation: the sub-issue to be spawned under #364. It comes before the catalog (#401) in the merge order.
- **Scope:** what a source is, what it serves, the default source, and `tingle module source list|add|remove`. The catalog, `refresh` and install by name stay in [catalog.md](catalog.md).
- **Source files:** the table of the two locations, the `{ "format": 1, "url": … }` shape, the name taken from the file name, `format` evolution, the URL rules, the invalid-file rule (skipped with a warning by every reader, never fatal), the separate namespace, and the display order (`default` first, then sorted with `LC_ALL=C`).
- **Index format:** the JSON example; why the entries are an array; the entry fields; unknown fields ignored (a `signature` field is accepted and has no meaning); the SemVer 2.0.0 grammar as an anchored regular expression, with accepted and refused examples; the all-or-nothing rule; the 1 MiB cap (`--max-filesize` plus a check after download).
- **Index versions:** one version per name in `format: 1`, a duplicate name rejecting the index, `@version` still refused, and pinning deferred with room for it in the array shape.
- **Default source:** the `sources/default.json` content (a raw URL pinned to the tag `v<X.Y.Z>`), the `sources/index/default.json` location, the empty index, the release mechanism (build zips → hash → write the index and URL → commit → tag → upload the same zips as release assets), why the tag is pinned, the rejected alternatives, and that `default` cannot be removed and disabling it is deferred.
- **Ambiguous names:** the refuse-unless-`<source>/<name>` rule, the candidate list in the error, `--replace` following the same rule, and the rejected alternatives with the reason for each.
- **Private sources:** deferred, with the reason and the future-compatible note.
- **`tingle module source`:** the usage block, then `list`, `add` and `remove` with their checks, effects, stdout and stderr output and statuses; usage errors (status 2, per #389); completion (the `source` verb and subverbs only, no source names).
- **Edge cases:** the issue's table.
- **Trust and hardening:** the issue's performance and security bullets, linking [catalog.md → Trust and hardening](catalog.md#trust-and-hardening) instead of repeating it.
- **Tests:** the issue's testing strategy, in the shell test harness with the fake `curl`.
- **Deferred:** pinning, private sources, disabling the default source, and source names in completion.

## Files to Change
- `docs/agents/specs/module/sources.md`: new feature spec.
