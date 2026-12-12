# Issue: module: minimum tingle version check (min_tingle_version)

## Description
Finish the module compatibility check decided in #376: a module may declare an optional `min_tingle_version` (`X.Y.Z`, a minimum only) in `module.json`.

Most of the behaviour was already delivered by the sub-issues this one depended on (#394, #396, #391, #421, #415):

| Item | State | Where |
|---|---|---|
| Install guard (`install`, `--replace`, `--check`): refusal, invalid value (sanitized, never echoed raw), unknown-version warning | Done | `install/module.sh` (check 2a); `python/tests/shell/test_module_guard_chain.py`, `test_module_install_command.py` |
| Loader never reads `module.json` | Done (unchanged) | — |
| `tingle module list` findings `Requires newer tingle` / `Invalid min_tingle_version`, exit 0 | Done | `shell/module/report.sh`; `test_module_list.py` |
| `tingle module show` prints the declared minimum | Done | `shell/module/show.sh`; `test_module_show.py` |
| Guide documents the error messages, the `list` finding and the `show` field | Done | `docs/guides/module.md` |
| Guide documents the key in the **`module.json` format** section | **Missing** | `docs/guides/module.md` |
| Test: a `--replace` refused **because of the minimum** leaves the old module untouched and the lock released | **Missing** | `python/tests/shell/test_module_replace.py` |
| Test: the loader ignores the key | **Missing** | loader tests under `python/tests/shell/` |

This issue now covers only the three missing items. It must land before the epic's (#364) release. See #376 for the full rationale, edge cases and alternatives.

## Problem
- The `module.json` format section of `docs/guides/module.md` lists `name`, `version`, `description` and `images`, but not `min_tingle_version`. A module author reading the format has no way to learn that the key exists; it only appears in the error table and the `show` output.
- Two cases from #376's Testing strategy have no test: a `--replace` refused because of the minimum, and the loader ignoring the key.

## Expected Behavior
- **Guide:** the `module.json` format section of `docs/guides/module.md` lists `min_tingle_version` as an optional key of the stable module format: a string `X.Y.Z` (a minimum only: no ranges, no prefixes), checked when a module is installed or replaced (including `--check`), reported by `tingle module list` and `tingle module show`, and never read by the loader. The example `module.json` there includes it. The section links to the existing error-table rows instead of repeating them.
- **Test, `--replace`:** a `--replace` whose new source declares a minimum above the installed version is refused with `hello requires tingle >= <min>; this is tingle <installed>. Run 'tingle update' first.`; the old module is untouched and the lock is released (the `refused` fixture in `test_module_replace.py` already asserts both).
- **Test, loader:** a registered module whose `module.json` declares a minimum above `tingle.json`'s version runs normally, and the loader prints nothing extra (`tingle help`, `tingle commands` and the module's command itself).
- Both tests pass in both harness lanes (`make tests`: Debian bash 5 and Alpine bash 3.2).
- No behaviour change: the check's messages, exit codes and placement stay as implemented.

## Solution
- **Out of scope:** any change to the check itself, version ranges or maximums, an override flag.
- **Alternatives:** settled in #376 and not reopened. Closing this issue as done was rejected: #376 explicitly lists the guide text and these tests, and the epic needs the key documented as part of the stable format before release.
- **Edge cases:** all of #376's cases are already tested (equal, lower, higher, `0.10.0` vs `0.9.0`, two-digit components, every invalid shape including control characters, `"unknown"`/missing/corrupt/unreadable `tingle.json`, `--check`). Leading zeros (`1.02.3`) match the pattern and compare as `1.2.3`; acceptable, no change.
- **Backward compatibility, performance and security:** unaffected, documentation and tests only.
