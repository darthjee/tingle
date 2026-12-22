# Issue: shell: add an automated test suite for shell/ commands

## Description
A shell test suite has since been built (while this issue sat as an idea): `python/tests/shell/` drives `bin/tingle` and the scripts under `shell/`/`install/` through `subprocess`, in two Docker lanes (`make tests-main`: Debian/bash 5/the whole suite; `make tests-bash32`: Alpine/bash 3.2.57/busybox, shell tests only; `make tests` runs both), wired into the `Makefile` and CI (`.circleci/config.yml`), and documented in `docs/agents/architecture.md` ("Test folder location") and `docs/agents/module.md` ("Test harness"). It already covers `tingle module`'s commands in depth and the hub's (`bin/tingle`) flow-verb dispatch and map loading extensively.

What it does **not** cover yet: `shell/install` and `shell/uninstall` — the `tingle install`/`tingle uninstall` commands that wire tingle onto `PATH` and bash completion via a marker block in `~/.bashrc`. No test touches that block-handling logic at all.

## Problem
`shell/install/executor.sh` and `shell/uninstall/executor.sh` edit `~/.bashrc` (append, rewrite-in-place, or strip a `# >>> tingle >>>` / `# <<< tingle <<<` block) with several distinct behaviors — first install, already installed, moved tingle folder, unmatched markers, no `~/.bashrc` at all, uninstall of a never-installed setup — that are currently only checked by hand. That makes regressions in this logic easy to miss, and it is the one remaining gap now that the rest of `shell/` has a test suite and pattern to follow.

## Expected Behavior
- `python/tests/shell/test_install.py` and `python/tests/shell/test_uninstall.py` exist and pass in both `make tests-main` and `make tests-bash32`, and in CI.
- Every behavior documented in `shell/install/executor.sh`'s and `shell/uninstall/executor.sh`'s own header comments (listed under Solution) is covered.
- `tingle linux` test coverage is tracked separately (#508) and stays out of this issue.

## Solution
In scope: `shell/install` and `shell/uninstall` only. Out of scope: `tingle linux` (`shell/linux/`) test coverage — unlike install/uninstall, which only edit files under a fake `$HOME`, `tingle linux`'s executor drives real Docker (`docker run`, host-integration flags for git/ssh/kube/aws, `--isolated`) and needs its own test-design pass (likely mocking `docker` on `PATH`, the way `python/tests/code_check/docker_check/` and the `rubycritic` tests mock Docker calls instead of running them). Spun off as #508.

Add `python/tests/shell/test_install.py` and `python/tests/shell/test_uninstall.py`, reusing the existing harness (`tingle_env`/`run_tingle` fixtures from `python/tests/shell/conftest.py`; `tingle_env.home` is already an isolated fake `$HOME`, so these tests never touch a real developer's `~/.bashrc`). No new runner, Docker wiring, Makefile target or CI job is needed — both lanes already run `python/tests/shell/`.

Test cases, read directly off each executor's own header comment (`shell/install/executor.sh`, `shell/uninstall/executor.sh`):

- `install`, no `~/.bashrc` yet: the file is created, the block appended (preceded by a blank line), stdout `tingle installed. Run 'source ~/.bashrc' or restart your shell to start using it.`
- `install`, block already present and pointing at this tingle folder: `~/.bashrc` is left byte-for-byte untouched, stdout `tingle is already installed in ~/.bashrc`.
- `install`, block present but pointing at another folder (moved/re-cloned tingle): the block is rewritten in place to the new folder, everything outside the markers is preserved, stdout `tingle install updated in ~/.bashrc (now pointing to <folder>)...`.
- `install`, a start marker with no matching end marker: nothing is changed, exits non-zero, stderr asks to fix `~/.bashrc` by hand.
- `uninstall`, no `~/.bashrc` or no block present: exits 0, stdout `tingle is not installed in ~/.bashrc`, no file is created.
- `uninstall`, block present: the block and the single blank line before it are removed, everything else preserved, stdout `tingle uninstalled from ~/.bashrc. ...`.
- `uninstall`, a start marker with no matching end marker: nothing is changed, exits non-zero, same by-hand-fix stderr pattern as install.
- Round-trip: `install` then `uninstall` restores `~/.bashrc` to its exact original content.
- `~/.bashrc` is a symlink: both commands write through the existing file rather than replacing it, so the symlink and its target's permissions survive.
- Flow-verb dispatch (`main.sh run ...` → `executor.sh`) needs no dedicated test: invoking `tingle install`/`tingle uninstall` through `run_tingle` already exercises it end to end, the same as every other command in this suite.

## Benefits
- `shell/install` and `shell/uninstall` get the same safety net the rest of `shell/` already has, closing the one gap left after the shell test suite was built.
