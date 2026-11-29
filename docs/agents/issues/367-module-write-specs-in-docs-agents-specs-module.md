# Issue: module: write specs in docs/agents/specs/module/

## Description
Write the specs that let tingle install additional commands ("modules") after installation (parent #364). Tingle keeps shipping all of its current commands. This work covers only the groundwork: the on-disk layout, the two-loop loader, the install-time guards and the `tingle module` management command.

The specs go under `docs/agents/specs/module/`, and `docs/agents/specs.md` indexes them. They are temporary. A later cleanup sub-issue removes them once `docs/guides/module.md` and the code cover everything.

This issue writes the specs **as they stand in the #364 draft**, without resolving its open questions. It marks every unresolved point as an open question in the specs instead. Each open question already has its own issue under #364 (#369–#383). #368 then runs the exploration and technical checks and spawns the implementation and cleanup sub-issues.

## Problem
Today `bin/tingle` globs `commands/*.json`, sorts the files alphabetically, and lets the first file to define a name win silently. It concatenates the install root with each command's `path` and never validates it. One unparseable map aborts the hub with `exit 1`. `completions/bash/tingle.sh` reimplements the same loader. Because of this, simply dropping a third-party JSON into `commands/` would:
- silently steal `install`, `update`, `uninstall` and `linux` from `shell.json`, for any filename that sorts before `s`
- remove every command, including the `install`/`update` recovery path, if that one map is malformed
- let a map point at any file on disk

The #364 body has a detailed draft design: layout, loader code, guard chain, management command, edge cases and test list. That draft is **source material, not a contract**. The loader, the completion, the installer and the management command share several contracts. Without one agreed, normative source, the implementation sub-issues would drift apart.

## Expected Behavior
### Shared contracts (`README.md`)
Starting from the #364 draft, pin down:
- **Layout:** core registry `commands/*.json` (release), vendor registry `commands/vendor/<name>.json` (user), vendor code `vendor/<name>/`. Neither vendor folder is in the release zip allowlist or the `MANIFEST`.
- **Precedence:** loop order, not filename order. All core maps load first, then vendor maps. Core keeps its silent first-wins rule. A vendor map that redefines a core command or another module's command is skipped whole, with a warning.
- **Naming:** the module name pattern, the command name pattern, and the reserved names (the hub verbs `help`, `resolve`, `commands`, plus the core command names).
- **The `path` rule:** a vendor `path` must be relative, non-empty, have no `..` or `//`, and sit inside `vendor/<module>/`.
- **Failure policies:** fail closed at install time (`install/module.sh`), fail open at load time (a bad vendor map prints a warning on stderr on every invocation, and the hub keeps working).
- **Map reading:** one `jq -s` process per map, with NUL-separated output and an `ok` header. The specs state the minimum `jq` version.
- **Hub verbs:** the hidden `commands` verb, which completion calls instead of reimplementing the loader. `resolve` keeps its behaviour for vendor commands.
- **`--help` layout:** byte-for-byte unchanged when no module is installed. Vendor commands appear under `Modules:`, and the "command not found" error uses the same layout.
- **Exit codes** for `tingle module` and the install guard chain.
- **Merge order** of the implementation sub-issues.
- **Trust model and backward compatibility:** updater interaction, downgrading, version control, and `code_check` on a checkout with `vendor/`.

### One spec per feature
- `loader.md`: `register_core_map`, `register_vendor_map` (all or nothing), `read_command_map`, the `commands` verb, and completion asking the hub
- `install-guard.md`: the `install/module.sh` guard chain and its write procedure (staging with `.tingle-new`/`.tingle-old`, the map written last, symlink refusal, the writability check)
- `module-list.md`: `tingle module list`, including how it reports orphans, missing or non-executable files, and leftover staging folders, plus optional `vendor/<name>/module.json` metadata
- `module-install.md`: `tingle module install`, from a local directory only
- `module-remove.md`: `tingle module remove`, deleting the map first, then the code, and handling orphan halves

Each feature spec covers its edge cases and its test list, taken from the #364 "Edge cases (pinned)" and "Testing" sections.

### Open questions
Do not resolve the open questions here. Mark each one explicitly and link it to its issue:
- The `README.md` has an `## Open questions` section that lists every question as **unresolved**, each with its issue:
  - distribution, where a module comes from: #369
  - integrity: #370
  - curation: #371
  - signing: #372
  - runtime dependencies: #373
  - dependency declaration: #374
  - Docker dependencies: #375
  - compatibility with tingle versions: #376
  - runtime failure isolation: #377
  - module version visibility: #378
  - inter-module calls: #379
  - enable and disable: #380
  - the `tingle module` surface beyond `list`/`install`/`remove`: #381
  - the shell test harness: #382
  - splitting core commands into modules: #383
- Wherever a feature spec depends on an open question, it carries an inline marker at that point, `> **Open question:** <question> (#<issue>, see README.md#open-questions)`, and it does not guess the answer. For example, every test list depends on #382.
- Any new unresolved point that comes up while the specs are written is added to the README list with the marker `(no issue yet)`. It is never decided silently. #368 spawns its issue.

### Out of scope
- Any code change. This sub-issue only adds documentation.
- Acquiring modules from a remote source, and integrity, curation or signing.
- Splitting the current core commands into modules.
- Resolving the open questions (#369–#383).
- The exploration and technical checks, and creating the implementation and cleanup sub-issues (#368).

## Solution
- Add `docs/agents/specs/module/README.md` and the five feature specs, written normatively ("must"/"is"). The README links #364, and each feature spec links its sub-issue once that sub-issue exists.
- Add a `module` row to the "Current specs" table in `docs/agents/specs.md`, linking #364.
- Anywhere the specs depart from the #364 draft, list the change in a "Deviations from #364" section. Never drop a change silently.

Responsible agent: `product-owner` (`docs/agents/`), with input from `shell` (loader, `install/module.sh`, `shell/module/`) and `cli` (`bin/tingle` dispatch, hub verbs, completion).
