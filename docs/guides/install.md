# `tingle install`

Install tingle onto `PATH` and enable bash completion.

## What it does

`tingle install` wires tingle into your bash shell. It appends a small marker
block to `~/.bashrc` that adds tingle's `bin/` folder to your `PATH` and loads
tingle's bash completion script, so you can run `tingle` from anywhere and use
`tingle <TAB>` to complete command names.

## Prerequisites

- `bash`.
- `jq` 1.6 or newer, which `bin/tingle` needs to run (and which the
  completion script uses too, through `bin/tingle`).

## Supported shells

tingle only wires itself into **bash**, through `~/.bashrc`. Other shells are
not configured:

- **zsh** (the default shell on macOS) and **fish** are not supported. If you
  use one of them, add tingle's `bin/` folder to your `PATH` yourself in that
  shell's configuration file.
- **macOS and bash:** Terminal starts bash as a login shell, which reads
  `~/.bash_profile` instead of `~/.bashrc`. For the tingle block to take
  effect, make sure `~/.bash_profile` loads `~/.bashrc` by adding this line to
  it:

  ```
  [ -f ~/.bashrc ] && source ~/.bashrc
  ```

## When to run it

- **Web installer:** if you installed tingle with the one-line installer
  described in the [Installation](../../README.md#installation) section of
  the main README, you do not need to run this yourself. The installer
  unpacks tingle to `~/.tingle` and runs `tingle install` as its last step.
- **Cloned repository:** if you cloned the repo manually, `tingle` is not on
  your `PATH` yet. Run it from the repository root the first time:

  ```
  ./bin/tingle install
  ```

## How the web installer checks the release

Before it unpacks anything, the one-line installer checks that the release
zip arrived complete and is a genuine tingle release. This section covers
only the web installer.
A cloned repository is not checked this way.

The installer's error and warning messages start with `bootstrap.sh: `, the
name of the installer script, and are printed on stderr. They are quoted
below as you see them.

### Requirements

Besides `curl`, `unzip` and `bash`, the web installer needs:

- `sha256sum` **or** `shasum` (either one is enough), to check the
  download's checksum (see [The checksum check](#the-checksum-check)).
  `sha256sum` comes preinstalled on Linux and `shasum` on macOS.
- `ssh-keygen` from **OpenSSH 8.0 or later**, to check the release
  signature. It comes preinstalled on macOS and on almost every Linux
  system.

If neither `sha256sum` nor `shasum` is found, the installer stops at once,
before it asks anything or downloads anything, and prints:

```
bootstrap.sh: sha256sum or shasum is required to verify the release download
```

Install one of them (on Linux, `sha256sum` is part of the `coreutils`
package), then run the installer again.

For `ssh-keygen`:

- If `ssh-keygen` is **missing**, the installer stops at once, before it
  asks anything or downloads anything.
- If `ssh-keygen` is **too old** (before OpenSSH 8.0), this only shows up
  when the installer checks the signature: the release has been downloaded
  by then, but nothing has been unpacked or installed.

Either way it prints:

```
bootstrap.sh: ssh-keygen (OpenSSH 8.0 or later) is required to verify the release
```

Install or upgrade OpenSSH (for example the `openssh-client` package on
Debian and Ubuntu), then run the installer again.

### What the installer shows

Before it asks for confirmation, the installer prints the download URL and
the **fingerprint** of the release key built into it (a short `SHA256:...`
value):

```
This will download and install tingle from:
  https://github.com/darthjee/tingle/releases/download/<version>/tingle-<version>.zip
Release signing key fingerprint:
  SHA256:...
(trust on first use: compare it with a fingerprint you got out of band, or set TINGLE_RELEASE_KEY_FINGERPRINT)
Proceed? [y/N]
```

The `(trust on first use: ...)` line is left out when you set
`TINGLE_RELEASE_KEY_FINGERPRINT` (see [The key fingerprint](#the-key-fingerprint)).
Answer `y` or `yes` to go on. Anything else prints `Aborted.` and installs
nothing. Nothing is downloaded until you answer.

The question is asked on your terminal, because the installer script itself
arrives through the pipe. With no terminal (for example in a script or a CI
job), the installer stops with:

```
bootstrap.sh: no /dev/tty available to confirm; re-run with TINGLE_ASSUME_YES=1 to skip the prompt
```

Set `TINGLE_ASSUME_YES=1` to skip the question:

```
curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | TINGLE_ASSUME_YES=1 bash
```

Put installer settings like this one right before `bash`, after the `|`.
That is where the installer runs. A setting written before `curl` only
reaches `curl`, and the installer never sees it.

### The checksum check

Each tingle release has three files: the zip `tingle-<version>.zip`, its
checksum `tingle-<version>.zip.sha256`, and its signature
`tingle-<version>.zip.sig`. After you confirm, the installer downloads the
zip, then its checksum, and checks the zip against the checksum. It does
this first, before it checks the signature and before it unpacks anything.
Nothing is printed when the checksum matches.

If the checksum can't be downloaded, the installer stops and installs
nothing:

```
bootstrap.sh: could not download the checksum <url>.sha256 (HTTP <status>); nothing was changed
```

`<status>` is `000` when the download failed because of the network. Try
again later, or pick another release.

If the zip does not match its checksum, the installer stops and installs
nothing:

```
bootstrap.sh: checksum mismatch for tingle-<version>.zip (expected '<expected>', got '<actual>'); nothing was changed
```

`<expected>` is the value from the checksum file (it is empty when that
file is empty), and `<actual>` is the checksum of the zip you downloaded.

The two checks catch different problems:

- A **checksum mismatch** means the download is corrupted or incomplete,
  for example because the connection dropped. Run the installer again.
- A **signature failure** (see [The signature check](#the-signature-check))
  means the zip is not the one tingle signed. Do not install that release.

The checksum comes from the same place as the zip, so it does not prove
who made the zip: anyone who can swap the zip can swap the checksum too. It
only shows that the download is complete and not corrupted. The signature
is what proves the zip is a genuine tingle release.

Every tingle release has a checksum file, and there is no setting to skip
this check, not even `TINGLE_ALLOW_UNSIGNED` (see
[Installing an unsigned release](#installing-an-unsigned-release)).

### The signature check

The installer script has the tingle release public key built in. Once the
checksum matches, it downloads the release signature and checks it against
that key, before it unpacks anything. When the check passes, it prints:

```
Signature verified (SHA256:...)
```

If the signature does not match, the installer stops, installs nothing and
prints:

```
bootstrap.sh: signature verification failed for tingle-<version>.zip; nothing was changed
```

Do not install that release by other means. A signature that is there but
does not match is never accepted, not even with `TINGLE_ALLOW_UNSIGNED`
(see [Installing an unsigned release](#installing-an-unsigned-release)).

If the release has no signature, or the signature can't be downloaded, the
installer stops as well. When the signature download returns HTTP 404, it
prints:

```
bootstrap.sh: could not download the signature <url>.sig (HTTP 404); nothing was changed (releases made before signing have no .sig: set TINGLE_ALLOW_UNSIGNED=1 to install one unverified)
```

A 404 means there is no `.sig` file at that address, which usually means the
release was made before tingle started signing. You can pick a signed release
instead. If you need that particular release, see
[Installing an unsigned release](#installing-an-unsigned-release): it is
installed without any signature check.

For any other status, the installer prints:

```
bootstrap.sh: could not download the signature <url>.sig (HTTP <status>); nothing was changed
```

`<status>` is `000` when the download failed because of the network. Try
again later, or pick another release.

The signed zip also records its own version. If that is not the version
you asked for, the installer stops and installs nothing:

```
bootstrap.sh: tingle-<version>.zip carries VERSION '<other version>', expected '<version>'; nothing was changed
```

### The key fingerprint

The installer shows the fingerprint of its release key before the
`Proceed? [y/N]` prompt (see [What the installer shows](#what-the-installer-shows)).
Compare this value with a fingerprint for tingle that you got from a source
you trust.

To make the installer do the comparison, set
`TINGLE_RELEASE_KEY_FINGERPRINT` to the fingerprint you expect, right
before `bash`:

```
curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | TINGLE_RELEASE_KEY_FINGERPRINT=SHA256:... bash
```

If the release key does not match it, the installer stops before it asks
anything or downloads anything, installs nothing and prints:

```
bootstrap.sh: release key fingerprint mismatch: expected <your fingerprint>, this script carries <its fingerprint>; nothing was changed
```

This also happens when `TINGLE_ASSUME_YES` is set: `TINGLE_ASSUME_YES` skips
the question, but it never skips a fingerprint mismatch.

### Trust on first use

The installer script, the key built into it and the release zip all come
from GitHub. A fingerprint for tingle is not yet published anywhere outside
GitHub, and the copy in the repository counts as GitHub too. So the
**first install is trust-on-first-use**. It catches a release zip that was
swapped on its own, but if someone controls everything you download from
GitHub, they could also swap the key. Comparing the fingerprint helps only
when your copy of it came from somewhere outside GitHub.

### The key is pinned

After a successful install with a verified signature, the installer saves
the release key in the `release_key` field of `~/.tingle/tingle.json`. This
is the **pinned key**. From then on, [`tingle update`](update.md) checks
every new release against the pinned key, not against a key that comes with
the download. Leave this field alone: if you edit or remove it, updates will
not be checked correctly. See
[Release signatures](update.md#release-signatures-web-installs) in the
`update` guide for how the pinned key is used and replaced.

### Installing an unsigned release

Releases made before tingle started signing have no `.sig` file, so the
installer refuses them. To install one anyway, set `TINGLE_ALLOW_UNSIGNED=1`
right before `bash`, together with the version:

```
curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | TINGLE_ALLOW_UNSIGNED=1 TINGLE_VERSION=0.9.0 bash
```

The installer then warns, and installs the release without checking its
signature:

```
bootstrap.sh: warning: no signature for tingle-0.9.0.zip (HTTP 404); installing it UNVERIFIED because TINGLE_ALLOW_UNSIGNED=1, and pinning no release key
```

Keep in mind:

- `TINGLE_ALLOW_UNSIGNED=1` only covers a signature that **could not be
  downloaded**. A signature that is there but does not match always stops
  the install.
- With it set, a signature that fails to download for any reason (including
  a network failure) is treated the same way, and the release is installed
  unverified. Only use it for a release you know is unsigned.
- The checksum is still checked (see [The checksum check](#the-checksum-check)).
  `TINGLE_ALLOW_UNSIGNED=1` does not get past a checksum that is missing or
  does not match. With no signature, though, the checksum is the **only**
  check: it shows that the download is complete, not that the zip is a
  genuine tingle release. That is why the release is still installed
  "UNVERIFIED".
- An install made this way has **no pinned key**. The next
  [`tingle update`](update.md) to a signed release pins one (see
  [Installs without a pinned key](update.md#installs-without-a-pinned-key)).

## Usage

```
tingle install
```

The command takes no options.

## What it changes

If `~/.bashrc` does not exist, it is created. Then tingle appends a blank line
followed by this block, where `/path/to/tingle` is the folder tingle lives in
(for example `~/.tingle` or wherever you cloned it):

```
# >>> tingle >>>
export PATH="/path/to/tingle/bin:$PATH"
source "/path/to/tingle/completions/tingle.bash"
# <<< tingle <<<
```

Nothing else in `~/.bashrc` is touched: tingle only ever writes or rewrites
its own block, between the `# >>> tingle >>>` and `# <<< tingle <<<` markers.
The rest of the file is never rewritten or removed.

When it finishes, it prints:

```
tingle installed. Run 'source /home/you/.bashrc' or restart your shell to start using it.
```

## Running it again

Running `tingle install` more than once is safe. What happens depends on
where the existing block points:

- **Same folder:** if `~/.bashrc` already contains the tingle block and it
  points to the folder you are running tingle from, the file is left
  unchanged and tingle prints:

  ```
  tingle is already installed in /home/you/.bashrc
  ```

- **Moved or reinstalled elsewhere:** if the block points to a different
  folder (for example, you moved your clone or reinstalled tingle in a new
  location), tingle rewrites the block in place so it points to the new
  folder, and prints:

  ```
  tingle install updated in /home/you/.bashrc (now pointing to /new/path/to/tingle). Run 'source /home/you/.bashrc' or restart your shell to pick it up.
  ```

In both cases, the rest of `~/.bashrc` is never touched.

## Check that it worked

1. Reload your shell configuration, or open a new terminal:

   ```
   source ~/.bashrc
   ```

2. Run `tingle` with no arguments. You should see the list of available
   commands.
3. Type `tingle`, then a space, then press **Tab**. Bash should suggest the
   available command names.

## Updating

To upgrade tingle later, run `tingle update`. It updates a web install to a
newer release, and a cloned repository with `git pull --ff-only`. See the
[`update` guide](update.md) for details.

## Uninstalling

To remove the tingle block from `~/.bashrc`, run `tingle uninstall`. See the
[`uninstall` guide](uninstall.md) for details.
