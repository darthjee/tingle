# Reduce test files: file_size + docker_check

## Problem

Four test modules under `python/tests/code_check/` are past the point where a reader can hold them: `file_size/test_executor.py` at 682 lines, `file_size/test_executor_config.py` at 488, `file_size/test_file_collector.py` at 430 and `docker_check/test_executor.py` at 428. The cause is not the volume of assertions. It is scaffolding rebuilt inside each module (three separate `FileCollector.__init__` spies, a private `fake_git`, private config writers), plus modules that mix unrelated behaviour axes, so someone looking for the gate logic reads filesystem tests first.

This is the `file_size` + `docker_check` slice of the #435 epic. It depends on #436 and #437, both delivered: the shared helpers live in the `python/tests/code_check/support/` package (`cli.py`, `files.py`, `fakes.py`, `docker.py`), and `tests/code_check/conftest.py` exposes opt-in fixtures built on them. The four modules still carry private copies of helpers that package already exports, so splitting them without deleting those copies would multiply the duplication instead of removing it.

## Current behaviour (reference)

Line counts measured with `wc -l` on `main` at `0b5c6e4`.

| Location | Behaviour today |
| --- | --- |
| [file_size/test_executor.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/file_size/test_executor.py) (682) | One flat module: CLI and usage tests, report and table tests, threshold and gate tests, the exclude/ignore/include tests, and `TestRunInGitRepository`. Its only banner is a `# --min-level` marker at line 522. Local helpers: `_project(tmp_path, *line_counts)`, `_make_project`, `_make_excluded_project`, `_leveled_project`, `_spy_excludes`, `_spy_collector_kwargs`. |
| [file_size/test_executor_config.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/file_size/test_executor_config.py) (488) | Eight banners, in order: `single values` (47), `lists` (115), `booleans` (163), `errors` (202), `--no-config` (265), `Config: header line` (288), `leftover check_file_size section is ignored` (317), `_merge` (364). Local helpers: `_config_path`, `_write_config`, `_spy_collector`, `_project(root)`, `EMPTY_CLI`. |
| [file_size/test_file_collector.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/file_size/test_file_collector.py) (430) | One banner only (`outside_symlinks`, line 384). Unbannered groups by test-name prefix: basic collection (lines 14–125), ignore/include/exclude globs (127–240), gitignore (245–340, with a private `fake_git` fixture identical to the shared one), binary check (344–383). |
| [docker_check/test_executor.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/docker_check/test_executor.py) (428) | Drives `DockerCheck` through an in-process fake (`FakeError`, `FLAGS`, `FakeCheck`, `DetailsCheck`, autouse `reset_fake`) — no Docker. The scaffolding takes lines 1–127. Seven banners: `run: help and parse` (128), `run: full flow` (145), `config` (205), `merge` (276), `validate` (335), `resolve_target` (375), `header` (415). Local helpers: `_write_config`, `_run`, `_cli`, `_options`. |
| [support/cli.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/support/cli.py) | `run_exit_code(args, executor)` and `cli_options(**overrides)`. `cli_options` has `path="x"`, includes `min_level` and `details`, and has no `ext` key. |
| [support/files.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/support/files.py) | `config_path`, `write_config`, `make_fixture_dir(root, names, content)` (one content string for every name). |
| [support/fakes.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/support/fakes.py) | `stub_git_ignore` (returns `{"calls", "result"}` state) and `SelectionSpy`. |
| [conftest.py](https://github.com/darthjee/tingle/blob/main/python/tests/code_check/conftest.py) | Autouse `_isolate_home`, plus opt-in `docker`, `echo_docker`, `no_docker`, `fake_git` (wraps `stub_git_ignore`) and `selection_spy`. |
| `js_complexity/`, `php_complexity/` | Precedent from #436/#437: `test_executor_<axis>.py` modules (`config`, `merge`, `errors`, `gate`, `wiring`, …), a non-test helper module per check (`sample_output.py`) and a per-check `conftest.py` for check-bound fixtures. |

Three facts about the production code that constrain the split:

- `file_size/executor.py` never imports `docker_check`; the dependency runs one way only.
- `CheckFileSize._merge` reads `cli[key]` for each of `LIST_KEYS = ("ignore", "include", "ext")`, so any CLI dict handed to it must carry `ext`; the `_merge` tests assert `path == "."`.
- `DockerCheck._merge` reads only `path`, the check's own single/list keys and the boolean switches, so a CLI dict with extra keys (`min_level`, `details`) is harmless to it, and no docker_check test asserts on `path`.

## Proposal

```
python/tests/code_check/
    support/fakes.py                               + spy_file_collector (shared FileCollector.__init__ spy)

python/tests/code_check/file_size/
    projects.py                                    _project(tmp_path, *line_counts), _leveled_project (non-test helper module)
    test_executor_cli.py                           usage, argument errors, exclude/ignore/include wiring into FileCollector
    test_executor_report.py                        rendered report, --top, --min-level display
    test_executor_levels.py                        thresholds, --fail-on gate, _gate_failed, _analyze
    test_executor_git_repository.py                TestRunInGitRepository, intact
    test_executor_config.py                        single values + lists + booleans
    test_executor_config_errors.py                 errors + leftover check_file_size section
    test_executor_config_switches.py               --no-config + Config: header line
    test_executor_merge.py                         _merge (keeps EMPTY_CLI)
    test_file_collector.py                         basic collection + binary check + outside_symlinks
    test_file_collector_filters.py                 ignore / include / exclude globs
    test_file_collector_gitignore.py               gitignore (uses the shared fake_git)

python/tests/code_check/docker_check/
    fake_check.py                                  FakeError, FLAGS, FakeCheck, DetailsCheck (non-test helper module)
    conftest.py                                    reset_fake fixture (opt-in)
    test_executor_run.py                           run: help and parse + run: full flow + header
    test_executor_config.py                        config + merge
    test_executor_validate.py                      validate + resolve_target
```

The old `file_size/test_executor.py` and `docker_check/test_executor.py` are deleted; the other three originals keep their names with reduced content.

### Semantics

1. **`file_size/test_executor.py`** splits by behaviour axis into the four modules above. No test is rewritten.
   - `test_executor_cli.py`: no arguments and `--help` exit 0 with usage, missing path exits 1, invalid options and invalid `--fail-on`/`--min-level` exit 1, the `--exclude`/`--no-default-excludes`/`--no-gitignore` help text, `_parse_excludes`/`_resolve_excludes`, the `--ignore`/`--include` tests, and the tests asserting what `FileCollector` receives.
   - `test_executor_report.py`: `Analyzing:`, the table, `Summary:`, `Total:`, non-TTY output, `--top`, the `--min-level` display rules, the "No files at or above" note, `_select_shown`, and `test_run_min_level_ok_matches_default_output`.
   - `test_executor_levels.py`: `--fail-on` exit 2 cases, gate passing below the level, gate still failing when `--top`/`--min-level` hides the offender, `--fail-on` with no files, `_gate_failed`, `_analyze`.
   - `test_executor_git_repository.py`: `TestRunInGitRepository` intact, with its `skipif(shutil.which("git") is None)` marker and `repo` fixture.
2. **`file_size/test_executor_config.py`** (eight banners) groups into four modules, never splitting a banner: config precedence (`single values`, `lists`, `booleans`), failures and legacy (`errors`, `leftover check_file_size section is ignored`), switches (`--no-config`, `Config: header line`), and `_merge` → `test_executor_merge.py`, matching the js/php naming.
3. **`file_size/test_file_collector.py`** is in scope. Having one banner, it splits by test-name prefix into three modules: basic collection + `binary_check` + `outside_symlinks`; ignore/include/exclude globs; gitignore.
4. **`docker_check/test_executor.py`** groups its seven banners into three modules (one per banner would yield files of 15–70 lines): run path (`run: help and parse`, `run: full flow`, `header`), option resolution (`config`, `merge`), and validation (`validate`, `resolve_target`).
5. **The docker_check fake** moves to `docker_check/fake_check.py` (non-test module, as `sample_output.py` in js/php), since three modules now need it. `reset_fake` moves to a new `docker_check/conftest.py` as an **opt-in** fixture, enabled per module with `pytestmark = pytest.mark.usefixtures("reset_fake")`, matching the opt-in convention stated in the root `conftest.py` docstring. It never reaches `file_size`.
6. **Local scaffolding** is replaced as follows:

| Local helper | Replacement |
| --- | --- |
| `_config_path` (file_size config) | `support/files.py::config_path` |
| `_write_config` (file_size config and docker_check) | `support/files.py::write_config` |
| `_run` (docker_check) | `support/cli.py::run_exit_code(args, FakeCheck)` |
| `_cli` (docker_check) | `support/cli.py::cli_options` — the extra `min_level`/`details` keys are ignored by `DockerCheck._merge`, and no test asserts on `path` |
| `_options` (docker_check `validate`/`header`) | **Stays local** — it is a resolved-options dict (`warn=1, error=2, critical=3, top=0`), not a CLI dict |
| `EMPTY_CLI` (`_merge`) | **Stays local** in `test_executor_merge.py` — needs `ext` and `path == "."`; `cli_options` is not extended |
| `_spy_collector`, `_spy_excludes`, `_spy_collector_kwargs` | One new `support/fakes.py::spy_file_collector(monkeypatch)`, recording `excludes`, `extensions` and every keyword argument — a superset of all three, so existing `seen[...]` assertions hold |
| `_make_project`, `_make_excluded_project` | `support/files.py::make_fixture_dir(root, names, "x\n")` — every file holds `"x\n"`, an exact match |
| `_project(tmp_path, *line_counts)`, `_leveled_project` | Move to `file_size/projects.py`; both are used by more than one new module and write per-file line counts, which `make_fixture_dir` cannot express |
| `_project(root)` (file_size config) | Stays local to its single consumer module (5/50/500-line files, a different shape) |
| `fake_git` fixture in `test_file_collector.py` | Deleted; the shared `conftest.py::fake_git` is byte-for-byte the same behaviour |

7. `file_size` stays Docker-free: no file under `file_size/` imports from `docker_check/`.

### Not split

`tests/code_check/test_executor.py`, `file_size/test_config.py`, `file_size/test_file_analyzer.py`, `file_size/test_reporter.py`, `file_size/test_skip_checks.py`, `file_size/test_git_ignore.py`, `file_size/test_glob_matcher.py`, `docker_check/test_docker_runner.py`, `docker_check/test_image.py`, `docker_check/test_selection.py`. The other over-budget rows of #441 stay with #441.

## Expected

- Every module touched or created by this slice is at most ~300 lines.
- The sorted list of collected test names, with the file path stripped, is identical to the `main` baseline.
- Per-file coverage of the production modules under `code_check/file_size/` and `code_check/docker_check/` is unchanged.
- `ruff check python/` is clean.
- No local copy of a helper that `support/` or `conftest.py` already provides remains in the touched modules.
- `TestRunInGitRepository` still skips, rather than fails, on a machine without git.

## Design decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Split granularity | Group banners into modules of roughly 80–200 lines, never splitting a banner | One module per banner would produce 15–70-line files and scatter the shared fake/helpers across many imports, without helping a reader find anything faster |
| Module naming | `test_executor_<axis>.py`, `test_executor_merge.py` for `_merge` | Matches the js/php precedent from #436/#437 |
| `test_file_collector.py` axis | Test-name prefix (`ignore`/`include`/`exclude`, `gitignore`, the rest) | It has only one banner; the prefixes are already consistent |
| docker_check fake location | `docker_check/fake_check.py`, non-test module | Three modules need it; mirrors `sample_output.py`; not promoted to the root `conftest.py` |
| `reset_fake` | Opt-in fixture in `docker_check/conftest.py` | Scoped to `docker_check` only, so `file_size` stays untouched; opt-in matches the root `conftest.py` convention and avoids patching `FakeCheck` in `test_docker_runner.py` etc. |
| FileCollector spies | One shared `spy_file_collector` in `support/fakes.py` | Three near-identical local spies across two modules; `support/fakes.py` already imports from `file_size` |
| `cli_options` | Reused for docker_check `_cli`; not extended for `file_size` | Extending it would change a helper shared with the php/js/rubycritic slices |
| `_run` → `run_exit_code` | Accepted | `run_exit_code` returns 0 for a non-exiting run where `_run` would fail; every migrated call site asserts the exit code, so a regression still fails the test. Same trade-off taken in #436/#437 |
| `projects.py` vs `conftest.py` fixture | Plain helper module | The builders take arguments (line counts) and are called mid-test; a factory fixture would add indirection for no gain |
| Backward compatibility | None to preserve | Test-only refactor: no production code, CLI or config changes |
| Performance / security | Not applicable | Same tests, same fixtures; no new I/O beyond what moves |

### Edge cases (pinned)

- `TestRunInGitRepository` moves with its `skipif` marker and its `repo` fixture, unchanged.
- `test_run_min_level_ok_matches_default_output` stays in the report module with the tests it compares against.
- Tests that pin "`--top`/`--min-level` never hide a file from the `--fail-on` gate" live in `test_executor_levels.py`, not with the display tests.
- The `errors` group keeps asserting that an invalid config file exits 1 and prints nothing on stdout, including `test_no_args_prints_help_even_with_invalid_config`.
- The legacy section's tests (`test_legacy_only_section_is_not_read`, `test_invalid_legacy_section_is_ignored`, `test_file_size_section_ignores_other_top_level_keys`) assert it is **ignored**; they move together into `test_executor_config_errors.py`.
- docker_check `_write_config` uses `os.environ["HOME"]` and `write_config` uses `Path.home()`; both resolve through `HOME`, which the autouse `_isolate_home` always sets.
- `spy_file_collector` must call the real `FileCollector.__init__` so the run still collects files.
- `make_fixture_dir` replacements must keep `"x\n"` as content so file counts and line counts are unchanged.

## Implementation notes

- Delete each local helper before creating the new modules, so it is not copied into several new files.
- Each module that uses `FakeCheck` sets `pytestmark = pytest.mark.usefixtures("reset_fake")`; forgetting it leaks class state between tests, so verify by running the three docker_check modules in random order (`-p random_order` if available, otherwise each module alone).
- `run_exit_code` only replaces `_run`; tests calling `FakeCheck().run(...)` to inspect captured output stay as they are.
- No change to the root `conftest.py` is needed.
- `python/tests/` is outside the coverage source, so the split cannot change the coverage denominator.

## Testing

Verification, in order:

1. `pytest --collect-only -q python/tests/code_check/file_size python/tests/code_check/docker_check` on the branch and on `main`; compare the two lists with the file path stripped from each node id.
2. Run each new module on its own (`pytest <module>`) to prove none depends on fixtures or state from a sibling module.
3. `pytest python/tests/code_check --cov` and compare per-file coverage of `code_check/file_size/` and `code_check/docker_check/` against `main`.
4. `ruff check python/`.
5. `wc -l` every touched or created module and confirm the ~300-line bar.

## Context

Originated as `darthjee/tingle#439`, labels `Refactor`, `shipit` and `Spawned`, opened by `darthjee` on 2026-12-04, spawned from the #435 epic.

| Sub-issue | Area | Depends on |
| --- | --- | --- |
| #436 | `tests/code_check/support/`, `code_check/conftest.py` fixtures, `php_complexity` | none |
| #437 | `js_complexity` | #436 |
| #438 | `rubycritic` | #436 |
| #439 | `file_size`, `docker_check` | #436 |
| #440 | `tests/kube/support.py`, `kube/conftest.py` `pods_patches`, `kube` | none |

Affected package: `python/`, specifically `tests/code_check/file_size/`, `tests/code_check/docker_check/` and one addition to `tests/code_check/support/fakes.py`. Reference conventions: [docs/agents/architecture.md](https://github.com/darthjee/tingle/blob/main/docs/agents/architecture.md) and [docs/agents/contributing.md](https://github.com/darthjee/tingle/blob/main/docs/agents/contributing.md).
