# Issue: module: check does not report installed files that other users can write to

## Description
`tingle module check` does not report installed files that other users can write to.

#496 stops new installs from keeping group and other write bits that the installing user's umask does not allow. Modules installed before that change keep their modes until they are reinstalled with `--replace`, and nothing tells the user they are affected.

## Problem
- Modes are not part of the integrity record, so `check` says `<name>: ok` for a module whose files are writable by every user of the machine.
- The only hint is the user guide, which few users will read again after an update.

## Expected behaviour
`tingle module check` tells the user which installed modules have files or folders with unsafe write access, and how to fix it (a reinstall with `--replace`).

## Solution
`tingle module check` also looks at the permissions of what tingle installed, and prints an information line and a remedy for each affected module.

```
foo: ok
  unsafe permissions (info): 12 files or folders writable by other users, e.g. lib/x.sh
  → tingle module install --replace foo
bar: ok
vendor/: writable by every user (info)
  → chmod o-w vendor
```

The exact wording may change during planning. The rules below are decided.

### What counts as unsafe
- Write access for others (`o+w`) is always reported.
- Write access for the group (`g+w`) is reported only when the parent shared folder (`vendor/`, or `commands/vendor/` for a command map) is not group-writable itself.
  - A shared install made under umask `002` has a group-writable `vendor/`, so it is not flagged. Its group can already replace any module.
  - Looking only at `o+w` is not enough: on macOS every local user is normally in the `staff` group, so a `0775` file can be writable by all of them.
  - Comparing with the umask of the user who runs `check` was rejected, because the result would depend on who runs it.

### What is checked
- The recorded files, the folders that contain them (the module folder included), the integrity record and the command map of the module.
- Not the run-time files a module creates, nor folders that hold only such files. Their modes are the module's own choice, and a reinstall would not fix them for good. Extra files are still listed as today.
- `vendor/` and `commands/vendor/` themselves, for `o+w` only. They are reported once per run, after the modules, with a `chmod o-w` remedy, because a reinstall does not change them.
- Symlinks are never followed, and their own modes are ignored.

### Output and exit status
- The finding is information only. `<name>: ok` stays as it is and the exit status does not change, as for extra files and for the findings of `list`. The exit statuses of `check` are documented as stable.
- One summary line per module, with the count and the first path in `LC_ALL=C` order, not one line per file: the remedy is for the whole module, and an old install can have every file affected.
- Paths go through `module_sanitize`.

### Remedy
- Module matching its record: `tingle module install --replace <name>`, without `--force`, which is not needed.
- Drifted module: the same command with `--force`, as the plain `--replace` would be refused.
- Origin `path`: `--path <dir>` instead of the name, as in the current remedies.
- A suggested `chmod` for modules was rejected as the main remedy: a reinstall also removes files that another user may have added.

## Edge cases
- Missing or corrupt record, symlinked module folder: no permission finding. The existing remedy is already a reinstall, which fixes the modes.
- Recorded file that is missing, or replaced by a symlink: reported as drift only.
- Drift and unsafe permissions together: both are shown, with one remedy.
- Reinstall under a permissive umask (`000`, or `002` with a `vendor/` that is not group-writable): the finding stays. The guide says to run the remedy under umask `022`.
- A reinstall deletes the run-time files in the module folder. The guide says so next to the remedy.
- Nothing installed: the output stays `no modules installed`.

## Backward compatibility
- No change to the integrity record format. Modes are read from disk, so modules installed before #496 are covered.
- Existing output lines and exit statuses do not change. Only new lines are added.

## Performance and security
- `check` stays read-only and lock-free, with no network access. It reads file metadata only, in one pass per module and not one process per file.
- It must work with Bash 3.2 and with both BSD and GNU tools, so `find -perm -0002` and `-perm -0020` rather than `stat`.
- This is a hint, not a security boundary. `ok` does not prove that nobody else could have changed the module before: a user with write access could have edited the record as well.

## Testing
Shell tests with the existing module fixtures, in both the default and the Bash 3.2 images:
- `o+w` on a recorded file, on a folder, on the record and on the command map;
- `g+w` with and without a group-writable `vendor/`;
- an unsafe run-time file is not reported;
- `vendor/` and `commands/vendor/` writable by others, reported once with several modules;
- drift together with unsafe permissions, and origin `path` (remedy text);
- missing or corrupt record, symlinked module folder, control characters in a path;
- exit status 0 for a module with only this finding;
- running the remedy clears the finding.

## Scope
In scope: `tingle module check`, `docs/agents/module.md`, the user guide and the `check` example.

Out of scope:
- `tingle module list` and `show`: `check` is the command that inspects the installed files.
- Fixing the modes automatically, or a notice printed by `tingle update`, which never inspects modules.
- ACLs, file ownership, and folders above `vendor/` and `commands/vendor/`.
- `sources/vendor/` and `sources/cache/`: they are as sensitive, but they are not installed modules.

The dependency on #496 is resolved: it is merged, so a reinstall fixes the modes.
