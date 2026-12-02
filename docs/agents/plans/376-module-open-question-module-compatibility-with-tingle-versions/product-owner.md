# Product-owner Plan: module: open question — module compatibility with tingle versions

Main plan: [plan.md](plan.md)

## Overview
Turn the #376 answer into normative text in `docs/agents/specs/module/`:
- Remove its four inline `> **Open question:**` markers (`README.md` Backward compatibility, `loader.md`, `install-guard.md`, `module-list.md`).
- Move its row from `## Open questions` → `### With an issue` to `### Resolved`.
- Record the alternatives considered.
- Wire the implementation sub-issue #424 into the merge order, the dependencies table and the docs-to-write table.

No code changes.

## Context
The issue's Solution section holds every decision. Reuse its wording:
- **Key:** `min_tingle_version` in `module.json`. It is optional, a string matching `^[0-9]+\.[0-9]+\.[0-9]+$`, and a minimum only. A missing key means compatible.
- **Installed version:** `<root>/tingle.json` → `version`.
  - Compared per component as integers, in `jq` (works with `jq` 1.6).
  - If the version is `"unknown"`, `tingle.json` is missing, or it is unreadable: warn on stderr and proceed.
- **Install guard chain:** refuses when the declared minimum is above the installed version, or when the value is invalid.
  - `--check` reports the same refusal.
  - `--replace` leaves the old module in place.
  - There is no override flag, and `--force` keeps its single meaning (the drift override).
- **Loader:** never reads `module.json` or the key.
- **`list`:** new findings `Requires newer tingle` (remedy `tingle update`, or install an older module version) and `Invalid min_tingle_version`. The exit status stays 0. No finding when the installed version is unknown or there is no `module.json`.
- **`show` (#415):** displays the declared minimum.
- **`tingle update`:** unchanged.
- **Messages:**
  - refusal: `<name> requires tingle >= <min>; this is tingle <installed>. Run 'tingle update' first.`
  - `list` finding: `! requires newer tingle: <min> (installed: <installed>)`
  - warning: `cannot check min_tingle_version of <name>: tingle version unknown`
  - The value is pattern-validated before it is printed. An invalid value follows "Untrusted text on the terminal".
- **Constraint on #391 (agreed):** a module-capable tingle must not refuse a `module.json` because it holds a key that tingle does not know.
- **Implementation:** #424 (sub-issue of #364). It depends on #394, #396, #391 and #421, and on #415 for the `show` part. It blocks no other sub-issue, and lands before the epic's release, so the first module-capable release has the check.

## Steps

- [01 — Layout, metadata and backward compatibility](product-owner/01-readme-normative-text.md)
- [02 — Install guard chain and `install` messages](product-owner/02-install-guard-and-install.md)
- [03 — Loader, `list` and `show`](product-owner/03-loader-list-show.md)
- [04 — Alternatives, merge order, dependencies and open questions](product-owner/04-alternatives-and-open-questions.md)

## Notes
- Do not renumber the existing guard chain checks (0–11). They are referenced by number across the specs ("check 4", "check 10"). Add the new check as **2a**, right after check 2 (Names).
- Do not touch the #378, #391, #403 or #415 markers or rows: they stay open. Only add the forward constraint for #391 next to its text.
- Keep the style of the neighbouring #374 and #375 text: short bullets, issue links as `[#376](https://github.com/darthjee/tingle/issues/376)`.
- After editing, run `grep -rn "#376" docs/agents/specs/module/`. No `> **Open question:**` line for #376 may remain, and every remaining mention must read as resolved.
- There is no CI job for docs (CI runs only `ruff` and pytest under `python/`), so this issue needs no CI checks.
