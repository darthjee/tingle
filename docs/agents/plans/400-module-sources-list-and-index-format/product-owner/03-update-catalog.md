# Update catalog.md

Make `docs/agents/specs/module/catalog.md` consistent with the decided sources spec:

- **Scope**: replace "belong to #400" and the open-question marker with a link to [sources.md](sources.md).
- **Requirements on #400**: keep the list as the constraints the format was held to, and add one line saying [sources.md](sources.md) meets them (or rename the section to point there). Existing anchors that link to `#requirements-on-400` must keep working.
- **Install argument**:
  - `@version` stays refused, with "pinning is deferred (one version per name in index `format: 1`)" replacing the "until #400 decides" wording;
  - `<source>/<name>` is required when a bare name is offered by several sources, following [sources.md → Ambiguous names](sources.md#ambiguous-names);
  - remove both open-question markers.
- **Origin and trust notice / Trust**:
  - remove the ambiguity open-question marker and link the rule;
  - the private-sources line becomes "not supported; deferred (see sources.md)", and its open-question marker goes;
  - the ambiguity bullet in Trust links the rule.
- **Future work**: note that `list` flagging updates is no longer blocked on #400. It remains deferred by #378.
- **Edge cases / Tests**: add a pointer to `sources.md` for the source and index validation cases. Do not duplicate them.

## Files to Change
- `docs/agents/specs/module/catalog.md`: scope, requirements, install argument, trust, future work and pointers updated; all #400 open-question markers removed.
