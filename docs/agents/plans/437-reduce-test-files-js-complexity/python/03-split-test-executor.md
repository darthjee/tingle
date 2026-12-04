# Split test_executor.py

Delete `js_complexity/test_executor.py` (759 lines) and distribute its tests. Drop its local `fake_git`, `_run`, `no_docker`, `FakeDocker`, `fixture_dir` and `docker`; the conftest fixtures replace them. Every target module gets `pytestmark = pytest.mark.usefixtures("fake_git")` and `run = partial(run_exit_code, executor=CheckJsComplexity)`; `_run(args)` becomes `run(args)`.

| Lines today | Target |
| --- | --- |
| help and usage errors (47–100) | `test_executor_errors.py` (new) |
| `_merge`/`_selection_options` tests (100–165) | `test_executor_merge.py` (new) |
| path and image (167–207) | `test_executor_errors.py` |
| nothing selected, gitignore consultation (208–273) | `test_executor_wiring.py` (new) |
| `test_broken_config_file_is_skipped_with_no_config` (274) | `test_executor_config.py` (`--no-config` banner) |
| end to end (286–455, minus scaffolding) | `test_executor_end_to_end.py` (new) |
| Docker failures (455–540) | `test_executor_docker_failures.py` (new) |
| duplication (jscpd) (540–591) | `test_executor_end_to_end.py` |
| details (escomplex) (591–704) | `test_executor_details.py` (new) |
| gate (704–749) | `test_executor_gate.py` (new) |
| `test_print_header` (750) | `test_executor_config.py` (header banner) |

Pinned:

- Keep the banner comments in the targets, in php's order.
- `DETAIL_FUNCTIONS`, `_fn_line` and `_details_out` stay local to `test_executor_details.py`; `_details_out` calls `run`. `test_jscpd_warning_comes_before_escomplex` stays there too.
- `test_gitignore_is_consulted_by_default` and `test_no_gitignore_does_not_consult_git` take `fake_git` as a parameter to read `["calls"]`.
- `test_docker_not_on_path` keeps mutating `docker.state["which"]`.
- Each new module gets a one-line docstring like its php twin.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor.py` — deleted
- `python/tests/code_check/js_complexity/test_executor_errors.py` — new
- `python/tests/code_check/js_complexity/test_executor_merge.py` — new
- `python/tests/code_check/js_complexity/test_executor_wiring.py` — new
- `python/tests/code_check/js_complexity/test_executor_end_to_end.py` — new
- `python/tests/code_check/js_complexity/test_executor_details.py` — new
- `python/tests/code_check/js_complexity/test_executor_docker_failures.py` — new
- `python/tests/code_check/js_complexity/test_executor_gate.py` — new
- `python/tests/code_check/js_complexity/test_executor_config.py` — gains two tests
