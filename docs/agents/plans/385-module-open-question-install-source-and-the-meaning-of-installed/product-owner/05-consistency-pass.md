# Consistency pass
Check that the specs are consistent after steps 01 to 04:

- `grep -rn "#385" docs/agents/specs/module/` returns no `> **Open question:**` line. Only links to #385 as a resolved issue remain.
- Every "Open question" marker for other issues that sat next to rewritten text is still present.
- Every new message text appears exactly once as normative, in the spec that owns the step: guard chain refusals in `install-guard.md` or `module-install.md` § Messages, and the zip root refusal in `catalog.md`. Every other mention links to it.
- Check numbering: check 0 is new, checks 1 to 11 are unchanged, and the cross-references in `README.md`, `module-install.md`, `module-remove.md` and `catalog.md` still point to the right checks.
- Every in-file anchor link that was added (`#source-location`, `#snapshot`, and so on) resolves to a real heading.
- `docs/agents/specs.md` needs no change (the folder and its row stay until #398).

## Files to Change
- `docs/agents/specs/module/*.md` — fixes found by the pass only.
