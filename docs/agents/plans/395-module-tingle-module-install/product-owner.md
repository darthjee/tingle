# Product-owner Plan: module: `tingle module install`

Main plan: [plan.md](plan.md)

## Shared contracts

- The command layout of [plan.md → Command layout](plan.md#command-layout) (`shell/module/main.sh`, `executor.sh` and `completion.sh`, with the flow verbs `run` and `complete`) and the texts in [plan.md → Texts and behaviour the docs describe](plan.md#texts-and-behaviour-the-docs-describe).
- The trust model text comes from `docs/agents/specs/module/README.md` (*Trust model*, *Curation*, *Trust notices*), which is normative.

## Implementation Steps

### Step 1 — Trust model in `architecture.md`

Add a `### Module trust model` section to `docs/agents/architecture.md` (near the `bin/` and `install/` sections that the loader and guard chain issues already extended). It states:

- installing a module means trusting it fully: the hub `exec`s its code as the user, with no sandbox;
- the `path` rule, the symlink refusal, the command-name rule and core-wins precedence keep the layout consistent, and are **not** a security boundary;
- the curation promise, with no assurance vocabulary, and no revocation;
- the trust notices: the `--path` notice on every `install --path` run, on stderr, never a prompt, and the `source add` notice (#400), marked as not yet implemented;
- the origin recorded in the integrity record's `source` field, kept apart from the author-written `module.json` so a module cannot forge it, and shown later by `list`.

Use the README spec's sections as the source, and paraphrase rather than copy, since the specs folder is removed by #398.

### Step 2 — Command layout mention

In `architecture.md`'s `### shell/` section (and in `docs/agents/folder-structure.md` if it lists the `shell/<command>/` folders), add `shell/module/` with its three files and one line each. Say that `main.sh` owns all parsing, that `executor.sh` is a thin call into `install/module.sh`, and that only `install` exists for now.

## Files to Change
- `docs/agents/architecture.md`: a new trust-model section, and `shell/module/` in the shell layout.
- `docs/agents/folder-structure.md`: `shell/module/`, only if the file lists per-command shell folders.

## Notes
- Do not edit `docs/agents/specs/module/`. It is temporary and normative, and #398 removes it.
