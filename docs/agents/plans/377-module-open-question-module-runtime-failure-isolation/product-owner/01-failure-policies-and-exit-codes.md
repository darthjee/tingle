# Failure policies and exit codes
Make "no runtime policy" normative in `docs/agents/specs/module/README.md`.

In `## Failure policies`:

1. Add a fourth row to the policy table:

   | When | Subject | Policy |
   |---|---|---|
   | Run (`bin/tingle`, after dispatch) | a dispatched command's outcome: exit status, signal, crash or hang | **None:** the hub `exec`s the command and never observes it. No quarantine ([#377](https://github.com/darthjee/tingle/issues/377)). |

2. Replace the `> **Open question:** Is a module that fails at runtime
   quarantined…` line with a short paragraph (or two). It must say:
   - Skip-at-load is the only isolation the hub applies. Tingle does not
     track, record or react to a module's runtime outcome, and keeps no state
     file, so the install root may stay read-only.
   - A non-zero exit is normal command behaviour, not a fault signal, and it
     passes through unchanged. A signal shows as 128+n. The user interrupts a
     hang like any other command.
   - A missing or non-executable `path` fails at `exec` with the shell's own
     error (see [Dispatch and `resolve`](loader.md#dispatch-and-resolve)), and
     [`tingle module list`](module-list.md#findings) reports it as
     **Missing file**.
   - User-driven disabling is the separate question #380.
   - The answer is **rejected, not deferred**. Any future quarantine proposal
     must first justify giving up `exec`, which today passes signals, the TTY
     and the exit status to the module with no wrapper process.

In `## Exit codes`, change the "hub: dispatched command" row's status cell to
"the command's own status (the hub `exec`s it; see
[Failure policies](#failure-policies))".

## Files to Change
- `docs/agents/specs/module/README.md` — `## Failure policies` table row and
  paragraph replacing the open-question marker; `## Exit codes` row link.
