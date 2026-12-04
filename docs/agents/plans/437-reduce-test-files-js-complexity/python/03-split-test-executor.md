# Split test_executor.py

Replace `js_complexity/test_executor.py` (759 lines) with seven modules, one per banner group. Remove its local `fake_git`, `_run`, `no_docker`, `FakeDocker`, `fixture_dir` and `docker`. Every module that used the autouse `fake_git` gets `pytestmark = pytest.mark.usefixtures("fake_git")`. `_run(args)` becomes `run_exit_code(CheckJsComplexity, args)`.

| Lines today | Target |
| --- | --- |
| help/usage errors, `_merge`, `_selection_options` (47–165) | `test_executor_contract.py` |
| path and image, nothing selected (167–285) | `test_executor_run.py` |
| end to end (286–455), plus `test_print_header` | `test_end_to_end_js.py` |
| Docker failures (455–540) | `test_executor_docker_failures.py` |
| duplication (jscpd) (540–591) | `test_executor_duplication.py` |
| details (escomplex) (591–704) | `test_executor_details.py` |
| gate (704–750) | `test_executor_gate.py` |

Pinned:

- `DETAIL_FUNCTIONS`, `_fn_line` and `_details_out` stay local to `test_executor_details.py`.
- `test_jscpd_warning_comes_before_escomplex` stays in `details`.
- `test_gitignore_is_consulted_by_default` and `test_no_gitignore_does_not_consult_git` take `fake_git` as a parameter to read `["calls"]`.
- `test_docker_not_on_path` keeps mutating `docker.state["which"]`.
- Keep each module's docstring header, noting that HOME is isolated by the conftest.

## Files to Change
- `python/tests/code_check/js_complexity/test_executor.py` — deleted
- `python/tests/code_check/js_complexity/test_executor_contract.py` — new
- `python/tests/code_check/js_complexity/test_executor_run.py` — new
- `python/tests/code_check/js_complexity/test_end_to_end_js.py` — new
- `python/tests/code_check/js_complexity/test_executor_docker_failures.py` — new
- `python/tests/code_check/js_complexity/test_executor_duplication.py` — new
- `python/tests/code_check/js_complexity/test_executor_details.py` — new
- `python/tests/code_check/js_complexity/test_executor_gate.py` — new
