# Remove the open-question markers

Remove every #379 `> **Open question:**` marker and, where the context needs it, put a short normative sentence with a link in its place.

- `docs/agents/specs/module/README.md`, `## Naming`: remove the #379 marker. After the reserved-names list, add one sentence: module command names carry no stability promise from tingle, and modules that call each other do so as described in [Inter-module calls](#inter-module-calls).
- `docs/agents/specs/module/loader.md` (the #379 marker, around line 290): remove it. If a pointer helps, add one line saying that the loader treats a call made from inside a module like any other invocation (a full load, then `exec`), with a link to `README.md#inter-module-calls`.
- `docs/agents/specs/module/install-guard.md` (the #379 marker, around line 331, after check 5): remove it. Add one line saying that the collision check protects no module that another module calls, because the guard chain knows of no dependency between modules, with a link to `README.md#inter-module-calls`.
- Check that no other #379 marker is left: `grep -rn "#379" docs/agents/specs/`.

## Files to Change
- `docs/agents/specs/module/README.md`: remove the Naming marker and add the sentence.
- `docs/agents/specs/module/loader.md`: remove the marker and add the optional pointer.
- `docs/agents/specs/module/install-guard.md`: remove the marker and add the pointer line.
