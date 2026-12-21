# Runner and output parser

- `DockerRunner(image, report_dir=None)`: when `report_dir` is set, `run_args` returns the base list with `-v <report_dir>:/report` inserted before the image and `--html` appended after it. The shared `run` already calls `self.run_args(root)`, so nothing else is needed to run it.
- Docker's `-v` cannot express a path that holds a `:`. Raise a `RubycriticError` for such a temporary folder, in the style of the existing mount message.
- The base `check_outcome` blames the source folder for every mount failure. When a report folder is set and Docker's stderr names it, raise the error for that folder instead and suggest `TMPDIR`; otherwise defer to the base method.
- `output_parser.py`: add `html_report: bool | None = None` to `ParsedOutput`. An absent key gives `None`; a value that is not a boolean raises `OutputFormatError("unexpected html_report")`, like the other checks.

Tests: the exact web argument list, still with `--network none`; the exact batch list, unchanged; both mount-failure messages; `html_report` true, false, absent and malformed.

## Files to Change

- `python/code_check/rubycritic/docker_runner.py` — the report mount, `--html` and the mount error.
- `python/code_check/rubycritic/output_parser.py` — `html_report`.
- `python/tests/code_check/rubycritic/test_docker_runner.py`, `test_output_parser.py` — coverage.
