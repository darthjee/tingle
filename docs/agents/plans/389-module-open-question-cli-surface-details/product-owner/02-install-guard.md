# install-guard.md: check 3 and orchestrator statuses
Update `docs/agents/specs/module/install-guard.md`:

- **Guard chain table, check 3 (Reserved module name):** "the module name is a
  core command name **or a hub verb** (`help`, `resolve`, `commands`)". Update
  check 3's details and its refusal message to match (`module name '<name>' is
  reserved`). Add a test to the guard-chain tests, with `--check` too.
- **Public functions / orchestrators:** state that `module_install_main` and
  `module_remove_main` exit 0 on success and 1 on every refusal or failure, and
  never 2. Usage errors are detected by `shell/module/main.sh` before it sources
  `install/module.sh` (consistent with its existing "owns CLI parsing, usage
  text and its messages" rule). Link to README's "Usage errors and help" and
  "Exit codes".
- Wherever this file says "non-zero" for a guard refusal, make it 1.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — check 3 row and details, orchestrator exit statuses, the guard-chain test list.
