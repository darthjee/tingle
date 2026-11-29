# Shared contracts README
Write `docs/agents/specs/module/README.md`. It links parent #364, this issue #367, and #368. Sections:
- **Overview** and **staging:** core commands stay packed; this is the groundwork.
- **Feature list:** the five feature specs, each with a one-line summary.
- **Merge order** by feature: loader (with completion asking the hub) → install guard chain → `module install` → `module list` → `module remove`.
- **Layout:** `commands/*.json` (core), `commands/vendor/<name>.json`, `vendor/<name>/`. The non-recursive glob, the release zip allowlist, the `MANIFEST`, and the updater's keep-user-files rule.
- **Precedence:** loop order; core silent first-wins; vendor all-or-nothing on collision.
- **Naming:** the module name pattern, the command name pattern, and the reserved names (`help`, `resolve`, `commands` and the core names).
- **The `path` rule.**
- **Failure policies:** fail closed at install, fail open at load, and the warning text format.
- **Map reading contract:** `read_command_map`, the `jq -s` program, NUL fields and the `ok` header.
- **Hub verbs:** the hidden `commands` verb, and `resolve` for vendor commands.
- **`--help` layout:** byte-for-byte unchanged without modules; a `Modules:` section with them.
- **Exit codes.**
- **Trust model.**
- **Backward compatibility:** downgrading, version control, `jq` version, `code_check` with `vendor/`.
- **Deviations from #364:** empty if there are none.
- **Open questions:** every #369–#383 entry, listed as unresolved with its issue.

## Files to Change
- `docs/agents/specs/module/README.md` — new.
