# Split the Docker-driven executor tests

- `test_executor_end_to_end.py` (~350): the full-example golden test, docker calls/stdin, single-file mount, default image from VERSION, thresholds, the `--details` family and older-image note, pull of missing image, warning order, jscpd warnings, and the whole Docker-failure block (not on PATH, daemon, pull, mount, container, unparsable output, `_parse_output`). Uses the shared `docker` fixture and the php `fixture_dir`. `test_docker_not_on_path` keeps `docker.state["which"] = None`; `test_end_to_end_pulls_missing_image` keeps reading `subcommands` from `docker.configure(...)`'s return value. Keep `_jscpd_failure`, `_bad_*` helpers local (they are check-specific data, not on the forbidden list).
- `test_executor_gate.py` (~140): `test_fail_on` table, hidden rows, total CCN, parse rows never failing, files without data, `test_details_do_not_change_the_exit_code`.
- `test_executor_selection.py` (~380, rewritten in place): drop the local `EchoDocker`, `docker`, `_touch`, `_run`; request `echo_docker` instead of `docker` (rename the argument in each test and `docker.stdin()` → `echo_docker.stdin()`); keep `no_git_env`, `repo`, `_git` and `needs_git` local with `pytestmark = pytest.mark.usefixtures("no_git_env")`. Replace every `_touch(root, *rels)` with `make_fixture_dir(root, (*rels,), "<?php\n")`: same behaviour (parents created, `<?php\n` written, order kept). `_touch` is on the forbidden list, so it must not stay local; if the call sites get too long, a module constant `PHP = "<?php\n"` is fine.

Delete `test_executor.py` once all its tests are moved.

## Files to Change
- `python/tests/code_check/php_complexity/test_executor_end_to_end.py` — new.
- `python/tests/code_check/php_complexity/test_executor_gate.py` — new.
- `python/tests/code_check/php_complexity/test_executor_selection.py` — rewritten.
- `python/tests/code_check/php_complexity/test_executor.py` — deleted.
