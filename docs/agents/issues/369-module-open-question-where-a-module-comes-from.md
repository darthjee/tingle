# Issue: module: open question — where a module comes from

## Description
Resolve one of the open questions of the module design (parent #364): **distribution**.

Where a module is acquired from: a git URL, a zip with a checksum, a central registry, or local paths only. The first `tingle module install` (#364) only accepts a local directory.

The specs written by #367 under `docs/agents/specs/module/` list this question as unresolved in the `README.md` `## Open questions` section, and mark it inline with `> **Open question:**` wherever a feature spec depends on it.

Depends on #367.

## Problem
The specs under `docs/agents/specs/module/` still mark distribution as an open question, and describe `tingle module install <source>` as accepting only a local directory. Until the answer below becomes normative text, the `install` usage (#395), the fetch step before the install guard chain, and the trust model stay unsettled. In particular, #395 must ship the final argument shape (`--path`) from day one, so that installing by name can be added later without a breaking change.

## Expected Behavior
- **New spec `docs/agents/specs/module/catalog.md`** holding the decided material below: the refresh command and the cache, install by name, the fetch step contract, edge cases and tests. Future work is listed there: the `search` and `show` subcommands (no issue yet), and `list` flagging updates (#378).
- **`module-install.md`:**
  - The usage becomes `install --path <dir>` and `install <name>` / `install <source>/<name>`, with `@version` reserved and URLs refused.
  - The first version (#395) accepts only `--path` and refuses a bare argument with "install by name is not supported yet".
  - The "remote location → refused" row is rewritten.
  - The `#369` open-question marker is removed.
- **`install-guard.md`:** the `#369` marker and "until #369 says otherwise, the only source is a local directory" are replaced by a link to the fetch step in `catalog.md`.
- **`README.md`:**
  - The scope line drops "acquiring a module from a remote source".
  - `catalog.md` is added to the feature specs table and the merge order.
  - The layout table gains `sources/default.json`, `sources/vendor/` and `sources/cache/`.
  - The trust model gains the source-trust paragraph, the extended shared-install warning and the known limitations.
  - The Downgrading section gains the `sources/` line.
  - The `#369` marker in the trust model is removed.
  - The `## Open questions` Distribution row is replaced by a link to this issue and its outcome.
- **The new top-level `sources/` folder** (`default.json`, `vendor/`, `cache/`) is owned by the **`shell`** agent, which owns the installer-side code that reads and writes it. The specs record this. The implementation issue adds `sources/` to `AGENTS.md`'s list of allowed non-code folders and to the `shell` agent's scope.
- **The implementation issue** for the catalog, `refresh` and install by name is spawned under #364 as part of this issue's spec PR, once `catalog.md` exists, so it can link the final spec. It depends on #395 and on #400 (both spec and implementation).

## Related
- #400: the sources list and the index format. It must have:
  - source names that follow the module name pattern;
  - a `format` version on each index;
  - no credentials in source URLs;
  - index entries that carry `version`, `url` and `sha256`.
- #395: ships `--path` only at first.
- #370 (integrity), #371 (curation), #372 (signing, including rollback and freeze attacks), #378 (version visibility), #381 (how a replacement is requested), #382 (test harness), #385 (zip and source tree layout), #386 (locking), #391 (metadata and origin), #392 (release guard for `sources/vendor/` and `sources/cache/`).

## Out of scope
- Any code change; this issue changes only the specs.
- The format of the sources and their index, the default source and `tingle module source` (#400).
- The `search` and `show` subcommands.
- The other open questions, each of which has its own issue under #364.

Responsible agent: `product-owner`, with input from `shell` and `cli` where the answer touches the loader, the installer or the hub.

## Solution
**apt-like sources and a local catalog.** Tingle ships a list of sources and the user can add more (the format belongs to #400). `tingle module refresh` fetches each source's index into a local catalog. `tingle module install <name>` resolves the name through that catalog, downloads the zip, checks its `sha256` and hands the unpacked tree to the unchanged guard chain. A local directory is installed with `tingle module install --path <dir>`. The decisions and their reasons are recorded in the subsections below.

### Alternatives considered
- **Local paths only (defer).** This is the current first version. It stays supported through `--path` (see [Install argument](#install-argument-decided)).
- **Git URL or zip URL passed directly to `install`.** Rejected as the main model: the user has to find and paste URLs, and there is no discovery.
- **apt-like sources (chosen).** Tingle ships a list of sources and the user can add more. Each source is a live URL (a server, a raw file in a GitHub repo, and so on) that serves an index of modules. Tingle keeps a **local catalog** built from those indexes.

### Split
- The format of the sources and their index, tingle's default source, and `tingle module source list|add|remove` belong to **#400**.
- This issue covers the **local catalog**: refreshing it from the sources, storing it, and how `install` resolves a module name through it.

### Install argument (decided)
```
tingle module install --path <dir>                # local directory
tingle module install <name>                      # catalog lookup
tingle module install <source>/<name>             # catalog lookup, one source only
tingle module install <name>@<version>            # reserved: pinning
```
- **A local directory needs `--path`.** A bare argument is always a catalog name, never a folder, so what gets installed never depends on the current directory. This changes the specced `tingle module install <source>` usage to `tingle module install --path <dir>`. Nothing is implemented yet (#395 is not merged), so nothing breaks.
- Rejected alternatives: telling a path apart by its prefix (`/`, `./`, `../`, `~`, as `apt install ./foo.deb` does), and installing from a folder whenever one of that name exists (behaviour that depends on the current directory, and a stray folder could take the place of a catalog module).
- **Direct URLs are refused.** An argument starting with `https://`, `http://`, `git@` or another URL scheme is refused with a clear message pointing to sources (#400). The syntax stays free for a future version.
- **`@version` is reserved.** `<name>@<version>` and `<source>/<name>@<version>` are reserved for pinning. Until #400 decides whether an index lists several versions, an argument holding `@` is refused with a clear message.
- **Source names follow the module name pattern**, so they cannot contain `/` or `@`. `<source>/<name>@<version>` therefore parses unambiguously. Whether `<source>/<name>` is required or optional when two sources offer the same name is decided in #400.

### Local catalog (decided)
- `tingle module refresh [<source>]` fetches every source's index, or a single source's, and stores it locally. It is named `refresh` and not `update` so that it is not confused with `tingle update`, which updates tingle itself.
- Storage is one cached file per source (for example `sources/cache/<source>.json`) holding the fetched index plus `fetched_at` and `url`. Files are merged when the catalog is read. A source that fails to refresh keeps its previous copy, and removing a source deletes its file.
- Each file is written atomically (temporary file, check, rename). The cache lives in the install root, is git-ignored and is kept out of the release zip.
- If no catalog exists when `install <name>` runs, it refreshes once automatically. Otherwise it uses the cached catalog, however old, and never reaches the network to refresh it without being asked.
- `install <name>` resolves the name through the catalog and runs the [fetch step](#fetch-step-contract-decided).
- Later uses of the catalog, left to separate issues: `search` and `show` subcommands, and `list` flagging updates (#378).

### Fetch step contract (decided)
The fetch step only turns `<name>` into a local folder. From then on the install is exactly `install --path <folder>`, and the guard chain does not change. It reuses the installer's existing tools and patterns (`install/bootstrap.sh`, `install/update.sh`, `tingle_sha256` in `install/manifest.sh`).

| # | Step | On failure |
|---|---|---|
| 1 | Check the required tools: `curl`, `unzip`, `jq`, and `sha256sum` or `shasum`. That is the installer's own list, with no `wget` fallback. | refuse, nothing written |
| 2 | Look the name up in the catalog to get its source, version, zip URL and `sha256`. If no catalog exists, refresh once first. | not found: refuse and suggest `tingle module refresh`; ambiguous: the rule from #400 |
| 3 | Create a work folder with `mktemp -d "${TMPDIR:-/tmp}/tingle-module.XXXXXX"`, outside the install root. An EXIT/INT/TERM trap removes it on success, failure or signal. | — |
| 4 | Download with `curl -q -fsSL --proto =https --proto-redir =https --connect-timeout 10 --speed-limit 1024 --speed-time 30 -o <work>/module.zip <url>`. Only HTTPS is used, including redirects, and the user's `~/.curlrc` is ignored. | refuse |
| 5 | Check the file with `tingle_sha256` against the catalog's `sha256`. | refuse, saying the catalog may be stale; no automatic retry or refresh |
| 6 | Check the zip's contents before unpacking: list the entries (`unzip -Z`) and refuse an absolute path, a `..` component, or a symlink. | refuse |
| 7 | Unpack into `<work>/tree/`. | refuse |
| 8 | Hand the module tree to the guard chain, as `--path` would. | the guard chain's own rules |

- A partial download never reaches `vendor/`. The existing staging (`.tingle-new`/`.tingle-old`) still covers the write itself.
- A `sha256` mismatch is always fatal: tingle cannot tell a stale catalog from a tampered file.
- **No size cap** for now. Modules come from sources the user chose to trust; a cap can be added later.
- **Deferred:**
  - Which folder inside the unpacked zip is the module tree (the zip root, or a single top-level folder as in GitHub archives). This follows the source tree layout decided in #385.
  - Recording an installed module's source and version is left to #378 (version visibility) and #391 (metadata).
  - Locking against concurrent `install`, `remove` and `tingle update` is left to #386.

### Edge cases (decided)

**Refresh**

| Case | Behaviour |
|---|---|
| A source cannot be reached (offline, DNS failure, HTTP error) | That source keeps its previous cache file and the failure is reported. The other sources still refresh. |
| Refresh interrupted | The atomic rename leaves the old copy in place. A leftover temporary file is removed by the next refresh. |
| Index is not valid JSON, or has the wrong top-level shape | The whole index is rejected and the previous copy is kept. |
| Index holds any invalid entry (invalid module name, missing or malformed `sha256`, a non-HTTPS URL) | **The whole index is rejected** and the previous copy is kept. This is the same all-or-nothing rule the loader applies to a vendor map. |
| Some sources succeed and some fail | The successful sources are updated, and `refresh` **exits non-zero** so that scripts notice. |
| A cache file has no matching source file (the source was removed by hand) | It is ignored when the catalog is read, and deleted by the next `refresh`. |

**Install by name**

| Case | Behaviour |
|---|---|
| Offline with no catalog | The automatic refresh fails and the install is refused with the network error. No empty cache file is written. |
| Offline with a catalog | The lookup works, then the download fails: refused with "could not download". |
| A local cache file is corrupt | That source is ignored with a warning that suggests `refresh`. A corrupt file does not count as "no catalog", so it does not trigger the automatic refresh. |
| The automatic refresh partly fails but the name is found | The install goes ahead. |
| Zip URL no longer valid, or `sha256` mismatch | Refused, suggesting `refresh`. Tingle never refreshes automatically in this case. |
| Interrupted, disk full, or `TMPDIR` not writable | The trap removes the work folder; nothing reaches `vendor/`. |
| The zip holds no valid module tree | The guard chain refuses it, as it would with `--path`. |
| The module name in the downloaded tree differs from the catalog name | **Refused.** The names must match, so a source cannot install something under another name. |
| The name is already installed and no replacement was requested | **Refused before downloading.** The guard chain still checks again as the final authority. How a replacement is requested is #381's question. |

### Backward compatibility (decided)
- **`--path` from day one.** #395 ships `tingle module install --path <dir>` as its only form. It works without any configured source and skips sources, the catalog, the download and the `sha256` check. A bare argument is refused with "install by name is not supported yet". When #369/#400 are implemented, a bare `install <name>` starts working and no existing usage changes. #395's spec and issue are updated to match; #369 does not block #395.
- **Spec text that changes:**
  - `module-install.md`: lines 19 and 50 change from `install <source>` to `install --path <dir>`; line 53 ("a local directory… remote source not accepted") and line 144 ("remote location → refused") are rewritten.
  - `install-guard.md:50` ("until #369 says otherwise, the only source is a local directory") is replaced by a link to the fetch step.
  - `README.md:44` no longer lists "acquiring a module from a remote source" as out of scope, and its feature table row for `module-install.md` is updated.
- **The `sources/` folder and updates.**
  - `sources/default.json` ships in the release zip and is replaced by `tingle update`.
  - `sources/vendor/` and `sources/cache/` belong to the user: git-ignored, outside the update manifest, never hashed or pruned, the same as `vendor/` and `commands/vendor/`. If `sources` joins the release zip allowlist, those `.gitignore` entries are load-bearing.
  - The release guard (#392) should refuse them too.
- **Modules on disk** look the same whether installed by name or with `--path`, so there is no migration. Once #378/#391 record a module's origin, modules installed earlier report "origin unknown".
- **Downgrading** to a release without catalog support prunes `sources/default.json` and leaves `sources/vendor/`, `sources/cache/` and installed modules untouched. Updating forward again restores everything. The README's Downgrading section gains this line.
- **Cache layout across releases:** an unreadable cache file is treated as corrupt (warn and suggest `refresh`; see Edge cases), so the cache heals itself after a refresh.
- **Index format version (requirement for #400):** an index declares a format version (for example a top-level `format: 1`). An unknown major version rejects the whole index, under the all-or-nothing rule.

### Testing strategy (decided)
The tests for the implementation issue that this issue spawns. Where the tests live and what runs them is #382's question.

- **No network, and no test hook in tingle's code.** Tests put a fake `curl` ahead of the real one on `PATH`. It serves fixture files for known URLs, logs every call and its arguments, and fails on demand (404, timeout, HTTP error). HTTPS-only therefore stays truly enforced; there is no environment variable that allows `file://`.
- **The call log** lets tests check that `--proto =https --proto-redir =https` is always passed, that an install with an existing catalog does not refresh, and that an already-installed name fails before anything is downloaded.
- **A few real-TLS tests** run against a local HTTPS server with a self-signed certificate, trusted through `CURL_CA_BUNDLE`, to cover redirects (HTTPS to HTTP is refused) wherever the #382 harness can provide `openssl` and `python3`.
- **Fixtures are generated when the tests run** by a small `python3` script using `zipfile`, so no binary files are committed. It builds valid modules and malicious zips (`../` entries, absolute paths, symlinks). Hashes are computed when the fixtures are generated, and a wrong-hash fixture is derived from them.

**Refresh**
- Success writes one cache file per source.
- An unreachable source keeps its previous copy.
- Invalid JSON, a single bad entry, and an unknown `format` major version each reject the whole index and keep the previous copy.
- A partial failure exits non-zero, and the successful sources are updated.
- A cache file with no matching source is deleted.
- A leftover temporary file from an interrupted refresh is removed.

**Install by name**
- With no catalog, install refreshes once; with an existing catalog, it does not refresh (checked in the call log).
- A name that is not found is refused with a message suggesting `refresh`; an ambiguous name follows #400's rule.
- A 404 and a `sha256` mismatch are each refused, with nothing written.
- A zip with a `..` entry, an absolute path or a symlink is refused before unpacking.
- A module whose name differs from the catalog entry is refused.
- An already-installed name fails before downloading (checked in the call log).
- The work folder is gone after success, after each failure, and after SIGINT/SIGTERM.

**Argument**
- `https://…`, `git@…` and `name@1.0` are refused, each with its message.
- `--path` passes every existing guard chain test unchanged.
- A bare argument without catalog support (the first #395 version) gives "install by name is not supported yet".

### Performance & security (decided)
**Trust** (to be stated in the trust model in the specs README)
- Adding a source means trusting it to run code as the user. The index picks both the zip URL and its `sha256`, so a malicious source passes every check. The `sha256` protects only against a tampered or swapped zip (a compromised mirror, CDN or release host), not against the source itself.
- The zip may therefore be hosted somewhere other than the index (GitHub releases, a CDN). The index's hash pins it, so the security of the index is what matters.
- `sources/vendor/` and `sources/cache/` are as sensitive as `vendor/`: whoever can write them decides what `install <name>` downloads. The shared-install warning extends to both folders.
- #400's ambiguity rule (refuse unless written `<source>/<name>`) also stops an added source from silently taking the place of a module in the default source.
- Known limitations, left to #372 (signing): a source that serves an old or frozen index (a rollback or freeze attack) cannot be detected, and an index is only as trustworthy as the HTTPS connection it came over.

**Hardening**
- Module and source names are checked against the module name pattern before they are used in any path, including cache file names.
- A URL must start with `https://` before it reaches `curl`, so it can never be read as an option. Index values are never passed through `eval` or the shell.
- Every fetch runs `curl -q`, ignoring the user's `~/.curlrc`, which could add `--insecure` or relax the protocol limits. Proxy environment variables still apply.
- A source URL that contains credentials (`https://user:token@…`) is refused, so no secret is stored in a source file or shown by `source list`. Authentication to private sources is left to #400.
- Fixed timeouts, with no override setting:
  - every fetch: `--connect-timeout 10`;
  - index fetch: `--max-time 30`;
  - zip fetch: no total limit, aborted only if it stalls (`--speed-limit 1024 --speed-time 30`).

**Performance**
- The loader, `--help` and completion never read `sources/` or the cache, so tingle's startup is not affected. Only `tingle module …` subcommands read the catalog.
- There is no network access in everyday use: the only automatic refresh happens when no catalog exists.
- `refresh` fetches the sources one after another, which keeps output and failure reporting simple.
- Conditional requests (ETag, `If-Modified-Since`) are left for later.

## Benefits
- Modules can be discovered and installed by name, in the familiar apt model, while installing a local folder with `--path` keeps working.
- Everyday tingle commands never touch the network, and their startup cost does not change.
- Every downloaded zip is pinned by `sha256` and checked before unpacking, and the guard chain stays the single gate for what reaches `vendor/`.
- #395 can ship now with the final argument shape, so nothing breaks when installing by name arrives.
