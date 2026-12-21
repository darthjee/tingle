# tingle_rubycritic

The [RubyCritic](https://github.com/whitesmith/rubycritic) image behind the
`tingle code_check rubycritic` command of
[tingle](https://github.com/darthjee/tingle). It runs RubyCritic (Flog, Flay
and Reek) on a list of Ruby files and prints the report as one JSON object,
so tingle can check code complexity without a local Ruby setup.

Supported platforms: `linux/amd64`, `linux/arm64`.

## What it contains

| Component | Version |
|-----------|---------|
| Ruby | `3.3.12` (`ruby:3.3.12-slim`, pinned by digest) |
| RubyCritic | `5.0.0` |

Every gem (Flog, Flay, Reek, parser, ...) is pinned by a committed
`Gemfile.lock`. The image has no git and no compiler, so RubyCritic computes
no churn.

## Contract

- **stdin:** one file path per line, relative to the working directory
  (`/src`). Blank lines are ignored; duplicates are kept once.
- **stdout:** exactly one JSON object: RubyCritic's `report.json` plus a
  top-level `parse_errors` list. Files that can't be parsed (syntax errors,
  invalid UTF-8, missing files) are listed there as `{"path", "message"}`
  and are not analysed, so one broken file doesn't abort the whole run.
  A top-level `methods` list holds Flog's per-method scores as
  `{"path", "name", "line", "score"}`, most complex first.
  With no analysable file, it prints
  `{"metadata":null,"analysed_modules":[],"score":null,"parse_errors":[...],"methods":[]}`.
- **stderr:** RubyCritic's own output and any error message.
- **exit status:** `0` when the JSON was printed (even with parse errors),
  non-zero otherwise.

The image works under any `--user <uid>:<gid>`, with no network and a
read-only `/src`. It only writes under `/tmp` (and under `/report` with
`--html`). The project's own `coverage/` folder (SimpleCov data) is ignored,
so coverage is not reported.

## HTML report (`--html`)

With the `--html` argument, the image also writes RubyCritic's HTML report:

- **mount:** a writable folder at `/report`, writable by the `--user` uid. The
  entry page is `overview.html`, the assets are under `assets/` and every link
  is relative.
- **argument:** `--html`, after the image name. Other arguments are ignored.
- **extra key:** stdout has one more top-level boolean, `html_report`: `true`
  when the report was written to `/report`, `false` when there is no
  analysable file (nothing is written). If the report can't be written, the
  exit status is non-zero and nothing is printed on stdout.

```bash
report_dir="$(mktemp -d)"
find . -name '*.rb' | docker run --rm -i --pull never --network none \
  --security-opt no-new-privileges --user "$(id -u):$(id -g)" \
  -v "$PWD:/src:ro" -w /src -v "$report_dir:/report" \
  darthjee/tingle_rubycritic:<tag> --html
echo "$report_dir/overview.html"
```

## Usage

### Through `tingle code_check rubycritic` (preferred)

Install [tingle](https://github.com/darthjee/tingle) and run:

```bash
tingle code_check rubycritic <path>
```

### Directly with Docker

The canonical run line:

```bash
find . -name '*.rb' | docker run --rm -i --pull never --network none \
  --security-opt no-new-privileges --user "$(id -u):$(id -g)" \
  -v "$PWD:/src:ro" -w /src darthjee/tingle_rubycritic:<tag>
```

## Tags

- Tags are plain semver (for example `1.0.0`): the same string as the
  matching tingle release and `X.Y.Z` git tag. tingle `X.Y.Z` uses
  `darthjee/tingle_rubycritic:X.Y.Z` by default.
- Every tingle release tag publishes this image, as one multi-platform
  manifest. There is no `latest` tag.
- The current tag is pinned in
  [`shell/linux/VERSION`](https://github.com/darthjee/tingle/blob/main/shell/linux/VERSION).

## Links

- [Repository](https://github.com/darthjee/tingle)
- [Dockerfile](https://github.com/darthjee/tingle/blob/main/docker/rubycritic/Dockerfile)
