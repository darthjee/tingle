# Feature specs: catalog, install guard, install

Bring the feature specs in line with `README.md`.

1. **`catalog.md`, *Trust and hardening*:** "Known limitations, left to [#372] (signing): …" becomes "Accepted limitations while signing is deferred ([#372]; prerequisite [#412]): …", keeping both bullets and linking [Signing](README.md#signing). Leave the deferred yanked-flag bullet (which overlaps with #372) as it is.
2. **`install-guard.md`, *Guards that depend on open questions*:** replace the signing marker with a plain line: "No signature guard: signing is deferred (see [Signing](README.md#signing))." Keep the other markers in that section.
3. **`module-install.md`:** delete the signing marker after the `--path` alternatives.

## Files to Change
- `docs/agents/specs/module/catalog.md`: reword the known-limitations bullet.
- `docs/agents/specs/module/install-guard.md`: replace the marker with the "No signature guard" line.
- `docs/agents/specs/module/module-install.md`: delete the marker.
