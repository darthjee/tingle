# `tingle install`

Install tingle onto `PATH` and enable bash completion.

## What it does

`tingle install` wires tingle into your bash shell. It appends a small marker
block to `~/.bashrc` that adds tingle's `bin/` folder to your `PATH` and loads
tingle's bash completion script, so you can run `tingle` from anywhere and use
`tingle <TAB>` to complete command names.

## Prerequisites

- `bash`.
- `jq`, which `bin/tingle` needs to run (and which the completion script
  uses too).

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
zip is a genuine tingle release. This section covers only the web installer.
A cloned repository is not checked this way.

### Requirements

Besides `curl`, `unzip` and `bash`, the web installer needs `ssh-keygen`
from **OpenSSH 8.0 or later** to check the release signature. It comes
preinstalled on macOS and on almost every Linux system. If it is missing or
too old, the installer stops before downloading the release and prints:

```
ssh-keygen (OpenSSH 8.0 or later) is required to verify the release
```

Install or upgrade OpenSSH (for example the `openssh-client` package on
Debian and Ubuntu), then run the installer again.

### The signature check

Each tingle release has three files: the zip `tingle-<version>.zip`, its
checksum `tingle-<version>.zip.sha256`, and its signature
`tingle-<version>.zip.sig`. The installer script has the tingle release
public key built in. It downloads the zip and its signature and checks the
signature against that key. If the signature does not match, the installer
stops, installs nothing and prints:

```
signature verification failed for tingle-<version>.zip; nothing was changed
```

If the release has no signature, or the signature can't be downloaded, the
installer stops as well:

```
could not download the signature <url> (HTTP <status>); nothing was changed
```

Do not install that release by other means. Try again later, or pick
another release.

### The key fingerprint

The installer shows the **fingerprint** of the release key (a short
`SHA256:...` value) with its download URL, before the
`Proceed? [y/N]` prompt. Compare this value with a fingerprint for tingle
that you got from a source you trust.

To make the installer do the comparison, set
`TINGLE_RELEASE_KEY_FINGERPRINT` to the fingerprint you expect, as a one-off
prefix:

```
TINGLE_RELEASE_KEY_FINGERPRINT=SHA256:... curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | bash
```

If the release key does not match it, the installer stops and installs
nothing. This also happens when `TINGLE_ASSUME_YES` is set:
`TINGLE_ASSUME_YES` skips the question, but it never skips a fingerprint
mismatch.

### Trust on first use

The installer script, the key built into it and the release zip all come
from GitHub. A fingerprint for tingle is not yet published anywhere outside
GitHub, and the copy in the repository counts as GitHub too. So the
**first install is trust-on-first-use**. It catches a release zip that was
swapped on its own, but if someone controls everything you download from
GitHub, they could also swap the key. Comparing the fingerprint helps only
when your copy of it came from somewhere outside GitHub.

### The key is pinned

After a successful install, the installer saves the release key in the
`release_key` field of `~/.tingle/tingle.json`. This is the **pinned key**.
From then on, [`tingle update`](update.md) checks every new release against
the pinned key, not against a key that comes with the download. Leave this
field alone: if you edit or remove it, updates will not be checked
correctly. See
[Release signatures](update.md#release-signatures-web-installs) in the
`update` guide for how the pinned key is used and replaced.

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
