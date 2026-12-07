# Plan: module: open question — core helpers as public API for modules

Issue: [408-module-open-question-core-helpers-as-public-api-for-modules.md](../../issues/408-module-open-question-core-helpers-as-public-api-for-modules.md)

## Overview

Resolve open question #408 in the module specs. Core helpers (`shell/**`, `python/**`, `node/**`, `commands/*.json`, `shell/linux/VERSION`, the install root layout, hidden hub verbs) are not public API. A module that uses them is **unsupported**, and default-source modules **must not** use them. A module vendors a copy of what it needs into `vendor/<name>/`. A declared public subset or a separate helper library is explicitly **deferred**. No code changes. Following the #403 precedent, `product-owner` writes the normative spec text, and `guide` adds the matching author guidance to the existing `docs/guides/module.md`.

## Agents involved

- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

- **Spec section:** `### Core helpers` in `docs/agents/specs/module/README.md`, placed under `## Runtime dependencies` right after `### Inter-module calls` and before `### Docker images`. Anchor: `#core-helpers`.
- **Spec alternatives:** `#### Core helper alternatives` under `### Alternatives considered`, right after `#### Inter-module call alternatives`. Anchor: `#core-helper-alternatives`.
- **Guide section:** `### Core helpers` in `docs/guides/module.md`, under `## \`tingle module install\``, right after `### Interpreter version` and before `### Install a module`. Anchor: `#core-helpers`. Like `### Interpreter version`, it opens with "This part is for module authors."
- **Rule wording, used the same way in both documents:**
  - Core helpers are internal to tingle, not public API, and carry no stability promise. tingle may rename, change or remove any of them in any release.
  - A module that uses one is **unsupported**. tingle neither detects nor refuses it, and the module may break on any `tingle update`.
  - Default-source modules **must not** use core helpers. Normal code review enforces this.
  - A module copies what it needs into `vendor/<name>/` (Python under `lib/`, using its own package name so that it never shadows core's), pins any image reference in the copy (`darthjee/tingle:<tag>` or a digest, never `shell/linux/VERSION`), and notes the origin file and the tingle release it was copied from.
  - Still public for modules: the documented `tingle <cmd>` CLI, `tingle resolve <cmd>`, the `run`/`complete` contract, the `module.json`/`commands.json` formats, `~/.tingle/<name>/`, and pinned `darthjee/*:<tag>` images.
