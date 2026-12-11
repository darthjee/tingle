## Description
Implement `tingle module check [<name>...]`, the explicit integrity check whose command line was decided in #381.

Part of the `tingle module` epic #364. Specs: `docs/agents/specs/module/` (see `README.md#integrity-record`, updated by #381).

## Expected Behavior
- `tingle module check` checks every installed module; `tingle module check <name>...` checks only those.
- For each module, re-hash the files under `vendor/<name>/` and compare them with `vendor/<name>/.tingle-integrity.json`:
  - report changed and missing recorded files;
  - list extra (unrecorded) files separately, as information only (run-time files are not drift); the record itself is never an extra file.
- A missing or corrupt record, or an unknown `format`, is reported as such, with the remedy to reinstall with `--replace`.
- Exit status: 0 when every checked module matches its record; non-zero on drift, a missing/corrupt record, or an unknown/invalid name. Exact codes follow #389.
- Never writes anything, never fetches.
- The same re-hash routine is shared with the drift guard of `install --replace` (see #381).

## Out of scope
- `list` behaviour (`list` never re-hashes).
- Exit code numbering and `--help` text (#389).

Depends on #381 (spec update), #395 (`tingle module install`, which writes the record).

Responsible agent: `shell`, with `cli` for dispatch.

## Enhancement notes

The spec in `docs/agents/specs/module/README.md#tingle-module-check` is the source of truth; the points below fix how this issue applies it.

### Scope boundaries
- In scope: the `check` subcommand in `shell/module/` (dispatch in `main.sh`, an executor, `--help` usage line), its completion, tests in the shell harness (#421), and the user guide / spec docs for `check`.
- Not in scope: `module_rehash` itself (already shipped by #394 in `install/module.sh`; `check` only calls it), orphan findings (stay with `list`, #390), `list` re-hashing, exit code numbering (#389, already fixed: 0 / 1 / usage 2).
- No-argument `check` covers only modules with both a map and a folder. A named orphan folder that has a record is checked. Duplicate names are checked once.
- The remedy is `tingle module install --replace --force <name>` (`--path <dir>` variant for `path` origin), not plain `--replace`: without `--force` the drift guard would refuse it.

### Alternative solutions
- Reuse `module_rehash` from `install/module.sh` (sourced), as the spec says. Rejected: a second hashing routine, `list --check` (mixes `list`'s cheap read with re-hashing), and a `verify` alias.

### Edge cases
- Nothing installed: `no modules installed`, exit 0.
- Unknown name: `<name>: not installed`; invalid name: error on stderr; both exit 1, and the check continues with the other names.
- Symlink or folder at a recorded path: reported as changed, never followed. A symlinked `vendor/<name>`, or a record path that is absolute, empty, holds `..`, or goes through a symlinked folder: corrupt as a whole, nothing outside `vendor/<name>/` is opened.
- File names from the record or tree are sanitized (control characters replaced by `?`) before printing.
- `check` never takes the write lock, so it can briefly see an in-flight install.

### Backward compatibility
- New subcommand; no existing behavior changes. The human output is not a stable interface; only the exit statuses are.

### Testing strategy
- Shell harness (#421), with the cases listed in the spec's "Tests" list: ok, drifted (changed / missing / extra), no record, corrupt record, mixed/duplicate/unknown/invalid names with exit statuses, symlink and unsafe-path cases, batched hashing, nothing installed, and a byte-identical install root afterwards (read-only).

### Performance & security
- One hashing process per batch of up to 500 files (done inside `module_rehash`). Read-only, never fetches, never executes module files. Known limitation: non-UTF-8 file names always show drift.

### Decisions on open points
- **Extras only:** a module with only unrecorded files prints `<name>: ok` followed by indented `extra (info): <file>` lines, and exits 0.
- **Scope includes** the dispatch entry in `shell/module/main.sh`, the `--help` usage line and completion (installed module names not already on the command line).
- **Docs and examples:** this issue also adds the `tingle module check` user guide under `docs/guides/` and an example under `examples/`, rather than leaving them to the cleanup issue #398.
