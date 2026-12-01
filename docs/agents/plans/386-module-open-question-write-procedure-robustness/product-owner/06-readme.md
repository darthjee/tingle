# README.md: layout, lock, check, trust, open questions

- **Layout.**
  - Add `vendor/.<name>.tingle-trash/` to the list of temporary names that are never modules.
  - Note that `<root>/.tingle-update.lock/` (and `<lock>.stale.<pid>`) live in the install root, shared with `tingle update`.
  - Say that staged folders are owner-writable.
- **Lock.** Add a short section, or a paragraph under the module surface, that sets the root-wide lock: who takes it, who never takes it, the busy text, and that `tingle update`'s busy message is generalized as part of the code work (#394). Link to install-guard.md for the protocol.
- **`tingle module check`.** Replace "Whether it takes the write lock belongs to #386" with: it never takes the lock, and may briefly see an in-flight state.
- **Dry run (`--check`).** Add that `--check` takes no lock, reports a live lock, and simulates the recovery step.
- **Trust model.** Add the planted-lock denial of service, accepted within the existing boundary; that `u+w` adds only the owner bit; and that the pid file is untrusted.
- **Open questions.**
  - Remove the four `#386` rows from `### With an issue`.
  - Add one `### Resolved` row "Write-procedure robustness", summarizing the four outcomes and linking to the new sections, with the issue column `[#386](https://github.com/darthjee/tingle/issues/386)`.
  - Check that no other `#386` marker is left in the README.
- Keep the blocker table (sub-issue 2, #394) as it is: earlier fixes (#385) left their rows in place.

## Files to Change
- `docs/agents/specs/module/README.md` — Layout, the new lock text, `tingle module check`, dry run, trust model, and Open questions (the `#386` rows move to Resolved).
