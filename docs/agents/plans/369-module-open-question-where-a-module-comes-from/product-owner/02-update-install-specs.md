# Update module-install.md and install-guard.md
Make the install specs match the decided argument shape and point to the fetch step.

`module-install.md`:
- The command block (line 19) and the `## Usage` block (line 50): `tingle module install <source>` becomes `tingle module install --path <dir>`. Add the by-name forms with a link to `catalog.md#install-argument`.
- Rewrite the paragraph at line 53:
  - In this feature's first version, `--path <dir>` is the only accepted form.
  - A bare argument is refused with "install by name is not supported yet". [catalog.md](catalog.md) adds install by name later, without changing `--path`.
- Remove the `#369` open-question marker (line 58).
- Edge-case row "`<source>` is a remote location": replace it with rows for a bare argument (refused, "not supported yet", until `catalog.md` is implemented) and for a URL argument (refused, pointing to sources).
- Every other mention of `<source>` as the install argument becomes `<dir>`. Leave the `#385` markers, which are about the source tree layout, in place but reworded to `<dir>` where they name the argument.

`install-guard.md`:
- Remove the `#369` marker (line 47), and replace "Any fetch step comes before the guard chain. Until #369 says otherwise, the only source is a local directory." with a sentence saying that install by name runs the [fetch step](catalog.md#fetch-step-contract) first and hands the guard chain a local tree exactly as `--path` would, so the guard chain itself does not change.

## Files to Change
- `docs/agents/specs/module/module-install.md`: the usage, the first-version restriction, the `#369` marker removed, the edge-case rows.
- `docs/agents/specs/module/install-guard.md`: the `#369` marker and the "until #369" sentence replaced by a link to the fetch step.
