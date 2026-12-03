# Resolve the question and update the documentation list

Close the question in the index tables, and hand the author guidance to the guide issue.

- `docs/agents/specs/module/README.md`, `## Open questions`: remove the "Inter-module calls" row from **With an issue**. Add a row to **Resolved**, after the Version visibility row: `| Inter-module calls | Tolerated, not supported: a module may run \`tingle <cmd>\` (found on \`PATH\`; an exported \`TINGLE_BIN\` is deferred), tingle declares and protects nothing between modules, module command names carry no stability promise, and direct entry-point calls are unsupported. See [Inter-module calls](#inter-module-calls). | [#379](https://github.com/darthjee/tingle/issues/379) |`.
- `## Backward compatibility` → `### Module commands across releases`: in the bullet that freezes the `run` and `complete` flow verb contract, add that it stays a hub-to-entry-point contract. Running another module's entry point directly is unsupported (see [Inter-module calls](#inter-module-calls)).
- `## Documentation to be written`, `docs/guides/module.md` row: append the module-author guidance for calling other commands. That covers the `tingle resolve <cmd>` preflight with a stderr message that names the missing command and the module; `tingle` from `PATH`; never running another module's entry point directly; never removing or replacing a module (itself included) from a running module command; and the cost of a nested call. Link #379.
- `docs/agents/specs.md`: check whether it lists open questions or resolutions per spec. If it does, update the #379 entry. If it doesn't, leave it alone.

## Files to Change
- `docs/agents/specs/module/README.md`: the Open questions tables, the Backward compatibility bullet, and the Documentation to be written row.
- `docs/agents/specs.md`: only if it tracks open questions.
