# Issue: cli: add tingle --version to report the installed core version

## Description
Add a `tingle --version` hub flag that prints the installed tingle version.

## Problem
tingle has no way to report its own version: `tingle --version` makes the hub report "command not found". The installed version lives only in the `version` field of `<root>/tingle.json`, written by the release and updater tooling. The module specs (`docs/agents/specs/module/`) produce messages such as "requires tingle X.Y.Z" (the `min_tingle_version` checks), which assume a user can find out which version they have.

Spun off from #378 (module version visibility), which corrected the false premise that `--version` reports the core version.

## Expected Behavior
- `tingle --version` prints `tingle X.Y.Z` (the installed version from `tingle.json`) on stdout and exits 0.
- When the version is unknown, it prints `tingle unknown` on stdout and also exits 0. The version is unknown in exactly the cases where `module_installed_version` (`install/module.sh`) prints nothing:
  - no `tingle.json` (a git checkout);
  - `tingle.json` is a symlink, unreadable, or corrupt JSON;
  - `version` is missing or not a string;
  - `version` is `"unknown"`, or anything other than a plain `X.Y.Z` (e.g. `1.2.3-rc1`).

  This matches how the module specs (`docs/agents/specs/module/module-install.md`) treat an unknown installed version.
- There is no `git describe` fallback for git checkouts: `min_tingle_version` treats a checkout as unknown, and `--version` must report the same.
- `tingle --version <anything>` prints `Error: --version takes no arguments.` on stderr, prints nothing on stdout, and exits 1. It must not fall through to "command '--version' not found".
- `--version` works even when a core command map is broken or a vendor map is skipped, and prints no loader warnings.
- The general help (`tingle`, `tingle --help`) is unchanged: `test_loader_surface` requires it to match the pre-module output. `--version` is documented in `docs/guides/` instead.

### Out of scope
- A `tingle version` command, and the short flags `-v` / `-V`. A `version` command would mean adding `version` to the names `command_name_is_valid` reserves (`help`, `resolve`, `commands`), which would knock out any module that already defines a `version` command. A flag cannot collide with a command name.
- Module versions (#378).
- Bash completion: `completions/bash/tingle.sh` completes command names only (it does not complete `--help` either) and stays unchanged.

## Solution
### Hub (`bin/tingle`) — `cli` agent
- `--version` is a hub verb, handled alongside `--help` / `resolve` / `commands`. It is matched only when it is the first argument.
- It is checked right after the `jq` check and **before** any command map is loaded.
- The version is read with copies of `module_installed_version` and `module_version_is_plain` from `install/module.sh`. The copies are byte-identical, following the existing pattern for `module_name_is_valid`, so the hub and the `min_tingle_version` checks always agree on the installed version and on when it is unknown.
- Rejected alternatives:
  - having the hub source `install/module.sh`: it is large, and it would couple the hub to the installer code;
  - registering a core command under `commands/*.json`: that gives a command name, not a flag, and it would show up in the command list.
- Compatibility: nothing changes except that `--version` is no longer "command not found". No core command or valid module command can be named `--version` (names must start with `[a-z]`), so no reserved name changes.
- Security: only a value that passes the plain `X.Y.Z` check is ever printed, so control characters or terminal escapes in `tingle.json` never reach the terminal. A symlinked `tingle.json` is refused, as in the module code. The cost is one `jq` call, with no map loading.

### Documentation
- `docs/guides/README.md` (`guide` agent): a short "Checking your version" note covering `tingle --version`, its output, and when the version is unknown. Add a link to it from the `unknown` paragraph of `docs/guides/update.md`.
- `bin/tingle` header comment (`cli`) and `docs/agents/architecture.md` (`product-owner`): add `--version` to the list of hub verbs.

### Tests
New hub tests under `python/tests/shell/` (e.g. `test_hub_version.py`):
- a plain version is printed, exit 0;
- each unknown case (missing file, symlink, corrupt JSON, non-string, `"unknown"`, non-plain) prints `tingle unknown`, exit 0;
- an extra argument is refused: the stderr message, nothing on stdout, exit 1;
- `--version` works with a broken core map and with a skipped vendor map, with nothing on stderr.

Also add the two copied helpers to the byte-identical copy check in `python/tests/shell/test_module_interface.py`.

## Benefits
- Users can answer "which tingle do I have?" when a module reports "requires tingle X.Y.Z", or when they file a bug.
- One version reader is shared by the hub and the module checks, so they never disagree.
