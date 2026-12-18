# Plan: module: installed files keep group and other write permission as shipped

Issue: [496-module-installed-files-keep-group-and-other-write-permission-as-shipped.md](../../issues/496-module-installed-files-keep-group-and-other-write-permission-as-shipped.md)

## Overview
The staged copy of a module is made under `umask & 022` of the installing user instead of `umask 0`, so a group or other write bit that the umask does not allow is never created in `vendor/`. Read, execute and owner bits, the snapshot and the integrity hashes do not change. The agent docs and the user guide describe the new rule.

## Agents involved

- [shell](shell.md)
- [product-owner](product-owner.md)
- [guide](guide.md)

## Shared contracts

- **Rule**: an installed file or folder has the shipped `rwx` bits minus `umask & 022` of the installing user. Folders still get `u+w`; setuid, setgid and sticky bits are still stripped. No other bit is added or removed.
- **Examples**: shipped `0777` / `0666` gives `0755` / `0644` under umask `022` and `077`, `0775` / `0664` under `002`, and is unchanged under `000`.
- **Snapshot**: still copied under `umask 0` (its parent folder is private).
- **Map and integrity record**: unchanged, `0666 & ~umask`.
- **Installed modules**: keep their modes until `tingle module install --replace`. Reporting them is #498, not this issue.
- No message, option or exit code changes.
