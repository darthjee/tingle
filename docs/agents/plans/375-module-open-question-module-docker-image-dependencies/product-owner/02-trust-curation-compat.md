# Update trust model, curation and backward compatibility

In `README.md`:

- **`## Trust model` → *Trust notices*.** Keep the notice text unchanged. Replace the #375 `> **Open question:**` marker with a short paragraph: "run code as you" already covers Docker images, because any module's code can call `docker` if the user can, and on Linux `docker` group membership is root-equivalent. Link to *Docker images*. Record that a conditional notice for modules declaring an image is deferred until a declaration exists (#374, #391), and that adding images to the notice was rejected.
- **`### Curation`.** Add the default-source Docker review rules: only `darthjee/*` images, pinned references, module images tagged with the module's version, and the hardening profile as a review requirement with justified, documented deviations. State that these are review rules, not install checks. Keep the "no assurance vocabulary" rule. Add an edge-case note that if these rules change, modules already in the default source are re-reviewed, not grandfathered (B6). Do not add a separate module-specific checklist: *Curation* says ordinary code review applies, so phrase these as what that review checks for Docker images.
- **`## Backward compatibility`.** Add:
  - B1: core image resolution (`<repo>:<VERSION>` from `shell/linux/VERSION`, `--image`) and core image contents are unchanged by modules, and contents stay free to change between releases.
  - B2: the never-re-push / never-remove promise for `darthjee/*` tags covers every tag published from the first release that ships the module system onward. Older tags are kept in practice but not promised. Enforcement belongs to #409.
  - B5: the trust notices are settled before the module system ships, and afterwards are stable in meaning but not a machine-readable contract. Put this where the notices' stability is already discussed, if anywhere; otherwise here.

## Files to Change
- `docs/agents/specs/module/README.md` — *Trust notices*, *Curation* and *Backward compatibility*.
