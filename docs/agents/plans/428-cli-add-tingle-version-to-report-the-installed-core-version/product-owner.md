# Product-owner Plan: cli: add tingle --version to report the installed core version

Main plan: [plan.md](plan.md)

## Shared contracts

- `--version` is a hub verb matched before any command map is loaded. It prints `tingle X.Y.Z` or `tingle unknown` (exit 0); extra arguments give `Error: --version takes no arguments.` (exit 1).
- The hub reads the version with byte-identical copies of `module_installed_version` and `module_version_is_plain` from `install/module.sh`.
- It is absent from `--help`, and `version` is **not** a reserved command name.

## Implementation Steps

### Step 1 — Architecture doc
In `docs/agents/architecture.md`'s hub section, add a `--version` bullet next to "Internal verbs" (it is a user-facing verb, not internal, but likewise absent from `--help`). The bullet covers:
- the output and exit statuses;
- that it runs before map loading;
- the unknown cases, linked to `module-install.md`'s definition;
- that the reader is a byte-identical copy of `install/module.sh`'s.

Also extend the existing list of byte-identical copies, if the doc keeps one. Leave the "Names" bullet's reserved list (`help`, `resolve`, `commands`) unchanged.

## Files to Change
- `docs/agents/architecture.md` — the `--version` hub verb.

## Notes
- The issue file under `docs/agents/issues/` and this plan are removed or archived per the usual issue lifecycle. Nothing more is needed here.
