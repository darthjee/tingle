# Install guard chain spec
Write `docs/agents/specs/module/install-guard.md` for `install/module.sh`. It covers:
- the ordered guard chain: JSON validity, module name pattern and reserved names, already installed, collisions with core and with other modules (allowed when replacing the same module), the `path` rule, the referenced file existing and executable, invalid command names and hub verbs, symlink refusal, install root writability
- the write procedure: clean leftover `.tingle-new` and `.tingle-old` folders, stage, swap the code, write the map last, delete `.tingle-old`, and follow rule S2
- the interruption guarantee

Add the edge cases and tests, with a `#382` marker. Mark integrity (#370), signing (#372), runtime and Docker dependencies (#373, #375) and compatibility (#376) where they would add guards.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — new.
