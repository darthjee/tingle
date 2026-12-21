# Plan: Add web version of code_check rubycritic

Issue: [505-add-web-version-of-code-check-rubycritic.md](../../issues/505-add-web-version-of-code-check-rubycritic.md)

## Overview

`tingle code_check rubycritic <path> --web [--port N]` prints the usual table, then serves RubyCritic's HTML report on `127.0.0.1` until `Ctrl+C`. The container stays one-shot and offline: it also writes the HTML into a temporary host folder mounted at `/report`, and tingle serves that folder with Python's `http.server`. Batch runs do not change.

## Agents involved

- [shell](shell.md)
- [python](python.md)
- [product-owner](product-owner.md)
- [guide](guide.md)

The four can work in parallel against the contracts below. The end-to-end check at the end of [python.md](python.md) needs both the `shell` and the `python` work.

## Shared contracts

### Container invocation (python calls, shell implements)

Batch, unchanged:

```
docker run --rm -i --pull never --network none --security-opt no-new-privileges \
  --user <uid>:<gid> -v <root>:/src:ro -w /src <image>
```

Web mode adds one mount before the image and one argument after it:

```
docker run --rm -i --pull never --network none --security-opt no-new-privileges \
  --user <uid>:<gid> -v <root>:/src:ro -w /src -v <tmp>:/report <image> --html
```

- stdin is the same in both modes.
- With `--html`, the entrypoint puts the full HTML report in `/report`. The entry page is `/report/overview.html`; assets are under `/report/assets/`, and every link is relative.
- Without `--html`, stdout is byte-for-byte what it is today, with no new key.

### JSON key (shell produces, python consumes)

With `--html`, the stdout object has one extra top-level boolean key, `html_report`:

| Value | Meaning |
|-------|---------|
| `true` | The report was written to `/report`. |
| `false` | No file survived the pre-parse (or stdin was empty), so RubyCritic did not run and there is no report. |
| absent | The image is too old to know `--html` (it ignores arguments). |

If the report cannot be written, the entrypoint exits non-zero and prints nothing on stdout, as for any other failure.

### User-facing surface (python produces, guide documents)

| Item | Value |
|------|-------|
| Flags | `--web` (off by default), `--port N` (default `8080`, `1` to `65535`) |
| Extra output line, after the `Score:` line | `Web: http://127.0.0.1:<port>/` |
| Exit status in web mode | `0` after `Ctrl+C`, when no `.rb` file is selected or when no file can be parsed; `1` on errors; never `2` |
| `--port` without `--web` | `Error: --port needs --web` |
| `--port` out of range | `Error: --port must be an integer between 1 and 65535` |
| `--fail-on` with `--web` | `Error: --fail-on cannot be used with --web` |
| `fail_on` in the config with `--web` | Ignored |
| Busy port | `Error: port <N> is already in use on 127.0.0.1; pick another with --port` |
| Image too old | `Error: the RubyCritic output from <image> has no HTML report; --web needs a newer tingle_rubycritic image` |
| No file can be parsed | `No HTML report to serve: no file could be parsed.` on stdout, exit `0` |
| Report missing on the host | `Error: the HTML report did not reach <tmp>; Docker may not share this folder with the host: set TMPDIR to a shared folder, then retry` |
| Config keys `web`, `port` | Rejected as unknown keys, like any other |
