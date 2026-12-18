# Shell Plan: module: install --replace --prune-images is silent for a module that was not installed

Main plan: [plan.md](plan.md)

## Shared contracts

- Case: `tingle module install --replace --prune-images` (with or without `--check`, from `--path` or by name) when, after the recovery step, neither `commands/vendor/<name>.json` nor `vendor/<name>/` exists.
- Exact line, on stderr: `tingle module install: <name> was not installed; no image was removed`
- Printed after every check passed and before the write. A refused install does not print it.
- No Docker command is called, stdout and the exit status do not change, and the plain install goes on.
- Every other message stays as it is (`<name> declares no images; ...` for an old version without images and for orphan halves, and all of `remove`).

## Implementation Steps

### Step 1 — Print the line
In `module_install_main`, at the "`--prune-images`: decide what to remove" block, split the condition: when `MODULE_PRUNE_IMAGES` is set and `MODULE_HAS_MAP` or `MODULE_HAS_FOLDER` is set, keep the current `module_plan_images` call; when it is set and neither half exists, call `module_warn "$MODULE_NAME was not installed; no image was removed"`. `MODULE_PRUNE_REFS` stays empty, so `module_prune_images` removes nothing. Update the comment above the block.

Do not change `module_plan_images`: `remove` shares it.

### Step 2 — Test it
In the `install --replace --prune-images` section of the test file, reuse the `replace_with`, `docker` and `tingle_env` fixtures without calling `install_hello`:

- Fresh install, parametrized over no `images` key and a declared image (`["reg/a:1"]`): exit 0, the module is installed, stdout is the plain install success line only, stderr is the trust notice followed by the exact new line, `docker.calls() == []`.
- The same with `--check`: exit 0, the same stderr, `docker.calls() == []`, and `tree_state` of the root unchanged.

`NOT_INSTALLED` is already a constant in that file (the Docker preflight message), so use another name.
`test_replace_without_old_images_warns` must keep passing unchanged.

## Files to Change
- `install/module.sh` — the new branch and its comment
- `python/tests/shell/test_module_prune_images.py` — the new tests

## CI Checks
- `install/`: `make lint-shell` (CI step: `ShellCheck`)
- `python/`: `ruff check .` from `python/` (CI step: `Lint`)
- `python/tests/shell/`: `make tests-main` and `make tests-bash32` (CI steps: `Tests`, `Tests (bash 3.2)`)

## Notes
- `install/module.sh` must keep working on bash 3.2.
