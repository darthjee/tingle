# module-install.md: `--path` notice and origin record
Fold the #371 requirements for `tingle module install` (#395) into
`docs/agents/specs/module/module-install.md`.

- **`## Behaviour`**: remove the #371 `> **Open question:**` marker after the
  trust-model link. Add that `install --path` prints the `--path` trust
  notice (link `README.md#trust-notices`) on stderr on every run, never a
  prompt, without changing stdout or the exit status. Add that the install
  records the origin `path`, written by tingle and kept apart from
  `module.json` (requirement; storage belongs to #391 and #385, cross-link
  them).
- **`## Messages`**: add a bullet for the `--path` trust notice, pointing at
  the README table for its exact text.
- **`## Tests`**: add the cases: the notice goes to stderr, stdout and exit
  status are unaffected, no prompt even without a TTY; the origin `path` is
  recorded.

## Files to Change
- `docs/agents/specs/module/module-install.md` — marker removed; notice, origin record, message bullet and tests added.
