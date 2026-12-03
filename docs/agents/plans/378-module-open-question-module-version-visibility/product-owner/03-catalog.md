# Resolve the references in catalog.md
Point `catalog.md`'s mentions of #378 at the answer.

1. **Future work** (~line 85–87, "`list` flagging updates (#378)"): keep it as future work, and say it is explicitly deferred by #378 because it waits for #400's answer on whether an index lists one version or several.
2. **~lines 549–555:** replace "How a user learns a module's version is left to #378 and #391" with a sentence that links to README `#version-visibility`: the recorded index version is the version `list` and `show` print. Remove the `> **Open question:** How does a user learn a module's version? (#378 …)` marker. Keep the #391 marker.
3. **~line 575** (yanked/advisory flag overlap): keep it deferred by #371, and make the #378 mention point at the deferral of update visibility.

## Files to Change
- `docs/agents/specs/module/catalog.md` — Future work wording, version paragraph and inline marker, yanked-flag overlap note.
