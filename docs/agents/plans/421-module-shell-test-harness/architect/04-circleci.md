# CircleCI jobs
- `tests` becomes a `machine` job (`image: ubuntu-2404:current`) that runs from the repo root (`checkout`, no `path`, no `working_directory`):
  - `make tests-main`;
  - the Codacy upload, now with `-r python/coverage.xml` (same command and token handling as today).
- New `tests-bash32` `machine` job (`ubuntu-2404:current`): `checkout`, then `make tests-bash32`. No coverage upload.
- Add `tests-bash32` to the `test` workflow, in parallel with `lint`, `tests` and `setup-builder`.
- `lint` stays on `cimg/python:3.11`, unchanged (`ruff check .` in `python/` already covers `tests/shell/`).
- After the first green run, check on Codacy that coverage is still reported for the Python packages. `coverage.xml`'s `<source>` is now `/app`, but file names stay relative to `python/`.

## Files to Change
- `.circleci/config.yml` — the `tests` job switches to `machine`, plus the new `tests-bash32` job and its workflow entry.
