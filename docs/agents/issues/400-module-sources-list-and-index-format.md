# Issue: module: sources list and index format

## Description
Specify the **sources** that tingle's local module catalog (#369) is built from, in the style of apt's sources list (parent #364).

Several properties of the format are already fixed by other decisions and are inputs here, not open choices:

- [`catalog.md` → Requirements on #400](../specs/module/catalog.md#requirements-on-400) (#369): source names follow the module name pattern; `path` and `default` are reserved; each index declares a `format` version and an unknown major rejects the whole index; source URLs carry no credentials; entries carry `version`, `url` and `sha256`.
- Integrity (#370): `version` is an exact semver-like version (never `latest`); `sha256` is 64 hex characters, accepted in any case and stored in lowercase; SHA-256 only, with no algorithm negotiation.
- Curation (#371): the default source is a file in the tingle repository, not a separate repository; `source add` prints the [`source add` trust notice](../specs/module/README.md#trust-notices) once, on stderr.
- CLI surface (#389): exit statuses 0 / 1 / 2; source names in completion were deferred to #400 and #401.

## Problem
#369 decides that tingle keeps a local catalog of available modules, fetched from a list of sources. The specs do not yet say what a source is or what it serves. Four open questions in [README.md → Open questions](../specs/module/README.md#open-questions) are assigned to #400: source and index format, index versions, ambiguous names and private sources.

## Expected Behavior
A new spec, `docs/agents/specs/module/sources.md`, specifies everything below. The work also:

- moves the four #400 open questions to **Resolved** in `README.md` and removes the inline `> **Open question:**` markers that point at #400 in `README.md` and `catalog.md`;
- updates the `source …` row of the subcommand table so that its implementation points at the implementation issue spawned under #364, not at #400.

### Out of scope
- The local catalog and how it is refreshed (#369, implemented by #401).
- Integrity beyond the index `sha256` (#370), curation of the default source (#371) and signing (#372).
- Private-source authentication, disabling the default source and version pinning (all deferred, see above).
- Source names in shell completion.
- Any code change. This issue writes the spec. The `source` subcommands (and the index validation shared with #401) are implemented in a separate issue spawned under #364.

## Solution

### Source files

| File | Owner | Shipped |
|---|---|---|
| `sources/default.json` | the release, replaced by `tingle update` | yes |
| `sources/vendor/<name>.json` | the user, through `tingle module source add` | no (git-ignored, refused by the release guard) |

- A source file is a JSON object: `{ "format": 1, "url": "https://…" }`.
- **The source name is the file name without `.json`. The file does not repeat it**, so a file name and a `name` field can never disagree.
- `format` is an integer. Fields may be added within the same `format`, and readers ignore unknown fields. Removing a field or changing its meaning bumps `format`.
- `url` must start with `https://`, contain no userinfo (`user:token@`), no whitespace and no control character. A query string is allowed.
- A source file in `sources/vendor/` is **invalid** if any of these is true. An invalid file is skipped with a warning on stderr by every reader (`source list`, `refresh`, `install`, `show`), and is never fatal:
  - its name fails the module name pattern;
  - its name is reserved (`default`, `path`);
  - it is not valid JSON;
  - its `format` is unknown;
  - its `url` breaks the rules above.
- Source names live in their own namespace: a source name may match a module or a command name.
- Order: `default` first, then the added sources sorted with `LC_ALL=C`. The order is used only for display. Resolution never depends on it (see [Ambiguous names](#ambiguous-names)).

### Index format

```json
{
  "format": 1,
  "modules": [
    { "name": "foo", "version": "1.2.0", "url": "https://…/foo-1.2.0.zip", "sha256": "…64 hex…" }
  ]
}
```

- The top level is an object with an integer `format` and a `modules` array. An unknown `format` rejects the whole index, as do a missing field and a wrong type.
- **Entries are an array, not an object keyed by name.** jq keeps the last of two duplicate keys without complaint (README → duplicate keys), which would silently hide a duplicate. An array lets tingle detect duplicates.
- Each entry has these fields:
  - `name` follows the module name pattern;
  - `version` follows the version grammar below;
  - `url` is HTTPS with no credentials, may point anywhere (GitHub releases, a CDN), and must point to immutable content (a rule for authors; tingle does not detect a mutable URL);
  - `sha256` is 64 hex characters.
- **Unknown fields, top-level or per entry, are ignored** within the same `format`. A `signature` field is therefore accepted and has no meaning (see README → Signing). An optional field (for example a `description` for a future `search`) can be added later without a format bump.
- **Version grammar:** SemVer 2.0.0, `MAJOR.MINOR.PATCH` with no leading zeros, optionally followed by `-<pre-release>` and `+<build>` in SemVer's identifier syntax. It is checked as an anchored regular expression. `latest`, `stable`, `main` and the empty string fail it.
- The all-or-nothing rule of [catalog.md → Refresh edge cases](../specs/module/catalog.md#refresh-edge-cases) applies: one invalid entry rejects the whole index, and the previous copy is kept.
- **Size cap:** an index larger than 1 MiB is rejected (`curl --max-filesize 1048576`, plus a size check after download, because a chunked response can get past `--max-filesize`). At about 200 bytes per entry, that leaves room for some 5,000 entries.

### Index versions

**Decision: `format: 1` lists at most one version per module. Pinning stays reserved.**

- A `name` that appears twice in one index rejects the whole index.
- `install <name>@<version>` and `<source>/<name>@<version>` stay refused with the existing "pinning is not supported yet" message ([catalog.md → Install argument](../specs/module/catalog.md#install-argument)).
- **Room for more:** `modules` is already an array of `{name, version, …}` entries, so a later format can allow several entries per name (with distinct versions) without changing its shape. Pinning is **deferred** (no issue yet). It will need SemVer precedence (pre-release ordering) and a rule for what a bare name selects. Both belong to that later design.
- #378's deferred "`list` flags updates" is unblocked: with one version per name, "an update exists" means the index `version` differs from the recorded `version`.

### Default source

**Decision: the default index is a file in the tingle repository, fetched through a raw URL pinned to the release tag.**

- `sources/default.json` is an ordinary source file (`format`, `url`) under the reserved name `default`:
  `{ "format": 1, "url": "https://raw.githubusercontent.com/darthjee/tingle/v<X.Y.Z>/sources/index/default.json" }`.
- The index lives at `sources/index/default.json` in the repository. While the default source holds no modules, it is `{ "format": 1, "modules": [] }`.
- **Release mechanism:**
  1. The release build builds each default-source module zip and computes its `sha256`.
  2. It writes the index and the tagged URL into `sources/default.json`, then commits.
  3. It tags that commit and uploads the same zips as assets of that release, so each entry's `url` is `https://github.com/darthjee/tingle/releases/download/v<X.Y.Z>/<name>-<version>.zip`.
  4. Because the zips are uploaded after they were hashed, the committed hashes match the uploaded bytes.
- Why it is pinned to the tag:
  - The index a tingle install sees matches its own release, so an older tingle never meets a newer index `format`.
  - Retiring or fixing a module takes effect after `tingle update` then `refresh`, as [catalog.md → Trust](../specs/module/catalog.md#trust) already says.
  - Both the index URL and the zip URLs are immutable per release.
- Rejected:
  - `releases/latest/download/index.json`: a format bump would break every older install;
  - a raw file on `main`: unreleased changes would reach users, against "released with tingle".
- `default` cannot be removed with `source remove`, and `sources/vendor/default.json` is invalid (reserved name).
- Disabling the default source is **deferred** (no issue yet). A user who edits `sources/default.json` by hand loses the edit at the next `tingle update`, and the guide says so.
- The exact build steps belong to the implementation issue (`scripts/release_cli.sh`). `sources/index/` ships harmlessly with `sources/` and is never read by tingle from disk: the index is always fetched.

### Ambiguous names

**Decision: a bare name offered by two or more sources is refused. It must be written `<source>/<name>`.** No source silently wins, and the default source gets no priority.

- A bare `install <name>` or `show <name>` that matches exactly one source resolves to it.
- A bare name that matches several sources is refused with status 1. The message lists every candidate as `<source>/<name>` with its version.
- `install --replace <name>` follows the same rule. It does not fall back to the installed copy's recorded origin, so a replacement never changes source without the user saying so.
- `<source>/<name>` always narrows the lookup to that one source, ambiguous or not.
- Why:
  - The trust model ([catalog.md → Trust](../specs/module/catalog.md#trust)) already relies on this rule to keep an added source from silently replacing a default-source module.
  - It also covers the reverse case: a later release adds a default-source module under a name the user already installs from an added source.
  - Rejected: "first source in order wins". Resolution would depend on source order, and adding a source could silently change what a bare name installs.
  - Rejected: "the default source wins". This is safe against shadowing, but a `tingle update` could still silently change what a bare name resolves to.

### Private sources

**Decision: deferred (no issue yet). Only public HTTPS sources are supported.**

- The no-credentials-in-URL rule stands, and `curl -q` keeps `~/.netrc` and `~/.curlrc` out of the fetch.
- A future design (for example a token in an environment variable named per source, or an opt-in `--netrc`) needs no change to the source format: it adds an optional field within `format: 1`.
- The open question moves to **Resolved** as "not supported; deferred".

### `tingle module source` subcommands

```
tingle module source list
tingle module source add <name> <url>
tingle module source remove <name>
```

- **`list`** prints one line per valid source to stdout: `<name>\t<url>\t<fetched_at|never>`. `fetched_at` comes from `sources/cache/<name>.json`. Lines follow the display order, and invalid files are warned about on stderr. Exit 0.
- **`add <name> <url>`**:
  - **Checks:** it validates the name (pattern; not `default` or `path`) and the URL (rules above). A name that already exists is refused with status 1; remove it first (no `--replace` in v1).
  - **Effects:** it creates `sources/vendor/` if needed and writes the file atomically (temporary file, rename). It prints the `source add` trust notice once on stderr, then a hint to run `tingle module refresh <name>`. Exit 0.
  - **No network.** `add` never fetches the index. `refresh` is the only network step, so `add` works offline and reports nothing about a URL it never tried.
- **`remove <name>`**:
  - **Refusals:** `default` is refused, and so is an unknown name (both status 1).
  - **Effects:** it deletes `sources/vendor/<name>.json` and `sources/cache/<name>.json`.
  - **Installed modules are left alone.** Modules installed from the source keep their recorded origin. A later `install --replace` of a bare name then resolves through the remaining sources.
- **Errors:** a missing or extra argument, or an unknown `source` verb, is a usage error (status 2), per #389.
- **Completion:** `completion.sh` gains the `source` verb and its `list|add|remove` subverbs. **Source names stay out of completion**, because the existing rule that completion never reads `sources/` or the cache stands.
- `source` subcommands never read or write `vendor/` or `commands/vendor/`.

### Edge cases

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

### Backward compatibility
- New subcommands only. No existing command, exit code or output changes.
- `sources/default.json` joins the release allowlist, and the existing `.gitignore` entries and the release guard (#452) already cover `sources/vendor/` and `sources/cache/`.
- Format evolution:
  - adding a field: same `format`, and older readers ignore it;
  - removing a field or changing its meaning: `format` bump.
- An older tingle that meets a newer index `format` rejects that index on `refresh`, keeps its previous copy and suggests `tingle update`.

### Performance & security
- The loader, `--help` and completion never read `sources/` (unchanged).
- `source add|remove|list` do no network I/O.
- HTTPS only, `curl -q`, no credentials, URLs validated before they reach `curl`, values never `eval`ed (catalog.md → Hardening).
- The 1 MiB index cap bounds memory and `jq` time.
- Source names pass the module name pattern before they are used in any path (`sources/vendor/<name>.json`, `sources/cache/<name>.json`).

### Testing strategy
The tests run in the shell test harness (#421) with the fake `curl` of [catalog.md → Tests](../specs/module/catalog.md#tests):

- `source add` / `remove` / `list`:
  - success paths;
  - every refusal in the edge-case table;
  - the trust notice is printed once on stderr;
  - `add` never calls `curl` (call log);
  - the atomic write leaves no temporary file.
- Source-file validation: the name pattern, reserved names, bad JSON, unknown `format`, bad URLs, unknown fields ignored.
- Index validation, as a table-driven test:
  - version grammar: valid SemVer, pre-release and build; refused `latest`/`LATEST`, `1.2`, `01.2.3`, `v1.2.3`, empty;
  - `sha256` length and case;
  - a duplicate `name`;
  - unknown fields ignored;
  - unknown `format`;
  - size cap.
- Ambiguity: a single match resolves; two sources (including `default`) refuse a bare name and list the candidates; `<source>/<name>` narrows; `--replace` follows the same rule.
- Updater and release tests: `sources/default.json` ships and is replaced by `tingle update`; `sources/vendor/` and `sources/cache/` survive an update.

## Benefits
- Closes the four #400 open questions (source and index format, index versions, ambiguous names, private sources) that block the catalog implementation (#401) and `show` (#415).
- Unblocks #378's deferred "`list` flags updates" (one version per name).
- Keeps the trust model intact: no source silently shadows another, the default index is pinned to the release that ships it, and adding a source never touches the network.
- Leaves room to grow (pinning, private sources, optional index fields) without reshaping either format.

Related: #369, #370, #371, #372, #378, #389, #401.

Responsible agent: `product-owner`, with input from `shell` and `cli`.
