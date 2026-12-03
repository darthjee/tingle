# Issue: module: open question — module runtime failure isolation

## Description
Resolve one of the open questions of the module design (parent #364): **failure isolation**.

Whether a module that fails at runtime should be quarantined, beyond the loader's skip-at-load behaviour.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

### Out of scope
- Any code change.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Problem
Until this question is answered, the parts of the specs that depend on it stay unsettled. It affects the fail-open load policy in the specs `README.md`.

## Expected Behavior
- The question is discussed and answered, with the alternatives considered and the reason for the choice recorded.
- `docs/agents/specs/module/` is updated: the answer becomes normative text, the inline `> **Open question:**` markers for it are removed, and the `README.md` `## Open questions` entry is replaced by a link to this issue and its outcome.
- If the answer is "not now", the specs record it as explicitly deferred, with a link to this issue, rather than leaving it open.
- If the answer needs code, a separate implementation issue is spawned under #364. This issue changes only the specs.

## Solution

### Context

- The hub `exec`s a dispatched command (`bin/tingle`, and the README's
  `## Exit codes`: "the command's own status (the hub `exec`s it)"). After
  dispatch, tingle no longer exists: it never observes a module's exit status,
  signal, crash or hang.
- The loader judges only the text of the maps and never stats a vendor file.
- `tingle module list` already reports a **Missing file** finding (a map
  entry's `path` does not exist or is not executable), the one form of runtime
  breakage that can be detected statically.
- Manually disabling a module without uninstalling it is the separate open
  question #380.

### Proposed answer

**No quarantine. Runtime failure isolation is rejected, not deferred.** The
specs state as normative text that tingle does not track, record or react to
a module's runtime outcome.

### Alternatives considered

| Alternative | Verdict | Reason |
|---|---|---|
| No quarantine (chosen) | accepted | Fits `exec`, keeps the hub stateless, and the recovery tools already exist (`list` findings, `remove`, `install --replace`). |
| Automatic quarantine after N failures | rejected | Needs the hub to stop `exec`ing, and a state file written on every invocation. A non-zero exit is normal CLI behaviour (`grep` returns 1), so it is not a fault signal. |
| Manual quarantine | folded into #380 | A user-driven quarantine is exactly enable/disable, so this issue does not answer it. |
| Failure log (diagnostics only, no quarantine) | rejected | Same cost as quarantine (no `exec`, writes on every run) for information the user already sees on their terminal. |

### What counts as a runtime failure

| Kind | Detectable by tingle? | Handling |
|---|---|---|
| Non-zero exit | no (after `exec`), and not a fault | status passes through unchanged |
| Signal or crash | no (after `exec`) | status passes through (128+n) |
| Hang | no | the user interrupts it, as for any command |
| `path` missing or not executable | yes, statically | `tingle module list` **Missing file** finding (already specified); at dispatch, see "Dispatch-time check" below |

### `exec` is normative

The hub keeps `exec`ing dispatched commands: signals, TTY and exit status reach
the module directly, with no wrapper process. Any future quarantine proposal
must first justify giving that up. That is the condition under which this
issue could be reopened.

### Relation to other issues

- **#380 (enable/disable):** independent. If #380 adds a disabled state, that
  is the user's manual tool for a misbehaving module. Automatic disable is
  rejected here regardless of #380's outcome.
- **#379 (inter-module calls):** a module invoking a failing module sees only
  that module's exit status, like any subprocess. Nothing extra is needed.
- **Fail-open load policy:** unchanged. Skip-at-load stays the only isolation
  the hub applies.

### Scope

Specs only. No implementation issue is spawned, because "no quarantine" needs
no code. The edits to `docs/agents/specs/module/`:

- **`README.md` `## Failure policies`**: add a fourth row to the table:

  | When | Subject | Policy |
  |---|---|---|
  | Run (`bin/tingle`, after dispatch) | a dispatched command's outcome: exit status, signal, crash or hang | **None:** the hub `exec`s the command and never observes it. No quarantine ([#377](https://github.com/darthjee/tingle/issues/377)). |

  Under the table, add a short paragraph. Skip-at-load is the only isolation
  the hub applies. Tingle does not track, record or react to a module's runtime
  outcome. A missing or non-executable `path` fails at `exec` with the shell's
  own error (see "Dispatch-time check" below), and `tingle module list` reports
  it as **Missing file**. State the reopen condition there: any future
  quarantine proposal must first justify giving up `exec`.
- **`README.md` `## Exit codes`**: the row "hub: dispatched command" keeps its
  status text and gains "see [Failure policies](#failure-policies)".
- **`README.md` `## Open questions`**: remove the "Failure isolation" row from
  `### With an issue`, and add a row to `### Resolved`:
  `` | Failure isolation | No quarantine: the hub `exec`s dispatched commands and never observes their outcome; rejected, not deferred, and reopened only by a proposal that first gives up `exec`. See [Failure policies](#failure-policies). | [#377](https://github.com/darthjee/tingle/issues/377) | ``
- **`README.md` sub-issue ordering paragraph**: remove #377 from the
  "Non-blocking, each additive over the first version" list, and add
  "Failure isolation (#377) is resolved and adds no work: the hub keeps
  `exec`ing." next to the other resolved-and-adds-no-work sentences.
- **Inline markers**: remove the `> **Open question:**` line for #377 from
  `README.md` (`## Failure policies`) and from `loader.md` (before
  `` ## The `commands` verb ``). The loader rule "never stats a vendor file"
  stays as written.

### Edge cases

- A failure inside the hub's own verbs (`resolve`, `commands`, `help`) is not
  a module runtime failure. Existing exit codes cover it.
- A flaky module that fails intermittently gets no special treatment, by design.

### Backward compatibility

None affected. No behaviour changes, and no state file is introduced.

### Testing strategy

The specs add one harness expectation (an existing lane, no new lane): a
vendor command that exits with status N yields status N from `tingle <cmd>`,
and the run creates no file under the install root.

The harness must not pin the status of a missing `path`: see "Dispatch-time
check" below.

### Performance & security

- No write per invocation. The install root may stay read-only, and concurrent
  invocations need no locking.
- With no failure counter, a module (or an attacker) cannot game it. For
  example, it cannot make another module look failing to get it quarantined.

### Dispatch-time check

**Status quo.** When a vendor command's `path` is missing or not executable,
the hub `exec`s it as usual, and the shell prints its own error naming the
path. The status depends on the bash version: a missing file gives 126 on
bash 3.2 (macOS `/bin/bash` 3.2.57) and 127 on bash 5, and a file that is
not executable gives 126 on both (checked 2026-12-02). The hub does not stat `path` before dispatch, so the rule "the
loader never stats a vendor file" holds as written. The specs document this
behaviour and point to `tingle module list`, whose **Missing file** finding
names the problem and its recovery.

Rejected: a pre-`exec` executable check with a tingle-specific error. It
would give a clearer message, but it adds code and a stat on the dispatch path
for a state that `list` already reports. The install guard chain already
prevents that state.

Also considered: `shopt -s execfail` before the `exec`. On bash 3.2 and 5 it
lets the hub continue after a failed `exec`, so it could print a hint
("run `tingle module list`") and exit with the shell's status. That needs
**no stat**, and costs nothing when the `exec` succeeds. It is still rejected:
the state is one the install guard chain prevents, the shell's error already
names the path, and the hint would be the only post-dispatch code path in the
hub.

### Resolved during enhancement

- **Dispatch-time check:** status quo, with the status recorded as
  version-dependent (126 or 127), and `execfail` recorded as a rejected,
  stat-free alternative.
- **README wording:** a new `Run` row in `## Failure policies` plus one
  paragraph, a link from `## Exit codes`, a `### Resolved` row, and #377
  moved from the non-blocking list to the resolved-and-adds-no-work sentences.
  See "Scope".
- **Rejected or deferred:** rejected, not deferred. The reopen condition
  (first justify giving up `exec`) is written into the normative text, so the
  question cannot silently reopen.

## Benefits

- Closes the failure-isolation open question with a normative answer, so no feature spec depends on it any more.
- Keeps the hub stateless: no state file, no write per invocation, a read-only install root, and no locking.
- Keeps `exec` semantics (signals, TTY and exit status reach the module directly), and records exactly what would justify reopening the question.
- Needs no code: specs only, nothing added to #364's work.
