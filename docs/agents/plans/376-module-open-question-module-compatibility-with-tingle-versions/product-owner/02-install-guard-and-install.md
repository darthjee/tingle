# Install guard chain and `install` messages

- `docs/agents/specs/module/install-guard.md`:
  - **Guard chain table:** add check **2a — Compatibility**, after check 2. It is refused when `module.json`'s `min_tingle_version` is present and is not a string matching `^[0-9]+\.[0-9]+\.[0-9]+$`, or is above the installed version.
  - **Check details:** add a matching entry.
    - It runs before any write.
    - `--check` reports the same refusal.
    - `--replace` leaves the installed module in place.
    - An unknown installed version (`"unknown"`, no `tingle.json`, or an unreadable one) skips the check with the stderr warning, and the install proceeds.
    - There is no override flag.
  - **`### Guards that depend on open questions`:** remove the #376 marker there. The guard now exists, so link to check 2a instead.
- `docs/agents/specs/module/module-install.md`:
  - **Messages:** add the refusal text, the invalid-value refusal (the value is never echoed raw) and the unknown-version warning.
  - **Edge cases:** add rows for a declared version equal to, below and above the installed one, an invalid value, an unknown installed version, and `--replace` refused for compatibility.
  - **Tests:** add the matching cases, including the `0.10.0` vs `0.9.0` comparison trap, in both harness lanes.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — check 2a, its details, and removal of the #376 marker.
- `docs/agents/specs/module/module-install.md` — messages, edge cases and tests.
