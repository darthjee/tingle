# `tingle_rubycritic` Docker image

This is the implementation view of the image that runs RubyCritic for
`tingle code_check rubycritic`. Tingle sends a list of files on stdin and
reads one JSON object on stdout; in web mode (`--web`, #505) the image also
writes RubyCritic's HTML report into a mounted folder. The `darthjee/tingle`
image (`tingle linux`) is described in [tingle-linux-image.md](tingle-linux-image.md), the
`darthjee/tingle_js_complexity` image in
[tingle-js-complexity-image.md](tingle-js-complexity-image.md) and the
`darthjee/tingle_php_complexity` image in
[tingle-php-complexity-image.md](tingle-php-complexity-image.md); all four
images are released by the same script and the same CircleCI workflow.

- **Image**: `darthjee/tingle_rubycritic` on Docker Hub.
- **Tag strategy**: the published Docker tag is exactly the plain semver git
  tag, the same string as `darthjee/tingle:X.Y.Z` and as the CLI release.
  Pushing git tag `X.Y.Z` publishes `darthjee/tingle_rubycritic:X.Y.Z`.
  **Every release tag publishes the image** (there is no change detection,
  see [Release pipeline](#release-pipeline)), so `tingle_rubycritic:X.Y.Z`
  always exists for CLI `X.Y.Z`. There is no `latest` tag and no build on
  regular commits. A `v`-prefixed tag triggers no release. Each published tag
  is one multi-platform manifest covering `linux/amd64` and `linux/arm64`. No
  per-architecture tags are published.
- **Default tag in the CLI**: the trimmed content of `shell/linux/VERSION`,
  the same file the release reads, so the CLI and the image always agree.
- **Source**: `docker/rubycritic/` (owned by the `shell` agent):

  | Path | Content |
  |------|---------|
  | `Dockerfile` | The two-stage image. |
  | `Gemfile` | `source "https://rubygems.org"` and `gem "rubycritic", "5.0.0"`, nothing else. |
  | `Gemfile.lock` | The resolved lock, committed. |
  | `entrypoint.rb` | The entrypoint wrapper (see [Contract](#contract)). |
  | `coverage_path_patch.rb` | A preload patch that makes RubyCritic honour `--coverage-path` (see [Contract](#contract)). |
  | `fixture/` | The smoke-test fixture (see [Smoke test](#smoke-test)). |
  | `DOCKERHUB_SHORT_DESCRIPTION.txt`, `DOCKERHUB_DESCRIPTION.md` | The Docker Hub description (see [Docker Hub description](#docker-hub-description)). |
  | `.dockerignore` | Excludes `fixture/` and both Docker Hub description files from the build context. |

  The build context is `docker/rubycritic/` itself, not the repo root
  (`docker buildx build -f docker/rubycritic/Dockerfile docker/rubycritic`),
  so every `COPY` source is relative to that folder.
  - A `build` stage installs `build-essential` (`--no-install-recommends`,
    version pinned, `12.12` at the time of writing) and runs
    `bundle install`. The build tools are needed because `prism` compiles a
    native extension.
  - The final stage starts again from `BASE_IMAGE`, copies the installed
    gems (`/usr/local/bundle`) and the Gemfile pair from `build`, and
    installs no apt package. It has no compiler.
  - Both stages set `BUNDLE_GEMFILE=/opt/tingle_rubycritic/Gemfile` and
    `BUNDLE_FROZEN=true`, so `bundle install` fails if the lock does not
    match the Gemfile, and the runtime loads exactly the locked versions.
  - `entrypoint.rb` and `coverage_path_patch.rb` are copied to
    `/opt/tingle_rubycritic/` (`COPY entrypoint.rb coverage_path_patch.rb /opt/tingle_rubycritic/`).
  - `ENTRYPOINT ["ruby", "/opt/tingle_rubycritic/entrypoint.rb"]`, no `CMD`.
    The base image's `LANG=C.UTF-8` is kept, so sources are read as UTF-8.
- **Reproducible pins**: the same Dockerfile builds the same image later.
  - The base is pinned by its multi-platform index digest in a top-level
    `ARG BASE_IMAGE`
    (`ruby:3.3.12-slim@sha256:379ffc9ca20cae2655cb80cac53ee23e1e7d859c03a4cceb7f567d6ce4873cee`,
    Debian trixie), which resolves on `linux/amd64` and `linux/arm64`.
  - Every gem is pinned by `Gemfile.lock`. The lock lists the platforms
    `aarch64-linux` and `x86_64-linux`, and not `ruby`, so the same lock
    installs on both architectures.

  | Component | Version | Pinned by |
  |-----------|---------|-----------|
  | Ruby | `3.3.12` (`ruby:3.3.12-slim`, digest above) | `ARG BASE_IMAGE` |
  | Bundler | `2.5.22` (shipped with the base image) | `BUNDLED WITH` in `Gemfile.lock` |
  | `rubycritic` | `5.0.0` | `Gemfile` (`= 5.0.0`) and `Gemfile.lock` |
  | `flog` | `4.9.4` | `Gemfile.lock` |
  | `flay` | `2.14.4` | `Gemfile.lock` |
  | `reek` | `6.5.0` | `Gemfile.lock` |
  | `parser` | `3.3.12.0` | `Gemfile.lock` |
  | `prism` | `1.9.0` | `Gemfile.lock` |
  | `ruby_parser` | `3.22.0` | `Gemfile.lock` |

## Contract

Tingle (and the smoke test) runs the image with one of two canonical lines.
Batch mode:

```sh
docker run --rm -i --pull never --network none --security-opt no-new-privileges \
  --user <uid>:<gid> -v <root>:/src:ro -w /src <image>
```

Web mode (`--web`) adds one mount before the image and one argument after it:

```sh
docker run --rm -i --pull never --network none --security-opt no-new-privileges \
  --user <uid>:<gid> -v <root>:/src:ro -w /src -v <tmp>:/report <image> --html
```

`<root>` is the resolved path for a directory, or its parent directory for a
single file. `<tmp>` is a temporary folder on the host, created by tingle for
the run. Tingle pulls the image beforehand when it is missing.

- **stdin**: the files to analyse, one path per line, relative to `/src`,
  UTF-8. Blank lines are ignored. Duplicates are kept once, at their first
  position. stdin is the same in both modes.
- **Arguments**: the only argument the entrypoint knows is `--html`; any
  other argument is ignored. With `--html`, it puts the full HTML report in
  `/report` (see [HTML report](#html-report---html)). Without it, stdout has
  no `html_report` key and nothing is written outside `/tmp`.
- **stdout**: exactly one JSON object followed by `\n`: the object read from
  RubyCritic's `/tmp/out/report.json`, with two extra top-level keys:
  - `parse_errors`: each entry is
    `{"path": <the line as received>, "message": <first line of the error>}`,
    in input order.
  - `methods`: Flog's per-method scores for the files passed to RubyCritic
    (the pre-parse survivors). Each entry is
    `{"path": <the line as received>, "name": <Flog's "Class#method" or "Class::method">, "line": <int, first line of the method>, "score": <number, rounded to 2 decimals>}`,
    for example
    `{"path": "complex.rb", "name": "Classifier#classify", "line": 5, "score": 82.06}`.
    Order: `score` descending, then `path`, then `name`. Flog's non-method
    buckets (names ending in `#none`) are left out, and so are methods Flog
    gives no score (a method whose body has no call, like a plain string
    interpolation). Flog keys methods by name, so a method reopened in two
    files is one entry, attributed to the location Flog reports.

  With `--html`, the object has one more top-level key, the boolean
  `html_report` (see [HTML report](#html-report---html)).

  When no path survives the pre-parse (or stdin had no paths), RubyCritic is
  not run and the entrypoint prints
  `{"metadata":null,"analysed_modules":[],"score":null,"parse_errors":[...],"methods":[]}`,
  plus `"html_report":false` with `--html`.
  Nothing else is ever written to stdout.
- **stderr**: everything else. RubyCritic prints its progress lines, the
  "Churn will not be calculated" notice and `Score: NN.NN` on stdout, so the
  entrypoint redirects RubyCritic's stdout and stderr to its own stderr.
- **Exit status**:

  | Status | When |
  |--------|------|
  | `0` | The JSON was printed, including when some or all files are in `parse_errors`. |
  | RubyCritic's status (non-zero) | RubyCritic exited non-zero. Nothing is printed on stdout. |
  | `1` | `report.json` is missing or not valid JSON after a successful RubyCritic run, the HTML report cannot be written (`--html`), or any other entrypoint failure. A one-line reason goes to stderr. Nothing is printed on stdout. |

- **Run**: with at least one surviving path, the entrypoint runs
  `bundle exec rubycritic --format json --no-browser -p /tmp/out --coverage-path /tmp/coverage <paths>`
  in `/src`, under the locked bundle, with the paths as separate arguments in
  input order, and with `RUBYOPT` set to the existing `RUBYOPT` (if any) plus
  `-r/opt/tingle_rubycritic/coverage_path_patch.rb`. RubyCritic is never run
  with zero paths, because it would then analyse `.`. With `--html`, the same
  single run uses `--format json --format html`; the other options do not
  change.
- **Why `--coverage-path` and the preload patch**: RubyCritic reads SimpleCov
  data from `./coverage` by default, that is the analysed project's
  `/src/coverage`. When that folder holds a `.resultset.json`, SimpleCov opens
  `.resultset.json.lock` for writing, which raises `Errno::EROFS` on the
  read-only `/src` and crashes the run (for example with a leftover
  `coverage/.resultset.json.lock`). RubyCritic 5.0.0 parses `--coverage-path`
  but drops it in `RubyCritic::Cli::Options::Argv#to_h`, so the flag alone does
  nothing. `coverage_path_patch.rb` prepends a module to `Argv#to_h` that adds
  `coverage_path` to the config only when `--coverage-path` was given. The
  entrypoint never creates `/tmp/coverage`, so the project's `coverage/` is
  ignored, coverage in the report is always empty, and nothing is written
  under `/src`. The patch can be dropped once RubyCritic forwards
  `coverage_path` upstream.
- **Why the entrypoint pre-parses**: RubyCritic 5.0.0 aborts the whole run
  on the first file with a syntax error (Reek raises
  `Reek::Errors::SyntaxError`, RubyCritic exits 1 and writes no report). So
  the entrypoint first parses every path with the parser Reek uses,
  configured as Reek configures it
  (`Reek::Source::SourceCode.new(source: File.read(path), origin: path).syntax_tree`).
  Any `StandardError` or `ScriptError` (syntax errors, invalid UTF-8,
  unreadable or missing files) puts the path in `parse_errors`, and that path
  is not passed to RubyCritic. A file with a syntax error is therefore not a
  failure.
- **Per-method scores**: after RubyCritic, the entrypoint scores the same
  paths in-process with the Flog API from the locked bundle (`flog` 4.9.4, a
  RubyCritic dependency):
  `Flog.new(all: true, methods: true, quiet: true).flog(*paths)`, then reads
  `totals` (name to score) and `method_locations` (name to
  `"<path>:<first>-<last>"`, split on the last `:`). If Flog raises, the run
  fails with exit 1 like any other entrypoint failure.
- The JSON field paths and meanings used by tingle are pinned in
  [RubyCritic JSON contract](#rubycritic-json-contract).

### HTML report (`--html`)

With `--html`, the entrypoint puts RubyCritic's full HTML report in `/report`.
The entry page is `/report/overview.html` (there is no `index.html`), the
assets are under `/report/assets/`, and every link is relative, so any static
file server can serve the folder.

RubyCritic still generates into `/tmp/out`, and the entrypoint copies the
finished report into `/report` afterwards. It cannot generate straight into
`/report`: the entrypoint deletes the output folder before each run, which
fails on a mount point.

The `html_report` key says what happened:

| Value | Meaning |
|-------|---------|
| `true` | The report was written to `/report`. |
| `false` | No file survived the pre-parse (or stdin was empty), so RubyCritic did not run and there is no report. |
| absent | The image is too old to know `--html` (it ignores arguments). |

`true` is set only after the copy succeeded. If the report cannot be written,
the entrypoint exits non-zero and prints nothing on stdout, as for any other
failure.

## RubyCritic JSON contract

The entrypoint prints RubyCritic's `report.json` plus a `parse_errors` key
and a `methods` key (per-method Flog scores, added by #291; see
[Contract](#contract)). With `--html` it also adds `html_report` (#505). This
trimmed sample of a batch run comes
from a real run of `rubycritic 5.0.0` on the fixture (smell lists cut to one
entry, `simple.rb`, `dup_b.rb` and `constants_only.rb` removed, the
`broken.rb` entry from the entrypoint run):

```json
{
  "metadata": {"rubycritic": {"version": "5.0.0"}},
  "analysed_modules": [
    {
      "name": "Complex",
      "path": "complex.rb",
      "smells": [
        {
          "context": "Complex#run",
          "cost": 0,
          "locations": [{"path": "complex.rb", "line": 2}],
          "message": "has a flog score of 72",
          "score": 72,
          "status": "new",
          "type": "VeryHighComplexity"
        }
      ],
      "churn": 0,
      "committed_at": null,
      "complexity": 72.25,
      "duplication": 0,
      "methods_count": 1,
      "cost": 2.89,
      "rating": "B"
    },
    {
      "name": "DupA",
      "path": "dup_a.rb",
      "smells": [
        {
          "context": "Identical code",
          "cost": 6,
          "locations": [
            {"path": "dup_a.rb", "line": 2},
            {"path": "dup_b.rb", "line": 2}
          ],
          "message": "found in 2 nodes",
          "score": 156,
          "status": "new",
          "type": "DuplicateCode"
        }
      ],
      "churn": 0,
      "committed_at": null,
      "complexity": 15.11,
      "duplication": 39,
      "methods_count": 1,
      "cost": 6.6044,
      "rating": "C"
    },
    {
      "name": "Empty",
      "path": "empty.rb",
      "smells": [],
      "churn": 0,
      "committed_at": null,
      "complexity": 0.0,
      "duplication": 0,
      "methods_count": 0,
      "cost": 0.0,
      "rating": "A"
    }
  ],
  "score": 83.23,
  "parse_errors": [
    {"path": "broken.rb", "message": "unexpected token tSTRING"}
  ],
  "methods": [
    {"path": "complex.rb", "name": "Complex#run", "line": 2, "score": 72.25}
  ]
}
```

### Fields used

`m` is one entry of `analysed_modules`.

| Report item | JSON path | Type | Notes |
|-------------|-----------|------|-------|
| File | `m.path` | str | Mapped back as below. |
| `Complexity` (and the level) | `m.complexity` | number | Flog's total score for the file, rounded to 2 decimals by RubyCritic. `0.0` for a file with no code. |
| `Rating` | `m.rating` | str | One of `A`, `B`, `C`, `D`, `F` (RubyCritic has no `E`). From `m.cost`: ≤2 A, ≤4 B, ≤8 C, ≤16 D, else F. |
| `Smells` | `m.smells` | list | Count of entries whose `type` is **not** `DuplicateCode` (Flay), `HighComplexity` or `VeryHighComplexity` (Flog). That is the Reek smell count. The JSON has no analyser field. |
| `Duplication` | `m.duplication` | number | Flay mass for the file (integer in practice). |
| `PARSE` rows | `parse_errors[].path`, `parse_errors[].message` | list of objects | Added by the entrypoint. |
| `Score:` | `score` (top level) | number or `null` | RubyCritic's overall score, 0–100. `null` when RubyCritic did not run (every file failed to parse). |
| Web mode | `html_report` (top level) | bool, or absent | Added by the entrypoint with `--html` (#505); see [HTML report](#html-report---html). Only web mode acts on the value. |
| `--details` lines | `methods[].path`, `methods[].name`, `methods[].line`, `methods[].score` | list of objects | Added by the entrypoint (#291). One entry per method Flog scored: `path` as sent on stdin, `name` as `Class#method` / `Class::method` (Flog's `#none` buckets excluded), `line` the method's first line (int), `score` rounded to 2 decimals. Sorted by score descending, then `path`, then `name`. `[]` when RubyCritic did not run. |

Fields not used: `name` (derived from the file name, e.g. `Empty`),
`churn` (always `0` without git), `committed_at` (`null`), `methods_count`,
`cost`, `metadata`. Each file appears once in `analysed_modules`, even when it
holds several classes.

### Checks

The output is unparsable (see [Contract](#contract)) when any of these fail; the
`<reason>` names the first failure:

- stdout is one JSON object (`invalid JSON: <error>` /
  `expected a JSON object`);
- `analysed_modules` is present and a list (`unexpected analysed_modules`),
  and each entry has `path` (str),
  `complexity` (number), `rating` (str), `smells` (list) and `duplication`
  (number) (`unexpected analysed_modules entry: <path or index>`);
- `score` is a number or `null` (`unexpected score`); a missing `score`
  counts as `null`;
- `parse_errors` is a list of objects with `path` and `message` strings
  (`unexpected parse_errors`); a missing `parse_errors` counts as an empty
  list;
- `methods`, when present, is a list of objects with `path` (str), `name`
  (str), `line` (int) and `score` (number) (`unexpected methods`). A present
  but malformed `methods` key always fails, whether or not `--details` is
  set. A missing `methods` key is ignored without `--details`; with
  `--details` it is an error (see below);
- `html_report`, when present, is a boolean (`unexpected html_report`). An
  absent key is valid JSON for the parser: it is the normal batch output, and
  in web mode it means the image is too old to know `--html`, so tingle fails
  with exit 1 and asks for a newer image (the message lives in the code, under
  `python/code_check/rubycritic/`).

JSON booleans are not numbers here.

### Path mapping

The entrypoint passes the stdin paths to RubyCritic as
they are, so `m.path` is the sent path, relative to `/src` (RubyCritic only
removes a leading `./`; an absolute path would stay absolute). Tingle:

1. removes a leading `/src/`, then any leading `./`, from `m.path` and
   `parse_errors[].path`;
2. matches the result exactly against the lines it sent;
3. ignores entries that match no sent line, and keeps only the first entry
   for a path given twice;
4. turns each sent line back into its host path (`<root>/<line>`) for the
   report.

`methods[].path` is mapped the same way; entries whose path matches no sent
line (or a `PARSE` file) are ignored.

### Per-method details (`--details [N]`, #291)

`--details` alone means 5,
`--details 0` means all methods, and an absent flag (with no `details` config
key) prints no detail lines. Under each shown level row (never under `PARSE`
rows), the report prints up to N lines, in dim/gray, for that file's methods,
sorted by score descending then name:

```
{'':<16} {score:>10.2f}  {name}  ({display_path}:{line})
```

The score is aligned under the `Complexity` column; `display_path` is the
row's file display path. A file with no methods gets no lines. Method scores
are informative only: levels, `--fail-on`, the summary and the exit codes stay
file-based. If `--details` is set and the output has no `methods` key (an
older image), the run fails with exit 1 (the messages live in the code, under
`python/code_check/rubycritic/`).

## Runtime user and hardening

- **Arbitrary uid**: the image ends with `USER 1000:1000`, but tingle always
  overrides it with `--user <uid>:<gid>` (the host user, for example `501:20`
  on macOS). The image works for any uid without a passwd entry: it writes
  only under `/tmp` (world-writable) and, with `--html`, into the mounted
  `/report`, and the run needs no extra environment (checked with
  `--user 501:20` and the inherited `HOME=/`).
- **Read-only `/src`**: the sources are mounted with `:ro`. RubyCritic writes
  its report to `/tmp/out` (`-p /tmp/out`), never under `/src`, and reads
  coverage from `/tmp/coverage` (never created) instead of the project's
  `coverage/` (see [Contract](#contract)).
- **One writable host path, in web mode only**: `-v <tmp>:/report` is the only
  writable mount. It is a temporary folder that tingle creates for the run,
  and the batch line has no writable host path at all.
- **No network**: both canonical lines use `--network none`; the image needs
  no network at runtime, and web mode publishes no port (the report is served
  from the host, not from the container). `--security-opt no-new-privileges`
  is always set.
- **No git**: neither stage installs git and the base image has none
  (`command -v git` fails). Without git, RubyCritic skips version control:
  it computes no churn, and git's "dubious ownership" error cannot happen
  under a foreign uid. RubyCritic then prints
  `RubyCritic can provide more feedback if you use a Git, Mercurial or Perforce repository. Churn will not be calculated.`
  on its stdout, which the entrypoint sends to stderr.

## Release pipeline

The image is released by `scripts/release_image.sh`, the same script as the
linux image, through an optional image selector:

```sh
scripts/release_image.sh <subcommand> [linux|rubycritic|js_complexity|php_complexity]
```

The `js_complexity` selector and its settings are described in
[tingle-js-complexity-image.md](tingle-js-complexity-image.md#release-pipeline),
and the `php_complexity` selector in
[tingle-php-complexity-image.md](tingle-php-complexity-image.md#release-pipeline).

- The selector defaults to `linux`, so calls without it keep releasing
  `darthjee/tingle`. `setup-builder` ignores it (the buildx builder
  `tingle-builder` is shared). An unknown selector prints the usage line on
  stderr and exits 1.
- Per-image settings:

  | Setting | `linux` | `rubycritic` |
  |---------|---------|--------------|
  | Image name | `darthjee/tingle` | `darthjee/tingle_rubycritic` |
  | Dockerfile | `shell/linux/Dockerfile` | `docker/rubycritic/Dockerfile` |
  | Build context | `.` (repo root) | `docker/rubycritic` |
  | Change detection | `shell/linux/` since the previous tag | none, always runs |
  | Smoke test | `smoke_test_image` | `smoke_test_rubycritic` |
  | Short description | `DOCKERHUB_SHORT_DESCRIPTION.txt` | `docker/rubycritic/DOCKERHUB_SHORT_DESCRIPTION.txt` |
  | Full description | `DOCKERHUB_DESCRIPTION.md` | `docker/rubycritic/DOCKERHUB_DESCRIPTION.md` |

- **Tag**: `$CIRCLE_TAG` in CI, else the trimmed content of
  `shell/linux/VERSION`. In CI, `verify_version_pin` fails the job before
  building if `shell/linux/VERSION` differs from `$CIRCLE_TAG`.
- **No change detection**: for `rubycritic`, `build`, `smoke-test`, `scan`
  and `publish` never skip because of change detection, even when
  `docker/rubycritic/` did not change
  since the previous tag. Skipping would leave `tingle_rubycritic:X.Y.Z`
  missing while CLI `X.Y.Z` defaults to it.
- **Re-push guard** (#409): these subcommands still skip when
  `darthjee/tingle_rubycritic:<tag>` is already published with every
  platform (exit 0), so
  `X.Y.Z` always exists and is never overwritten. A tag missing a platform is
  re-published to repair it, and a registry that cannot be checked fails the
  job. There is no override. Details:
  the **Re-push guard** bullet in [tingle-linux-image.md](tingle-linux-image.md).
- **Platforms**: the `PLATFORMS` env var (default `linux/amd64 linux/arm64`),
  as for the linux image.

### Steps

1. `setup-builder`: unchanged from the linux image (see
   [tingle-linux-image.md](tingle-linux-image.md)).
2. `build`: `verify_version_pin`, then one `docker buildx build --load` per
   platform, tagged `darthjee/tingle_rubycritic:<tag>-<arch>`, with
   `-f docker/rubycritic/Dockerfile docker/rubycritic`. These local tags are
   never pushed.
3. `smoke-test`: `smoke_test_rubycritic`, per platform (see
   [Smoke test](#smoke-test)).
4. `scan`: the pinned Trivy image against each local `<tag>-<arch>` image,
   report-only, as for the linux image.
5. `publish`: `verify_version_pin`, `docker login`, one
   `docker buildx build --push` for all of `$PLATFORMS` tagged
   `darthjee/tingle_rubycritic:<tag>`, then
   `docker buildx imagetools inspect`. The job fails unless the manifest
   lists every platform. The first `publish` creates the Docker Hub
   repository.
6. `update-description`: see [Docker Hub description](#docker-hub-description).

### Smoke test

For each platform, `smoke_test_rubycritic` runs the local `<tag>-<arch>`
image with `--platform <platform>` and the canonical run line
(`--network none`, `-v docker/rubycritic/fixture:/src:ro`,
`--user 501:20`), pipes the fixture list on stdin (one file per line), and
checks the JSON with `python3`. The fixture:

| File | Content | Expected in the output |
|------|---------|------------------------|
| `simple.rb` | A class with one trivial method. | In `analysed_modules`, `complexity` below 5, `rating` `"A"`. |
| `complex.rb` | One method with nested conditionals, loops and a `case`. | In `analysed_modules`, `complexity` above 50. In `methods` as `Classifier#classify`, `score` above 50, int `line`. |
| `dup_a.rb`, `dup_b.rb` | Two classes with the same method body. | Both in `analysed_modules` with `duplication` above 0. |
| `broken.rb` | A method with an unclosed parameter list. | Only in `parse_errors`. |
| `empty.rb` | An empty file. | In `analysed_modules`, `complexity` `0.0`, `methods_count` `0`. |
| `constants_only.rb` | A module with two constants and no method. | In `analysed_modules`, `complexity` `0.0`, `methods_count` `0`. |
| `coverage/.resultset.json` | A small, valid SimpleCov resultset. Not sent on stdin. | Nowhere: no report path starts with `coverage/`. |
| `coverage/.resultset.json.lock` | An empty, leftover SimpleCov lock file. Not sent on stdin. | Nowhere. Without the coverage fix the run crashes with `Errno::EROFS`. |

It asserts that:

- the exit status is 0 and stdout parses as one JSON object;
- the object has no `html_report` key (a run without `--html`);
- `metadata.rubycritic.version` is `"5.0.0"`;
- the set of `analysed_modules[].path` is exactly the six non-broken files;
- `parse_errors[].path` is exactly `["broken.rb"]`;
- no `analysed_modules[].path` or `parse_errors[].path` starts with
  `coverage/` (the leftover lock in `coverage/` neither crashes the read-only
  run nor shows up in the report);
- `score` is a number between 0 and 100;
- the per-file expectations in the table hold;
- `methods` is a list, with no entry for `broken.rb`, `empty.rb` or
  `constants_only.rb` and no name ending in `#none`;
- `command -v git` fails inside the image (with `--entrypoint sh`);
- empty stdin prints the empty object (`metadata` null, empty
  `analysed_modules`, `score` null, empty `parse_errors`, empty `methods`)
  with exit 0.

The `--html` mode is checked by `smoke_test_rubycritic_html`, which
`smoke_test_rubycritic` calls last. It runs the image with a temporary folder
mounted at `/report` and `--html` after the image name. These runs use
`--user "$(id -u):$(id -g)"`, not `501:20`, because files owned by a foreign
uid could not be deleted afterwards on the Linux CI machine. The temporary
folders are deleted on success and on failure. It asserts that:

- the full fixture run exits 0 and stdout is one JSON object with
  `html_report` exactly `true`;
- the folder holds `overview.html`, `complex.html` and a non-empty `assets/`,
  and every file in it belongs to the calling user;
- a second run, with only `broken.rb` on stdin and another empty folder,
  exits 0 with `html_report` exactly `false` and leaves the folder empty.

Any failed check prints `<reason> on <platform>` on stderr and exits 1.

### CircleCI

Two jobs in the `release` workflow, with the same tag filter as the existing
ones (`/^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$/`) and
`branches: ignore: /.*/`:

| Job | Executor | Steps | Requires |
|-----|----------|-------|----------|
| `build-and-publish-rubycritic-image` | `machine: image: ubuntu-2404:current` | `checkout`, then `scripts/release_image.sh <step> rubycritic` for `setup-builder`, `build`, `smoke-test`, `scan`, `publish` | none |
| `update-rubycritic-description` | `machine: true` | `checkout`, `scripts/release_image.sh update-description rubycritic` | `build-and-publish-rubycritic-image` |

- A git tag `X.Y.Z` also triggers the js_complexity jobs
  (`build-and-publish-js-complexity-image`,
  `update-js-complexity-description`; see
  [tingle-js-complexity-image.md](tingle-js-complexity-image.md#circleci))
  and the php_complexity jobs (`build-and-publish-php-complexity-image`,
  `update-php-complexity-description`; see
  [tingle-php-complexity-image.md](tingle-php-complexity-image.md#circleci)).
- `build-and-publish-rubycritic-image` runs in parallel with
  `build-and-publish-linux-image`,
  `build-and-publish-js-complexity-image` and
  `build-and-publish-php-complexity-image`; each runs its own
  `setup-builder`.
- `check-release-zip` (the CLI release zip) only checks that the tag
  builds and requires no image job. The CLI release is built, signed and
  published by the maintainer locally (see
  [tingle-release-zip.md](tingle-release-zip.md)), so publishing it after
  the images is up to the maintainer.
- The existing linux jobs keep calling the script without a selector.
- The `test` workflow is unchanged: no image is built on regular commits.

## Docker Hub description

- `docker/rubycritic/DOCKERHUB_SHORT_DESCRIPTION.txt`: one line, 1 to 100
  characters after trimming.
- `docker/rubycritic/DOCKERHUB_DESCRIPTION.md`: what the image is for, the
  stdin/stdout contract, the canonical run line, the `--html` argument with
  its `/report` mount, the pinned Ruby and RubyCritic versions, the tag
  strategy (same tag as tingle, no `latest`) and a link to the tingle repository. Links must be absolute URLs, because
  Docker Hub cannot resolve paths relative to the repository.
- Both files are excluded from the build context by
  `docker/rubycritic/.dockerignore`.
- `scripts/release_image.sh update-description rubycritic` pushes both in one
  PATCH to `https://hub.docker.com/v2/repositories/darthjee/tingle_rubycritic/`,
  through the `update-rubycritic-description` CircleCI job. It validates the
  files as for the linux image: a missing file, an empty or too-long short
  description, or a failed HTTP call exits 1. It runs after `publish`, so the
  repository exists by then.

## Local build

The root `Makefile` has a `rubycritic-image` target:

```sh
make rubycritic-image
# runs: docker build -t tingle_rubycritic:dev docker/rubycritic
```

It builds `tingle_rubycritic:dev` for the host architecture. Use it for
end-to-end tests before the image is published:

```sh
tingle code_check rubycritic <path> --image tingle_rubycritic:dev
```

To run the release steps locally without emulation, limit the platforms, for
example `PLATFORMS=linux/arm64 scripts/release_image.sh build rubycritic` on
Apple silicon.

## Bumping versions

Nothing bumps the pins automatically. Bumping Ruby or RubyCritic is a
deliberate change:

1. **Ruby**: update `ARG BASE_IMAGE` (tag and multi-platform index digest,
   for example from `docker buildx imagetools inspect ruby:3.3.N-slim`).
   Check that the pinned `build-essential` version still resolves in the new
   base image.
2. **RubyCritic**: update the version in `Gemfile`, then regenerate
   `Gemfile.lock` inside the base image with
   `bundle lock --add-platform x86_64-linux aarch64-linux` and
   `bundle lock --remove-platform ruby`. Update the versions table in this
   doc.
3. Re-run the smoke test on both platforms (`scripts/release_image.sh build
   rubycritic` then `smoke-test rubycritic`). If the JSON shape changed,
   update the [RubyCritic JSON contract](#rubycritic-json-contract), the
   Python parser and the smoke-test checks in the same change.
4. Release as usual: bump with `scripts/bump-version.sh X.Y.Z` and push git
   tag `X.Y.Z`. The rubycritic image is published on every release tag,
   whether or not `docker/rubycritic/` changed.
