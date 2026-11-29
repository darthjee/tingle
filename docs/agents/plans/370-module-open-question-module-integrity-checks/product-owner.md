# Product-owner Plan: module: open question — module integrity checks

Main plan: [plan.md](plan.md)

## Overview
Every change lives under `docs/agents/specs/module/`, which `product-owner` owns. The issue file is the source of truth for the decisions; this plan says where each one lands. Reference the issue's labels (A1, B2, C1, E1–E16, P1–P4, S1–S9, H1–H4, K1–K4, T-G*, T-C*, T-L*, T-R1) only in this plan — the specs get plain prose, tables and test bullets in their existing style, never the issue's labels.

## Context
- `catalog.md` (#369) already checks the downloaded zip against the index `sha256`; #370 makes it the module integrity rule and adds the at-rest record, the version-pattern requirement and the hardening details.
- Current #370 markers: `README.md` (carve-out at "Out of scope: integrity beyond the index `sha256` (#370)", the non-blocking list in Merge order, the Curation paragraph "Released with tingle", the inline marker after Trust notices, and the `## Open questions` row), `install-guard.md` ("Guards that depend on open questions"), `module-install.md` (Backward compatibility).
- Since the issue was written, main gained #371's **origin record** (`default` / `<source name>` / `path`, tingle-written, kept apart from `module.json`, storage left to #391/#385) and a Curation edge case saying "`list` reads the installed state, never the catalog". Both interact with #370 and are reconciled in steps 01 and 05.

## Steps

- [01 — README.md: resolve the question, trust model, merge order](product-owner/01-readme.md)
- [02 — catalog.md: version pattern, fetch hardening, record fields](product-owner/02-catalog.md)
- [03 — install-guard.md: reserved `.tingle-*` check and the record in the write procedure](product-owner/03-install-guard.md)
- [04 — module-install.md, module-remove.md, loader.md](product-owner/04-install-remove-loader.md)
- [05 — module-list.md: integrity findings](product-owner/05-module-list.md)

## Notes
- **Merge-order change (K1).** `README.md` lists #370 as non-blocking/additive. The decision requires the record to ship with the first `install` (#395), so #370 becomes an input of #394, #395 and #396. Step 01 updates the dependency table and the non-blocking list accordingly.
- **Origin record vs integrity record.** The issue's record has `source`/`version`/`zip_sha256` and says `source` is `null` for `--path`; #371's origin record uses `path`. Resolution taken here: the integrity record's `source` field **is** the origin value (`default`, `<source name>` or `path`), with `version` and `zip_sha256` `null` for `path`. The integrity record therefore satisfies #371's storage requirement; README.md says so and drops "where and how the record is stored belongs to #391/#385" for the origin, keeping #391/#385 only for `module.json` and the meaning of "installed". Flag this in the PR description so the reviewer can veto it — if vetoed, keep the two records separate and use `null` as the issue wrote.
- **`list` and the catalog.** The Curation edge case "`list` reads the installed state, never the catalog" conflicts with the agreed "index changed for an installed version" finding. Resolution: amend it to "`list` never fetches or refreshes the catalog; it reads the local cache only to compare an installed module's recorded zip hash (#370)". Retirement behaviour is unchanged: a module missing from the cache produces no finding.
- The guard chain gets a new check; renumbering shifts "Writability" from 9 to 10. Update every in-spec reference to check numbers (grep `check 9`, `9. Writability`).
- Verification is manual: `grep -rn "#370" docs/agents/specs/module/` must show no `> **Open question:**` line; relative links checked by hand. There is no docs CI job (the only CI jobs are Python `lint`/`tests`).
- No separate implementation issue (decided in the issue): code lands through #393–#396.
