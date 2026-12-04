# Loader and hub verb (`commands --status`)
Specify the second sole-argument form of the hidden `commands` verb, and how the
loader feeds it. This answers topic 2 and removes its marker.

- Record the owner module of each registered vendor command (one more parallel
  array next to `command_names`) and the reason of each skipped map.
- `tingle commands --status` prints one tab-separated record per line, in loader
  order, on stdout (warnings stay on stderr):
  `command<TAB><module><TAB><name><TAB><short_help>` for each registered vendor
  command, and `skipped<TAB><module><TAB><reason>` for each skipped map, with
  the reason exactly as in the warning (the invalid-module-name case included,
  the module field being the sanitized stem). State why no field can hold a tab
  or newline (validated names, `short_help` control characters replaced with
  `?`, sanitized file names).
- The `commands` verb now matches as the sole argument, or as the sole argument
  followed by `--status`. `--status` is internal, absent from `--help`, and adds
  no reserved name, so the fixed hub-verb list and #389 are unchanged.
- Add the alternatives considered: re-implementing the vendor loop in `list`,
  parsing stderr, an exported variable, a new verb.
- Note under `register_vendor_map` that the loader's rule "a skipped map claims
  no name" is unchanged and that the install guard is stricter on purpose
  (link to check 5, topic 1).
- Add the loader test for the exact records (registered, skipped, invalid-name,
  colliding maps).
- Remove the #390 marker at `loader.md` ("How does `list` obtain the loader's
  skip reason…").

## Files to Change
- `docs/agents/specs/module/loader.md` — new `commands --status` section, updated `commands` verb rules, note on check 5, tests, marker removed.
- `docs/agents/specs/module/README.md` — hub verbs table: the `--status` form of `commands`.
