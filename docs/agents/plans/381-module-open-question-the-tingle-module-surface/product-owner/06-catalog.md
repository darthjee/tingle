# catalog.md: deferred note and future work

1. **Deferred**: replace "How a replacement is requested is left to #381" and its marker with: a replacement is requested with `install --replace` (by name or `<source>/<name>`), with the `--force` drift guard. Link the README section.
2. **Future work**:
   - `show` moves out: it is specified in the README section and implemented by #415;
   - `search` stays, explicitly deferred by #381;
   - `list` flagging updates stays with #378;
   - mention that `upgrade` was deferred by #381 in favour of `install --replace <name>`.
3. **Install argument**: in the usage block, show that `--replace`, `--force` and `--check` apply to every form, or link the README section.
4. **`install --check` and the catalog**: state that `--check` never refreshes the catalog. With no local catalog, an install by name is refused with the `tingle module refresh` suggestion.
5. **Tests**: add `install --check` by name with no catalog (refused, no refresh) and `install --replace <name>` across a source change.

## Files to Change
- `docs/agents/specs/module/catalog.md` — Deferred, Future work, the install argument, the `--check` rule and tests; the `#381` marker removed.
