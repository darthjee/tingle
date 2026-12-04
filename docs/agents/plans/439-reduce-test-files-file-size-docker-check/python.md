# Python Plan: Reduce test files: file_size + docker_check

Main plan: [plan.md](plan.md)

## Overview
Split `file_size/test_executor.py` (682 lines), `file_size/test_executor_config.py` (488), `file_size/test_file_collector.py` (430)
and `docker_check/test_executor.py` (428) into modules of at most ~300 lines, grouped by behaviour, never splitting a banner group.
Delete every local helper that `tests/code_check/support/` or `tests/code_check/conftest.py` already provides. Add one shared helper,
`spy_file_collector`, to `support/fakes.py`, plus two non-test helper modules: `file_size/projects.py` and `docker_check/fake_check.py`.

## Context
- #436 and #437 already split `php_complexity` and `js_complexity` this way. Follow their example: `test_executor_<axis>.py` names, a non-test helper module per check (`sample_output.py`), and a per-check `conftest.py`.
- `tests/code_check/conftest.py` has an autouse `_isolate_home` and opt-in `docker`, `echo_docker`, `no_docker`, `fake_git` and `selection_spy` fixtures.
- `support/cli.py`: `run_exit_code(args, executor)`, `cli_options(**overrides)` (`path="x"`, no `ext`). `support/files.py`: `config_path`, `write_config`, `make_fixture_dir(root, names, content)`. `support/fakes.py`: `stub_git_ignore`, `SelectionSpy`.
- `CheckFileSize._merge` reads `cli["ext"]` unconditionally, so `EMPTY_CLI` stays local. `DockerCheck._merge` reads only `path`, its own option keys (via `.get`) and the exclude/gitignore switches, so `cli_options()` can replace docker_check's `_cli`.
- Pytest runs from `python/` with `--cov` (source `code_check`, `common`, `kube`) and `--cov-fail-under=75`. `tests/` is outside the coverage source.

## Steps

- [01 — Baseline and shared FileCollector spy](python/01-baseline-and-collector-spy.md)
- [02 — Split file_size/test_executor.py](python/02-split-file-size-executor.md)
- [03 — Split file_size/test_executor_config.py](python/03-split-file-size-executor-config.md)
- [04 — Split file_size/test_file_collector.py](python/04-split-file-collector.md)
- [05 — Extract the docker_check fake and split docker_check/test_executor.py](python/05-split-docker-check-executor.md)
- [06 — Verify](python/06-verify.md)

## CI Checks
- `python/`: `ruff check .` (CI job: `lint`)
- `python/`: `pytest` (CI job: `tests`)

## Notes
- Move tests verbatim. Change only helper call sites (renamed or shared helpers). Test names and parametrisations stay as they are, so the collected test names stay identical.
- The issue names four target modules for `file_size/test_executor.py`. The tests that check what reaches `FileCollector` (`--ignore`/`--include`/`--exclude`/`--no-gitignore`) add up to about 180 lines on their own, which would push `test_executor_cli.py` past ~300. They therefore get a fifth module, `test_executor_selection.py`, the name the js/php slices use. The issue's ~300-line bar takes precedence over its module list.
- The issue planned `_project(tmp_path, *line_counts)` and `_leveled_project` as shared helpers in `projects.py`. The code shows that each is used by only one new module (levels and report respectively). The `_THRESHOLDS` list is the thing that is shared, between report and levels. So `projects.py` holds `THRESHOLDS`, and each builder stays local to its single consumer. If an implementer finds a builder used by two modules after all, move it into `projects.py` as well.
- `file_size/` must never import from `docker_check/`.
