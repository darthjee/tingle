# Write the inter-module calls section

Add the normative text and the alternatives for #379 to `docs/agents/specs/module/README.md`.

1. Add a new `### Inter-module calls` subsection right after the bullets of `## Runtime dependencies`, before `### Docker images`. Give it a link to [#379](https://github.com/darthjee/tingle/issues/379). The bullets state:
   - A module may run `tingle <cmd>`, for a core or a module command. This is tolerated, not supported: tingle declares, resolves and protects nothing between modules (`install`, `remove` and replacement are unchanged).
   - A call is an undeclared runtime dependency, like a host tool. The #374 preflight rule applies: right before the code path that needs the callee, run `tingle resolve <cmd> >/dev/null 2>&1`. On failure, print a message to stderr that names the missing command and the module, and exit non-zero. If the deferred informational declaration of #374 is ever added, it covers module dependencies too.
   - The flat command namespace is not a stability constraint for module commands. A module command's name and CLI are the module's own concern, and tingle adds no alias, rename or deprecation mechanism. A callee may disappear: it can be skipped whole on a collision (see [Precedence](#precedence)) or removed. A core command's CLI is as stable for a module as for a user.
   - Only the hub route is tolerated. Running another module's entry point directly (`vendor/<other>/…`, or the path that `tingle resolve` prints, with the `run`/`complete` verbs) is unsupported. Core helpers are #408's question.
   - Invocation: a module calls `tingle` from `PATH`, and the hub exports nothing for this. Under a custom root or with several installs, that may be another install, and the preflight reports it as a missing command. An exported variable (for example `TINGLE_BIN=<root>/bin/tingle`, used as `"${TINGLE_BIN:-tingle}"`) is **deferred**: it is additive and breaks no module.
   - Behaviour of a nested call: the hub uses `exec`, so exit status, stdout and stderr pass through unchanged. Call loops are not detected. A module may run `tingle module install`/`remove` or `tingle update`. That cannot deadlock, because `install` and `remove` never run module code, so the [write lock](#write-lock) is never held on a running module's behalf, and a concurrent write gets the existing busy refusal. A module that removes or replaces itself, or its caller, while running is unsupported.
   - Each nested call runs the loader again, at the calling module's cost. The [trust model](#trust-model) is unchanged, since a module already runs with the user's full permissions.
2. Replace the last bullet of `## Runtime dependencies` ("…Run-time calls through `tingle <cmd>` are #379's question.") with a pointer to `### Inter-module calls`.
3. Add `#### Inter-module call alternatives` under `### Alternatives considered`, after `#### Version visibility alternatives`, in the same bullet style:
   - **Supported** (a declared dependency that tingle installs or protects): **Rejected.** It needs resolution and declaration (#373, #374), and it makes every module command name public API.
   - **Forbidden:** **Rejected.** It cannot be enforced, because the hub `exec`s and cannot see the caller.
   - **Left open or deferred:** **Rejected.** Tolerating calls is already the current state.
   - **The hub exports `TINGLE_BIN`:** **Deferred.**
   - **Deriving `<root>/bin/tingle` from the module's own path:** **Rejected.** It would make the root layout a public contract.
   - **Chosen:** tolerated, not supported.

## Files to Change
- `docs/agents/specs/module/README.md`: the new `### Inter-module calls` subsection, the Runtime dependencies bullet, and `#### Inter-module call alternatives`.
