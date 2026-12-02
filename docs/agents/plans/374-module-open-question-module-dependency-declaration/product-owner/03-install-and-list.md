# Feature specs: install and list
Remove the inline markers from the two feature specs and state their behaviour.

1. `module-install.md`: under the sentence "`install` never runs a package manager; the module tree is installed as is", replace the #374 `> **Open question:**` marker with this sentence: "`install` reads no dependency declaration and checks no host tool, interpreter or Docker image ([#374](https://github.com/darthjee/tingle/issues/374)): a missing one is reported by the module itself at run time."
2. `module-list.md`: replace the #374 marker with this sentence: "`list` shows no runtime dependencies: a module does not declare them ([#374](https://github.com/darthjee/tingle/issues/374), deferred)." In the following Docker-image paragraph, replace "Whether a module may declare them is decided with #374 and #391" with text saying that a module does not declare them in the first version (deferred with #374). Keep the "optional and informational, never refused" guarantee.
3. Leave the #391, #378 and #376 markers in `module-list.md` untouched.

## Files to Change
- `docs/agents/specs/module/module-install.md` — replace the #374 marker with normative text.
- `docs/agents/specs/module/module-list.md` — replace the #374 marker. Update the Docker-image paragraph.
