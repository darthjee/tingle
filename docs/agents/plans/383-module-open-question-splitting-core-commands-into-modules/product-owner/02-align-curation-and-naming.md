# Align Curation, backward compatibility and naming
Make the rest of the README agree with the decision:

- `### Curation`, bullet "Core command or default-source module": keep that both are the author's code and that promotion to core is allowed (core-wins precedence shadows a vendor copy). Limit demotion: only `linux`, `code_check` and `kube` may be demoted, per the core split; the lifecycle commands and the hub verbs are never demoted, and after the split no core command is demoted. Keep the breaking-change wording (release notes, version bump).
- `### Module commands across releases`, bullet "Demoting a core command to a default-source module…": scope it to the three listed commands and link the core split subsection.
- `## Naming`, "Core command names" bullet: add a note that, because the reserved set is derived from `commands/*.json`, a demoted command's name stops being reserved when it leaves core, and the move epic must keep that name from being claimed by another module (link the obligations list).

In `install-guard.md`, next to check 3 (Reserved module name) or its matching edge-case row ("Module name equals a core command name"), add the same note pointing to the README obligations list.

## Files to Change
- `docs/agents/specs/module/README.md` — `### Curation`, `### Module commands across releases`, `## Naming`.
- `docs/agents/specs/module/install-guard.md` — note on the reserved module name check.
