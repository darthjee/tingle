# Issue: Add web version of code_check js_complexity

## Description

Add `--web` and `--port` to `tingle code_check js_complexity`, the same way #505 (commit c20d593) did for `code_check rubycritic`: after the table, serve an HTML report on a loopback port until Ctrl+C.

## Problem

RubyCritic already produces an HTML report, so #505 only had to mount a report folder, pass `--html` and add a loopback server (`python/code_check/rubycritic/report_server.py`).

`tingle_js_complexity` is different: it runs three tools (FTA, jscpd, typhonjs-escomplex) and merges them into one JSON object on stdout (`docker/js_complexity/entrypoint.js`). There is no single HTML report to expose:

| Tool | Gives | Native HTML report? |
|---|---|---|
| FTA 3.1.0 | per-file score, cyclomatic complexity, Halstead | No. `fta --format` accepts only `table`, `csv`, `json` (checked in image `darthjee/tingle_js_complexity:1.0.0`). |
| jscpd 5.4.1 | duplication | Yes (`--reporters html`): one self-contained `jscpd-report.html` with inline CSS. |
| typhonjs-escomplex 0.1.0 | per-function metrics | No. |

## Expected Behavior

`tingle code_check js_complexity <path> --web [--port N]` prints the table as today, then serves an HTML report on `http://127.0.0.1:<port>/` (default port 8080) until Ctrl+C. Without `--web` nothing changes.

## Solution

Generate our own HTML report and link it to jscpd's native HTML report for the duplication detail.

- **Page rendered on the host (Python), not in the image.** The OK/WARN/ERROR/CRITICAL labels depend on the user's thresholds (`--warn`/`--error`/`--critical` and the config), which only the host knows. The image keeps returning the merged JSON; Python renders the page from the parsed output with the standard library only (every value HTML-escaped, inline CSS, no external assets, no network).
- **Page content:** every analysed file (the page ignores `--top`, `--min-level` and `--details`, which apply to the table only), sorted by FTA score like the table, with label, FTA score, cyclomatic complexity, lines, duplicated lines and FTA's assessment; each file's per-function data in a collapsible `<details>` block (no JavaScript); a link to the jscpd report.
- **Image:** add jscpd's `html` reporter next to `json`, written into a report folder mounted at `/report` (writable), and a boolean `html_report` key in the JSON (additive, so old CLIs ignore it). The image contract doc, `Dockerfile`/entrypoint comments ("Nothing is written outside /tmp"), the Dockerhub description and `scripts/release_image.sh` need the matching update.
- **Shared code, no behaviour change for rubycritic.** Move the report server (`ReportServer`, `ReportHandler`, host-header check) and the report-folder logic of the Docker runner (mount, `:` check, mount-failure hint, container removal on Ctrl+C) into `code_check.docker_check`, parameterised by error class and entry page. `rubycritic` keeps thin bindings, as it already does for `docker_runner`, so its tests and behaviour stay the same.
- **Flags:** `--web` and `--port` (default 8080), same rules as rubycritic: `--port` needs `--web`; `--fail-on` is rejected with `--web`; a config `fail_on` is ignored in web mode; neither flag has a config key. Add both to the flag definitions (help and shell completion).
- **Flow in web mode:** bind the port before any Docker call; run the container once with the report folder mounted; print the warnings and the table as usual; render the page into the same temporary folder; print `Web: http://127.0.0.1:<port>/`; serve until Ctrl+C; delete the folder. Exit 0 after Ctrl+C, 1 on errors (busy port, image too old, report not reaching the host), never 2.
- **Docs and tests:** `docs/guides/code_check/js_complexity.md`, the architecture and image docs under `docs/agents/`, the examples (if any), and tests mirroring `test_executor_web.py`, `test_report_server.py` and the runner tests from #505, plus tests of the page renderer.

### Scope

In scope: the two flags, the report page, the jscpd link, the shared server and runner code, the image change, docs and tests.

Out of scope:
- config keys for `web`/`port`;
- live reload, re-running from the browser, exporting the report to a chosen folder or file;
- changing the default table output or the exit codes without `--web`;
- the other `code_check` subcommands (`php_complexity` and others): the shared server and runner code makes them easy later, but each gets its own issue.

### Edge cases

- No file selected: exit 0 with the usual "No JavaScript/TypeScript files found for analysis." message, no server started.
- No file could be parsed: print a "No HTML report to serve: no file could be parsed." message, exit 0 (as rubycritic).
- jscpd failed or found no clone: the page says so and has no jscpd link; the run does not fail.
- escomplex failed (whole or for one file): the page shows the "per-function data unavailable" text in place of the functions.
- Image too old (no `html_report` key): error "the output from <image> has no HTML report; --web needs a newer tingle_js_complexity image", exit 1.
- Busy port: fails before any Docker call, with the `--port` hint.
- Docker cannot mount the temporary folder (Docker Desktop file sharing, or a `:` in the path): error suggesting `TMPDIR`.
- Ctrl+C at any point: server closed, container removed, temporary folder deleted, exit 0.
- File names, function names and messages come from the analysed code: every value is HTML-escaped in the page.

### Backward compatibility

- Without `--web` nothing changes: same flags, table and exit codes.
- The container JSON only gains `html_report`; the parser already ignores unknown keys, so an older CLI keeps working with a newer image.
- A newer CLI with an older image works without `--web`, and fails with a clear message under `--web`. The default image tag is pinned to the tingle version, so a release publishes the new image together with the CLI.
- `code_check rubycritic` behaviour, messages and tests stay as they are after the shared-code move.

### Testing strategy

- Python unit tests, mirroring #505: flag validation (`--port` without `--web`, `--fail-on` with `--web`, range of `--port`), the runner arguments (report mount, `:` in the path, mount-failure message, container removal on Ctrl+C), the executor web flow with a fake runner and server (no-files, no-parse, jscpd failure, old image, Ctrl+C, folder cleanup), the report server (loopback only, `/` redirect, no listings, foreign `Host` refused, no logs, busy port) and the page renderer (labels follow the thresholds, escaping, collapsible functions, missing duplication and per-function data).
- The rubycritic tests keep passing unchanged, as the check that the shared-code move does not change its behaviour.
- Image: extend the entrypoint checks on the existing `docker/js_complexity/fixture` to cover the report folder, the jscpd HTML file and the `html_report` key, and confirm the run still works without the mount.
- Manual: run `--web` against the fixture and a real project, open the page and the jscpd link in a browser.

### Security and performance

- The server binds `127.0.0.1` only, refuses foreign `Host` headers (DNS rebinding), lists no directories, serves nothing outside the report folder and logs nothing, as in #505. The jscpd HTML holds code snippets, which is why this matters.
- The page is generated once, from data already in memory; the extra cost is jscpd's HTML reporter and one more writable mount. The container stays sandboxed (no network, source mounted read-only, same user and group id); only the report folder is writable.

### jscpd report names

jscpd runs on the staged copies, so its HTML report lists `plain/4.ts` or `sfc/5.vue.ts` instead of the real paths, and it has no per-file anchors (one self-contained page). Decision: the entrypoint rewrites every staged name in the HTML to its real path (the entrypoint knows the input-line-to-path mapping) before leaving the file in the report folder, and our page links to it once, as a whole.

- It depends on jscpd 5.4.1's HTML layout, which is pinned; a jscpd bump must re-check it.
- A test on the image fixture (which has `.ts`, `.js`, `.vue` and `.svelte` files and clones) must fail when any `plain/<n>` or `sfc/<n>` name is left in the HTML.
- If the rewrite cannot be done (jscpd's HTML not as expected), the image treats it like a jscpd failure: no report, a path-less `jscpd` warning, and our page shows no jscpd link.

## Benefits

- Complexity, duplication and per-function data can be browsed in one page instead of a terminal table.
- The report server and the report-folder handling become shared code, ready for the other `code_check` Docker commands.
