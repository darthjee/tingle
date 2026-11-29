# Product-owner Plan: code_check: remove the deprecated check_file_size alias and config section

Main plan: [plan.md](plan.md)

## Shared contracts

- Rely on: after this PR there is no `check_file_size` shim (python) and no registry entry (cli). The old name falls through to `bin/tingle`'s generic `command_not_found`, and a legacy config key is ignored because `load_section` reads only the requested section.
- `docs/agents/architecture.md` must not mention `check_file_size` afterwards.

## Implementation Steps

### Step 1 — Update docs/agents/architecture.md
- **Completion fallback paragraph (lines ~54–57):** "Commands without a `completion.<ext>` (e.g. the `check_file_size` alias, `install`) get ..." → "Commands without a `completion.<ext>` (e.g. `install`) get ...".
- **Shim rule (lines ~417–424):** replace the paragraph that names `python/check_file_size/` with a general rule, without a concrete example:
  > When an existing command becomes a subcommand, its old entry point may stay as a temporary, deprecated shim so existing callers keep working: a thin `<old>/main.<ext>` registered under the old name that prints a deprecation warning on stderr and forwards to the new subcommand, leaving stdout and exit codes unchanged. A renamed config section may be read the same way, with a deprecation warning. Both are removed later in a dedicated issue. After that, the old name falls through to the hub's generic "command not found" error (exit 1), and the old config key is simply ignored, because each subcommand reads only its own section.
- Also check the rest of `docs/agents/` (other than `issues/` and `plans/`) for `check_file_size` mentions, such as folder-structure listings, and remove them.

## Files to Change
- `docs/agents/architecture.md` — the completion example and the generalized shim rule.

## Notes
- If `docs/agents/architecture.md` lists `python/check_file_size/` in a folder tree elsewhere, remove that entry too.
