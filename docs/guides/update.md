# `tingle update`

Update tingle: a web install to the latest or a pinned release, or a git
checkout with `git pull`.

## What it does

`tingle update` always updates the folder of the `tingle` you are running, and
names that folder at the start of its output:

```
Updating tingle in /home/you/.tingle
```

How it updates depends on how that folder was installed:

- **Web install**: one made with the one-line `curl | bash` installer
  described in the [Installation](../../README.md#installation) section of the
  main README. A web install is recognised by the `tingle.json` file in its
  folder, which records the installed version, the GitHub repository it came
  from, and the list of files it shipped. `tingle update` downloads the new
  release, checks it, and then replaces the shipped files in place. Files you
  added to the tingle folder yourself are left alone. Most of this guide
  describes this case.
- **Git checkout**: a clone of the repository. `tingle update` fast-forwards
  the current branch with `git pull --ff-only` and then re-runs
  `tingle install`. See [Updating a git checkout](#updating-a-git-checkout).

With `--prune-images`, it also removes the core Docker images of other tingle
versions; see [Removing old core images](#removing-old-core-images).

`tingle update` first shipped in 0.4.0. An install on 0.3.x or earlier has no
`tingle update`, and the one-line installer refuses to run over a folder that
already has a `tingle.json`, so moving such an install to 0.4.0 is a manual
step: remove the old tingle folder (keep a copy of any files you added to it)
and run the one-line installer again.

## Prerequisites

- A tingle folder on 0.4.0 or later (see [What it does](#what-it-does)).
- Write access to the tingle folder.
- For `--prune-images` only: Docker, installed and running.
- For a **git checkout**: `git`, and network access to the branch's upstream
  remote.
- For a **web install** only:
  - `curl`, `unzip` and `jq`;
  - `sha256sum` or `shasum`, to check the download's checksum;
  - `ssh-keygen` from OpenSSH 8.0 or later, to check the release signature
    (see [Release signatures](#release-signatures-web-installs));
  - network access to GitHub, to download the release (and, when no version
    is pinned, to look up the latest one through the GitHub API).

## Usage

```
tingle update [--check] [--force] [--prune-images] [<version>]
```

### Update to the latest release

```
tingle update
```

On a web install, without a version, the target is the latest **stable** GitHub release:
pre-releases and drafts are skipped. When the installed version already
matches it, nothing is changed and tingle prints:

```
tingle is already up to date (0.5.0)
```

and exits 0.

Otherwise it prints the installed and target versions, for example
`0.4.0 → 0.5.0`, downloads and checks the new release, asks for
confirmation, and updates. If the latest release is older than the installed
version, it is refused (see [No silent downgrades](#no-silent-downgrades)).

If `tingle.json` records the installed version as `unknown` (for example when
tingle was installed by running the installer from a checkout without setting
`TINGLE_VERSION`), the install is always treated as out of date, and the
versions line reads `unknown → 0.5.0`. To check which version is installed,
run [`tingle --version`](README.md#checking-your-version), which prints
`tingle unknown` in this case.

On a git checkout, the same command pulls the current branch instead; see
[Updating a git checkout](#updating-a-git-checkout).

### Pin a version (web installs only)

```
tingle update 0.4.1
TINGLE_VERSION=0.4.1 tingle update
```

Pass a version, or set `TINGLE_VERSION`, to install that exact release
instead of the latest one. When both are given, the argument wins over
`TINGLE_VERSION`.

A pinned version:

- must be `X.Y.Z` or `X.Y.Z-<suffix>` (for example `0.5.0` or `0.5.0-rc1`),
  with **no** `v` prefix;
- must be **0.4.0 or later**; older versions are refused with
  `tingle update can only install 0.4.0 or later`;
- must be **1.1.0 or later** when you also pass `--prune-images` (see
  [Removing old core images](#removing-old-core-images));
- may be older than the installed version (a downgrade). This is the only
  way to go back to an older version: without a pinned version,
  `tingle update` never installs a release older than the one you have;
- may be a pre-release.

A version released before tingle started signing its releases (for example
`tingle update 0.9.0`) has no signature, so it is refused unless you set
`TINGLE_ALLOW_UNSIGNED=1`. See
[Installing an unsigned release](#installing-an-unsigned-release).

A pin is checked before any network call, and it skips the GitHub API
lookup, so pinning is also a way around a GitHub API rate limit.

Pins are refused on a git checkout; check out a tag yourself instead (see
[Updating a git checkout](#updating-a-git-checkout)).

### Options

- `--check` — Dry run. On a web install, prints the installed and target
  versions (`unknown → X` when the installed version is unknown) and, when
  the install tracks file hashes, the shipped files you edited locally. When
  the install is already up to date, it prints the up-to-date line instead.
  It downloads nothing and does not ask for confirmation. On a git checkout,
  fetches the upstream and reports how far behind and ahead the branch is.
  Either way it exits 0 without changing anything in the tingle folder. The
  one exception: when the latest release is older than the installed version,
  `--check` reports the same refusal as a real update and exits 1 (see
  [No silent downgrades](#no-silent-downgrades)). With `--prune-images`, it
  also lists the images a real run would remove, and removes none.
- `--force` — Web installs only. Update even when shipped files were edited
  locally. Those edits are overwritten. It is refused on a git checkout.
- `--prune-images` — After a successful update, remove the core Docker images
  of other tingle versions. It is off by default, works on web installs and
  git checkouts, and needs Docker. Available from 1.1.0. See
  [Removing old core images](#removing-old-core-images).

### Confirmation (web installs only)

On a web install, `tingle update` first downloads the new release and checks
it (see [Release signatures](#release-signatures-web-installs)). Only then
does it ask, so that it can tell you which release key the release was
checked with. Nothing in the tingle folder has changed at this point. A
typical run looks like this:

```
Updating tingle in /home/you/.tingle
0.10.0 → 0.11.0
Signature verified with the pinned release key: SHA256:...
Proceed? [y/N]
```

The line before the prompt shows the release key status. It is one of:

- `Signature verified with the pinned release key: SHA256:...`: the usual
  case.
- `Release key (not pinned yet, trust on first use; it will be pinned now): SHA256:...`:
  the install has no pinned key yet, and this one will be pinned (see
  [Installs without a pinned key](#installs-without-a-pinned-key)).
- `Release key rotation (signed by the pinned key): SHA256:<old> → SHA256:<new>`:
  the release switches to a new key (see [Key rotation](#key-rotation)).
- `WARNING: tingle-<version>.zip is not signed; installing it UNVERIFIED because TINGLE_ALLOW_UNSIGNED=1`
  (see [Installing an unsigned release](#installing-an-unsigned-release)).

Answer `y` (or `yes`) to go ahead. Anything else prints `Aborted.`, deletes
the download, and exits non-zero with nothing changed.

Set `TINGLE_ASSUME_YES` (to any value) to skip the prompt. The key status
line is still printed. `TINGLE_ASSUME_YES` is **required** when there is no
terminal to ask on, for example in a script or a CI job:

```
TINGLE_ASSUME_YES=1 tingle update
```

A missing terminal is caught early, before anything is downloaded:

```
tingle update: no /dev/tty available to confirm; re-run with TINGLE_ASSUME_YES=1 to skip the prompt
```

When the update is about to pin a new release key (a first pin or a key
rotation), you can set `TINGLE_RELEASE_KEY_FINGERPRINT` to the fingerprint
you expect. If the key does not match it, the update is refused before the
prompt, even when `TINGLE_ASSUME_YES` is set, and the download is deleted:

```
tingle update: release key fingerprint mismatch: expected <your fingerprint>, tingle-<version>.zip carries <its fingerprint>; nothing was changed
```

The check for locally edited shipped files runs after you confirm, when the
new release's installer takes over. Run `tingle update --check` first if you
want to see that list before you answer.

A git checkout is updated without a prompt, and `TINGLE_ASSUME_YES` is ignored
there.

## Updating a git checkout

If the tingle folder is a clone of the repository, `tingle update`:

1. checks that the checkout is safe to update (see the refusals below);
2. fetches the current branch's upstream (for example `origin/main`);
3. runs `git pull --ff-only` on the current branch, showing git's own output;
4. re-runs [`tingle install`](install.md) from the freshly pulled folder, so
   `~/.bashrc` and the bash completion pick up the new version. The exit
   status of `tingle update` is the exit status of that `tingle install`.
   With `--prune-images`, the old core images are removed after a successful
   `tingle install`, and a failed removal also makes `tingle update` exit 1
   (see [Removing old core images](#removing-old-core-images)).

There is no confirmation prompt. Only `git` is needed; `curl`, `unzip` and
`jq` are not. Untracked files (files git does not know about) do not stop the
update and are left alone.

When the branch is not behind its upstream, nothing is pulled and tingle
prints (with your branch and its short commit hash):

```
tingle is already up to date (main, 1a2b3c4)
```

### Checking a git checkout

```
tingle update --check
```

This fetches the upstream and prints how the branch compares with it, without
pulling or re-running `tingle install`:

```
main: 3 commit(s) behind, 0 ahead of origin/main
```

When the branch is not behind, the up-to-date line above is printed instead.
It exits 0.

### When a git checkout is not updated

In each case below, tingle prints the message (prefixed with
`tingle update: `, on stderr), exits 1, and changes nothing. `<folder>` is the
tingle folder, `<branch>` the current branch and `<upstream>` its upstream.

- **Uncommitted changes.** Staged or unstaged changes to tracked files:

  ```
  tingle update: <folder> has uncommitted changes; commit or stash them, then re-run; nothing was changed
  ```

  Commit your changes, or put them aside with `git stash`, then re-run
  `tingle update` (and `git stash pop` afterwards if you stashed).

- **Detached HEAD.** No branch is checked out, for example after checking out
  a tag:

  ```
  tingle update: <folder> is on a detached HEAD; check out a branch, then re-run; nothing was changed
  ```

  Check out a branch, e.g. `git -C <folder> checkout main`, then re-run.

- **No upstream.** The current branch does not track a remote branch:

  ```
  tingle update: branch '<branch>' in <folder> has no upstream; set one with 'git branch --set-upstream-to', then re-run; nothing was changed
  ```

  Set one, e.g. `git -C <folder> branch --set-upstream-to=origin/main`, then
  re-run.

- **Fetch failed.** git's own error is shown first, then:

  ```
  tingle update: could not fetch <upstream> in <folder>; nothing was changed
  ```

  Check your network connection and access to the remote, then try again.

- **Diverged branch.** The pull could not fast-forward, usually because you
  have local commits and the upstream has new ones too. git's own error is
  shown first, then:

  ```
  tingle update: git pull --ff-only failed in <folder> (has the branch diverged from <upstream>?); nothing was changed
  ```

  Reconcile the branch yourself, e.g. with `git -C <folder> pull --rebase`
  or a merge, then re-run `tingle update` (or `tingle install`).

- **Version pin.** A `<version>` argument or `TINGLE_VERSION` was given:

  ```
  tingle update: <folder> is a git checkout; version pins are not supported there. Check out a tag yourself instead, e.g. 'git -C <folder> checkout <version>'
  ```

  To run a specific release from a clone, check out its tag yourself and then
  run `tingle install`. Note that this leaves a detached HEAD, so check out a
  branch again before the next `tingle update`.

- **`--force`.**

  ```
  tingle update: --force is not supported on a git checkout (<folder>)
  ```

  Drop `--force`. To discard local edits, use git (for example
  `git -C <folder> stash`).

- **`git` missing.**

  ```
  tingle update: required tool 'git' not found on PATH
  ```

  Install git, or add it to your `PATH`.

## Removing old core images

tingle runs some of its commands in Docker images tagged with its own version.
After an update, the images of the previous version stay in your local Docker
cache. To remove them, add `--prune-images`:

```
tingle update --prune-images
```

Without the flag, `tingle update` never removes any image.

### Upgrading from before 1.1.0

`--prune-images` is available from tingle **1.1.0**. An older `tingle update`
does not know the option and refuses it
(`tingle update: unknown option '--prune-images'`). So the first update from an
older install runs without it:

```
# First: update to 1.1.0 or later, without the flag.
tingle update

# Then: clean up the old images.
tingle update --prune-images
```

The second run also works when tingle is already up to date.

### What is removed

The local images that match both of these:

- the repository is one of tingle's four core images, with or without a
  `docker.io/` prefix:
  - `darthjee/tingle`
  - `darthjee/tingle_rubycritic`
  - `darthjee/tingle_js_complexity`
  - `darthjee/tingle_php_complexity`
- the tag is a release version (`X.Y.Z` or `X.Y.Z-<suffix>`) other than the
  installed one, which is the version in `shell/linux/VERSION` in the tingle
  folder.

Every release tag except the installed one is removed, including **newer**
tags left behind by a downgrade. Docker pulls an image again the next time
something needs it.

tingle does not know which images you use outside tingle. If you use an older
core image yourself and no container or module holds it, it is removed too.
Run [`--check`](#previewing-the-removal) first if in doubt.

### What is kept

These are never touched:

- images of the installed version;
- any image outside the four core repositories, including the images of
  modules (see
  [Removing a module's images](module.md#removing-a-modules-images));
- tags that are not release versions, such as a locally built
  `darthjee/tingle:dev`;
- untagged (`<none>`) images; use `docker image prune` for those.

An old core image is also kept, with a line on stderr naming the reason, when:

| Reason | Meaning |
|---|---|
| `used by module <name>` | An installed module declares that image in the `images` key of its `module.json`, by tag or by digest (see [Declaring Docker images](module.md#declaring-docker-images)). |
| `in use by a container` | A container, running or stopped, was created from it. |

```
tingle update: kept image darthjee/tingle_rubycritic:1.1.0 (in use by a container)
```

If a module's `images` list is malformed, tingle warns and goes on, and that
module protects no image:

```
tingle update: ignoring malformed images list of module <name>
```

### When the images are removed

Images are removed only **after the update ends successfully**, so the new
version is in place first. If the update is refused, aborted (for example at
the `Proceed? [y/N]` prompt, or because of locally edited files) or fails, no
image is removed.

When tingle is already up to date, the old images are removed straight away:

```
Updating tingle in /home/you/.tingle
tingle is already up to date (1.1.0)
Removed image darthjee/tingle:1.0.0
Removed image darthjee/tingle_rubycritic:1.0.0
```

If there is nothing to remove, tingle prints:

```
No old core image to remove
```

As usual, `tingle update --prune-images` updates tingle first when there is a
newer release. To only clean up a web install, pin the version you already
have (`tingle --version` prints it):

```
tingle update --prune-images 1.1.0
```

### Docker must be running

With `--prune-images`, tingle checks Docker **before anything is downloaded or
changed**, even when there turns out to be nothing to remove. If Docker is not
installed, or its daemon does not answer within 10 seconds, the whole update is
refused with exit 1:

```
tingle update: --prune-images needs Docker, which is not installed; retry without --prune-images
tingle update: --prune-images needs Docker, which is not running; start it or retry without --prune-images
```

Start Docker and retry, or run the update without the flag.

### Versions before 1.1.0

The version you update to does the removal, so it must be 1.1.0 or later (a
1.1.0 pre-release counts as earlier). Anything older is refused with exit 1,
and nothing is changed:

```
tingle update: --prune-images requires a target version 1.1.0 or later
```

To go back to such a version, leave the flag out.

### Previewing the removal

```
tingle update --check --prune-images
```

This prints what `--check` prints, then `Would remove image <ref>` for each
image a real run would remove, and the `kept image` lines. It removes nothing,
but it does need Docker to be running.

```
Updating tingle in /home/you/.tingle
1.1.0 → 1.2.0
Would remove image darthjee/tingle:1.1.0
```

On a web install, the list is worked out for the version you would update to.
On a git checkout it is worked out for the version currently checked out, so
when the pull brings a new version, the real run also removes the images of
the current one.

### If an image cannot be removed

The update stays applied. tingle goes on with the other images, prints this
for each failed one, and exits 1 at the end:

```
tingle update: could not remove image darthjee/tingle:1.0.0; remove it with 'docker image rm darthjee/tingle:1.0.0'
```

## Examples

```
# See what an update would do, without changing anything.
tingle update --check

# Update to the latest stable release.
tingle update

# Install a specific release, e.g. to go back to an earlier version.
tingle update 0.4.0

# Go back to a release made before tingle started signing releases.
TINGLE_ALLOW_UNSIGNED=1 tingle update 0.9.0

# Try a pre-release.
tingle update 0.5.0-rc1

# Update even though you edited some shipped files (your edits are lost).
tingle update --force

# Update, then remove the core Docker images of other versions.
tingle update --prune-images

# See what would be updated and which images would be removed.
tingle update --check --prune-images

# Update from a script, without the prompt.
TINGLE_ASSUME_YES=1 tingle update

# In a git checkout: see how far behind the upstream you are, then pull.
tingle update --check
tingle update
```

## What it changes and what it keeps (web installs)

- **The download is checked first.** Before anything in the tingle folder is
  replaced, the release zip is checked against its SHA-256 checksum and its
  signature is checked against your pinned release key. tingle also checks
  that the version recorded inside the zip is the version you asked for. If
  any check fails, the download is deleted and nothing is changed. See
  [Release signatures](#release-signatures-web-installs).
- **Shipped files are replaced** with the new release's versions, and files
  that the old release shipped but the new one no longer does are removed
  (along with any directories they leave empty).
- **Files you added are kept.** Anything in the tingle folder that was not
  shipped by a release is never touched, and directories that still hold such
  files are kept.
- **Locally edited shipped files stop the update.** If you changed a file
  that tingle shipped, the update aborts before changing anything and lists
  those files:

  ```
  installer.sh: these shipped files were edited locally:
    bin/tingle
  installer.sh: update aborted; nothing was changed. Re-run with TINGLE_UPDATE_FORCE=1 (tingle update --force) to overwrite them
  ```

  Keep a copy of your changes if you need them, then re-run with
  `tingle update --force` to overwrite them. `tingle update --check` lists
  the same files without changing anything.
- **Installs from before 0.4.0 can't detect edits.** Their `tingle.json`
  records no file hashes, so tingle cannot tell whether you edited a shipped
  file. It warns that local edits will be overwritten, and goes on:

  ```
  installer.sh: warning: '/home/you/.tingle/tingle.json' records no file hashes (installed before 0.4.0 or by hand); local edits to shipped files cannot be detected and will be overwritten
  ```

- **An empty file list deletes nothing.** If `tingle.json` lists no shipped
  files at all (`"manifest": []`), tingle can't tell which old files are
  stale, so it removes none of them and warns:

  ```
  installer.sh: warning: '/home/you/.tingle/tingle.json' has an empty manifest; stale files from the previous version may be left behind
  ```

  The new release's files are still installed. Any file the old release
  shipped and the new one dropped stays behind; delete it by hand if you want.
- **Unsafe paths are skipped.** A file path in `tingle.json` or in the
  release's `MANIFEST` that is absolute (starts with `/`) or contains `..` is
  never hashed, replaced or deleted, so a tampered file list can't touch
  anything outside the tingle folder. Each one is reported:

  ```
  installer.sh: warning: skipping unsafe manifest path '../outside'
  ```

- **`~/.bashrc` is rewired.** As its last step the update runs
  [`tingle install`](install.md) from the updated folder, then prints:

  ```
  tingle in '/home/you/.tingle' was updated to 0.5.0.
  Already-open shells need a restart (or 'source ~/.bashrc') to pick up the new completion.
  ```

## Release signatures (web installs)

Each tingle release has three files: the zip `tingle-<version>.zip`, its
checksum `tingle-<version>.zip.sha256`, and its signature
`tingle-<version>.zip.sig`. The checksum only shows that the download is
not corrupted. It comes from the same place as the zip, so anyone who can
swap the zip can swap the checksum too. The signature proves that the zip
was made with the tingle release key, which you already have on your
machine.

### The pinned key

When you install with the one-line installer, it saves the release key in
the `release_key` field of `tingle.json`. This is the **pinned key** (see
[How the web installer checks the release](install.md#how-the-web-installer-checks-the-release)).
Every `tingle update` checks the new release's signature against the
pinned key. It never trusts a key that only came with the download. If the
signature does not match, was made with another key, or if the zip was
changed after it was signed, the update stops with:

```
tingle update: signature verification failed for tingle-<version>.zip; nothing was changed
```

If the signature can't be downloaded, the update stops with:

```
tingle update: could not download the signature <url>.sig (HTTP <status>); nothing was changed
```

Either way the download is deleted and nothing is changed. The only way past
a missing signature is `TINGLE_ALLOW_UNSIGNED=1` (see
[Installing an unsigned release](#installing-an-unsigned-release)); there is
no way past a signature that does not match.

An update keeps the pinned key as it is, unless the release rotates it (see
[Key rotation](#key-rotation)). Leave the `release_key` field in
`tingle.json` alone. If it no longer holds a valid key, every update stops
with:

```
tingle update: /home/you/.tingle/tingle.json is corrupt ('release_key' is not an ssh-ed25519 public key line); nothing was changed
```

### Key rotation

The tingle project may move to a new release key. When that happens, the
next release is still signed with the **current** key, and it carries the
new key. `tingle update` checks the release against your pinned key as
usual, shows both fingerprints before the prompt:

```
Release key rotation (signed by the pinned key): SHA256:<old> → SHA256:<new>
```

and, once you confirm, saves the new key as your pinned key. Releases after
that are checked against the new key. You don't need to do anything. If you
got the new key's fingerprint from a source you trust, set
`TINGLE_RELEASE_KEY_FINGERPRINT` to it, and the update is refused when the
new key does not match (see
[Confirmation](#confirmation-web-installs-only)).

A new key is accepted only from a release signed by the key you already
have pinned. A release signed only with an unknown key is refused. A release
whose new key is not a valid key is refused too:

```
tingle update: tingle-<version>.zip ships an invalid install/release_key.pub; nothing was changed
```

### Lost or leaked key

There is no automatic way to revoke a key. If the tingle project announces
that its release key was lost or leaked, `tingle update` can't switch to a
new key on its own. Reinstall tingle by hand:

1. Keep a copy of any files you added to the tingle folder.
2. Remove the tingle folder (for example `~/.tingle`).
3. Run the one-line installer again, and check the fingerprint it shows
   (see [The key fingerprint](install.md#the-key-fingerprint)). The new
   install pins the new key.

### No silent downgrades

`tingle update` refuses to go back to an older version unless you ask for
that version yourself:

- Without a version, `tingle update` never installs a release older than
  the installed one. An attacker can't make it go back to an older, signed
  release that has known bugs. This is checked right after the versions
  line, before anything is downloaded:

  ```
  tingle update: the target 0.9.0 is older than the installed 0.10.0; refusing a rollback that was not asked for (pin it, e.g. 'tingle update 0.9.0', to downgrade); nothing was changed
  ```

- Each signed zip records its own version, and the signature covers that
  record. The update is refused if that version is not the version you
  asked for, so an older signed zip can't be passed off as a newer release:

  ```
  tingle update: tingle-0.11.0.zip carries VERSION '0.9.0', expected '0.11.0'; nothing was changed
  ```

- To downgrade on purpose, pin the version:
  `tingle update <version>` (see [Pin a version](#pin-a-version-web-installs-only)).

### Installs without a pinned key

An install made with the one-line installer before tingle started signing
its releases has no pinned key, and neither does one that was then updated
to the first signed release (see
[The first signed release](#the-first-signed-release-bridge-release)). When
such an install updates to a signed release, `tingle update`
checks the signature against the key that comes with that release, shows
the key's fingerprint before the `Proceed? [y/N]` prompt:

```
Release key (not pinned yet, trust on first use; it will be pinned now): SHA256:...
```

and, once you confirm, pins it. Compare the fingerprint the same way as on a
first install. You can also set `TINGLE_RELEASE_KEY_FINGERPRINT` to make
tingle compare it for you:

```
TINGLE_RELEASE_KEY_FINGERPRINT=SHA256:... tingle update
```

If the fingerprints don't match, the update is refused, even when
`TINGLE_ASSUME_YES` is set (see
[Confirmation](#confirmation-web-installs-only) for the message).

If the release has a signature but carries no valid key to check it with,
the update is refused:

```
tingle update: signature verification failed for tingle-<version>.zip (it ships no valid install/release_key.pub); nothing was changed
```

Now that signed releases exist, an install without a pinned key also
refuses to update to an unsigned release, unless you set
`TINGLE_ALLOW_UNSIGNED=1`. This way, deleting a release's `.sig` file is
not enough to keep you from getting a pinned key. With
`TINGLE_ALLOW_UNSIGNED=1`, the unsigned release is installed and the
install still has no pinned key.

### The first signed release (bridge release)

The new version is downloaded and checked by the `tingle update` you
already have installed. An install from before signing does not know how
to check signatures. So when it updates to the **first signed release**,
that release is installed **without** a signature check, and only its
checksum is checked.

Checks start with the **next** update: the first signed release brings a
`tingle update` that checks signatures. On that next update it pins the
release key and shows its fingerprint (see
[Installs without a pinned key](#installs-without-a-pinned-key)), and from
then on every update is checked against the pinned key. If you want the first signed release to be checked as
well, reinstall with the one-line installer instead of updating (see
[Lost or leaked key](#lost-or-leaked-key) for the steps).

### Installing an unsigned release

Releases made before tingle started signing have no signature, and
`tingle update` refuses them. To install one anyway, for example to go back
to an older version, set `TINGLE_ALLOW_UNSIGNED=1`:

```
TINGLE_ALLOW_UNSIGNED=1 tingle update 0.9.0
```

With this setting, an unsigned release is installed with only its SHA-256
checksum checked, so the update is no safer than it was before signing. The
warning below is shown before the prompt, and your pinned key (if any) is
kept as it is:

```
WARNING: tingle-0.9.0.zip is not signed; installing it UNVERIFIED because TINGLE_ALLOW_UNSIGNED=1
```

`TINGLE_ALLOW_UNSIGNED=1` only covers a release that **has no signature
file** (GitHub answers "not found", HTTP 404). It never accepts:

- a signature that is there but does not match: that always stops the
  update;
- a signature that could not be downloaded for another reason, such as a
  network failure or a server error: try again later.

Set it as a one-off prefix for the run that needs it, not permanently.

## Interrupting it

It is safe to interrupt a web-install update (Ctrl-C, a closed terminal, even a power
loss). `tingle.json` is written last, so until then it still describes the
old version. **Re-running `tingle update` finishes an interrupted update**:
either there is nothing left to do, or it redoes the update from where the
files stand.

There is one exception. The very last step, after `tingle.json` is written, is
the [`tingle install`](install.md) run that rewires `~/.bashrc`. If the update
is cut off during that step, the files and `tingle.json` are already new, so a
re-run of `tingle update` just says `tingle is already up to date (<version>)`
and does **not** rewire `~/.bashrc`. Finish it by hand:

```
<folder>/bin/tingle install
```

where `<folder>` is the tingle folder (for example `~/.tingle`).

While it runs, the update holds a lock in the tingle folder
(`.tingle-update.lock/`, with the holder's process id in its `pid` file). The
lock is shared by every tingle operation that writes to the tingle folder, not
only by updates: an update refuses to start while another such operation holds
it, and those operations refuse to start while an update runs. A lock is never
waited for; see [Troubleshooting](#troubleshooting) for the refusal.

If a previous run was killed and left the lock behind, the next run notices
that its process is gone, clears it with a warning, and carries on:

```
installer.sh: warning: clearing stale lock '<folder>/.tingle-update.lock' (process <pid> is not running)
```

A lock whose process is still running counts as held, even when that process
belongs to another user (for example pid 1), so it is never cleared
automatically.

## After updating

Shells that are already open keep the old bash completion. Restart them, or
run:

```
source ~/.bashrc
```

## Troubleshooting

The failures below apply to web installs, except for the `--prune-images` ones
and the unknown option or extra argument, which apply to git checkouts too.
For other git checkout failures, see
[When a git checkout is not updated](#when-a-git-checkout-is-not-updated).
Every failure below exits non-zero (an update that finds nothing to do,
`tingle is already up to date (<version>)`, is not a failure and exits 0).
Unless stated otherwise, nothing in the tingle folder was changed, and any
download was deleted.

Messages are printed on stderr. Those from `tingle update` itself start with
`tingle update: `; those from the new release's installer, which takes over
after you confirm, start with `installer.sh: `.

- **Unknown option or extra argument:** `tingle update: unknown option
  '<option>'` or `tingle update: unexpected argument '<argument>'`, followed
  by the usage line
  `usage: tingle update [--check] [--force] [--prune-images] [<version>]`.
  Only `--check`, `--force`, `--prune-images` and a single version are
  accepted. An `unknown option '--prune-images'` means your tingle is older
  than 1.1.0: update without the flag first (see
  [Upgrading from before 1.1.0](#upgrading-from-before-110)).
- **`--prune-images` needs Docker:** `tingle update: --prune-images needs
  Docker, which is not installed; retry without --prune-images`, or `tingle
  update: --prune-images needs Docker, which is not running; start it or retry
  without --prune-images`. Nothing was downloaded or changed. Install or start
  Docker and retry, or leave the flag out.
- **Target too old for `--prune-images`:** `tingle update: --prune-images
  requires a target version 1.1.0 or later`. Pick 1.1.0 or later, or leave the
  flag out.
- **An old image could not be removed:** `tingle update: could not remove
  image <ref>; remove it with 'docker image rm <ref>'`. The update itself was
  applied, and tingle exits 1. Run that command to see Docker's own error.
- **Missing tool:** `tingle update: required tool '<tool>' not found on PATH`,
  where `<tool>` is `curl`, `unzip` or `jq`. Install it, or add it to your
  `PATH`, and try again.
- **`ssh-keygen` missing or too old:** `tingle update: ssh-keygen (OpenSSH
  8.0 or later) is required to verify the release`. A missing `ssh-keygen` is
  caught at the start. One that is too old (before OpenSSH 8.0) is only
  caught when the signature is checked, after the download, and the message
  then ends with `; nothing was changed`. Install or upgrade OpenSSH (for
  example the `openssh-client` package on Debian and Ubuntu), make sure its
  `ssh-keygen` is on your `PATH`, and try again.
- **No network:** `tingle update: could not reach <api> to find the latest
  release (network failure); pin a version to skip the lookup, e.g. 'tingle
  update X.Y.Z'` or `tingle update: could not download <url> (network
  failure); nothing was changed`. Check your connection and try again. If
  only the latest-release lookup fails, pin a version: `tingle update X.Y.Z`.
- **Unexpected GitHub response:** `tingle update: unexpected response (HTTP
  <status>) from <api>/releases/latest; pin a version to skip the lookup, e.g.
  'tingle update X.Y.Z'`, or `tingle update: unexpected response (HTTP
  <status>) while downloading <url>; nothing was changed`. GitHub answered
  with an error other than a rate limit or "not found". Try again later, or
  pin a version to skip the latest-release lookup.
- **Latest release unreadable:** `tingle update: could not read the latest
  release's tag_name from <api>/releases/latest; pin a version to skip the
  lookup, e.g. 'tingle update X.Y.Z'`. GitHub's answer did not name a
  release. Pin a version: `tingle update X.Y.Z`.
- **GitHub rate limit:** `tingle update: the GitHub API rate limit was hit
  (HTTP 403) while looking up the latest release; pin a version to skip the
  lookup, e.g. 'tingle update X.Y.Z'` (or HTTP 429). Wait and try again, or
  pin a version to skip the lookup: `tingle update X.Y.Z`. If it is hit while
  downloading the zip, the message is `tingle update: the GitHub rate limit
  was hit (HTTP <status>) while downloading <url>; try again later`.
- **Release not found:** `release <version> not found in <repo>`. The version
  you pinned does not exist (or has no release zip). Check the spelling and
  the list of releases on GitHub.
- **Invalid pin:** `tingle update: invalid version '<version>' (expected
  X.Y.Z or X.Y.Z-<suffix>, with no 'v' prefix)`. Drop any `v` prefix, e.g.
  `tingle update 0.5.0` rather than `tingle update v0.5.0`.
- **Pin older than 0.4.0:** `tingle update can only install 0.4.0 or later`.
  Releases before 0.4.0 can't be installed this way; pick 0.4.0 or later.
- **Checksum mismatch:** `tingle update: checksum mismatch for
  tingle-<version>.zip (expected '...', got '...'); the download was deleted
  and nothing was changed`. The download was corrupted or tampered with. Try
  again; if it keeps failing, do not install that release by other means.
- **Checksum file missing:** `tingle update: could not download the checksum
  <url>.sha256 (HTTP <status>); nothing was changed`. The release has no
  checksum file, or it could not be downloaded, so the zip can't be verified
  and is not installed. Try again later, or pick another release.
- **Signature check failed:** `tingle update: signature verification failed
  for tingle-<version>.zip; nothing was changed`. The zip's signature does
  not match your pinned release key: the zip was tampered with, signed with
  another key, or its signature is damaged. `TINGLE_ALLOW_UNSIGNED` does not
  get past this. Do not install that release by other means. If the tingle
  project announced a new release key, see
  [Lost or leaked key](#lost-or-leaked-key). On an install without a pinned
  key, the message can also end with `(it ships no valid
  install/release_key.pub); nothing was changed` (see
  [Installs without a pinned key](#installs-without-a-pinned-key)).
- **Signature missing:** `tingle update: could not download the signature
  <url>.sig (HTTP <status>); nothing was changed`. The release has no `.sig`
  file (HTTP 404), or it could not be downloaded (`000` means a network
  failure). If the failure was temporary, try again later. If the release is
  from before tingle started signing and you want it anyway, see
  [Installing an unsigned release](#installing-an-unsigned-release).
- **Fingerprint mismatch:** `tingle update: release key fingerprint mismatch:
  expected <your fingerprint>, tingle-<version>.zip carries <its
  fingerprint>; nothing was changed`. You set
  `TINGLE_RELEASE_KEY_FINGERPRINT`, and the release key that the update was
  about to pin (a first pin or a key rotation) does not match it. Check where
  your fingerprint came from, and do not update until the two match.
- **Invalid release key in the zip:** `tingle update: tingle-<version>.zip
  ships an invalid install/release_key.pub; nothing was changed`, or
  `tingle update: the release key shipped in tingle-<version>.zip is not
  valid; nothing was changed`. The release is broken; pick another release.
- **Corrupt pinned key:** `tingle update: <folder>/tingle.json is corrupt
  ('release_key' is not an ssh-ed25519 public key line); nothing was
  changed`. The `release_key` field was edited or damaged. Reinstall tingle
  with the web installer (see [Lost or leaked key](#lost-or-leaked-key) for
  the steps).
- **Bad release zip:** `tingle update: tingle-<version>.zip could not be
  unzipped; nothing was changed`, or `tingle update: tingle-<version>.zip has
  no executable install/installer.sh; nothing was changed`. The zip passed its
  checksum and signature checks but is not a usable tingle release. Pick
  another release.
- **Downgrade refused:** `tingle update: the target <target> is older than
  the installed <installed>; refusing a rollback that was not asked for (pin
  it, e.g. 'tingle update <target>', to downgrade); nothing was changed`.
  `tingle update` without a version found a release older than the installed
  one. To downgrade on purpose, pin the version: `tingle update <version>`.
  See [No silent downgrades](#no-silent-downgrades).
- **Wrong version in the zip:** `tingle update: tingle-<version>.zip carries
  VERSION '<other version>', expected '<version>'; nothing was changed`. The
  zip served for that version is a different release. Do not install it by
  other means. See [No silent downgrades](#no-silent-downgrades).
- **Broken release file list:** the release zip's `MANIFEST` (its list of
  shipped files) is missing, malformed or empty, and the update is refused:
  `installer.sh: the release tree has no MANIFEST ('<path>'); nothing was
  changed`, `installer.sh: '<path>/MANIFEST' is malformed; nothing was
  changed` or `installer.sh: '<path>/MANIFEST' is empty; nothing was changed`.
  This protects your install from a broken release that would otherwise
  delete every file. Pick another release.
- **Corrupt `tingle.json`:** `tingle update: <folder>/tingle.json is corrupt
  (it can't be parsed, or 'version', 'repo' or 'manifest' is missing);
  nothing was changed`. The file was edited or damaged. Reinstall tingle with
  the web installer into a fresh folder.
- **Not a web install:** `tingle update: can't tell how tingle was installed
  in <folder> (no tingle.json and not a git checkout); nothing was changed`.
  Reinstall with the web installer to be able to use `tingle update`.
- **Folder not writable:** `tingle update: the install folder <folder> is not
  writable`. Fix the folder's permissions, or run the update as the user who
  owns it.
- **Another operation in progress:** two lines on stderr:

  ```
  installer.sh: another tingle operation on '<folder>' is in progress (pid <pid> holds '<folder>/.tingle-update.lock'); nothing was changed
  installer.sh: if no tingle operation is running, remove '<folder>/.tingle-update.lock' by hand
  ```

  Another tingle operation (another update, for example) is writing to the
  same tingle folder. Wait for it to finish, then re-run `tingle update`. A
  lock left behind by a process that is no longer running is cleared
  automatically; a lock held by a running process, even one of another user
  (for example pid 1), is not. If you are sure no tingle operation is
  running, remove the lock folder by hand and re-run.
- **Lock not taken:** `installer.sh: could not take the lock
  '<folder>/.tingle-update.lock'; nothing was changed`. The lock could not be
  taken for a reason other than a running holder: for example the tingle
  folder is not writable, the lock's `pid` file could not be written, or the
  lock kept coming back while being cleared. Check the folder's permissions
  and free disk space, then re-run.
- **No terminal:** `tingle update: no /dev/tty available to confirm; re-run
  with TINGLE_ASSUME_YES=1 to skip the prompt`. This is caught before
  anything is downloaded. Set `TINGLE_ASSUME_YES` when running without a
  terminal.
- **Locally edited shipped files:** `installer.sh: update aborted; nothing
  was changed. Re-run with TINGLE_UPDATE_FORCE=1 (tingle update --force) to
  overwrite them`, after the list of edited files. See
  [What it changes and what it keeps](#what-it-changes-and-what-it-keeps-web-installs).
- **Failure in the middle of an update:** `installer.sh: could not replace
  '<file>'; re-run the update to finish it`, or `installer.sh: could not write
  '<folder>/tingle.json'; re-run the update to finish it`. Here some files may
  already be new. `tingle.json` still describes the old version, so fix the
  cause (for example a full disk or a permissions problem) and re-run
  `tingle update` to finish; see [Interrupting it](#interrupting-it).
- **Update done, but `~/.bashrc` not rewired:** `installer.sh: tingle
  <version> was installed in '<folder>', but wiring ~/.bashrc failed; re-run
  '<folder>/bin/tingle install' by hand`. The new version is installed; run
  that command yourself to finish.
