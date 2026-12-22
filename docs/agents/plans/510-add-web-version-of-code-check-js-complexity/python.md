# Python Plan: Add web version of code_check js_complexity

Main plan: [plan.md](plan.md)

## Shared contracts

See [plan.md](plan.md#shared-contracts): the `--html` argument and `/report` mount, the `html_report` key (`true`/`false`/absent), the report folder layout (`index.html` written by Python, `jscpd-report.html` written by the image), the `--web`/`--port` rules, and the shared `docker_check` API. Python produces the CLI side and consumes the image output.

## Steps

- [01 — Share the report server](python/01-share-report-server.md)
- [02 — Share the report-folder runner logic](python/02-share-report-runner.md)
- [03 — Add --web and --port options](python/03-web-options.md)
- [04 — Parse html_report](python/04-parse-html-report.md)
- [05 — Render the report page](python/05-render-report-page.md)
- [06 — Serve the report in web mode](python/06-serve-web-mode.md)

## CI Checks

- `python/`: `make tests-main` (CI job `tests`); `ruff check .` (CI job `lint`); `make tests-bash32` (CI job `tests-bash32`)

## Notes

- Steps 01 and 02 are behaviour-preserving moves: run the full rubycritic test suite after each and change no rubycritic test expectation.
- The page renderer uses the standard library only and escapes every value taken from the analysed code (paths, function names, messages, assessments).
- `python/tests/shell/` belongs to the `shell` agent; do not edit it.
