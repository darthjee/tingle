# install-guard.md: check 2 and check 2b
Add the install-time side of the answer to `docs/agents/specs/module/install-guard.md`.

1. **Guard table:** check 2 (Names) also covers "`module.json`'s root is not a JSON object". Add a row after 2a: `2b | Metadata | \`module.json\`'s \`version\` or \`description\` is present and is not a string (see [Module metadata](README.md#module-metadata))`.
2. **Check details:**
   - in **2. Names**, remove the `> **Open question:**` marker. Replace "#385 owns only this constraint; every other key … belong to #391" with a link to `README.md#module-metadata`, and add the non-object root to the refused cases;
   - add **2b. Metadata** after 2a: it runs on the same parsed `module.json` and before any write. It refuses a present `version` or `description` that is not a string (`null` included). It never refuses an unknown key, sets no length limit and no `version` pattern. `--check` reports the same refusal. A refused `--replace` leaves the installed module in place. The refusal message names the key and the expected type, and never echoes the value raw. Give the exact stderr text in the `tingle module install: <what>; <what to do>` shape (e.g. `tingle module install: module.json: version is not a string; fix module.json in the module`).
   - the bullet near line 231 ("… belong to #391") → link to `README.md#module-metadata`.
3. **Edge-case table:** add rows: `module.json` root is an array, string or `null` (refused by check 2); `version` or `description` is a number, object, array, boolean or `null` (refused by check 2b, no raw echo); an empty `description` (accepted); control characters in `description`/`version` (accepted; sanitized only when printed); duplicate keys (the last one wins). Update the existing "holds a key tingle does not know" row to link to `README.md#module-metadata` instead of naming #391 as the owner.
4. **Tests:** add the check 2b cases (each wrong type, `null`, with `--check`, a refused `--replace` leaving the module, no raw echo of the value), the non-object root under check 2, and unknown keys accepted.

## Files to Change
- `docs/agents/specs/module/install-guard.md` — guard table, check 2 and the new check 2b details, edge cases, tests; marker removed.
