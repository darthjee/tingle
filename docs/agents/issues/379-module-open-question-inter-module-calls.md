# Issue: module: open question — inter-module calls

## Description
Resolve one of the open questions of the module design (parent #364): **inter-module calls**.

Whether one module may invoke another through `tingle <cmd>`, and whether that makes the flat command namespace a stability constraint.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the precedence and naming rules in the specs `README.md`.

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If the answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If the answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

### Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution
### Decision
**Tolerated, not supported.** A module may run `tingle <cmd>` (core or module command) from its entry point, but tingle makes no promise about it: it declares, resolves and protects nothing between modules, and it adds no namespace stability rule for module commands. A call to another tingle command is a runtime dependency like any host tool (`git`, `kubectl`), and the existing [Runtime dependencies](../specs/module/README.md#runtime-dependencies) rules of #374 apply to it unchanged.

Alternatives considered:

| Alternative | Outcome | Why |
|---|---|---|
| **Supported:** a declared module dependency, which tingle installs or protects (for example `remove` refuses to remove a module that another module needs) | Rejected | It needs dependency resolution and declaration, which #373 and #374 ruled out or deferred. It also makes every module command name public API. |
| **Forbidden** | Rejected | It cannot be enforced. The hub `exec`s the entry point and cannot tell who called it, and a module can always run `tingle` or any other program. A rule nobody can check only misleads. |
| **Tolerated, not supported** | **Chosen** | It needs no code, it is consistent with #374 (the module fails on its own, with a clear message), and it keeps the namespace free to change. |
| **Deferred** (leave the question open) | Rejected | Nothing is missing to decide now. Tolerating it is the state that already exists, and the spec should say so. A future declared-dependency feature can still be added on top. |

### Scope
- **In scope:** calls through the hub, `tingle <cmd> …`, both to module commands and to core commands. That includes `tingle module …` and `tingle update`.
- **Calling core commands:** a core command's CLI is as stable for a module as it is for a user. It follows the normal release and version-bump rules, and this issue adds nothing to them.
- **Calling another module's entry point directly** (`vendor/<other>/…`, or the path that `tingle resolve` prints, run with the `run`/`complete` verbs) is **unsupported**. Another module's folder layout is internal to that module. Only `tingle <cmd>` is the tolerated route.
- **Out of scope:** sourcing or importing core helpers (`docker_run.sh`, `DockerRunner`, …), which belongs to #408.

### Namespace stability
- The flat command namespace is **not** made a stability constraint by tingle.
- A module command's name and CLI are that module's own concern. They are governed by the module's own versioning and guide. tingle adds no alias, rename or deprecation mechanism.
- Core command names are already constrained by the [core split](../specs/module/README.md#core-split) freeze and by the existing [Backward compatibility](../specs/module/README.md#module-commands-across-releases) rules. Nothing changes there.
- A caller has to treat the callee as something that can disappear: it is skipped whole on a name collision (after a `tingle update` that adds a core command, or when another vendor map that sorts first claims the name), and it is gone after `remove`. This follows from the existing [Precedence](../specs/module/README.md#precedence) rules, and no new rule is added.

### Dependency declaration
- Calling another module is an undeclared runtime dependency, exactly like a host tool (#374). It is not declared in `module.json`, not resolved at install, and not protected at `remove`.
- If the deferred informational declaration from #374 is ever added, it covers module dependencies too. No separate mechanism is planned.
- The calling module owns its preflight, as #374 requires. Before the code path that needs the callee, it checks that the callee is available: `tingle resolve <cmd> >/dev/null 2>&1` exits non-zero for an unknown or skipped command. When the callee is missing, the module prints a message to stderr that names the missing command and the module, and exits non-zero.

### Edge cases
| Case | Behaviour |
|---|---|
| Callee not installed, or skipped by the loader | The hub's existing "command not found" (exit 1). The caller's preflight turns it into its own clear message. |
| Exit status and streams | The hub `exec`s the callee, so the callee's exit status, stdout and stderr pass through unchanged. No wrapping is added. |
| Recursion or call loops (A calls B calls A) | Not detected. It is a bug in the modules, like a loop between any two scripts. |
| A module runs `tingle module install`/`remove` or `tingle update` | Not prevented. There is no deadlock: a module command never runs while the [write lock](../specs/module/README.md#write-lock) is held on its behalf, because `install` and `remove` never run module code. A concurrent write is refused by the existing busy rule. |
| A module removes or replaces **itself** (or its caller) while running | Unsupported. Deleting `vendor/<name>/` under a running script can break it partway. The module guide (#398) tells module authors not to do it. Nothing enforces this. |

### Invocation contract
- A module calls `tingle` from `PATH`, the same `tingle` a user would get. The hub exports nothing for the purpose.
- With a custom install root or several installs, the `tingle` on `PATH` may be a different install, where the module it calls is not installed. The calling module's preflight (`tingle resolve <cmd>`) reports that as a missing command, so nothing fails silently.
- **Exported variable (for example `TINGLE_BIN=<root>/bin/tingle`, set by the hub before `exec`): explicitly deferred.** It can be added later without breaking any module, since modules would use `"${TINGLE_BIN:-tingle}"`. It is not needed now, because calls are tolerated, not supported.
- **Deriving `<root>/bin/tingle` from the module's own path: rejected.** It would make the root layout (`vendor/<name>/` two levels below the root, and `bin/tingle`) a public contract.

### Backward compatibility
- No behaviour changes: tolerating calls is the current state. No existing command, exit code or output changes.
- The `run`/`complete` flow-verb contract stays the hub-to-entry-point contract. Because a direct call to another module's entry point is unsupported, that contract does not become a module-to-module API.

### Testing strategy
This issue changes only the specs. The decision adds no code, so it adds no tests. No implementation issue is spawned: the exported variable is deferred (see Invocation contract).

### Performance & security
- **Performance:** each nested call runs the loader again, with one `jq` pass per map. That cost is the calling module's choice, and the module guide mentions it. tingle adds no cache for it.
- **Security:** under the [Trust model](../specs/module/README.md#trust-model), a module already runs with the user's full permissions. Calling another module, or `tingle module install`, gives it no capability it did not already have, so the trust model does not change.

### Spec updates
- README `## Naming`, README `## Runtime dependencies`, `loader.md` and `install-guard.md`: remove the #379 `> **Open question:**` markers and replace the Runtime dependencies prose link with the decision above.
- README: add an `#### Inter-module call alternatives` subsection under `### Alternatives considered`.
- README `## Open questions`: move the row from **With an issue** to **Resolved**.
- `docs/guides/module.md` (#398): the author guidance on preflight, on direct entry-point calls, on self-removal, and on the cost of nested calls.
