# Guide Plan: module: open question — enforcing interpreter and dependency versions

Main plan: [plan.md](plan.md)

## Shared contracts

This agent restates, for module authors, the rule listed under [Shared contracts](plan.md#shared-contracts). The guide must not promise any check by tingle.

## Implementation Steps

### Step 1 — Add an "Interpreter version" section for module authors
In `docs/guides/module.md`, add a `### Interpreter version` subsection under `## tingle module install`, right after `### What the module folder holds` (around line 147), since that is where the guide already talks to module authors. It explains:

- tingle runs Python and Node entry points with `python3` and `node` from `PATH`, and never checks their versions, at install, `list` or run time; bundled library versions are entirely the module's business;
- so a module that needs a minimum version checks it itself, first thing in its entry point, before it imports anything from its bundled `lib/` or `node_modules/`;
- on failure it prints a message on stderr that names the module, the interpreter, the version found and the version needed, then exits non-zero;
- a module that needs a specific binary (`python3.11`) names it in its own entry point and checks for it with `command -v`.

Then give two short, copyable snippets.

Python (entry file kept free of f-strings and other new syntax, so that an old `python3` can still parse it):

```python
import sys

if sys.version_info < (3, 10):
    sys.stderr.write(
        "my-module: needs Python 3.10 or newer, found %d.%d\n"
        % sys.version_info[:2]
    )
    sys.exit(1)

sys.path.insert(0, ...)  # then set up lib/ and import as usual
```

Node (plain CommonJS, before any `require` from `node_modules/`):

```js
const [major] = process.versions.node.split('.').map(Number);
if (major < 18) {
  process.stderr.write(
    `my-module: needs Node 18 or newer, found ${process.versions.node}\n`
  );
  process.exit(1);
}
```

Use `my-module` to match the guide's existing example module. Replace the `sys.path.insert(0, ...)` placeholder line with whatever the guide already shows for `lib/` if it shows anything; otherwise use a comment only.

## Files to Change
- `docs/guides/module.md` — new `### Interpreter version` subsection with the rule and the Python and Node snippets.

## Notes
- Documentation only; no CI job covers `docs/guides/`.
- Keep the Node snippet free of syntax newer than the guide's minimum Node (template literals and destructuring are fine on every Node that tingle supports).
- Do not add the subsection to `docs/guides/README.md`'s index: it is part of the existing module guide.
