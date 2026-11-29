# Issue: code_check: remove the deprecated check_file_size alias and config section

## Description
Remove **both** compatibility shims left by #279 (the `tingle check_file_size` CLI alias and the legacy `check_file_size` section of `~/.tingle/code_check/config.json`) in a single change, so that `tingle code_check file_size` and its `file_size` config section are the only names left for the tool.
### In scope
- the `tingle check_file_size` CLI alias: `python/check_file_size/`, its `commands/python.json` entry, its guide and its tests;
- the legacy `check_file_size` section of `~/.tingle/code_check/config.json`: the two-section load, the deprecation warning and the "both sections set" error in `python/code_check/file_size/executor.py`, and their tests;
- every documentation mention of the shims (see Documentation changes), the generalized shim rule in `docs/agents/architecture.md`, and the `check_file_size` entry in the coverage `source` of `python/pyproject.toml`.
### Out of scope
- **`load_sections` API:** `python/code_check/config.py` keeps `load_sections` and `load_section` unchanged, even though `file_size` switches to `load_section` and `load_sections` then has no direct caller outside the module.
- **`dist/`:** the release zips under `dist/` are build artifacts and are not hand-edited.
- the version bump (a separate "Bump version" PR, which must be a minor), a CHANGELOG file or release-notes process, hub test infrastructure, and a generic "renamed command" mechanism in `bin/tingle`.

## Problem
Issue #279 moved `check_file_size` under `tingle code_check` and deliberately left two compatibility shims in place so users could migrate at their own pace: a CLI alias (`tingle check_file_size`) and a legacy config section (`check_file_size` in `~/.tingle/code_check/config.json`). Both shims are now the last traces of the old command name, and they cost code, tests and documentation that no longer earn their place.
Concretely, today:
- `python/check_file_size/main.py` exists only to print `Warning: 'tingle check_file_size' is deprecated; use 'tingle code_check file_size'.` on stderr and forward its arguments to `CheckFileSize`.
- `commands/python.json` still registers the alias, with `short_help` = `Deprecated: use code_check file_size.`
- `python/code_check/file_size/executor.py` keeps `LEGACY_CONFIG_SECTION = "check_file_size"`, a two-section load in `_load_config`, the fallback branch that emits a second deprecation warning, and the "both sections set" `ConfigError`.
- `python/code_check/file_size/config.py` documents the legacy section in its module docstring.
- `docs/guides/check_file_size.md` is a full guide for a command that is meant to disappear, and the `long_help` of `code_check` in `commands/python.json` still explains the legacy section.
- `python/tests/check_file_size/` and the `legacy check_file_size section` block in `python/tests/code_check/file_size/test_executor_config.py` exist only to pin the deprecated behaviour.
The result is a double naming convention: the `code_check` config shape is documented as "one section per subcommand", but `file_size` still accepts a second, older key, and the CLI exposes two names for the same tool.
### Correction to the "the update removes the key" assumption
`tingle update` does not fix user configs. On a web install it replaces only the files a release shipped and explicitly keeps everything else: "Files you added are kept. Anything in the tingle folder that was not shipped by a release is never touched" (docs/guides/update.md). The config lives at `~/.tingle/code_check/config.json` — see `default_path()` in `python/code_check/config.py` — and that directory is not part of a release payload. The config file is therefore a user file: it survives every `tingle update`, and a stale `check_file_size` key keeps sitting in it after this change ships.
That does not block the removal, but it settles the edge case: a leftover key must never stop the command, and it must not silently change behaviour without being documented.

### Current behaviour (reference)
| Location | Behaviour today |
| --- | --- |
| [python/code_check/file_size/executor.py](https://github.com/darthjee/tingle/blob/main/python/code_check/file_size/executor.py) | `CONFIG_SECTION = "file_size"` and `LEGACY_CONFIG_SECTION = "check_file_size"`. `_load_config` calls `load_sections([CONFIG_SECTION, LEGACY_CONFIG_SECTION], path)`, raises `ConfigError` when both are set, warns when only the legacy section is set, and then validates it with `validate`. `_warn` has a single call site: that warning. |
| [python/code_check/config.py](https://github.com/darthjee/tingle/blob/main/python/code_check/config.py) | `load_sections(names, path=None)` reads and parses the file once and returns `{name: section}`; `load_section(name, path=None)` delegates to it. Only the requested names are looked at: any other top-level key is never read or validated. `ConfigError(path, reason)` is raised for an unreadable file, invalid JSON, or a top level / requested section that is not an object. `file_size/executor.py` is its only direct caller (the other subcommands use `load_section`), but it stays as-is: see Scope. |
| [commands/python.json](https://github.com/darthjee/tingle/blob/main/commands/python.json) | Registers the `check_file_size` alias (`path: python/check_file_size/main.py`, deprecated `short_help`/`long_help`), and the `code_check` `long_help` says a legacy `check_file_size` section is still read with a deprecation warning. |
| [python/pyproject.toml](https://github.com/darthjee/tingle/blob/main/python/pyproject.toml) | The coverage `source` list includes `check_file_size`. |

## Expected Behavior
### Invoking the removed `tingle check_file_size` alias
Decision: rely on the hub's existing generic handling; add no tombstone stub and no "renamed command" mechanism.
- After the `check_file_size` entry is removed from `commands/python.json`, `bin/tingle check_file_size ...` falls into `command_not_found`: it prints `Error: command 'check_file_size' not found.` on stderr, followed by the command list (which includes `code_check`), and exits with status 1.
- This is the wanted behaviour for CI callers: a pipeline still running `tingle check_file_size --fail-on ...` now fails loudly on every run instead of silently passing, which forces the migration.
- The removal and its replacement (`tingle code_check file_size`) are communicated through the documentation (README and guides), not through runtime code.
- Rejected alternatives:
  - **Tombstone stub** (a minimal command entry that prints "'check_file_size' was removed; use 'tingle code_check file_size'"): it would keep a trace of the old name in code and in `commands/python.json`, which is exactly what this issue removes.
  - **Generic "renamed command" map in the hub** (e.g. a `renamed_to` field in `commands/*.json`): out of scope here; it would be a separate hub feature if it is ever needed.

### A leftover `check_file_size` key in the config file
Decision: ignore it, and document that it is ignored; add no runtime warning and no error.
- `_load_config` in `python/code_check/file_size/executor.py` reads only the `file_size` section (via `load_section(CONFIG_SECTION, path)`, like the other `code_check` subcommands). `LEGACY_CONFIG_SECTION`, the "both sections set" `ConfigError`, the deprecation warning and the now-unused `_warn` helper are removed.
- A leftover `check_file_size` key is then treated exactly like any other top-level key that `file_size` does not own: `load_sections` only looks at the names it is asked for, so the key is never read or validated, never stops the command, and never produces output. No trace of the legacy name remains in the code.
- Known consequence, which must be documented: options that lived only in the legacy section (thresholds, `exclude`/`ignore`/`include`/`ext`, `fail_on`, `min_level`, ...) stop applying, and `code_check file_size` falls back to its defaults. In particular, a CI gate configured only through a legacy `fail_on` silently stops failing.
- Documentation must state this explicitly: the `file_size` guide (`docs/guides/code_check/file_size.md`) and the release notes / migration text say that a `check_file_size` section is no longer read and must be renamed to `file_size`. This satisfies the constraint from the Problem section: the leftover key never stops the command, and the behaviour change is documented rather than silent.
- Rejected alternatives:
  - **Fail with a `ConfigError`**: contradicts "a leftover key must never stop the command".
  - **Warn on stderr and keep running**: removes the silent-pass risk, but keeps the legacy name (and a test for it) in the code indefinitely, which defeats the purpose of this issue.
  - **Warn now, remove later via a follow-up issue**: adds a second deprecation step for a shim that has already had its deprecation window (see #279).

### Backward compatibility
- **Deprecation window:** both shims (the `tingle check_file_size` alias and the legacy `check_file_size` config section, #282/#287) shipped in **0.5.0** (2026-09-30) and have printed deprecation warnings on stderr through 0.6.0, 0.7.0, 0.8.0 and 0.9.0 (2026-10-18). That window is considered sufficient; no further deprecation step is added.
- **This is a breaking change:** a command disappears and a config key stops being read. Under 0.x semantics, the release that ships it must be a **minor** bump (0.10.0 after 0.9.0), not a patch.
- **No version bump in this issue:** version bumps keep landing in their own "Bump version" PRs (`README.md`, `install/bootstrap.sh`, `shell/linux/VERSION`). This issue only flags that the next bump must be a minor one.
- **Announcing the break:**
  - **Docs:** the README and the guides state that `check_file_size` (alias and config section) was removed after 0.9.0, name the replacements (`tingle code_check file_size` and the `file_size` config section), and state that a leftover `check_file_size` section is now ignored (see the edge case above). Phrase the version as "removed after 0.9.0" (or the actual release number, if known when the PR lands) so the text does not depend on the next version number.
  - **Release note:** the GitHub release body of the release that ships this change must carry, in addition to the usual install line, a breaking-change line such as:
    `Breaking: the deprecated 'tingle check_file_size' alias and the legacy 'check_file_size' config section were removed. Use 'tingle code_check file_size' and rename the config section to 'file_size'; a leftover 'check_file_size' section is now ignored.`
    This is a manual step at release time, outside the implementation PR. The implementation PR description must restate it so whoever cuts the release sees it.
- **Out of scope:** introducing a CHANGELOG file or a release-notes process.

## Solution
### Code changes
- Delete `python/check_file_size/` (`__init__.py`, `main.py`) and remove the `check_file_size` entry from `commands/python.json`.
- In `python/code_check/file_size/executor.py`: drop `LEGACY_CONFIG_SECTION`, make `_load_config` read only the `file_size` section with `load_section(CONFIG_SECTION, path)` (import `load_section` instead of `load_sections`), and remove the "both sections set" `ConfigError`, the deprecation warning and the `_warn` helper (its only call site goes away).
- In `python/pyproject.toml`: remove `check_file_size` from the coverage `source` list.
- `python/code_check/config.py` is not changed (see Out of scope).

### Documentation changes
Every user-facing and agent-facing mention of `check_file_size` is removed or rewritten. The only mentions left are the migration notes below, which describe the removal itself.
- **Delete** `docs/guides/check_file_size.md`.
- **`README.md`:** remove the `check_file_size` row from the commands table.
- **`docs/guides/README.md`:** remove the `check_file_size` entry from the guides index.
- **`docs/guides/code_check.md` — "Migrating from `check_file_size`":** keep the section and its heading, so the `#migrating-from-check_file_size` anchor keeps working, but shrink it to a short note:
  - `tingle check_file_size` and the `check_file_size` config section were removed after 0.9.0 (deprecated since 0.5.0);
  - calling the old name now fails with the hub's `Error: command 'check_file_size' not found.` (exit status `1`), so scripts and CI jobs must call `tingle code_check file_size`, with the existing before/after example;
  - a leftover `check_file_size` key in `~/.tingle/code_check/config.json` is ignored and must be renamed to `file_size`; link to the file_size note below.
  - Drop the deprecation-warning examples and the "both sections set" error.
- **`docs/guides/code_check/file_size.md`:**
  - Intro: replace "that name still works but is deprecated and prints a warning" with "that name was removed after 0.9.0", keeping the link to the Migrating section.
  - Replace the "Legacy `check_file_size` section" subsection with a short note, for example "Leftover `check_file_size` section": a `check_file_size` section is no longer read and nothing is printed about it; any options that lived only there (thresholds, filters, `fail_on`, `min_level`, ...) no longer apply, so a CI gate configured only through that section stops failing; rename the key to `file_size`, keeping its contents, with the JSON example.
  - Remove the remaining legacy mentions: the `Config:` header line condition ("or a legacy `check_file_size` section"), the config-error bullet about the legacy section not being an object, and the "both sections are set" error bullet, plus the corresponding text in "How the config and the command line combine".
- **`commands/python.json`:** remove the `check_file_size` entry; in the `code_check` `long_help`, remove the sentence saying a legacy `check_file_size` section is still read.
- **`python/code_check/file_size/executor.py` docstrings** (module docstring and `_load_config`): remove the legacy-section sentences.
- **`python/code_check/file_size/config.py` module docstring:** remove the legacy-section sentence, and say the file is read by `code_check.config.load_section` instead of `load_sections`.
- **`docs/agents/architecture.md`:**
  - In the completion fallback paragraph, drop the `check_file_size` alias from the example list (keep `install`).
  - Generalize the "When an existing command becomes a subcommand" rule, with no concrete example: the old entry point *may* stay as a temporary, deprecated shim that forwards to the new subcommand and warns on stderr (stdout and exit codes unchanged); any legacy config key may be read the same way; both are removed later in a dedicated issue, after which the old name falls through to the hub's generic "command not found" error and the legacy key is ignored.
- **Examples:** `examples/` has no `check_file_size` content; nothing to change.

### Testing strategy
#### Tests removed
- `python/tests/check_file_size/` (`__init__.py`, `conftest.py`, `test_main.py`): the whole folder, together with `python/check_file_size/`. It only pins the shim (warning text, colouring, forwarding of args, stdout and exit status).
- In `python/tests/code_check/file_size/test_executor_config.py`, the `# --- legacy check_file_size section ---` block: `_deprecation_line`, `test_legacy_section_applies_with_warning`, `test_invalid_legacy_section_warns_then_errors`, `test_legacy_section_not_an_object_names_it`, `test_both_sections_is_an_error` and `test_both_sections_with_no_config_runs_normally`.

#### Tests added or rewritten (leftover key is ignored)
In `test_executor_config.py`, replace the legacy block with a short "leftover check_file_size section is ignored" block that pins the decision from the edge-case section:
- **Legacy-only section is not read:** with `{"check_file_size": {"warn": 10, "fail_on": "warn"}}` only, the run uses the built-in defaults (the `Thresholds:` header shows the default values), prints no `Config:` line, writes nothing to stderr, and exits 0 even though the legacy `fail_on` would have gated (this pins the documented "CI gate silently stops failing" consequence).
- **Invalid legacy section no longer errors:** `{"check_file_size": "not an object"}` and `{"check_file_size": {"warn": "x"}}` run normally (no `ConfigError`, empty stderr, exit 0).
- **Both sections set is no longer an error:** `{"file_size": {"warn": 10}, "check_file_size": {"warn": 99}}` applies only `file_size` (`Thresholds: warn=10 |`, `Config: <path>`), with empty stderr. This can be folded into `test_file_size_section_with_unrelated_key_has_no_warning` by parametrizing the unrelated key over `"other"` and `"check_file_size"`.
- Review the existing tests for leftover legacy cases (e.g. parametrizations or fixtures that mention `check_file_size`) and drop them, so that after this change `grep -rn check_file_size python/` only matches these "ignored" tests.

#### The removed alias
No automated test. Nothing in the suite exercises the hub (`make tests` runs pytest only; no test runs `bin/tingle` or reads `commands/*.json`), and adding hub test infrastructure is out of scope. The PR verifies it by hand instead, with the result recorded in the PR description:
- `bin/tingle check_file_size .` prints `Error: command 'check_file_size' not found.` plus the command list on stderr, and exits 1;
- `bin/tingle --help` no longer lists `check_file_size`;
- shell completion of `tingle <TAB>` no longer offers `check_file_size`.

#### Coverage configuration
- `python/pyproject.toml`: remove `check_file_size` from the coverage `source` list (`["code_check", "common", "kube"]`), so coverage does not look for a package that no longer exists.

#### Final check
- `make tests` passes.
- `grep -rn check_file_size` over the repo matches only the intended leftovers: the migration notes in `docs/guides/code_check.md` and `docs/guides/code_check/file_size.md`, the "ignored" tests above, and this issue's own files.

### Agents involved
- `python`: `python/check_file_size/`, `python/code_check/file_size/`, `python/pyproject.toml` and the Python tests.
- `cli`: the `commands/python.json` entry and the `code_check` `long_help`.
- `guide`: `docs/guides/` (delete `check_file_size.md`, update the index, `code_check.md` and `code_check/file_size.md`).
- `architect`: `README.md` (root file).
- `product-owner`: `docs/agents/architecture.md`.

## Benefits
- One name per tool: the CLI exposes only `tingle code_check file_size`, and the `code_check` config shape really is "one section per subcommand".
- Less code, tests and docs to maintain: the shim package, its test folder, a deprecated guide and the two-section config logic all go away.
- `file_size` loads its config the same way as every other `code_check` subcommand (`load_section`).
- CI callers that still use the old name fail loudly instead of silently passing, and the leftover-key consequence is documented rather than surprising.
