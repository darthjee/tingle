# Shell Plan: Add web version of code_check js_complexity

Main plan: [plan.md](plan.md)

## Shared contracts

See [plan.md](plan.md#shared-contracts). Shell owns the image side: accept `--html` (an argument of the entrypoint; without it the output and behaviour are unchanged and `/report` is never touched), add the `html_report` boolean, and leave `/report/jscpd-report.html` with real paths.

## Implementation Steps

### Step 1 — Add --html mode to the tingle_js_complexity image

In `docker/js_complexity/entrypoint.js` read `--html` from `process.argv` (today arguments are ignored; update the header comment: input, output, "Nothing is written outside /tmp" becomes "except /report with --html"). In `lib/jscpd.js` add the `html` reporter next to `json` only in `--html` mode (the report name is `jscpd`, so check the file jscpd 5.4.1 writes) and, after the JSON is read, copy the HTML to `/report/jscpd-report.html`, replacing every staged name with the real path of its input line: `plain/<n>.<ext>` and `sfc/<n>.<ext>.<vext>` map to `files[n-1].path`, the replacement HTML-escaped, matched as whole tokens (so `plain/1.ts` never matches inside `plain/11.ts`). Set `html_report` in the result: `true` when the file was written; `false` otherwise (no staged file, jscpd failed or wrote no HTML, rewrite failed) — a failed rewrite deletes the file and adds one path-less `{tool: "jscpd", message}` warning; it is never fatal. If `/report` is missing or not writable in `--html` mode, treat it like a jscpd failure (`html_report: false`, warning). The container still runs as the caller's user and group id, so the host-created folder is writable. Update `docker/js_complexity/DOCKERHUB_DESCRIPTION.md` (new `--html` argument, `/report` mount, `html_report` key) and the Dockerfile comments if they list the mounts; the Dockerfile needs no new dependency.

### Step 2 — Extend the smoke test and release docs

In `scripts/release_image.sh`, extend `smoke_test_js_complexity` to run the fixture a second time with `--html` and a writable `/report` mount (the foreign user id is already used): assert the JSON still parses and equals the run without `--html` apart from `html_report: true`, that `/report/jscpd-report.html` exists, and that it contains no `plain/<n>` or `sfc/<n>` staged name while it does contain the real fixture paths that have clones (the fixture has `.ts`, `.js`, `.vue` and `.svelte` files and clones); also assert the run without `--html` prints no `html_report` key and writes nothing to a mounted `/report`. Update the header notes of the script if they describe the smoke test. Keep ShellCheck clean and the bash 3.2 compatibility.

## Files to Change

- `docker/js_complexity/entrypoint.js` — `--html` argument, `html_report` in the result, header comment.
- `docker/js_complexity/lib/jscpd.js` — html reporter, copy to `/report`, staged-name rewrite.
- `docker/js_complexity/DOCKERHUB_DESCRIPTION.md` — document `--html`, `/report` and `html_report`.
- `scripts/release_image.sh` — smoke test for the `--html` mode and the name rewrite.

## CI Checks

- `scripts/`, `docker/`: `make lint-shell` (CI job `lint-shell`); `scripts/release_image.sh build js_complexity` and `scripts/release_image.sh smoke-test js_complexity` (CI job `build-and-publish-js-complexity-image`)

## Notes

- The jscpd HTML layout is not a stable interface (jscpd is pinned to 5.4.1): the smoke test is what catches a bump that breaks the rewrite.
- Do not change the existing stdout JSON for runs without `--html`.
