# Issue: Add web version of code_check rubycritic

## Description

Add `--web` to `tingle code_check rubycritic`: after the usual terminal table, serve RubyCritic's own HTML report at a local URL until `Ctrl+C`. The container writes the report and exits, and tingle serves it.

## Problem

`tingle code_check rubycritic` is batch-only. It selects the `.rb` files on the host, hands the list to the `darthjee/tingle_rubycritic` image on stdin, reads one JSON object on stdout, and prints a single table. Every consumer is a terminal: a human reading ANSI rows, or a CI job reading `--fail-on`. There is no way to look at the same analysis in a browser, where RubyCritic's own HTML report - with the per-module smell lists, Flay duplication blocks and Reek warnings - is actually readable.

The analysis needed for that report already happens. RubyCritic is invoked today with `--format json --no-browser -p /tmp/out`, and can write its HTML report in the same run. What is missing is not analysis, it is delivery: getting the rendered report out of the container, and a predictable way for the user to open it and stop viewing it.

The container is one-shot and isolated by design: `--rm -i --network none`, a read-only source mount, no published port, and an entrypoint that exits as soon as the JSON is printed. The web mode should keep those properties.

## Expected Behavior

- `tingle code_check rubycritic ./app --web` prints the table, serves the report at `http://127.0.0.1:8080/` and blocks until `Ctrl+C`.
- The URL is printed only when the report is ready to be served. If the analysis fails, the command exits `1` and prints no URL.
- After `Ctrl+C` the exit status is `0`, and neither a container nor the temporary folder remains.
- A second invocation on the same port fails with a clear message and exit `1`, before any container is started.
- The browser report covers every analysed file, including files hidden from the table by `--min-level` or `--top`.
- Without `--web`, the output, exit codes and `docker run` arguments are unchanged.
- `--fail-on` with `--web`, and `--port` without `--web`, fail fast with exit `1` and no container.
- No `.rb` files selected: the header and `No Ruby files found for analysis.` print, exit `0`, and no container is started.
- Docker missing, daemon down, image pull failing and an unshared source mount keep their current messages and exit `1`.

## Solution

```
tingle code_check rubycritic <path> --web [--port N] [options]
```

The container stays one-shot. In web mode it also writes RubyCritic's HTML report into a temporary host folder mounted for that purpose, then exits. Tingle prints the usual table and serves the folder on the loopback interface with Python's standard `http.server` until `Ctrl+C`.

### Semantics

1. `--web` is a mode switch on the existing subcommand, not a new subcommand. File selection, thresholds, `.rb` filtering, symlink rules, config section (`rubycritic`) and image resolution are unchanged.
2. `--web` is off by default. Without it the command's behaviour, output, exit codes and `docker run` arguments stay exactly what they are today.
3. `--web` is the only spelling; there is no `--live` alias. It is a command-line option only, with no config key.
4. `--port N` sets the port. Default `8080`. It is valid only together with `--web`; without it, it is a usage error.
5. The server binds `127.0.0.1` only. The report is never reachable from another machine.
6. RubyCritic runs **once** per invocation, producing both the JSON (terminal table) and the HTML (browser report). There is no re-analysis on request and no file watching.
7. The terminal prints the usual header, table, `Summary:` and `Score:` lines, then one extra line: `Web: http://127.0.0.1:<port>/`.
8. The command then blocks in the foreground until interrupted. `Ctrl+C` (SIGINT) stops the server, deletes the temporary folder and exits `0`.
9. `--fail-on` on the command line is rejected together with `--web`, with `Error: --fail-on cannot be used with --web` and exit `1`. A `fail_on` value saved in the config is ignored in web mode, so users who have one can still use `--web` without `--no-config`.
10. `--min-level`, `--top` and `--details` keep their current meaning and apply to the terminal table only. The browser report is RubyCritic's own document and covers every file it analysed.

### Flow in web mode

1. Validate the options, print the header and select the files, as today.
2. Bind `127.0.0.1:<port>`, so a busy port fails before Docker is called.
3. Run the existing Docker preflight and image pull.
4. Create the temporary report folder and run the container once, with the extra mount and argument below.
5. Check the outcome, parse the JSON from stdout and print the table, as today.
6. If `html_report` is `false`, say there is no report to serve and exit `0`. Otherwise check that the HTML report is in the folder, print the `Web:` line and serve until interrupted.
7. On every exit path, including errors and `Ctrl+C` during the analysis, close the server and delete the temporary folder.

### Container contract

- The canonical batch line in `DockerRunner.run_args` is not modified.
- Web mode adds only `-v <tmp>:/report` (writable) and the argument `--html` after the image name. Everything else stays, including `--network none`, `--rm`, `--pull never`, `--security-opt no-new-privileges`, `--user <uid>:<gid>` and the read-only `/src` mount. No port is published.
- With `--html`, the entrypoint runs RubyCritic with `--format json --format html` and puts the full HTML report, with its assets, in `/report`.
- stdout keeps its contract: exactly one JSON object followed by `\n`. With `--html` the object gets one extra key, `"html_report"`: `true` once the report has been written, or `false` when no file could be parsed, so RubyCritic did not run and there is no report.
- Older images ignore arguments and never print `html_report`, which is how tingle recognises them.

### Serving

- `/` redirects to `/overview.html`, RubyCritic's entry page (it writes no `index.html`).
- Only files in the report folder are served. Directory listings are disabled.
- Requests whose `Host` header is not `127.0.0.1` or `localhost` (with or without the port) are refused with `403`. This stops a malicious website from reading the report, which includes source code, through DNS rebinding.
- Request logs are not printed.

## Current behaviour (reference)

| Location | Behaviour today |
| --- | --- |
| [python/code_check/rubycritic/executor.py](https://github.com/darthjee/tingle/blob/main/python/code_check/rubycritic/executor.py) | `CheckRubycritic._execute` runs the fixed sequence: `_resolve_target` -> `resolve_image` -> `_print_header` -> `_select` -> `runner.preflight()` -> `runner.ensure_image()` -> `runner.run(root, selection.lines)` -> `runner.check_outcome` -> `_parse_output` -> `_check_methods` -> `Reporter.report` -> `_gate_failed`. The container is used once and its output parsed; nothing survives it. |
| [python/code_check/docker_check/docker_runner.py](https://github.com/darthjee/tingle/blob/main/python/code_check/docker_check/docker_runner.py) | `DockerRunner.run_args` returns the one-shot line: `docker run --rm -i --pull never --network none --security-opt no-new-privileges --user <uid>:<gid> -v <root>:/src:ro -w /src <image>`. `run` calls subprocess.run with `capture_output=True` and the selected lines on stdin, so the call blocks until the container exits. There is no port publish and no detached path. |
| [python/code_check/docker_check/executor.py](https://github.com/darthjee/tingle/blob/main/python/code_check/docker_check/executor.py) | `DockerCheck.run` owns the shared flow: parse (argparse exit 2 remapped to 1), config load/merge, `_validate`, `_execute`, and the single place where `DockerCheckError` becomes `Error: <message>` with exit 1. `_fail` prints to stderr and calls `sys.exit(1)`. |
| [python/code_check/rubycritic/flags.py](https://github.com/darthjee/tingle/blob/main/python/code_check/rubycritic/flags.py) | `FLAGS` has `path`, `--warn`, `--error`, `--critical`, `--top`, `--min-level`, `--fail-on`, `--details`, `--image` and the five selection flags. No flag selects an output mode and there is no port flag. |
| [python/code_check/rubycritic/constants.py](https://github.com/darthjee/tingle/blob/main/python/code_check/rubycritic/constants.py) | `IMAGE_REPO` is `darthjee/tingle_rubycritic`; `VERSION_FILE`, `DOCKER_INFO_TIMEOUT` and `MOUNT_ERROR_MARKERS` are re-exported from `docker_check`. No port, host or serve-related constant exists. |
| [docs/agents/tingle-rubycritic-image.md](https://github.com/darthjee/tingle/blob/main/docs/agents/tingle-rubycritic-image.md) | The image contract is stdin = one path per line, stdout = exactly one JSON object then `\n`, everything else on stderr. The entrypoint takes no arguments (`ENTRYPOINT ["ruby", "/opt/tingle_rubycritic/entrypoint.rb"]`, no `CMD`), and the canonical line is pinned in the doc, including `--network none`. |
| [docs/guides/code_check/rubycritic.md](https://github.com/darthjee/tingle/blob/main/docs/guides/code_check/rubycritic.md) | The user guide documents a completed analysis as a printed report and exit `0`, or exit `2` for `--fail-on`. `--min-level` and `--top` are documented as display-only, and `--fail-on` counts every analysed file including hidden rows. |

## Verified

Checked with the published `darthjee/tingle_rubycritic:1.0.0` image (RubyCritic `5.0.0`) on Docker Desktop for macOS, calling RubyCritic directly:

- `--format json --format html` in one run writes `report.json` and the HTML pages, with `overview.html` as the entry page.
- The run works with `--network none`, `--user <uid>:<gid>`, a read-only `/src` and the report folder as a writable mount, including the macOS default temporary folder.
- `python3 -m http.server` served the overview page and every local page and asset it links to. The pages use relative links and load nothing from the internet.

## Scope

In scope:

- `--web`: serve RubyCritic's own HTML report on the loopback interface, in the foreground, until `Ctrl+C`.
- `--port N`, default `8080`.
- The usual terminal table, printed from the same single analysis.

Out of scope:

- A `--live` alias, and `web` or `port` config keys.
- Opening the browser automatically.
- Detached mode, `--stop`, `--host`, file watching and re-analysis on request.
- Exporting the HTML report to a chosen host folder (a possible follow-up, `--output DIR`).
- `--web` for `js_complexity` and `php_complexity`, whose tools have no ready-made HTML report here.

## Alternatives considered

| Alternative | Why not |
| --- | --- |
| The container stays up and serves the report | Needs a published port, so `--network none` is lost. Also needs a custom Ruby server in the image (`webrick` is not available there), a readiness marker, streamed container output and signal handling to stop the container. The user sees the same result. |
| Export the HTML to a folder and let the user open it | Simplest, but gives no URL. It remains a small follow-up on top of this design. |
| A new subcommand | Would duplicate selection, thresholds, config and image resolution, which both modes share. |

## Design decisions

| Decision | Choice | Rationale |
| --- | --- | --- |
| Who serves | Tingle, with Python's standard `http.server` | The container stays one-shot and offline, and there is no server to write in the image. |
| Report delivery | Temporary host folder mounted at `/report`, deleted on exit | The source mount stays read-only, and the container can write to that one folder only. |
| Flag name | `--web` only, no `--live` alias | It names the output medium. "Live" suggests reloading on file changes, which this does not do. |
| Port selection | `--port N`, default `8080`, command line only | A stable URL is worth more than avoiding a collision, which gives a clear error. A config key can be added later. |
| Process lifecycle | Foreground, blocking, `Ctrl+C` to stop | Nothing to track and no second command to learn. |
| Exposure | Loopback only | A code report should not be visible on the local network. |
| Where the code lives | `python/code_check/rubycritic/` | The shared `docker_check` module and the other checks are unaffected. It can be extracted later. |
| `fail_on` with `--web` | Rejected on the command line, ignored from the config | A blocking command has no useful moment to return a gate result. An explicit flag deserves an error; a saved default should not block the mode. |

### Edge cases (pinned)

- Port already in use: `Error: port <N> is already in use on 127.0.0.1; pick another with --port`, exit `1`, and no container is created.
- `--port 0`, a negative number, a value above `65535` or a non-integer: usage error, exit `1`.
- `--fail-on` with `--web`: `Error: --fail-on cannot be used with --web`, exit `1`. With `fail_on` only in the config: ignored, and the exit status is never `2`.
- `--port` without `--web`: `Error: --port needs --web`, exit `1`.
- Image too old (no `html_report` key): an error saying `--web` needs a newer `tingle_rubycritic` image, in the style of the existing `--details` message, exit `1`.
- No file can be parsed (`html_report` is `false`): the table prints with its `PARSE` rows, followed by a message that there is no report to serve. No URL is printed, nothing is served, exit `0`, as in batch mode.
- `html_report` is `true` but the folder has no `overview.html`: Docker is not sharing the temporary folder with the host (possible with setups that share only the home folder, such as Colima). The error names the folder and suggests setting `TMPDIR` to a shared one, exit `1`.
- `Ctrl+C` during the analysis: the container is stopped, the temporary folder is deleted, no URL is printed, exit `0`.
- A hard kill (`kill -9`) can leave the temporary folder behind. This is accepted.
- Files that fail to parse keep their `Warning: cannot parse <file>: <message>` lines and `PARSE` rows, and are absent from the browser report, because RubyCritic never receives them.
- The `rubycritic` config section keeps its current schema: `web` and `port` are unknown keys and fail validation as any other unknown key.
- Two runs on different ports are independent; each has its own temporary folder.

## Implementation notes

- `python/code_check/rubycritic/flags.py`: add `--web` (`action="store_true"`) and `--port` (int, `default=None`). `code_check/completion.py` reads `FLAGS`, so it needs no extra mapping.
- `python/code_check/rubycritic/docker_runner.py`: `DockerRunner` already subclasses the shared runner, whose `run` calls `self.run_args(root)`. Extending `run_args` there is enough to add the mount and `--html`; `run` and `check_outcome` are reused.
- `python/code_check/rubycritic/`: a new small module for the report server (bind, serve, redirect, close).
- `python/code_check/rubycritic/executor.py`: `_execute` binds the port, manages the temporary folder and serves after the report. `web` and `port` must reach the options from the CLI without becoming config keys.
- `python/code_check/rubycritic/output_parser.py`: expose the optional `html_report` key.
- `python/code_check/rubycritic/constants.py`: default port, loopback host, container report path and entry page.
- `python/code_check/docker_check/` and `python/code_check/rubycritic/config.py`: no change.
- `docker/rubycritic/entrypoint.rb`: accept `--html`. It currently deletes its report folder before the run, which cannot work on a mount point, so `/report` must be handled differently (for example by copying the finished report into it).
- Docs: `docs/guides/code_check/rubycritic.md` (options, web mode, examples, exit status), `docs/agents/tingle-rubycritic-image.md` (the `--html` argument, the `/report` mount, the `html_report` key) and `docker/rubycritic/DOCKERHUB_DESCRIPTION.md`.

## Delivery

One issue covers both the image and the CLI: they are released together under the same version, and the image change is small. Until a release publishes the new image, `--web` works only with a locally built one (`make rubycritic-image`, then `--image tingle_rubycritic:dev`).

## Testing

- Flags: `--web` defaults to off and `--port` to `None`; `--port` without `--web` and `--fail-on` with `--web` exit `1` with the exact messages.
- Config: `web` and `port` in the `rubycritic` section are rejected as unknown keys; a saved `fail_on` is ignored with `--web` and still gates batch runs.
- Docker runner: the web argument list is the batch list plus the `/report` mount and `--html`, still with `--network none`; the batch list is unchanged.
- Report server: tested over a real loopback socket on a free port: `/` redirects to `/overview.html`, files are served, directory listings and paths outside the folder are refused, a foreign `Host` header gets `403`, and a busy port gives the pinned error.
- Executor: the `Web:` line appears only in web mode; the temporary folder is deleted after success, failure and interrupt; the old-image and unshared-folder errors are raised; when no file can be parsed, nothing is served and the exit status is `0`.
- The `docker_check`, `js_complexity` and `php_complexity` suites stay green without changes.
- Image: `smoke_test_rubycritic` gains a `--html` case with a writable `/report` mount. It checks that stdout is still one JSON object with `html_report` true, and that `overview.html` and its assets exist and belong to the calling user. A run with only `broken.rb` gives `html_report` false.

## Benefits

- RubyCritic's per-file smells, duplication and source views become readable in a browser, with no Ruby on the host.
- The container keeps its isolation: one-shot, offline and with a read-only source mount.
- Batch and CI runs are unaffected.

## Context

- Issue: [darthjee/tingle#505 - Add web version of code_check ruby_critic](https://github.com/darthjee/tingle/issues/505)
- Module: `python/code_check/rubycritic/`, built on `python/code_check/docker_check/`
- Image: `darthjee/tingle_rubycritic`, documented in [docs/agents/tingle-rubycritic-image.md](https://github.com/darthjee/tingle/blob/main/docs/agents/tingle-rubycritic-image.md)
- User guide: [docs/guides/code_check/rubycritic.md](https://github.com/darthjee/tingle/blob/main/docs/guides/code_check/rubycritic.md)
- Architecture: [docs/agents/architecture.md](https://github.com/darthjee/tingle/blob/main/docs/agents/architecture.md)
