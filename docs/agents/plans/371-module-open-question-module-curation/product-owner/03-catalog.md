# catalog.md: default source, `source add` notice, edge cases
Fold the #371 requirements for the catalog (#400, #401) into
`docs/agents/specs/module/catalog.md`.

- **`### Requirements on #400`**: add that the default source is a file in
  the tingle repository (not a separate repo), because the default-source
  modules live there (decided by #371; #400 keeps the format, exact path or
  URL, and how it is served); and that `tingle module source add` prints the
  `source add` trust notice once, on stderr, when a source is added (link
  `README.md#trust-notices`).
- **`### Trust`**: add that the default source is curated as described in
  the README Curation subsection (link it), and that other sources carry no
  promise from tingle. Add the retirement rule (installed copies are left
  alone, `install <name>` stops finding it), no revocation channel, and no
  reuse of retired names in the default source.
- **Install by name** (`## Fetch step contract` or the install-by-name
  steps): the install records the origin `default` or `<source name>`;
  installing from the default source or from an already-added source prints
  no trust notice.
- **`## Deferred`**: add the "yanked"/advisory index flag and the `list`
  warning built on it (cross-link #378, #372, #371), and opening the default
  source to outside modules (#371).
- **Tests** (`### Install by name tests`, and a `source add` case where the
  source commands are tested, or a note that #400 adds it): no notice for
  default-source or added-source installs; origin `default`/`<source>`
  recorded; `source add` prints the notice once and later installs from
  that source print nothing.

## Files to Change
- `docs/agents/specs/module/catalog.md` — requirements on #400, trust, origin at install by name, deferred items and tests.
