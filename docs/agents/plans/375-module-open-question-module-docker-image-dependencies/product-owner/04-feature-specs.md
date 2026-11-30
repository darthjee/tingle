# Update the feature specs

- **`module-list.md` → `### Metadata`.** Replace the #375 `> **Open question:**` marker with: `list` does not read or show a module's Docker images. Whether a module may declare them is decided with #374 and #391. Any such declaration stays optional, and a module without one is never refused for that reason (B4). Link to *Docker images* in `README.md`.
- **`install-guard.md` → `### Guards that depend on open questions`.** Replace the #375 marker with a note that no guard exists for Docker images: tingle ignores them (item 4). A check on declared image references was rejected because a declaration does not bind what the entry point runs. Link to *Docker images*.
- **`module-remove.md`.** Next to the existing sentence "`remove` deletes bundled libraries with the folder and leaves `~/.tingle/<name>/` in place", add: `remove` never deletes Docker images from the local cache. Another module or core may use the same image, and tingle does not know which images a module used. Removing them is explicitly deferred to [#410](https://github.com/darthjee/tingle/issues/410) and, if added, must be opt-in, never the default (B3).

## Files to Change
- `docs/agents/specs/module/module-list.md` — *Metadata*: the marker is replaced.
- `docs/agents/specs/module/install-guard.md` — *Guards that depend on open questions*: the marker is replaced.
- `docs/agents/specs/module/module-remove.md` — the note that images are never deleted, deferred to #410.
