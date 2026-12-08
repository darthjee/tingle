# Spec: sources list and index format

Part of [`tingle module`](README.md) (parent
[#364](https://github.com/darthjee/tingle/issues/364)).

Spec issue: [#400](https://github.com/darthjee/tingle/issues/400).
Implementation: the implementation sub-issue (to be spawned under #364).

The shared contracts are in [README.md](README.md). This feature comes before
the [catalog](catalog.md) ([#401](https://github.com/darthjee/tingle/issues/401))
in the [merge order](README.md#merge-order): the catalog reads the sources and
validates the indexes that this spec defines, and the index validation is
shared between the two.

## Scope

This spec covers:

- what a source is, and the file that declares it;
- the index a source serves;
- how many versions of a module an index lists;
- tingle's default source;
- how a name offered by several sources is resolved;
- private sources (deferred);
- `tingle module source list|add|remove`.

The local catalog, `tingle module refresh`, install by name and the fetch step
stay in [catalog.md](catalog.md). This format meets every constraint listed in
[catalog.md → Requirements on #400](catalog.md#requirements-on-400).

## Source files

| File | Owner | Shipped |
|---|---|---|
| `sources/default.json` | the release, replaced by `tingle update` | yes |
| `sources/vendor/<name>.json` | the user, through `tingle module source add` | no (git-ignored, refused by the [release guard](README.md#release-guard)) |

A source file is a JSON object:

```json
{ "format": 1, "url": "https://…" }
```

- **The source name is the file name without `.json`. The file does not repeat
  it**, so a file name and a `name` field can never disagree.
- `format` is an integer. Fields may be added within the same `format`, and
  readers ignore unknown fields. Removing a field or changing its meaning bumps
  `format`.
- `url` must:
  - start with `https://`;
  - contain no userinfo (`user:token@`): the authority, between `https://` and
    the next `/`, `?` or `#`, holds no `@`;
  - contain no whitespace and no control character.

  A query string is allowed.
- Source names follow the [module name pattern](README.md#naming)
  (`^[a-z][a-z0-9-]*$`), so they cannot contain `/` or `@`.
- `default` and `path` are reserved: `default` is tingle's
  [default source](#default-source), and both are
  [origin](catalog.md#origin-and-trust-notice) values.
- Source names live in their own namespace: a source name may match a module or
  a command name.

### Invalid source files

A source file in `sources/vendor/` is **invalid** if any of these is true:

- its name fails the module name pattern;
- its name is reserved (`default`, `path`);
- it is not valid JSON, or not a JSON object;
- its `format` is missing, not an integer, or unknown;
- its `url` is missing, not a string, or breaks the URL rules above.

Every reader (`source list`, `refresh`, `install`, `show`) skips an invalid
file with a warning on stderr. An invalid file is never fatal: the other
sources still work.

### Order

`default` comes first, then the added sources sorted with `LC_ALL=C`. The order
is used only for display. Resolution never depends on it (see
[Ambiguous names](#ambiguous-names)).

## Index format

A source's `url` serves an index:

```json
{
  "format": 1,
  "modules": [
    { "name": "foo", "version": "1.2.0", "url": "https://…/foo-1.2.0.zip", "sha256": "…64 hex…" }
  ]
}
```

- The top level is an object with an integer `format` and a `modules` array.
  An unknown `format`, a missing field or a wrong type rejects the whole index.
- **Entries are an array, not an object keyed by name.** `jq` keeps the last of
  two duplicate keys without complaint (see
  [Module metadata](README.md#module-metadata)), which would silently hide a
  duplicate. An array lets tingle detect duplicates (see
  [Index versions](#index-versions)).
- Each entry is an object with these fields, all required strings:
  - `name` follows the [module name pattern](README.md#naming);
  - `version` follows the [version grammar](#version-grammar);
  - `url` follows the same rules as a source `url` (HTTPS, no credentials, no
    whitespace or control character). It may point anywhere (GitHub releases, a
    CDN), and must point to immutable content. That is a rule for authors:
    tingle does not detect a mutable URL (see
    [catalog.md → Install by name edge cases](catalog.md#install-by-name-edge-cases));
  - `sha256` is exactly 64 hex characters (`^[0-9a-fA-F]{64}$`), accepted in
    any case and stored in lowercase. The hash is SHA-256, with no algorithm
    negotiation: another algorithm needs a new `format`.
- **Unknown fields, top-level or per entry, are ignored** within the same
  `format`. A `signature` field is therefore accepted and has no meaning (see
  [Signing](README.md#signing)). An optional field (for example a
  `description` for a future `search`) can be added later without a `format`
  bump.
- **All or nothing:** the rule of
  [catalog.md → Refresh edge cases](catalog.md#refresh-edge-cases) applies. One
  invalid entry rejects the whole index, and the previous copy is kept.
- **Size cap:** an index larger than 1 MiB is rejected, and the previous copy
  is kept. The fetch passes `curl --max-filesize 1048576`, and the size is
  checked again after the download, because a chunked response can get past
  `--max-filesize`. At about 200 bytes per entry, that leaves room for some
  5,000 entries.

### Version grammar

`version` is a [SemVer 2.0.0](https://semver.org/spec/v2.0.0.html) version:
`MAJOR.MINOR.PATCH` with no leading zeros, optionally followed by
`-<pre-release>` and `+<build>` in SemVer's identifier syntax. It is checked as
this anchored regular expression:

```
^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)(-(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*)(\.(0|[1-9][0-9]*|[0-9]*[a-zA-Z-][0-9a-zA-Z-]*))*)?(\+[0-9a-zA-Z-]+(\.[0-9a-zA-Z-]+)*)?$
```

| Accepted | Refused |
|---|---|
| `1.2.3` | `latest`, `LATEST`, `stable`, `main` |
| `0.1.0` | `1.2` |
| `1.0.0-rc.1` | `01.2.3` |
| `1.0.0-alpha-1` | `v1.2.3` |
| `1.0.0+build.5` | `1.0.0-01` |
| `1.0.0-beta.2+sha.abc123` | the empty string |

## Index versions

**`format: 1` lists at most one version per module. Pinning stays reserved.**

- A `name` that appears twice in one index rejects the whole index, and the
  previous copy is kept.
- `install <name>@<version>` and `<source>/<name>@<version>` stay refused with
  the existing "pinning is not supported yet" message (see
  [catalog.md → Install argument](catalog.md#install-argument)).
- **Room for more:** `modules` is already an array of `{name, version, …}`
  entries, so a later `format` can allow several entries per name (with
  distinct versions) without changing its shape. Pinning is
  [deferred](#deferred). It will need SemVer precedence (pre-release ordering)
  and a rule for what a bare name selects; both belong to that later design.
- With one version per name, "an update exists" for an installed module means
  that the index `version` differs from the `version` in its
  [integrity record](README.md#integrity-record). This unblocks the "`list`
  flags updates" work deferred by
  [#378](https://github.com/darthjee/tingle/issues/378) (see
  [Version visibility](README.md#version-visibility)).

## Default source

**The default index is a file in the tingle repository, fetched through a raw
URL pinned to the release tag.**

- `sources/default.json` is an ordinary source file under the reserved name
  `default`:

  ```json
  { "format": 1, "url": "https://raw.githubusercontent.com/darthjee/tingle/v<X.Y.Z>/sources/index/default.json" }
  ```

- The index lives at `sources/index/default.json` in the repository. While the
  default source holds no modules, it is:

  ```json
  { "format": 1, "modules": [] }
  ```

- `sources/index/` ships harmlessly with `sources/` and is never read by tingle
  from disk: the index is always fetched.

### Release mechanism

1. The release build builds each default-source module zip and computes its
   `sha256`.
2. It writes the index, and the tagged URL into `sources/default.json`, then
   commits.
3. It tags that commit `v<X.Y.Z>` and uploads the same zips as assets of that
   release, so each entry's `url` is
   `https://github.com/darthjee/tingle/releases/download/v<X.Y.Z>/<name>-<version>.zip`.
4. Because the zips are uploaded after they were hashed, the committed hashes
   match the uploaded bytes.

The exact build steps (`scripts/release_cli.sh`) belong to the implementation
sub-issue. `sources/default.json` joins the release zip allowlist.

### Why the tag is pinned

- The index a tingle install sees matches its own release, so an older tingle
  never meets a newer index `format`.
- Retiring or fixing a module takes effect after `tingle update` then
  `refresh`, as [catalog.md → Trust](catalog.md#trust) already says.
- Both the index URL and the zip URLs are immutable per release.

Rejected:

| Alternative | Why |
|---|---|
| `releases/latest/download/index.json` | A `format` bump would break every older install. |
| A raw file on `main` | Unreleased changes would reach users, against "released with tingle". |

### Removing or disabling it

- `default` cannot be removed with `source remove`, and
  `sources/vendor/default.json` is invalid (reserved name).
- Disabling the default source is [deferred](#deferred). A user who edits
  `sources/default.json` by hand loses the edit at the next `tingle update`, and
  the guide says so.

## Ambiguous names

**A bare name offered by two or more sources is refused. It must be written
`<source>/<name>`.** No source silently wins, and the default source gets no
priority.

- A bare `install <name>` or `show <name>` that matches exactly one source
  resolves to it.
- A bare name that matches several sources is refused with status 1. The
  message lists every candidate as `<source>/<name>` with its version.
- `install --replace <name>` follows the same rule. It does not fall back to
  the installed copy's recorded origin, so a replacement never changes source
  without the user saying so.
- `<source>/<name>` always narrows the lookup to that one source, ambiguous or
  not.

Why:

- The trust model ([catalog.md → Trust](catalog.md#trust)) relies on this rule
  to keep an added source from silently replacing a default-source module.
- It also covers the reverse case: a later release adds a default-source module
  under a name the user already installs from an added source.

Rejected:

| Alternative | Why |
|---|---|
| The first source in order wins | Resolution would depend on source order, and adding a source could silently change what a bare name installs. |
| The default source wins | Safe against shadowing, but a `tingle update` could still silently change what a bare name resolves to. |

## Private sources

**Deferred. Only public HTTPS sources are supported.**

- The no-credentials-in-URL rule stands, and `curl -q` keeps `~/.netrc` and
  `~/.curlrc` out of the fetch.
- A future design (for example a token in an environment variable named per
  source, or an opt-in `--netrc`) needs no change to the source format: it adds
  an optional field within `format: 1`.

## `tingle module source`

```
tingle module source list
tingle module source add <name> <url>
tingle module source remove <name>
```

`source` subcommands never read or write `vendor/` or `commands/vendor/`, and
never use the network.

### `source list`

- Prints one line per valid source to stdout:
  `<name>\t<url>\t<fetched_at|never>`.
- `fetched_at` comes from `sources/cache/<name>.json`; `never` is printed when
  the source has no cache file.
- Lines follow the [display order](#order).
- Invalid files are skipped with a warning on stderr.
- With no `sources/vendor/` folder, only `default` is listed.
- Exit 0.

### `source add <name> <url>`

- **Checks:**
  - the name follows the module name pattern and is not `default` or `path`;
  - the URL follows the [URL rules](#source-files);
  - a name that already exists is refused; remove it first (there is no
    `--replace` in v1).

  Each refusal exits 1 and writes nothing.
- **Effects:**
  - creates `sources/vendor/` if needed;
  - writes `sources/vendor/<name>.json` as `{ "format": 1, "url": "<url>" }`
    atomically (temporary file, then rename);
  - prints the [`source add` trust notice](README.md#trust-notices) once on
    stderr, then a hint to run `tingle module refresh <name>`.
- Exit 0.
- **No network.** `add` never fetches the index. `refresh` is the only network
  step, so `add` works offline and reports nothing about a URL it never tried.

### `source remove <name>`

- **Refusals:** `default` is refused, and so is an unknown name. Both exit 1.
- **Effects:** deletes `sources/vendor/<name>.json` and
  `sources/cache/<name>.json`.
- **Installed modules are left alone.** Modules installed from the source keep
  their recorded origin. A later `install --replace` of a bare name then
  resolves through the remaining sources.
- Exit 0.

### Usage errors

A missing or extra argument, or an unknown `source` verb, is a usage error
(status 2), per [Exit codes](README.md#exit-codes) and
[Usage errors and help](README.md#usage-errors-and-help)
([#389](https://github.com/darthjee/tingle/issues/389)).

### Completion

`completion.sh` gains the `source` verb and its `list|add|remove` subverbs.
**Source names stay out of completion**: the rule that completion never reads
`sources/` or the cache stands (see [Completion](README.md#completion)).

## Edge cases

| Case | Behaviour |
|---|---|
| `add` with an existing name | Refused (1); remove it first |
| `add default` / `add path` | Refused (1): reserved |
| `add` with an `http://`, `user:pass@` or non-URL argument | Refused (1) |
| `remove default` | Refused (1) |
| `remove` of a source that has installed modules | Allowed; installed modules untouched |
| `sources/vendor/` missing | `list` shows only `default`; `add` creates the folder |
| A source file edited by hand into something invalid | Skipped with a warning on stderr by every reader |
| `sources/default.json` missing or invalid (broken install) | Warning on stderr; the other sources still work; `tingle update` restores it |
| Index over 1 MiB | Rejected; previous copy kept |
| The same `name` twice in one index | Whole index rejected |
| Unknown fields in a source file or an index | Ignored |

## Trust and hardening

The trust model and the hardening rules of
[catalog.md → Trust and hardening](catalog.md#trust-and-hardening) apply. In
addition:

- The loader, `--help` and completion never read `sources/` (unchanged).
- `source add|remove|list` do no network I/O.
- Every fetch is HTTPS only, runs `curl -q`, and carries no credentials. URLs
  are validated before they reach `curl`, and values are never `eval`ed.
- The 1 MiB index cap bounds memory and `jq` time.
- Source names pass the module name pattern before they are used in any path
  (`sources/vendor/<name>.json`, `sources/cache/<name>.json`).

## Backward compatibility

- New subcommands only. No existing command, exit code or output changes.
- `sources/default.json` joins the release allowlist. The existing
  `.gitignore` entries and the [release guard](README.md#release-guard)
  ([#452](https://github.com/darthjee/tingle/issues/452)) already cover
  `sources/vendor/` and `sources/cache/`.
- Format evolution:
  - adding a field: same `format`, and older readers ignore it;
  - removing a field or changing its meaning: `format` bump.
- An older tingle that meets a newer index `format` rejects that index on
  `refresh`, keeps its previous copy and suggests `tingle update`.

## Tests

These tests run in the [shell test harness](README.md#test-harness), with the
fake `curl` of [catalog.md → Tests](catalog.md#tests).

- `source add` / `remove` / `list`:
  - success paths;
  - every refusal in the [edge-case table](#edge-cases);
  - the trust notice is printed once on stderr, and later installs from that
    source print nothing;
  - `add` never calls `curl` (checked in the call log);
  - the atomic write leaves no temporary file.
- Source-file validation: the name pattern, reserved names, bad JSON, unknown
  `format`, bad URLs, unknown fields ignored.
- Index validation, as a table-driven test:
  - version grammar: valid SemVer, pre-release and build accepted; `latest`,
    `LATEST`, `1.2`, `01.2.3`, `v1.2.3` and the empty string refused;
  - `sha256` length and case;
  - a duplicate `name`;
  - unknown fields ignored;
  - unknown `format`;
  - size cap.
- Ambiguity: a single match resolves; two sources (including `default`) refuse
  a bare name and list the candidates; `<source>/<name>` narrows; `--replace`
  follows the same rule.
- Updater and release tests: `sources/default.json` ships and is replaced by
  `tingle update`; `sources/vendor/` and `sources/cache/` survive an update.

## Deferred

None of these has an issue yet:

- **Pinning** (`<name>@<version>`) and several versions per name in an index
  (see [Index versions](#index-versions)).
- **Private sources** and their authentication (see
  [Private sources](#private-sources)).
- **Disabling the default source** (see
  [Removing or disabling it](#removing-or-disabling-it)).
- **Source names in shell completion** (see [Completion](#completion)).
