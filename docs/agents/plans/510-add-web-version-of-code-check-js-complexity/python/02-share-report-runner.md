# Share the report-folder runner logic

Move the web-mode logic of `python/code_check/rubycritic/docker_runner.py` into the shared `python/code_check/docker_check/docker_runner.py` `DockerRunner`: optional `report_dir` argument; `run_args` adding `-v <report_dir>:/report` (writable) and the `--html` argument after the image name, raising the error class when the folder path holds `:`; `run` removing the interrupted container on Ctrl+C (`_remove_report_container`); `check_outcome` naming the report folder (with the `TMPDIR` hint) when Docker could not mount it. The constants `CONTAINER_REPORT_DIR`, `HTML_ARGUMENT`, `MOUNT_ERROR_MARKERS` and `DOCKER_INFO_TIMEOUT` move to `docker_check/constants.py`. Messages keep the tool-specific wording through the existing `command`/`tool` parameters. Rubycritic's `DockerRunner` shrinks to its binding with `report_dir` passed through; no behaviour or message change, and with no `report_dir` the arguments are exactly today's.

## Files to Change
- `python/code_check/docker_check/docker_runner.py` — add the `report_dir` logic.
- `python/code_check/docker_check/constants.py` — add the shared constants.
- `python/code_check/rubycritic/docker_runner.py`, `python/code_check/rubycritic/constants.py` — keep thin bindings/aliases for the moved names.
- `python/tests/code_check/docker_check/` — runner tests for the report mount, the `:` check, the mount-failure message and the container removal, moved from `rubycritic/test_docker_runner.py` (keep a binding test there).
