# Plan: module: remove a module's Docker images

Issue: [410-module-remove-a-module-s-docker-images.md](../../issues/410-module-remove-a-module-s-docker-images.md)

## Overview

Add an optional `images` key to `module.json` and an opt-in `--prune-images`
flag on `tingle module remove` and `tingle module install --replace`. With the
flag, tingle deletes the images the module declared (old version only, on an
update) with plain `docker image rm`. It keeps core images, images another
installed module declares, and images a container uses. It refuses before
deleting anything when Docker is unavailable. The default behaviour does not
change. The spec is updated first (`product-owner`), then the implementation
and tests (`shell`), then the user guide (`guide`).

## Agents involved

- [product-owner](product-owner.md)
- [shell](shell.md)
- [guide](guide.md)

`cli` has no work: `bin/tingle` is unchanged, and `tingle module` parsing lives
in `shell/module/main.sh` (owned by `shell`). `examples` has no work: there is
no `examples/module/` folder.

## Shared contracts

### `module.json` key

| Key | Required | Type | Rule | Owner |
|---|---|---|---|---|
| `images` | no | array of strings | each entry a non-empty Docker image reference (`<repo>[:<tag>]` or `<repo>@<digest>`). Read **only** by `--prune-images` (and displayed by `show`, #415). Never checked at install, `list`, load or run time. | #410 |

- A malformed value (not an array, or any entry that is not a non-empty string)
  never makes `install`, `list` or `check` fail. Pruning ignores the whole key
  and warns.
- An entry that starts with `-` is skipped with a warning. Every reference is
  passed to Docker after `--`.

### CLI surface

```
tingle module remove  [--check] [--force] [--prune-images] <name>
tingle module install [--check] [--replace [--force] [--prune-images]] (--path <dir> | <name> | <source>/<name>)
```

- Help line (both): `    --prune-images  Also remove the Docker images the module declared (see tingle module docs)`.
  For `install`: `With --replace: also remove the images the old version declared and the new one does not`.
- `install --prune-images` without `--replace` is a usage error (exit 2),
  with the message `--prune-images requires --replace`.
- Executor protocol (internal), with `<prune>` = `0|1` added **after** `<force>`:
  - `executor.sh remove <check> <force> <prune> <name>` (5 args)
  - `executor.sh install <check> <replace> <force> <prune> path <dir>` (7 args)
  - `executor.sh install <check> <replace> <force> <prune> name <source> <name>` (8 args)
- Request global: `MODULE_PRUNE_IMAGES` (`""` or `1`), declared empty in
  `install/module.sh`, like `MODULE_FORCE`.

### Messages

Every message goes through `module_refuse`/`module_warn`, so it starts with
`tingle module <verb>: ` and is sanitized. Removal lines go to stdout.

| When | Stream | Text |
|---|---|---|
| image removed | stdout | `Removed image <ref>` (`Would remove image <ref>` under `--check`) |
| image kept | stderr | `kept image <ref> (<reason>)`, where `<reason>` is one of `core image`, `used by module <other>`, `still declared by the new version`, `in use by a container`, `not present` |
| no key | stderr | `<name> declares no images; no image was removed` |
| malformed key | stderr | `module.json: images is not a list of strings; no image was removed` |
| `-` entry | stderr | `skipped image entry '<entry>': it starts with '-'` |
| Docker missing | stderr, exit 1, nothing deleted | `--prune-images needs Docker, which is not installed; retry without --prune-images` |
| daemon down/timeout | stderr, exit 1, nothing deleted | `--prune-images needs Docker, which is not running; start it or retry without --prune-images` |
| rm failed | stderr, exit 1 at the end (module stays removed/replaced) | `could not remove image <ref>; remove it with 'docker image rm <ref>'` |

### Exit codes (additions)

| Case | Status |
|---|---|
| `remove --prune-images` / `install --replace --prune-images`: done, every image removed or kept for a listed reason | 0 |
| same, Docker unavailable | 1, nothing deleted (module included) |
| same, some `docker image rm` failed for another reason | 1 (the module is already removed or replaced) |
| `--check` with `--prune-images` | the status the real run would have had |
| `install --prune-images` without `--replace` | 2 |

### Selection algorithm (normative for spec and code)

1. Read the module's declared `images` (for `remove`: `vendor/<name>/module.json`,
   or the `.tingle-old` folder under a simulated recovery. For `install --replace`:
   the **installed** version's file, plus the new tree's for step 3c). Read it
   after the drift guard passes, and before anything is deleted or written.
2. Docker preflight: `command -v docker`, then `docker info` with a 10 s
   timeout. This runs also under `--check`, and only when there is at least
   one candidate.
3. Keep a candidate when:
   a. its image ID (`docker image inspect --format '{{.Id}}' -- <ref>`) cannot
      be read → `not present`;
   b. its ID belongs to a local image of a core repository (`darthjee/tingle`
      or `darthjee/tingle_*`, with or without a `docker.io/` prefix), found
      from one `docker image ls --no-trunc --format '{{.Repository}}\t{{.ID}}'`
      → `core image`;
   c. on update, its ID is also the ID of an image the new version declares →
      `still declared by the new version`;
   d. its ID is the ID of an image declared by another installed module
      (`vendor/<other>/module.json`, for valid names only, never dot-prefixed
      folders) → `used by module <other>`;
   e. `docker ps -a -q --filter ancestor=<id>` prints anything →
      `in use by a container`.
4. After the module is removed (or replaced), run `docker image rm -- <ref>`
   for each candidate left. Never `-f`, never `prune`.
