# `tingle_js_complexity` Docker image

This is the implementation view of the image that runs FTA, jscpd and
typhonjs-escomplex for `tingle code_check js_complexity`. Tingle sends a list of files on stdin and
reads one JSON object on stdout. The `darthjee/tingle` image (`tingle linux`)
is described in [tingle-linux-image.md](tingle-linux-image.md), the
`darthjee/tingle_rubycritic` image in
[tingle-rubycritic-image.md](tingle-rubycritic-image.md) and the
`darthjee/tingle_php_complexity` image in
[tingle-php-complexity-image.md](tingle-php-complexity-image.md). All four
images are released by the same script and the same CircleCI workflow.

The image currently runs FTA (complexity), jscpd (duplication) and
typhonjs-escomplex (per-function complexity, for `--details`). With the
`--html` argument (web mode, `--web`, #510) it also leaves jscpd's HTML report
in a mounted folder (see [HTML report](#html-report---html)). It also
accepts `.vue`, `.svelte` and `.astro` single-file components (their
`<script>` blocks and Astro frontmatter only), which the entrypoint extracts
into a padded virtual module (see
[Single-file components](#single-file-components)). The JSON it prints is
pinned in [Merged JSON](#merged-json).

- **Image**: `darthjee/tingle_js_complexity` on Docker Hub.
- **Tag strategy**: the published Docker tag is exactly the plain semver git
  tag, the same string as `darthjee/tingle:X.Y.Z`,
  `darthjee/tingle_rubycritic:X.Y.Z` and the CLI release. Pushing git tag
  `X.Y.Z` publishes `darthjee/tingle_js_complexity:X.Y.Z`.
  **Every release tag publishes the image** (there is no change detection,
  see [Release pipeline](#release-pipeline)), so `tingle_js_complexity:X.Y.Z`
  always exists for CLI `X.Y.Z`. There is no `latest` tag and no build on
  regular commits. A `v`-prefixed tag triggers no release. Each published tag
  is one multi-platform manifest covering `linux/amd64` and `linux/arm64`. No
  per-architecture tags are published.
- **Default tag in the CLI**: the trimmed content of `shell/linux/VERSION`,
  the same file the release reads, so the CLI and the image always agree.
- **Source**: `docker/js_complexity/` (owned by the `shell` agent):

  | Path | Content |
  |------|---------|
  | `Dockerfile` | The three-stage image (`fta`, `deps`, final). |
  | `package.json` | `"private": true`, the Node engine (`24.21.0`) , `"jscpd": "5.4.1"` and `"typhonjs-escomplex": "0.1.0"` (both exact). |
  | `package-lock.json` | The resolved lock (lockfile v3), committed. jscpd 5.4.1 is a Rust binary shipped as per-platform optional packages; the lock lists both `jscpd-linux-x64-gnu` and `jscpd-linux-arm64-gnu` `5.4.1`. It also pins the typhonjs-escomplex tree (see the versions tables below). |
  | `entrypoint.js` | The entrypoint (see [Contract](#contract)). |
  | `lib/` | Entrypoint helpers: `input.js` (stdin), `selection.js` (refused lines), `staging.js` (staged tree), `sfc.js` (single-file component extraction, no file system access), `fta.js` (FTA run and parsing), `jscpd.js` (jscpd run, report parsing and per-file duplicated lines), `escomplex.js` (the escomplex wrapper, run as its own process, plus the entrypoint helpers that spawn it and merge its output), `errors.js` (fatal errors). |
  | `fixture/` | The smoke-test fixture (see [Smoke test](#smoke-test)). |
  | `DOCKERHUB_SHORT_DESCRIPTION.txt`, `DOCKERHUB_DESCRIPTION.md` | The Docker Hub description (see [Docker Hub description](#docker-hub-description)). |
  | `.dockerignore` | Excludes `fixture/` and both Docker Hub description files from the build context. |

  The build context is `docker/js_complexity/` itself, not the repo root
  (`docker buildx build -f docker/js_complexity/Dockerfile docker/js_complexity`),
  so every `COPY` source is relative to that folder.
  - The `fta` stage (from `RUST_IMAGE`) builds FTA from the `fta` crate:
    `cargo install fta --version 3.1.0 --locked --root /opt/fta`. FTA is not
    installed from the `fta-cli` npm package, whose arm64 binary needs musl.
    The result, `/opt/fta/bin/fta`, links only against glibc (`libgcc_s`,
    `libm`, `libc`). The Rust toolchain never reaches the final image.
  - The `deps` stage (from `BASE_IMAGE`) copies `package.json` and
    `package-lock.json` to `/opt/tingle_js_complexity/` and runs
    `npm ci --omit=dev --no-audit --no-fund`. `npm ci` fails when the lock
    does not match `package.json`. It installs jscpd, the jscpd binary
    package for the build platform, and typhonjs-escomplex with its tree.
  - The final stage starts again from `BASE_IMAGE`, copies
    `/opt/fta/bin/fta` to `/usr/local/bin/fta`, `/opt/tingle_js_complexity/`
    from `deps`, then `entrypoint.js` and `lib/` into
    `/opt/tingle_js_complexity/`. It installs no apt package.
  - `USER 1000:1000` (the base image's `node` user), then
    `ENTRYPOINT ["node", "/opt/tingle_js_complexity/entrypoint.js"]`, no
    `CMD`.
- **Reproducible pins**: the same Dockerfile builds the same image later.
  - The base is pinned by its multi-platform index digest in a top-level
    `ARG BASE_IMAGE`
    (`node:24.21.0-slim@sha256:d6aa754f16b3197301076f047b5def2f02ea1dbbc2ca920407d46d7ec7f87b20`,
    Debian 12 bookworm, glibc), which resolves on `linux/amd64` and
    `linux/arm64`. It is not Alpine.
  - The Rust build image is pinned the same way in `ARG RUST_IMAGE`
    (`rust:1.99.0-slim-bookworm@sha256:2c3a22f0a5533ea2dd5a16627bc841228151faa2d4de2644ac9987e4a2f1f2fa`).
    `--locked` makes cargo use the crate's own `Cargo.lock`, so every Rust
    dependency is pinned.
  - The npm tools are pinned by `package.json` and `package-lock.json`.

  | Component | Version | Pinned by |
  |-----------|---------|-----------|
  | Node | `24.21.0` (`node:24.21.0-slim`, digest above) | `ARG BASE_IMAGE` |
  | Rust toolchain (build only) | `1.99.0` | `ARG RUST_IMAGE` |
  | FTA | `3.1.0` (crate `fta`) | `cargo install --version 3.1.0 --locked` |
  | jscpd | `5.4.1` (npm `jscpd`) | `package.json` and `package-lock.json` |
  | typhonjs-escomplex | `0.1.0` (npm `typhonjs-escomplex`) | `package.json` and `package-lock.json` |

  typhonjs-escomplex 0.1.0 (2018) depends on `@babel/parser` with a `^7`
  range, so the lock is what fixes the parser. The lock pins:

  | Package | Version |
  |---------|---------|
  | `typhonjs-escomplex` | `0.1.0` |
  | `typhonjs-escomplex-module`, `typhonjs-escomplex-project` | `0.1.0` |
  | `escomplex-plugin-*` | `0.1.0` |
  | `typhonjs-escomplex-commons` | `0.1.1` |
  | `@typhonjs/babel-parser` | `0.2.0` |
  | `@babel/parser` | `7.29.9` |

## Contract

Tingle (and the smoke test) runs the image with the canonical line:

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
the run (`tingle-js-complexity-*`). Tingle pulls the image beforehand when it
is missing.

- **stdin**: the files to analyse, one path per line, relative to `/src`.
  The entrypoint reads all of stdin; stdin that is not valid UTF-8 is a
  failure (exit 1). It splits on `\n`; a final `\n` does not start an extra
  line. Nothing is trimmed: a `\r` or a space is part of the name. Each line
  is one input line, numbered from 1. stdin is the same in both modes.
- **Arguments**: the only argument the entrypoint knows is `--html`; any
  other argument is ignored. With `--html`, it also puts jscpd's HTML report in
  `/report` and adds the `html_report` key (see
  [HTML report](#html-report---html)). Without it, the output is byte for byte
  the one described below, stdout has no `html_report` key and nothing is
  written outside `/tmp`.
- **Refused lines**: every line is checked in this order; the first rule
  that matches refuses it:

  | Rule | Warning message |
  |------|-----------------|
  | The line is empty. | `empty line` |
  | The line starts with `/`. | `absolute path` |
  | A `/`-separated segment is `..`. | `path has a '..' segment` |
  | The same line appeared earlier (refused or not). | `duplicate line` |
  | `/src/<line>` does not exist, is not a regular file, or its real path (symlinks resolved) is not inside `/src`. | `not a regular file under /src` |
  | Its extension (after the last `.` of the name, lower-cased) is not one of `js mjs cjs jsx ts mts cts tsx` or the single-file component extensions `vue svelte astro`. | `unsupported extension` |

  A refused line is never staged and never reaches FTA, jscpd or
  escomplex. It still gets its `files` entry, in its position, with
  `parse_error: false`, `fta: null`, `duplication: null` and
  `functions: null`,
  plus a warning `{"tool": "entrypoint", "path": <line>, "message": <message>}`.
  The image does not skip `.d.ts` or minified files; that is the host's job.
- **Staged tree**: each accepted line `<n>` with a core extension is read
  from its real path and copied to `/tmp/stage/plain/<n>.<ext>` (`<ext>`
  lower-cased). A single-file component is not copied: its extracted virtual
  module is written to `/tmp/stage/sfc/<n>.<ext>.<vext>` instead (see
  [Single-file components](#single-file-components)). FTA and
  jscpd run on `/tmp/stage`, never on `/src`, so jscpd only sees the
  selected files. The opaque names avoid FTA's built-in
  filters (directories named `dist`, `bin` and `build`, `.d.ts`, `.min.js`,
  `.bundle.js`, hidden files, upper-case extensions), and the files are
  copied because FTA does not follow symlinks. FTA reports paths relative to
  `/tmp/stage` (`plain/6.ts`, `sfc/21.vue.js`); the entrypoint parses `<n>`
  from the name and fills the `files` entry of line `<n>`; it never derives a
  path by stripping a prefix. A reported path that does not map to a staged
  file is a failure (exit 1).
- **Encoding check**: before staging, the file is decoded as UTF-8 with a
  fatal decoder (a leading BOM is accepted). A file that is not valid UTF-8
  (single-file components included) is not staged; it gets
  `parse_error: true` and the warning
  `{"tool": "fta", "path": <line>, "message": "file is not valid UTF-8"}`.
  FTA itself drops such a file silently (no log line), so this check is what
  makes it a parse error. CRLF line endings and a UTF-8 BOM are handled by
  all three tools: FTA gives the same score and `lines` as for the same code
  with LF and no BOM, and jscpd ranges and escomplex lines are the editor's
  line numbers.
- **Single-file components**: see
  [Single-file components](#single-file-components) below for the
  extraction, the virtual module, the line map and the two extraction-error
  warnings.
- **FTA run**: only when at least one file was staged. The entrypoint writes
  `/tmp/fta.json` (`{"extensions": [".mjs", ".cjs", ".mts", ".cts"]}`) and
  runs, in `/tmp` and with `DEBUG` removed from the environment:

  ```
  fta /tmp/stage --json --config-path /tmp/fta.json --score-cap 1000000000 --exclude-under 0 --include-comments false
  ```

  `DEBUG` is removed because FTA switches to debug logging when it is set.
  The config file **adds** the four extensions to FTA's own list
  (`.js .jsx .ts .tsx`), and with an explicit `--config-path` FTA never reads
  an `fta.json` from the scanned tree. `--score-cap` is raised because FTA
  exits 1 when a file scores above the cap (default 1000). `--exclude-under 0`
  keeps every file with at least one code line (the default, 6, drops small
  files). `--include-comments false` is FTA's default, pinned: comment lines
  are not counted in `line_count`.

  FTA logs files it cannot parse on stderr and drops them. Every stderr line
  matching `Failed to analyze /tmp/stage/(plain|sfc)/(\d+)\.\S*: (.*)$` sets
  `parse_error: true` on line `<n>` and adds
  `{"tool": "fta", "path": <line>, "message": <error>}` to `warnings`.
  `tool_versions.fta` comes from `fta --version` (`fta 3.1.0` gives
  `"3.1.0"`).
- **jscpd run**: after FTA, only when at least one file was staged. The
  entrypoint runs, in `/tmp`:

  ```
  /opt/tingle_js_complexity/node_modules/.bin/jscpd /tmp/stage \
    --reporters json --output /tmp/jscpd --report-name jscpd \
    --silent --no-tips --no-colors \
    --min-tokens 50 --min-lines 5 --mode mild --kind exact \
    --format javascript,typescript,jsx,tsx \
    --formats-exts "javascript:js,mjs,cjs;typescript:ts,mts,cts;jsx:jsx;tsx:tsx" \
    --cross-formats js-ts \
    --no-gitignore --max-size 1mb
  ```

  Every option that affects the result is pinned, even where it equals
  jscpd's default (`--min-tokens 50`, `--min-lines 5`, `--mode mild`,
  `--max-size 1mb`), so a change of default cannot change the result.
  `--kind exact` keeps only exact (Type-1) clones. `--format` limits jscpd to
  the formats tingle sends. Without `--formats-exts`, jscpd does not read
  `.mjs`, `.cjs`, `.mts` and `.cts`; without `--cross-formats js-ts`, a clone
  between a `.js` and a `.ts` file is not found. `--no-gitignore` makes sure
  nothing can hide a staged file. A virtual module is read as JavaScript or
  TypeScript, never with jscpd's own Vue, Svelte or Astro support.
  jscpd prints its summary on stdout even with `--silent`, so both its
  stdout and its stderr go to the entrypoint's stderr. jscpd exits 0 when
  it finds clones. The entrypoint reads the report from
  `/tmp/jscpd/jscpd.json`: for each staged file, it collects the set of line
  numbers covered by any `firstFile`/`secondFile` range (`start` and `end`
  1-based, inclusive) in which the file appears (a clone inside one file
  contributes both ranges), and maps the name (`plain/<n>.<ext>` or
  `sfc/<n>.<ext>.<vext>`) back to line `<n>`. Each line counts once, however
  many clones cover it, and a clone that starts or ends mid-line still counts
  the whole line. `format`, `kind`, `lines`, `tokens`, `fragment` and
  `statistics` are not used. With `--html`, jscpd also writes its HTML report
  (see [HTML report](#html-report---html)). Clones are only found within the staged files,
  so a clone with an excluded file (for example under `node_modules`) is never
  counted. jscpd picks the format of a
  virtual module from its last extension (`<vext>`). `tool_versions.jscpd` is read from
  `node_modules/jscpd/package.json` (`"5.4.1"`), whether or not files were
  staged.
- **jscpd failure**: jscpd exiting non-zero or killed, a missing or invalid
  `/tmp/jscpd/jscpd.json`, a `duplicates` that is not a list, an entry
  without `firstFile`/`secondFile` objects with `name` (str), `start` and
  `end` (ints), or a `name` that does not map to a staged file. A failure
  never fails the run: the entrypoint sets `duplication: null` on **every**
  file, keeps `tool_versions.jscpd`, adds exactly one warning
  `{"tool": "jscpd", "message": "<one-line reason>"}` **without** `path`,
  and goes on with an unchanged exit status. For each such warning, tingle
  prints on stderr:

  ```
  Warning: jscpd failed in <image>; duplication data is not available: <message>
  ```
- **escomplex run**: after jscpd, only when at least one file was staged.
  escomplex runs in a **separate process**, so a crash or an out-of-memory
  error in escomplex cannot take the entrypoint down. The entrypoint spawns
  (with a large output buffer):

  ```
  node /opt/tingle_js_complexity/lib/escomplex.js
  ```

  - **Input**: on stdin, a JSON array of the staged paths
    (`/tmp/stage/plain/<n>.<ext>` and
    `/tmp/stage/sfc/<n>.<ext>.<vext>`). The paths go on stdin, not on the
    command line, so there is no argument-length limit.
  - **Output**: on stdout, one JSON object mapping each staged path to
    either `{"functions": [...]}` or `{"error": "<one-line message>"}`.
  - For each file, the wrapper reads the staged copy as UTF-8 (already
    checked by the entrypoint) and calls
    `escomplex.analyzeModule(source, MODULE_OPTIONS, {sourceType: "unambiguous", plugins})`,
    catching any exception per file. The wrapper is the only code that
    loads escomplex.
  - **Pinned module options** (escomplex's defaults, made explicit):
    `{logicalor: true, switchcase: true, forin: false, trycatch: false, newmi: false}`.
  - **Parser plugins**: escomplex's default plugin set enables `jsx` and
    `typescript` together, which fails on `<T>value` type assertions in
    `.ts` files. The wrapper passes its own `plugins`, chosen by the staged
    file's **last** extension (so SFC virtual modules need no special
    case):

    | Staged extension | `plugins` |
    |------------------|-----------|
    | `ts`, `mts`, `cts` (and SFC `….ts`) | `["typescript", ...COMMON]` |
    | `tsx` (and SFC `….tsx`) | `["typescript", "jsx", ...COMMON]` |
    | `js`, `mjs`, `cjs`, `jsx` (and SFC `….js`, `….jsx`) | `["jsx", ...COMMON]` |

    `COMMON` is `decorators-legacy`, `classProperties`,
    `classPrivateProperties`, `classPrivateMethods`, `dynamicImport`,
    `importMeta`, `topLevelAwait`, `optionalChaining`,
    `nullishCoalescingOperator`, `logicalAssignment`, `numericSeparator`,
    `objectRestSpread`, `optionalCatchBinding` and `exportDefaultFrom`.
    `sourceType: "unambiguous"` lets both ES modules and CommonJS parse.
    Changing a plugin or a module option is a deliberate change, like a
    version bump (see [Bumping versions](#bumping-versions)): it can change
    which files escomplex parses and the functions it reports.
  - **Functions**: the wrapper flattens escomplex's `methods` (every
    function outside a class, nested and anonymous ones included) and
    `classes[].methods` (every method of a class, with the functions nested
    in them) into one list, sorted by `line`, then `name`:

    | Field | From | Notes |
    |-------|------|-------|
    | `name` | `m.name` for `methods`; `"<Class>.<name>"` for `classes[].methods` (`<anonymous>` when the class has no name) | `"reducer"`, `"Store.dispatch"`, `"<anon method-1>"`. |
    | `line` | `m.lineStart` | 1-based line in the original file; Babel counts `\r\n` as one line break and ignores a leading BOM, so it is the editor's line number. |
    | `cyclo` | `m.cyclomatic` | Cyclomatic complexity, ≥ 1. |
    | `sloc` | `m.sloc.physical` | `lineEnd - lineStart + 1`, the lines the function spans. |

  - The entrypoint maps each staged path back to line `<n>` and copies its
    list to `files[<n>].functions`, only for entries whose `parse_error` is
    `false`. A file with no function gets `[]`.
  - `tool_versions.escomplex` is read from
    `node_modules/typhonjs-escomplex/package.json` (`"0.1.0"`), whether or
    not files were staged and also when the wrapper failed.
- **escomplex failure**: never fails the run and never changes the exit
  status.
  - **One file** (`{"error": ...}` from the wrapper, for example syntax
    escomplex cannot parse though FTA did): that file keeps
    `functions: null` and gets a warning
    `{"tool": "escomplex", "path": <line>, "message": <error>}`. Tingle does
    not print these per-file warnings; under `--details` the row shows
    `(per-function data unavailable)`.
  - **The whole wrapper** (non-zero exit, killed, stdout not a JSON object,
    or an entry that does not map to a staged file): the entrypoint sets
    `functions: null` on **every** file, keeps `tool_versions.escomplex`,
    and adds exactly one warning
    `{"tool": "escomplex", "message": "<one-line reason>"}` **without**
    `path`. For each such warning, tingle prints on stderr:

    ```
    Warning: escomplex failed in <image>; per-function data is not available: <message>
    ```
- **stdout**: exactly one JSON object followed by `\n`, the merged JSON:

  ```json
  {
    "tool_versions": {"fta": "3.1.0", "jscpd": "5.4.1", "escomplex": "0.1.0"},
    "files": [
      {
        "path": "simple.js",
        "parse_error": false,
        "fta": {"score": 7.690944198185733, "cyclo": 1, "lines": 6, "assessment": "OK"},
        "duplication": {"lines": 0},
        "functions": [
          {"name": "add", "line": 3, "cyclo": 1, "sloc": 1},
          {"name": "double", "line": 5, "cyclo": 1, "sloc": 1}
        ]
      },
      {"path": "broken.js", "parse_error": true, "fta": null, "duplication": null, "functions": null},
      {"path": "../outside.js", "parse_error": false, "fta": null, "duplication": null, "functions": null}
    ],
    "warnings": [
      {"tool": "entrypoint", "path": "../outside.js", "message": "path has a '..' segment"},
      {"tool": "fta", "path": "broken.js", "message": "<FTA's error>"}
    ]
  }
  ```

  - `files` has exactly one entry per input line, in input order;
    `files[].path` is the input line as received.
  - `files[].fta` is `{"score", "cyclo", "lines", "assessment"}` (FTA's
    `fta_score`, `cyclo`, `line_count` and `assessment`), or `null` when the
    file is a parse error, was refused, or was dropped by FTA (a file with no
    code line, like `empty.js`).
  - `files[].duplication` is `{"lines": <int >= 0>}` or `null`:

    | Case | `duplication` |
    |------|---------------|
    | Staged, read by jscpd, in no clone (including a file FTA dropped, like `empty.js`) | `{"lines": 0}` |
    | Staged, in one or more clones | `{"lines": n}`, n = the number of distinct line numbers of the file covered by any clone range |
    | Staged but larger than 1,048,576 bytes (skipped by `--max-size 1mb`) | `null` |
    | `parse_error: true` | `null` |
    | Refused line | `null` |
    | jscpd failed | `null` for every file |

  - `tool_versions.jscpd` is `"5.4.1"`, also when jscpd failed.
  - `files[].functions` is a list of
    `{"name": str, "line": int >= 1, "cyclo": int >= 1, "sloc": int >= 1}`
    in source order, or `null`:

    | Case | `functions` |
    |------|-------------|
    | Staged, parsed by escomplex, with functions | the list (see [escomplex run](#contract)) |
    | Staged, parsed by escomplex, no function (`empty.js`, `short.js`, `ext/types.d.ts`) | `[]` |
    | Staged, escomplex could not parse it | `null`, plus a per-file `escomplex` warning |
    | `parse_error: true` | `null` |
    | Refused line | `null` |
    | The wrapper failed | `null` for every file |

  - `tool_versions.escomplex` is `"0.1.0"`, also when the wrapper failed.
  - With empty stdin, neither FTA, jscpd nor escomplex runs and the entrypoint prints empty `files`
    and `warnings` (with `tool_versions` filled) and exits 0. Tingle never
    starts the container with an empty list, but the image must handle it.
  - With `--html`, the object has one more top-level boolean,
    `html_report` (see [HTML report](#html-report---html)).
  - Nothing else is ever written to stdout. The key types and the per-file
    states are pinned in [Merged JSON](#merged-json).
- **stderr**: FTA's stderr, jscpd's stdout and stderr, and the escomplex
  wrapper's stderr are passed through, plus the failure reason.
- **Exit status**:

  | Status | When |
  |--------|------|
  | `0` | The JSON was printed, including when some or all files are parse errors, dropped or refused, and when jscpd or escomplex failed. |
  | FTA's status (non-zero) | FTA exited non-zero. Nothing is printed on stdout. |
  | `1` | Any other failure: stdin not valid UTF-8, `fta --version` failing, FTA killed by a signal, FTA's stdout not a JSON array, an FTA path that does not map to a staged file, or an unexpected error. A one-line reason prefixed with `tingle_js_complexity: ` goes to stderr. Nothing is printed on stdout. |

### Merged JSON

The JSON object printed on stdout. Tingle parses it with these types.

**Keys and types**:

| Key | Type | Rule |
|-----|------|------|
| `tool_versions` | object | Always present. |
| `tool_versions.fta` | str | FTA's version (`"3.1.0"`), from `fta --version`. |
| `tool_versions.jscpd` | str | jscpd's version (`"5.4.1"`), also when jscpd failed (see [jscpd run](#contract)). |
| `tool_versions.escomplex` | str | typhonjs-escomplex's version (`"0.1.0"`), also when the wrapper failed (see [escomplex run](#contract)). |
| `files` | list | Exactly one entry per input line, in input order. |
| `files[].path` | str | The input line, exactly as received. |
| `files[].parse_error` | bool | `true` when FTA could not parse the file, the file is not valid UTF-8, or a single-file component cannot be extracted. |
| `files[].fta` | object or `null` | `null` when `parse_error` is `true`, when FTA dropped the file (no code line), or when the line was refused. |
| `files[].fta.score` | number | FTA's `fta_score`, as reported (unrounded). |
| `files[].fta.cyclo` | int ≥ 0 | FTA's `cyclo`. |
| `files[].fta.lines` | int ≥ 0 | FTA's `line_count`: non-blank, non-comment lines. Tingle never recounts. |
| `files[].fta.assessment` | str | FTA's `assessment`: `"Needs improvement"` (score above 60), `"Could be better"` (above 50) or `"OK"`. |
| `files[].duplication` | object or `null` | `{"lines": <int ≥ 0>}`; `null` when jscpd failed, when jscpd did not read the file, or when `parse_error` is `true` (see the `duplication` table under [Contract](#contract)). |
| `files[].functions` | list or `null` | A list of `{"name": str, "line": int ≥ 1, "cyclo": int ≥ 1, "sloc": int ≥ 1}` in source order; `[]` when the file has no function; `null` when escomplex failed on the file or as a whole, or when `parse_error` is `true` (see the `functions` table under [Contract](#contract)). |
| `html_report` | bool (optional) | Only with `--html`: `true` when `/report/jscpd-report.html` was written, `false` when it was requested but there is none; absent without `--html` (see [HTML report](#html-report---html)). |
| `warnings` | list | Entries in the order they were produced. |
| `warnings[].tool` | str | `"entrypoint"`, `"fta"`, `"jscpd"` or `"escomplex"`. |
| `warnings[].message` | str | One line. |
| `warnings[].path` | str (optional) | The input line the warning is about. Absent for a warning about a whole tool run. |

Rules:

- **`null` means not available; `[]` or `0` means available and empty.**
  `"duplication": {"lines": 0}` means jscpd read the file and found no
  clone. `"functions": []` means escomplex parsed the file and found no
  function.
- When `parse_error` is `true`, `fta`, `duplication` and `functions` are all
  `null`.
- **No version field, no negotiation.** The image and the CLI share the
  tingle tag. Every key above is always present, except `html_report`, which
  appears only with `--html`. For tingle, a missing key or
  a value of the wrong type is an unparsable-output error (exit 1). Unknown
  extra keys are ignored by tingle.

**Tingle's checks** (`python/code_check/js_complexity/output_parser.py`).
The output is unparsable when a check fails;
`Error: could not parse the output of <image>: <reason>` names the first
failure:

| Check | Reason |
|-------|--------|
| stdout is valid JSON | `invalid JSON: <error>` |
| it is an object | `expected a JSON object` |
| `tool_versions` is an object with `fta` (str), `jscpd` and `escomplex` (str or `null`; the image always prints a string) | `unexpected tool_versions` |
| `files` is a list with exactly one entry per sent line | `files do not match the sent lines` |
| each `files[i]` is an object whose `path` equals sent line `i`, with the types above, and `fta`, `duplication` and `functions` all `null` when `parse_error` is `true` | `unexpected files entry: <i>` |
| `warnings` is a list of objects with a known `tool`, a str `message` and an optional str `path` | `unexpected warnings` |
| `html_report`, when present, is a bool (absent gives `None`, which only web mode rejects) | `unexpected html_report` |

JSON booleans are not numbers or ints here. The entrypoint never rewrites
paths, so tingle maps entry `i` to sent line `i` and turns it back into
`<root>/<line>` for the report; warnings are matched to files by exact
`path`.

**Per-file states**:

| State | `parse_error` | `fta` | `warnings` entry for the path | Report |
|-------|---------------|-------|-------------------------------|--------|
| Normal | `false` | object | none (or a per-file `escomplex` one) | normal row |
| Parse error | `true` | `null` | `tool: "fta"` (or `"entrypoint"` for a single-file component that cannot be extracted) | `⛔ PARSE` row |
| Dropped by FTA (no code line) | `false` | `null` | none | `OK`, score 0 |
| Refused line | `false` | `null` | `tool: "entrypoint"` | `OK`, score 0 |

### HTML report (`--html`)

With `--html`, the entrypoint puts jscpd's HTML report in `/report`, as
`/report/jscpd-report.html`: the only file it writes there, and the only write
outside `/tmp`. The page is one file with no external asset. Tingle's own entry
page (`index.html`, rendered on the host from the parsed JSON, so its labels
follow the user's thresholds) is written next to it and links to it with a
relative link. The image never writes `index.html`.

- **jscpd run**: the same command as in [Contract](#contract) with the `html`
  reporter next to `json` (`--reporters json,html`), still writing to
  `/tmp/jscpd`; the entrypoint copies the HTML file jscpd 5.4.1 wrote into
  `/report` afterwards (the exact file name under `/tmp/jscpd` is jscpd's, and
  is checked by the smoke test).
- **Staged-name rewrite**: jscpd sees the staged names, so the HTML is
  rewritten before it is copied: every `plain/<n>.<ext>` and
  `sfc/<n>.<ext>.<vext>` is replaced by the real input path of line `<n>`
  (`files[n-1].path`), HTML-escaped, matched as a whole token (so `plain/1.ts`
  never matches inside `plain/11.ts`). The names in the page and
  `files[].path` therefore agree.
- **Failure handling**: `--html` never fails the run. A failed rewrite
  deletes `/report/jscpd-report.html`, sets `html_report` to `false` and adds
  one path-less warning `{"tool": "jscpd", "message": "<one-line reason>"}`, the
  same kind as a jscpd failure; tingle prints its usual
  `Warning: jscpd failed in <image>; ...` line on stderr. A `/report` that is
  missing or not writable is treated the same way.

The `html_report` key says what happened:

| Value | Meaning |
|-------|---------|
| `true` | jscpd's HTML report was written to `/report/jscpd-report.html`, with every staged name replaced by the real path. |
| `false` | `--html` was given but no HTML report exists: no file was staged (nothing selected, or every line refused, a parse error or empty stdin), jscpd failed or wrote no HTML file (a failure keeps its path-less `jscpd` warning), or the name rewrite failed. |
| absent | The image is too old to know `--html` (it ignores arguments). The CLI fails under `--web` with `the output from <image> has no HTML report; --web needs a newer tingle_js_complexity image`. |

`true` is set only after the file was written and rewritten. Nothing else about
the JSON changes: with `--html` the stdout object equals the one without it,
apart from `html_report`.

**jscpd pin caveat**: jscpd is pinned to `5.4.1`, and its HTML layout is not a
stable interface. A jscpd upgrade must re-check the HTML file name and the
staged-name rewrite (see [Bumping versions](#bumping-versions)); the smoke
test fails when any staged name is left in the HTML.

### Single-file components

None of the three tools reads `.vue`, `.svelte` or `.astro` files the way
tingle needs, so the entrypoint (`lib/sfc.js`) **extracts their script part**
into one virtual module, and FTA, jscpd and escomplex analyse that module
like any other staged file. The `<template>` markup and the styles are never
analysed. The host selects these extensions in any letter case; the image
compares the lower-cased last extension. On the host side, tingle needs no
code for single-file components beyond adding the three extensions to its
selection.

- **Script blocks**, after the file is decoded as UTF-8 (see
  [Encoding check](#contract)):

  | Kind | Blocks |
  |------|--------|
  | `.vue` | every `<script ...>...</script>` element (`<script>`, `<script setup>`) |
  | `.svelte` | every `<script ...>...</script>` element (`<script>`, `<script context="module">`, `<script module>`) |
  | `.astro` | the frontmatter, then every `<script ...>...</script>` element |

  - A `<script>` element is an opening tag matching `<script\b[^>]*>`
    (case-insensitive); its content runs to the first following
    `</script\s*>`. HTML comments and `<template>` contents are not
    special-cased.
  - The **Astro frontmatter** is present when the first line (after an
    optional BOM) is exactly `---`; its content runs to the next line that is
    exactly `---`. With no closing fence, the file is an extraction error.
  - A block with a `src` attribute is **skipped** (the external file is
    analysed on its own when it is selected).
  - A block with a `type` other than `module`, `text/javascript` or
    `application/javascript` (case-insensitive) is skipped: it is data (for
    example `application/ld+json`), not code.
- **Language of a block**, from its `lang` attribute (case-insensitive):

  | `lang` | Language |
  |--------|----------|
  | absent, `js`, `javascript` | JS (TS for Astro: the frontmatter and Astro `<script>` blocks without `lang`) |
  | `jsx` | JS + JSX |
  | `ts`, `typescript` | TS |
  | `tsx` | TS + JSX |
  | anything else (for example `coffee`) | extraction error |

- **Virtual module**: all kept blocks of a file are combined into **one**
  module, in file order, so the file gets one FTA score, one set of
  duplication ranges and one list of functions. Per-block results are never
  summed: FTA and Halstead scores are not additive. A file with no kept
  block, or whose kept blocks are all empty, is still staged, as a module
  with no code. Its extension `<vext>` is `tsx` if any block is TS and any is
  JSX, `ts` if any is TS, `jsx` if any is JSX, else `js`. It is staged at
  `/tmp/stage/sfc/<n>.<ext>.<vext>` (`<n>` the input line, `<ext>` the
  lower-cased SFC extension), for example `/tmp/stage/sfc/5.vue.ts`. The
  `sfc/` subtree is separate from `plain/`, so a real `Cart.vue.ts` (staged
  as `plain/<m>.ts`) never collides with the virtual module of `Cart.vue`.
  Every tool picks the language from the last extension.
- **Line map (identity)**: the virtual module is the original text with
  every character outside the kept script contents replaced by a space and
  every line terminator (`\r\n`, `\n`, `\r`) kept as it is. Tags, markup,
  styles, skipped blocks, the Astro `---` fences and a leading BOM all become
  spaces. Line `L` of the module is line `L` of the original file, so
  `functions[].line` and the jscpd ranges are the component's own line
  numbers with no offset. FTA ignores blank lines, so the padding does not
  change its score or `lines` (`Cart.vue` gives the same result as its bare
  script: score about `33.59`, cyclo 3, 12 lines).
- **Mapping back**: the tools report `sfc/<n>.<ext>.<vext>`; the entrypoint
  parses `<n>` and fills the `files` entry of line `<n>`, whose `path` is the
  original line (for example `src/Cart.vue`). The JSON shape is unchanged. A
  `Failed to analyze /tmp/stage/sfc/<n>…` line from FTA (a syntax error in a
  script block) makes the component a parse error, as for any file.
- **Edge cases**:

  | Case | Result |
  |------|--------|
  | No kept block (template only, or only `src`/data blocks) | Staged as a module with no code: `parse_error: false`, `fta: null` (dropped by FTA), `duplication: {"lines": 0}`, `functions: []`. Tingle shows `OK 0.0`. |
  | Several blocks (`<script>` + `<script setup>`, `context="module"` + instance script, frontmatter + `<script>`) | One combined module. |
  | Two blocks declaring the same name | Analysed as one module; if a tool rejects it, the usual rules apply (FTA → parse error; escomplex only → `functions: null` plus a per-file `escomplex` warning). |
  | Unknown `lang` | Extraction error. |
  | Astro frontmatter with no closing `---` | Extraction error. |
  | Not valid UTF-8 | Parse error with the `file is not valid UTF-8` warning, as for any file. |

- **Extraction errors**: the file is not staged and gets
  `parse_error: true`, `fta: null`, `duplication: null`, `functions: null`
  and one warning `{"tool": "entrypoint", "path": <line>, "message": <msg>}`,
  where `<msg>` is either:
  - `unsupported <script lang="<lang>">`, with `<lang>` as written in the
    file (for example `unsupported <script lang="coffee">`);
  - `unterminated frontmatter`.

  Tingle shows the row as `⛔ PARSE` and prints
  `Warning: cannot parse <file>: <msg>` on stderr.

## Runtime user and hardening

- **Arbitrary uid**: the image ends with `USER 1000:1000`, but tingle always
  overrides it with `--user <uid>:<gid>` (the smoke test uses `501:20`). The
  entrypoint calls `/usr/local/bin/fta`,
  `/opt/tingle_js_complexity/node_modules/.bin/jscpd` and
  `node /opt/tingle_js_complexity/lib/escomplex.js` directly and never
  uses `npx`, which
  would write to `$HOME/.npm` (with a foreign uid, `HOME` is `/`).
- **Read-only `/src`**: the sources are mounted with `:ro`. The entrypoint
  writes only under `/tmp`: the staged tree, `/tmp/fta.json`, FTA's output
  and jscpd's report (`/tmp/jscpd/`). With `--html` it also writes
  `/report/jscpd-report.html`, and nothing else outside `/tmp`. The escomplex wrapper writes no
  file; it talks to the entrypoint only through stdin and stdout. The image
  must also work with a read-only root file system
  (`--read-only --tmpfs /tmp`).
- **One writable host path, in web mode only**: `-v <tmp>:/report` is the only
  writable mount. It is a temporary folder that tingle creates for the run,
  and the batch line has no writable host path at all. The container runs as
  the caller's user and group id, so the host-created folder is writable.
- **No network**: the canonical line uses `--network none`; the image needs
  no network at runtime. `--security-opt no-new-privileges` is always set.
- **No git**: no stage installs git and the base image has none
  (`command -v git` fails). The final stage also has no Rust toolchain and
  no apt package.

## Release pipeline

The image is released by `scripts/release_image.sh`, the same script as the
other three images, through the image selector:

```sh
scripts/release_image.sh <subcommand> [linux|rubycritic|js_complexity|php_complexity]
```

The `php_complexity` selector and its settings are described in
[tingle-php-complexity-image.md](tingle-php-complexity-image.md#release-pipeline).

- With no selector the script still uses `linux`. `setup-builder` ignores
  the selector (the buildx builder `tingle-builder` is shared). An unknown
  selector prints the usage line on stderr and exits 1.
- Per-image settings:

  | Setting | `linux` | `rubycritic` | `js_complexity` |
  |---------|---------|--------------|-----------------|
  | Image name | `darthjee/tingle` | `darthjee/tingle_rubycritic` | `darthjee/tingle_js_complexity` |
  | Dockerfile | `shell/linux/Dockerfile` | `docker/rubycritic/Dockerfile` | `docker/js_complexity/Dockerfile` |
  | Build context | `.` (repo root) | `docker/rubycritic` | `docker/js_complexity` |
  | Change detection | `shell/linux/` since the previous tag | none, always runs | none, always runs |
  | Smoke test | `smoke_test_image` | `smoke_test_rubycritic` | `smoke_test_js_complexity` |
  | Short description | `DOCKERHUB_SHORT_DESCRIPTION.txt` | `docker/rubycritic/DOCKERHUB_SHORT_DESCRIPTION.txt` | `docker/js_complexity/DOCKERHUB_SHORT_DESCRIPTION.txt` |
  | Full description | `DOCKERHUB_DESCRIPTION.md` | `docker/rubycritic/DOCKERHUB_DESCRIPTION.md` | `docker/js_complexity/DOCKERHUB_DESCRIPTION.md` |

- **Tag**: `$CIRCLE_TAG` in CI, else the trimmed content of
  `shell/linux/VERSION`. In CI, `verify_version_pin` fails the job before
  building if `shell/linux/VERSION` differs from `$CIRCLE_TAG`.
- **No change detection**: for `js_complexity`, `build`, `smoke-test`, `scan`
  and `publish` never skip because of change detection, even when
  `docker/js_complexity/` did not change
  since the previous tag. Skipping would leave `tingle_js_complexity:X.Y.Z`
  missing while CLI `X.Y.Z` points at it.
- **Re-push guard** (#409): these subcommands still skip when
  `darthjee/tingle_js_complexity:<tag>` is already published with every
  platform (exit 0), so
  `X.Y.Z` always exists and is never overwritten. A tag missing a platform is
  re-published to repair it, and a registry that cannot be checked fails the
  job. There is no override. Details:
  the **Re-push guard** bullet in [tingle-linux-image.md](tingle-linux-image.md).
- **Platforms**: the `PLATFORMS` env var (default `linux/amd64 linux/arm64`),
  as for the other images. The `fta` stage compiles Rust, so the emulated
  platform builds much more slowly under QEMU than the native one; that is
  accepted.

### Steps

1. `setup-builder`: unchanged from the linux image (see
   [tingle-linux-image.md](tingle-linux-image.md)).
2. `build`: `verify_version_pin`, then one `docker buildx build --load` per
   platform, tagged `darthjee/tingle_js_complexity:<tag>-<arch>`, with
   `-f docker/js_complexity/Dockerfile docker/js_complexity`. These local
   tags are never pushed.
3. `smoke-test`: `smoke_test_js_complexity`, per platform (see
   [Smoke test](#smoke-test)).
4. `scan`: the pinned Trivy image against each local `<tag>-<arch>` image,
   report-only, as for the other images.
5. `publish`: `verify_version_pin`, `docker login`, one
   `docker buildx build --push` for all of `$PLATFORMS` tagged
   `darthjee/tingle_js_complexity:<tag>`, then
   `docker buildx imagetools inspect`. The job fails unless the manifest
   lists every platform. The first `publish` creates the Docker Hub
   repository.
6. `update-description`: see [Docker Hub description](#docker-hub-description).

### Smoke test

For each platform, `smoke_test_js_complexity` runs the local `<tag>-<arch>`
image with the canonical run line plus `--platform <platform>`
(`--pull never --network none --security-opt no-new-privileges`,
`--user 501:20`, `-v docker/js_complexity/fixture:/src:ro -w /src`). On
stdin it pipes the 28 fixture files, one per line, in this order:

`simple.js`, `complex.ts`, `component.tsx`, `widget.jsx`, `dup_a.js`,
`dup_b.js`, `broken.js`, `empty.js`, `short.js`, `bundle.min.js`,
`build/out.js`, `ext/a.mjs`, `ext/b.cjs`, `ext/c.mts`, `ext/d.cts`,
`ext/UPPER.JS`, `ext/types.d.ts`, `crlf.js`, `bom.ts`, `latin1.js`,
`Cart.vue`, `NoScript.vue`, `External.vue`, `Coffee.vue`,
`TwoBlocks.vue`, `Counter.svelte`, `Page.astro`, `Cart.vue.ts`

followed by five hostile lines: an empty line, `/etc/passwd`,
`../outside.js`, a second `simple.js` and `missing.js`. The output is
checked with `python3`. The fixture:

| File | Content | Expected in the output |
|------|---------|------------------------|
| `simple.js` | Two one-line exported functions. | Normal row, `score` below 20, `assessment` `"OK"`. |
| `complex.ts` | About 260 lines of branchy TypeScript (reducer, class, rule functions). | Normal row, `score` above 60, `assessment` `"Needs improvement"`. |
| `component.tsx`, `widget.jsx` | React components with JSX. | Normal rows. |
| `dup_a.js`, `dup_b.js` | The same 20-line function body, renamed. | Normal rows; one exact clone (`dup_a.js` lines 3–25, `dup_b.js` lines 1–23), so `duplication.lines` is 23 for both (the smoke test asserts `>= 20`). |
| `broken.js` | A syntax error. | `parse_error: true`, `fta: null`, `duplication: null`, at least one `fta` warning. |
| `empty.js` | Empty (0 bytes). | `parse_error: false`, `fta: null` (dropped by FTA), `duplication.lines` `0` (still read by jscpd). |
| `short.js` | One statement. | Normal row, `fta.lines` `1` (proves `--exclude-under 0`). |
| `bundle.min.js` | One minified line. | Normal row, `fta.lines` `1` (minified files are not skipped). |
| `build/out.js` | A small function under `build/`. | Normal row (FTA's `build` filter is bypassed). |
| `ext/a.mjs`, `ext/b.cjs`, `ext/c.mts`, `ext/d.cts`, `ext/UPPER.JS` | The same small function in each extension. | Normal rows. |
| `ext/types.d.ts` | Only `declare` statements. | Normal row (`.d.ts` is not skipped). |
| `crlf.js` | A small function with CRLF line endings. | Normal row, same `score` as `ext/a.mjs`. |
| `bom.ts` | A small function with a UTF-8 BOM. | Normal row, same `score` as `ext/c.mts`. |
| `latin1.js` | ISO-8859-1 bytes. | `parse_error: true`, `fta: null`, `duplication: null`, an `fta` warning `file is not valid UTF-8`. |
| `Cart.vue` | A Vue SFC with one `<script>` block. | Normal row, `score` between 25 and 40, `fta.lines` `12`, `duplication.lines` `0`, and one function at `line` `13` (the original line, not the script's). |
| `Cart.vue.ts` | A real TypeScript file named next to `Cart.vue`. | Its own normal row, separate from `Cart.vue` (staged under `plain/`, not `sfc/`). |
| `NoScript.vue` | A template-only component. | `parse_error: false`, `fta: null`, `duplication.lines` `0`, `functions: []`, no warning. |
| `TwoBlocks.vue` | `<script>` + `<script setup lang="ts">`, with functions in both. | Normal row; its functions come from both blocks, at their original lines. |
| `External.vue` | Only `<script src="./external.js"></script>`. | Like `NoScript.vue`. |
| `Coffee.vue` | `<script lang="coffee">`. | `parse_error: true`, `fta: null`, `duplication: null`, `functions: null`, an `entrypoint` warning `unsupported <script lang="coffee">`. |
| `Counter.svelte` | `<script context="module">` + `<script lang="ts">`. | Normal row. |
| `Page.astro` | Frontmatter + `<script>`, with functions in both. | Normal row; functions at their original lines. |

Every other staged fixture file is in no clone and gets `duplication.lines`
`0`.

A **normal row** has `parse_error: false`, an `fta` object whose `score` is
a number (not a boolean), and no warning for its path (the `duplicate line`
warning of the hostile `simple.js` line is not counted against the fixture
row).

It asserts that:

- the fixture run exits 0;
- stdout parses as JSON and is an object;
- `tool_versions.fta` is `"3.1.0"`, `tool_versions.jscpd` is `"5.4.1"` and
  `tool_versions.escomplex` is `"0.1.0"`;
- `files` is a list of objects and the list of `files[].path` equals the
  input lines, in order (so there is one entry per input line);
- `warnings` is a list of objects;
- the per-file expectations in the table hold; for duplication,
  `duplication.lines >= 20` for `dup_a.js` and `dup_b.js`, `0` for
  `simple.js` and `empty.js`, and `null` for `broken.js` and `latin1.js`;
- there is no `jscpd` warning in the fixture run;
- for per-function data: `complex.ts` has at least 20 `functions`, one
  named `reducer` and one whose name starts with `Store.`; `empty.js` and
  `short.js` have `[]`; `broken.js` and `latin1.js` have `null`; every
  `line`, `cyclo` and `sloc` in every list is an int ≥ 1 (not a boolean);
- the single-file component expectations in the table hold, including the
  original line numbers for `Cart.vue`, `TwoBlocks.vue` and `Page.astro`;
- there is no `escomplex` warning without a `path` (the wrapper did not
  fail);
- each of the last five entries (the hostile lines) has
  `parse_error: false`, `fta: null`, `duplication: null`,
  `functions: null` and an
  `entrypoint` warning with the
  message from [Contract](#contract): `empty line`, `absolute path`,
  `path has a '..' segment`, `duplicate line` and
  `not a regular file under /src`;
- `command -v git` fails inside the image (run with `--network none`,
  `--platform <platform>` and `--entrypoint sh`);
- empty stdin exits 0 and prints a JSON object with `"files": []` and
  `"warnings": []`.

Any failed check prints `<reason> on <platform>` on stderr and exits 1.

The `--html` mode is checked by a second fixture run on each platform, with a
writable folder mounted at `/report` and `--html` after the image name (same
user id and flags). It asserts that the JSON equals the run without `--html`
apart from `"html_report": true`, that `/report/jscpd-report.html` exists, and
that it holds no staged name (`plain/<n>` or `sfc/<n>`) but does hold the real
paths of fixture files that have clones (`.ts`, `.js`, `.vue` and `.svelte`).
The run without `--html` must print no `html_report` key and leave a mounted
`/report` empty.

### CircleCI

Two jobs in the `release` workflow, with the same tag filter as the other
image jobs (`/^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.]+)?$/`) and
`branches: ignore: /.*/`:

| Job | Executor | Steps | Requires |
|-----|----------|-------|----------|
| `build-and-publish-js-complexity-image` | `machine: image: ubuntu-2404:current` | `checkout`, then `scripts/release_image.sh <step> js_complexity` for `setup-builder`, `build`, `smoke-test`, `scan`, `publish` | none |
| `update-js-complexity-description` | `machine: true` | `checkout`, `scripts/release_image.sh update-description js_complexity` | `build-and-publish-js-complexity-image` |

- A git tag `X.Y.Z` also triggers the php_complexity jobs
  (`build-and-publish-php-complexity-image`,
  `update-php-complexity-description`; see
  [tingle-php-complexity-image.md](tingle-php-complexity-image.md#circleci)).
- `build-and-publish-js-complexity-image` runs in parallel with
  `build-and-publish-linux-image`, `build-and-publish-rubycritic-image` and
  `build-and-publish-php-complexity-image`; each runs its own
  `setup-builder` (which ignores the `js_complexity` argument).
- `check-release-zip` (the CLI release zip) only checks that the tag
  builds and requires no image job. The CLI release is built, signed and
  published by the maintainer locally (see
  [tingle-release-zip.md](tingle-release-zip.md)), so publishing it after
  the images is up to the maintainer.
- The `test` workflow builds no image: nothing is built on regular commits.

## Docker Hub description

- `docker/js_complexity/DOCKERHUB_SHORT_DESCRIPTION.txt`: one line, 1 to
  100 characters after trimming.
- `docker/js_complexity/DOCKERHUB_DESCRIPTION.md`: what the image is for,
  the stdin/stdout contract, the canonical run line, the pinned Node, FTA,
  jscpd and typhonjs-escomplex versions, the exact-clone duplication
  (`duplication` field), the per-function complexity (`functions` field),
  the accepted extensions and the single-file component support (script
  blocks and Astro frontmatter only, original line numbers, no-script
  components scored OK 0, unknown `lang` or unterminated frontmatter as a
  parse error), the tag strategy (same tag as tingle, no `latest`) and a
  link to the tingle repository. Links must be absolute URLs, because Docker
  Hub cannot resolve paths relative to the repository.
- Both files are excluded from the build context by
  `docker/js_complexity/.dockerignore`.
- `scripts/release_image.sh update-description js_complexity` pushes both in
  one PATCH to
  `https://hub.docker.com/v2/repositories/darthjee/tingle_js_complexity/`,
  through the `update-js-complexity-description` CircleCI job. It validates
  the files as for the other images: a missing file, an empty or too-long
  short description, or a failed HTTP call exits 1. It runs after `publish`,
  so the repository exists by then.

## Local build

The root `Makefile` has a `js-complexity-image` target:

```sh
make js-complexity-image
# runs: docker build -t tingle_js_complexity:dev docker/js_complexity
```

It builds `tingle_js_complexity:dev` for the host architecture. Use it for
end-to-end tests before the image is published:

```sh
tingle code_check js_complexity <path> --image tingle_js_complexity:dev
```

To run the release steps locally without emulation, limit the platforms, for
example `PLATFORMS=linux/arm64 scripts/release_image.sh build js_complexity`
on Apple silicon.

## Bumping versions

Nothing bumps the pins automatically. Each bump is a deliberate change:

1. **Node**: update `ARG BASE_IMAGE` (tag and multi-platform index digest,
   from `docker buildx imagetools inspect node:<version>-slim`). Stay on the
   active LTS line and on Debian slim.
2. **FTA**: update `--version` in the `cargo install` line (and
   `ARG RUST_IMAGE` if the crate needs a newer Rust). Check FTA's built-in
   filters and the `Failed to analyze` log line format again.
3. **npm tools** (jscpd, typhonjs-escomplex and, through the lock,
   `@babel/parser`): update `package.json`, then regenerate
   `package-lock.json` inside the base image with
   `npm install --package-lock-only`. For jscpd, check that the lock still
   lists both `jscpd-linux-x64-gnu` and `jscpd-linux-arm64-gnu` at the same
   version, and check the JSON report shape and the pinned options again.
   For escomplex, check the resolved tree against the lock table in
   the source section above (a new `@babel/parser` within
   `^7` is a bump too), the report shape (`methods`, `classes[].methods`,
   `lineStart`, `cyclomatic`, `sloc.physical`), the pinned module options
   and the parser plugins again.
4. Re-run the smoke test on both platforms
   (`scripts/release_image.sh build js_complexity` then
   `smoke-test js_complexity`). If a tool's output shape, a pinned option or
   a fixture result changed (for jscpd, also the HTML file name and the
   staged-name rewrite), update this doc, the entrypoint, the Python
   parser and the smoke-test checks in the same change. Update the versions
   table in this doc.
5. Release as usual: bump with `scripts/bump-version.sh X.Y.Z` and push git
   tag `X.Y.Z`. The js_complexity image is published on every release tag,
   whether or not `docker/js_complexity/` changed.
