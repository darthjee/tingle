# Plan: Add web version of code_check js_complexity

Issue: [510-add-web-version-of-code-check-js-complexity.md](../../issues/510-add-web-version-of-code-check-js-complexity.md)

## Overview

`tingle code_check js_complexity --web [--port N]` prints the table as today, then serves an HTML report on `http://127.0.0.1:<port>/` until Ctrl+C, the way #505 did for rubycritic. The page is rendered on the host (Python) from the parsed container JSON, so the labels follow the user's thresholds. The image adds jscpd's HTML report (staged names rewritten to real paths) in a mounted `/report` folder, and the page links to it once. The report server and the Docker runner's report-folder handling move into shared `code_check.docker_check` code, with rubycritic behaviour unchanged.

## Agents involved

- [python](python.md)
- [shell](shell.md)
- [cli](cli.md)
- [guide](guide.md)
- [product-owner](product-owner.md)

`examples/` has no `code_check` walkthrough (only `kube` and `module`), so the `examples` agent has no work.

## Shared contracts

**Container input.** The CLI runs the same `docker run` as today; in web mode it adds a writable mount `<report_dir>:/report` and the extra argument `--html` after the image name (the image otherwise ignores arguments, so an old image ignores `--html` and prints no `html_report` key). Files are still sent on stdin, one path per line.

**Container output.** The stdout JSON keeps every current key. When `--html` is given it gains one top-level boolean:

- `"html_report": true` — jscpd's HTML report was written to `/report/jscpd-report.html`, with every staged name (`plain/<n>.<ext>`, `sfc/<n>.<ext>.<vext>`) replaced by the real input path (HTML-escaped), so `files[].path` and the names in the HTML agree;
- `"html_report": false` — `--html` was given but no HTML report exists (no staged file, jscpd failed or wrote no HTML file, or the name rewrite failed). A jscpd failure keeps its existing path-less `jscpd` warning; a failed rewrite adds the same kind of warning (`{"tool": "jscpd", "message": "..."}`) and deletes the file;
- key absent — the image does not support `--html`. The CLI fails under `--web` with: `the output from <image> has no HTML report; --web needs a newer tingle_js_complexity image`.

Without `--html` the output is byte-for-byte what it is today and nothing is written to `/report`.

**Report folder.** Host temporary folder `tingle-js-complexity-*` (prefix `REPORT_DIR_PREFIX`), mounted at `/report` (`Constants.CONTAINER_REPORT_DIR`). The image writes `jscpd-report.html` there; the host writes `index.html` (the entry page, `Constants.ENTRY_PAGE`) next to it, and `index.html` links to `jscpd-report.html` with a relative link only when `html_report` is `true`.

**CLI.** `--web` (flag), `--port N` (integer 1–65535, default 8080, needs `--web`); `--fail-on` with `--web` is an error, a config `fail_on` is ignored in web mode; neither flag has a config key. Exit codes in web mode: 0 after Ctrl+C or when nothing is served, 1 on errors, never 2.

**Shared Python API** (new, in `python/code_check/docker_check/`): `report_server.py` (`ReportServer(port, error_class, entry_page)` and the handler, behaviour of rubycritic's today) and, in `docker_runner.py`, `DockerRunner(..., report_dir=None)` with `run_args`, `run`, `check_outcome` and the mount-failure and container-removal logic of rubycritic's runner; constants `LOOPBACK_HOST`, `CONTAINER_REPORT_DIR`, `HTML_ARGUMENT`, `MOUNT_ERROR_MARKERS`, `DOCKER_INFO_TIMEOUT`, `DEFAULT_PORT` move to `docker_check/constants.py`. `code_check.rubycritic.report_server` and `.docker_runner` stay importable, as thin bindings.

## CI Checks

- `python/`: `make tests-main` (CI job `tests`), `ruff check .` (CI job `lint`), `make tests-bash32` (CI job `tests-bash32`)
- `docker/js_complexity`, `scripts/`: `make lint-shell` (CI job `lint-shell`), `scripts/release_image.sh build js_complexity` then `scripts/release_image.sh smoke-test js_complexity` (CI job `build-and-publish-js-complexity-image`)

## Notes

- Suggested order: shell (image) and python steps 01 to 05 can run in parallel; python step 06 and the guide need the contract above only, not the built image. Final check: build the image locally and run `tingle code_check js_complexity docker/js_complexity/fixture --web --image <local image>`.
- The shared-code move (python steps 01 and 02) must leave the whole existing rubycritic test suite passing unchanged.
- A jscpd upgrade must re-check the name rewrite (the HTML layout is not a stable interface); the shell smoke test fails if any staged name is left in the HTML.
