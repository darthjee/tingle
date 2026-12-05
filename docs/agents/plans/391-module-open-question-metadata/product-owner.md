# Product-owner Plan: module: open question — metadata

## Overview
Turn the answer recorded in issue #391 into normative spec text across `docs/agents/specs/module/`. `README.md` gets a new `### Module metadata` section, the single source of truth for the schema. The feature specs (`install-guard.md`, `module-list.md`, `catalog.md`, `module-install.md`) link to it and add only what is theirs: check 2b, the `Invalid module.json` finding, edge cases and tests. No code changes, and no implementation issue is spawned: #394 (install guard chain), #396 (`list`), #415 (`show`) and #424 (compatibility) implement from these specs.

## Context
The decided answer (see the issue file for the full text and reasons):

- **Schema:** `module.json` is a JSON object. The known keys are `name` (required string, `^[a-z][a-z0-9-]*$`, #385), `version` (optional string, no pattern), `min_tingle_version` (optional `X.Y.Z`, #376) and `description` (optional one-line string; empty means none). Every other key, `source` included, is ignored: allowed, never read, never displayed. "Present" means the key exists, so `null` is the wrong type. With duplicate keys, the last one wins.
- **Install:** check 2 also refuses a root that is not an object. The new **check 2b (Metadata)** comes after 2a and before any write. It refuses a present `version` or `description` that is not a string. There is no length limit, no `version` pattern, and unknown keys are never refused. `--check` reports the same refusal. A refused `--replace` keeps the installed module. Values are never echoed raw.
- **`list`:** a new finding, `Invalid module.json` (`! invalid module.json: <reason>`), with the fixed reasons `not valid JSON`, `not an object`, `version is not a string` and `description is not a string`. Recovery: `tingle module install --replace --force <name>` (`--path <dir>` for a `path`/`unknown` origin). When the file doesn't parse or isn't an object, no metadata is used and there is no compatibility finding. When one key has the wrong type, only that key is ignored. An invalid `min_tingle_version` keeps its own finding. `name` is not compared with the folder. A missing `module.json` is not a finding. `list` shows **no** `module.json` metadata (no description, no declared version).
- **`show`:** prints `description: <value>` (sanitized, labelled as set by the module author) when it is a non-empty string. It prints only known keys, and shows the same `Invalid module.json` line.

## Steps

- [01 — README: Module metadata section and resolution](product-owner/01-readme-module-metadata.md)
- [02 — install-guard.md: check 2 and check 2b](product-owner/02-install-guard-check-2b.md)
- [03 — module-list.md: metadata and the Invalid module.json finding](product-owner/03-module-list-metadata.md)
- [04 — catalog.md, module-install.md and the consistency pass](product-owner/04-remaining-specs-and-consistency.md)

## Notes
- The specs folder is temporary (see `docs/agents/specs.md`). Write normative text, not a discussion log, and keep the alternatives in a `#### Metadata alternatives` subsection as the other answered questions do.
- Keep the established wording of earlier answers (#376's constraint on #391, #378's declared version). Only replace "#391 decides …" phrasing with the answer and a link to `README.md#module-metadata`.
- No CI job checks docs. Check by hand that no `> **Open question:**` line mentions #391 any more, and that every new anchor link resolves.
