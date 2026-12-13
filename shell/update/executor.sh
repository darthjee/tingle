#!/usr/bin/env bash
#
# executor.sh - Updates tingle in place. A web install (one with
# tingle.json) goes to the latest stable release, or to a pinned one; a git
# checkout is fast-forwarded with `git pull --ff-only`.
#
# For a web install this is a deliberately thin command: it resolves the
# target version, downloads and verifies the release zip into a temp dir,
# then hands off to the NEW release's install/installer.sh in update mode,
# which does the actual replacement. The code being overwritten is therefore
# never the code doing the overwriting. For a git checkout, it pulls and then
# execs the freshly pulled bin/tingle install.
#
# Usage:
#   tingle update [--check] [--force] [--prune-images] [<version>]
#
# Inputs:
#   <version>          - Pin the target version: X.Y.Z or X.Y.Z-<suffix>, no
#                        "v" prefix. Skips the GitHub API. May be older than
#                        the installed version (downgrade) or a pre-release,
#                        but must be 0.4.0 or later. Refused on a git
#                        checkout (check out a tag yourself instead).
#   TINGLE_VERSION     - Same as <version>; the argument wins when both are
#                        given. Refused on a git checkout too.
#   --check            - Dry run: print the installed and target versions,
#                        and the locally edited shipped files when the
#                        install tracks hashes, then exit 0 without changing
#                        anything. On a git checkout: fetch, then print how
#                        many commits the branch is behind and ahead of its
#                        upstream, and exit 0 without pulling.
#   --force            - Go ahead even when shipped files were edited locally.
#                        Passed to the installer as TINGLE_UPDATE_FORCE=1.
#                        Refused on a git checkout.
#   --prune-images     - After a successful update, remove the local images of
#                        the core repositories (darthjee/tingle and
#                        darthjee/tingle_{rubycritic,js_complexity,
#                        php_complexity}) tagged with another release than the
#                        installed one, keeping those an installed module
#                        declares or a container uses (see
#                        install/core_images.sh). Allowed on a git checkout.
#                        Needs a running Docker, checked before anything else.
#                        With --check, only lists them. Passed to the installer
#                        as TINGLE_UPDATE_PRUNE_IMAGES=1; a target below 1.1.0,
#                        whose installer would ignore it, is refused.
#   TINGLE_ASSUME_YES  - When set (to any value), skip the y/N confirmation.
#                        Ignored on a git checkout, which never prompts. It
#                        never skips a TINGLE_RELEASE_KEY_FINGERPRINT mismatch.
#   TINGLE_RELEASE_KEY_FINGERPRINT
#                      - Optional "SHA256:..." fingerprint that a key about to
#                        be trusted (first pin or rotation) must match.
#   TINGLE_ALLOW_UNSIGNED
#                      - "1" accepts a target with no .sig (HTTP 404: an
#                        unsigned or pre-signing release), installed
#                        unverified, keeping the current pin. A .sig that is
#                        present is always verified; an invalid one is never
#                        accepted.
#
# Release signatures: every release zip ships a detached SSH signature
# <zip>.sig (ssh-keygen -Y, namespace tingle-release). The trust root is the
# "release_key" pin in tingle.json (install/verify.sh does the check):
#   - Pinned install: the .sig must verify against the pin. A missing .sig is
#     refused unless TINGLE_ALLOW_UNSIGNED=1.
#   - Unpinned install (made before signing, or by a hand-run installer): a
#     signed target is verified against its own install/release_key.pub
#     (trust on first use), whose fingerprint is shown before the prompt and
#     which is then pinned. An unsigned target is refused unless
#     TINGLE_ALLOW_UNSIGNED=1.
#   - Rotation: when a zip verified with the pinned key ships a different
#     install/release_key.pub, that new key becomes the pin.
#   - Anti-rollback: a signed zip's VERSION must equal the target (an
#     unsigned zip's too, when it ships a VERSION file), and a
#     target lower than the installed version is refused unless it was
#     pinned by the user (<version> or TINGLE_VERSION).
# The key to pin (first pin or rotation) reaches the new installer as
# TINGLE_VERIFIED_RELEASE_KEY; without it, update mode keeps the old pin.
# The pin is never taken from a zip that was not verified.
#
# Messages: "signature verification failed for tingle-<version>.zip; nothing
# was changed", "could not download the signature <url> (HTTP <status>);
# nothing was changed", "ssh-keygen (OpenSSH 8.0 or later) is required to
# verify the release".
#
# Flow, in order (every step before the handoff that fails exits non-zero
# with nothing changed):
#   0. --prune-images only: the Docker preflight (the docker CLI, then
#      `docker info` within 10 s), before anything is looked up or changed.
#   1. Detect the install: always the folder of the running bin/tingle. A
#      tingle.json means a web install (it wins when .git exists too);
#      otherwise a .git means a git checkout; otherwise the install is
#      unknown and refused.
#      Git checkout: refuse a pin or --force, require git, a clean tracked
#      tree (untracked files are fine), a branch (not a detached HEAD) with
#      an upstream; then `git fetch`. Behind 0: print "tingle is already up
#      to date (<branch>, <short sha>)" and exit 0. --check: print
#      "<branch>: <N> commit(s) behind, <M> ahead of <upstream>" and exit 0.
#      Otherwise `git pull --ff-only`, then exec <folder>/bin/tingle install
#      (with --prune-images, <folder>/shell/update/after_pull.sh, which runs
#      it and then removes the old core images). With --prune-images the "up
#      to date" and --check exits above also remove (--check: list) the old
#      core images. The installed tag is shell/linux/VERSION, except under
#      --check on a branch that is behind: there it is the upstream's
#      shell/linux/VERSION (the one the pull would bring), read from the
#      fetched objects, or the current file when that cannot be read.
#      Steps 2-6 below do not apply to a git checkout.
#      Web install: require curl, unzip, jq and ssh-keygen, validate the
#      pin, require a tingle.json passing tingle_json_check (with a valid
#      "release_key" when present) and a writable folder.
#   2. Resolve the target: the pin (validated before any network call), or
#      GET <api>/releases/latest (.tag_name), the latest stable release. The
#      target must be X.Y.Z[-suffix] and 0.4.0 or later (1.1.0 or later
#      with --prune-images, refused before any network call for a pin). The
#      lookup is
#      unauthenticated: GITHUB_TOKEN is not supported, so tingle never
#      handles a secret. A network failure, a rate limit (HTTP 403/429) or
#      an unexpected response aborts with a hint to pin a version, which
#      skips the lookup.
#   3. Up to date / rollback / --check: when the installed version equals
#      the target, print "tingle is already up to date (<version>)" and exit
#      0. An installed version of "unknown" is always out of date. A target
#      lower than the installed version that the user did not pin is
#      refused. --check prints "<installed> → <target>" and the edited
#      shipped files, then exits 0. With --prune-images, the "up to date"
#      exit also removes the old core images (--check: lists them, on either
#      exit, taking the target as the installed tag).
#   4. Download and verify: fetch <base>/<version>/tingle-<version>.zip, its
#      .sha256 and its .sig into a `mktemp -d` dir, check the hash (integrity
#      only), verify the signature (see "Release signatures"), unzip,
#      require install/installer.sh to exist and be executable, then check
#      VERSION.
#      A 404 on the zip prints "release <version> not found in <repo>". A
#      .sha256 that can't be downloaded, a hash that doesn't match the zip,
#      or a signature failure aborts and deletes the download (the whole
#      temp dir) with nothing changed.
#   5. Confirm: print the release key status (pinned, first pin with its
#      fingerprint, rotation, or unverified), then a y/N prompt on /dev/tty,
#      skipped by TINGLE_ASSUME_YES. Without a /dev/tty, abort with a hint to
#      set TINGLE_ASSUME_YES. Declining deletes the download.
#   6. Hand off: exec <tmp>/install/installer.sh with
#      TINGLE_UPDATE_TARGET=<folder>, TINGLE_UPDATE_CLEANUP=1,
#      TINGLE_REPO=<repo from tingle.json>, TINGLE_VERSION=<target>,
#      TINGLE_UPDATE_FORCE=1 when --force was given,
#      TINGLE_UPDATE_PRUNE_IMAGES=1 when --prune-images was given (the new
#      installer removes the old core images after the update), and
#      TINGLE_VERIFIED_RELEASE_KEY=<key> on a first pin or a rotation.
#
# Safety rule S1: this script sets NO trap (an exec drops traps anyway).
# Every failure after `mktemp -d` removes the temp dir itself before exiting,
# and the exec is the very last thing that runs. Since bin/tingle, main.sh
# and this script all exec, no process is reading a script inside the
# install folder after the handoff. TINGLE_UPDATE_CLEANUP=1 makes the
# installer remove the temp dir when it finishes or fails.
#
# Exit codes:
#   0           - Already up to date, or --check.
#   1           - With --prune-images, after "already up to date" or --check:
#                 an image could not be removed, or the images or containers
#                 could not be listed (nothing is updated either way).
#   installer's - Web install after the handoff: this script execs the
#                 installer, so the exit status is the installer's own: 0
#                 when the update completed, non-zero when it refused or
#                 failed (among others: locally edited shipped files without
#                 --force, or the update lock held by another run).
#   install's   - Git checkout after a successful pull: the exit status of
#                 the exec'd `bin/tingle install` (with --prune-images, of
#                 after_pull.sh: see its header).
#   non-zero    - Any refusal or failure before the handoff: unknown
#                 install, corrupt tingle.json, folder not writable, invalid
#                 pin, pin below 0.4.0, release not found, network failure
#                 or rate limit, missing or mismatched checksum, missing or
#                 invalid signature, fingerprint mismatch, unpinned
#                 rollback, VERSION mismatch, ssh-keygen missing, bad zip,
#                 declined confirmation, no /dev/tty without
#                 TINGLE_ASSUME_YES. On a git checkout: a pin or --force,
#                 git missing, uncommitted tracked changes, detached HEAD, no
#                 upstream, failed fetch, failed `git pull --ff-only`. With
#                 --prune-images: Docker missing or not running, or a target
#                 below 1.1.0.
#
# Test-only hooks (NOT user-facing; do not document them elsewhere). They let
# a local folder, a file:// URL or `python3 -m http.server` stand in for
# GitHub:
#   TINGLE_RELEASE_API_URL   - Default: https://api.github.com/repos/<repo>
#   TINGLE_RELEASE_BASE_URL  - Default: https://github.com/<repo>/releases/download
#
# Dependencies: <tingle root>/install/manifest.sh, install/verify.sh,
# install/docker.sh and install/core_images.sh (the installed copies, never
# the ones in the downloaded zip). Web install: curl, unzip, jq, sha256sum or
# shasum, ssh-keygen (OpenSSH 8.0 or later). Git checkout: git only.
# --prune-images also needs docker (and jq, to read the modules' images).
#
set -euo pipefail

TINGLE_FOLDER="$(cd "$(dirname "$0")/../.." && pwd)"

# shellcheck source=SCRIPTDIR/../../install/manifest.sh disable=SC1091
. "$TINGLE_FOLDER/install/manifest.sh"
# shellcheck source=SCRIPTDIR/../../install/verify.sh disable=SC1091
. "$TINGLE_FOLDER/install/verify.sh"
# shellcheck source=SCRIPTDIR/../../install/docker.sh disable=SC1091
. "$TINGLE_FOLDER/install/docker.sh"
# shellcheck source=SCRIPTDIR/../../install/core_images.sh disable=SC1091
. "$TINGLE_FOLDER/install/core_images.sh"

# The first release whose installer honours TINGLE_UPDATE_PRUNE_IMAGES.
PRUNE_IMAGES_MIN_VERSION=1.1.0

usage() {
    echo "usage: tingle update [--check] [--force] [--prune-images] [<version>]" >&2
}

CHECK=0
FORCE=0
PRUNE=0
PIN_ARG=""
HAVE_PIN_ARG=0
for arg in "$@"; do
    case "$arg" in
        --check) CHECK=1 ;;
        --force) FORCE=1 ;;
        --prune-images) PRUNE=1 ;;
        -*)
            echo "tingle update: unknown option '$arg'" >&2
            usage
            exit 1
            ;;
        *)
            if [ "$HAVE_PIN_ARG" -eq 1 ]; then
                echo "tingle update: unexpected argument '$arg'" >&2
                usage
                exit 1
            fi
            PIN_ARG="$arg"
            HAVE_PIN_ARG=1
            ;;
    esac
done

if [ "$HAVE_PIN_ARG" -eq 1 ]; then
    PIN="$PIN_ARG"
else
    PIN="${TINGLE_VERSION:-}"
fi

# Succeeds when $1 is X.Y.Z or X.Y.Z-<suffix> (E6) and is 0.4.0 or later
# (E2); otherwise prints why on stderr and fails. Any 0.4.0-<suffix> counts
# as 0.4.0 for the floor.
validate_version() {
    local version="$1" core major minor
    if ! [[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$ ]]; then
        echo "tingle update: invalid version '$version' (expected X.Y.Z or" \
            "X.Y.Z-<suffix>, with no 'v' prefix)" >&2
        return 1
    fi
    core="${version%%-*}"
    major="${core%%.*}"
    minor="${core#*.}"
    minor="${minor%%.*}"
    # 10# forces base 10, so a leading zero is not read as octal. The patch
    # number never matters for a X.4.0 floor.
    if [ "$((10#$major))" -eq 0 ] && [ "$((10#$minor))" -lt 4 ]; then
        echo "tingle update can only install 0.4.0 or later" >&2
        return 1
    fi
}

# Succeeds when version $1 is lower than version $2 (both already passed
# validate_version). X.Y.Z compare numerically; with equal X.Y.Z, a
# pre-release (X.Y.Z-<suffix>) is lower than the release, and two suffixes
# compare as strings.
version_lt() {
    local a="$1" b="$2" a_core b_core a_suffix b_suffix i x y
    local -a a_parts b_parts
    a_core="${a%%-*}"
    b_core="${b%%-*}"
    IFS=. read -r -a a_parts <<< "$a_core"
    IFS=. read -r -a b_parts <<< "$b_core"
    for i in 0 1 2; do
        x="${a_parts[$i]}"
        y="${b_parts[$i]}"
        if [ "$((10#$x))" -lt "$((10#$y))" ]; then
            return 0
        fi
        if [ "$((10#$x))" -gt "$((10#$y))" ]; then
            return 1
        fi
    done
    a_suffix="${a#"$a_core"}"
    b_suffix="${b#"$b_core"}"
    [ "$a_suffix" = "$b_suffix" ] && return 1
    [ -z "$a_suffix" ] && return 1
    [ -z "$b_suffix" ] && return 0
    [[ "$a_suffix" < "$b_suffix" ]]
}

# With --prune-images, refuses (exit 1) a target $1 whose installer would
# ignore TINGLE_UPDATE_PRUNE_IMAGES without a message.
require_prune_target() {
    if [ "$PRUNE" -eq 1 ] && version_lt "$1" "$PRUNE_IMAGES_MIN_VERSION"; then
        echo "tingle update: --prune-images requires a target version" \
            "$PRUNE_IMAGES_MIN_VERSION or later" >&2
        exit 1
    fi
}

# --- Core images (--prune-images) --------------------------------------------

# prune_core_images <dry_run> [<tag>]
# Removes (dry_run 1: lists) the old core images, <tag> being the installed
# one (default: the content of shell/linux/VERSION), then exits with that
# status. Only used where nothing is handed off.
prune_core_images() {
    local dry_run="$1" tag="${2:-}" status=0
    if [ -z "$tag" ]; then
        tag="$(cat "$TINGLE_FOLDER/shell/linux/VERSION" 2>/dev/null)" || tag=""
    fi
    core_prune_images "$TINGLE_FOLDER" "$tag" "$dry_run" || status=$?
    exit "$status"
}

# --- Git checkout update path -----------------------------------------------

# Updates a git checkout of tingle with `git pull --ff-only`, then execs the
# freshly pulled `bin/tingle install`. Never returns: it exits or execs. Git
# always runs as `git -C "$TINGLE_FOLDER"`; the script never cd's. There is
# no confirmation prompt here, and TINGLE_ASSUME_YES is ignored.
git_update() {
    local branch upstream behind ahead sha target_tag

    if [ -n "$PIN" ]; then
        echo "tingle update: $TINGLE_FOLDER is a git checkout; version pins" \
            "are not supported there. Check out a tag yourself instead, e.g." \
            "'git -C $TINGLE_FOLDER checkout $PIN'" >&2
        exit 1
    fi

    if [ "$FORCE" -eq 1 ]; then
        echo "tingle update: --force is not supported on a git checkout" \
            "($TINGLE_FOLDER)" >&2
        exit 1
    fi

    if ! command -v git >/dev/null 2>&1; then
        echo "tingle update: required tool 'git' not found on PATH" >&2
        exit 1
    fi

    # Tracked files only: untracked files do not make the tree dirty.
    if ! git -C "$TINGLE_FOLDER" diff --quiet \
        || ! git -C "$TINGLE_FOLDER" diff --cached --quiet; then
        echo "tingle update: $TINGLE_FOLDER has uncommitted changes; commit" \
            "or stash them, then re-run; nothing was changed" >&2
        exit 1
    fi

    if ! branch="$(git -C "$TINGLE_FOLDER" symbolic-ref -q --short HEAD)"; then
        echo "tingle update: $TINGLE_FOLDER is on a detached HEAD; check out" \
            "a branch, then re-run; nothing was changed" >&2
        exit 1
    fi

    if ! upstream="$(git -C "$TINGLE_FOLDER" rev-parse --abbrev-ref \
        --symbolic-full-name '@{u}' 2>/dev/null)"; then
        echo "tingle update: branch '$branch' in $TINGLE_FOLDER has no" \
            "upstream; set one with 'git branch --set-upstream-to', then" \
            "re-run; nothing was changed" >&2
        exit 1
    fi

    # With an upstream set, a bare fetch uses the upstream's remote. Git's own
    # error goes through to stderr.
    if ! git -C "$TINGLE_FOLDER" fetch; then
        echo "tingle update: could not fetch $upstream in $TINGLE_FOLDER;" \
            "nothing was changed" >&2
        exit 1
    fi

    behind="$(git -C "$TINGLE_FOLDER" rev-list --count 'HEAD..@{u}')"
    ahead="$(git -C "$TINGLE_FOLDER" rev-list --count '@{u}..HEAD')"

    if [ "$behind" -eq 0 ]; then
        sha="$(git -C "$TINGLE_FOLDER" rev-parse --short HEAD)"
        echo "tingle is already up to date ($branch, $sha)"
        if [ "$PRUNE" -eq 1 ]; then
            prune_core_images "$CHECK"
        fi
        exit 0
    fi

    if [ "$CHECK" -eq 1 ]; then
        echo "$branch: $behind commit(s) behind, $ahead ahead of $upstream"
        if [ "$PRUNE" -eq 1 ]; then
            # The real run prunes after the pull, so the upstream's tag counts
            # as the installed one. Empty falls back to the current file.
            target_tag="$(git -C "$TINGLE_FOLDER" show \
                '@{u}:shell/linux/VERSION' 2>/dev/null)" || target_tag=""
            prune_core_images 1 "$target_tag"
        fi
        exit 0
    fi

    # ff-only never merges, so a failure leaves the working tree untouched.
    if ! git -C "$TINGLE_FOLDER" pull --ff-only; then
        echo "tingle update: git pull --ff-only failed in $TINGLE_FOLDER (has" \
            "the branch diverged from $upstream?); nothing was changed" >&2
        exit 1
    fi

    # Nothing may run between the pull and these execs: the pull may have
    # replaced this very script. after_pull.sh is the pulled one, so it can
    # prune once `bin/tingle install` is done.
    if [ "$PRUNE" -eq 1 ]; then
        exec "$TINGLE_FOLDER/shell/update/after_pull.sh"
    fi
    exec "$TINGLE_FOLDER/bin/tingle" install
}

# --- 0. Docker preflight (--prune-images) -----------------------------------

# Before anything is looked up, downloaded or changed.
if [ "$PRUNE" -eq 1 ]; then
    docker_preflight "tingle update" || exit 1
fi

# --- 1. Detect the install (E3, E14, E11) -----------------------------------

TINGLE_JSON="$TINGLE_FOLDER/tingle.json"

echo "Updating tingle in $TINGLE_FOLDER"

# tingle.json wins when both it and .git exist.
if [ ! -e "$TINGLE_JSON" ]; then
    if [ -e "$TINGLE_FOLDER/.git" ]; then
        git_update
    fi
    echo "tingle update: can't tell how tingle was installed in" \
        "$TINGLE_FOLDER (no tingle.json and not a git checkout); nothing" \
        "was changed" >&2
    exit 1
fi

# --- Web install path -------------------------------------------------------

for tool in curl unzip jq ssh-keygen; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        if [ "$tool" = "ssh-keygen" ]; then
            echo "tingle update: ssh-keygen (OpenSSH 8.0 or later) is" \
                "required to verify the release" >&2
        else
            echo "tingle update: required tool '$tool' not found on PATH" >&2
        fi
        exit 1
    fi
done

# A pin is validated before any network call (E6, E2).
if [ -n "$PIN" ]; then
    validate_version "$PIN" || exit 1
    require_prune_target "$PIN"
fi

if ! tingle_json_check "$TINGLE_JSON"; then
    echo "tingle update: $TINGLE_JSON is corrupt (it can't be parsed, or" \
        "'version', 'repo' or 'manifest' is missing); nothing was changed" >&2
    exit 1
fi
INSTALLED="$(jq -r '.version | tostring' "$TINGLE_JSON")"
REPO="$(jq -r '.repo | tostring' "$TINGLE_JSON")"

# The pinned release key ("" on an unpinned install).
if ! PINNED_KEY="$(tingle_json_release_key "$TINGLE_JSON")" \
    || { [ -n "$PINNED_KEY" ] && ! tingle_key_is_valid "$PINNED_KEY"; }; then
    echo "tingle update: $TINGLE_JSON is corrupt ('release_key' is not an" \
        "ssh-ed25519 public key line); nothing was changed" >&2
    exit 1
fi

if [ ! -w "$TINGLE_FOLDER" ]; then
    echo "tingle update: the install folder $TINGLE_FOLDER is not writable" >&2
    exit 1
fi

# --- 2. Resolve the target (E2, E6, E8, E10) --------------------------------

API_URL="${TINGLE_RELEASE_API_URL:-https://api.github.com/repos/$REPO}"
BASE_URL="${TINGLE_RELEASE_BASE_URL:-https://github.com/$REPO/releases/download}"

PIN_HINT="pin a version to skip the lookup, e.g. 'tingle update X.Y.Z'"

if [ -n "$PIN" ]; then
    TARGET="$PIN"
else
    # No auth header: tingle never handles a GitHub token. The body and the
    # HTTP status are captured together (status on the last line) so that no
    # temp file is needed here.
    if ! response="$(curl -sS -w '\n%{http_code}' "$API_URL/releases/latest")"; then
        echo "tingle update: could not reach $API_URL to find the latest" \
            "release (network failure); $PIN_HINT" >&2
        exit 1
    fi
    status="${response##*$'\n'}"
    body="${response%$'\n'*}"
    # file:// (test hooks) reports no HTTP status: a successful curl is a 200.
    if [ "$status" = "000" ]; then
        status=200
    fi
    case "$status" in
        200) ;;
        403|429)
            echo "tingle update: the GitHub API rate limit was hit (HTTP" \
                "$status) while looking up the latest release; $PIN_HINT" >&2
            exit 1
            ;;
        *)
            echo "tingle update: unexpected response (HTTP $status) from" \
                "$API_URL/releases/latest; $PIN_HINT" >&2
            exit 1
            ;;
    esac
    TARGET="$(printf '%s\n' "$body" | jq -r '.tag_name // empty' 2>/dev/null)" || TARGET=""
    if [ -z "$TARGET" ] || [ "$TARGET" = "null" ]; then
        echo "tingle update: could not read the latest release's tag_name" \
            "from $API_URL/releases/latest; $PIN_HINT" >&2
        exit 1
    fi
    validate_version "$TARGET" || exit 1
    require_prune_target "$TARGET"
fi

# --- 3. Up to date and --check (E4) -----------------------------------------

# "unknown" (a standalone install) is always out of date.
if [ "$INSTALLED" != "unknown" ] && [ "$INSTALLED" = "$TARGET" ]; then
    echo "tingle is already up to date ($TARGET)"
    if [ "$PRUNE" -eq 1 ]; then
        prune_core_images "$CHECK"
    fi
    exit 0
fi

echo "$INSTALLED → $TARGET"

# Anti-rollback: only a version the user pinned may be lower than the
# installed one (an "unknown" install has nothing to compare with).
if [ -z "$PIN" ] && [ "$INSTALLED" != "unknown" ] \
    && validate_version "$INSTALLED" 2>/dev/null \
    && version_lt "$TARGET" "$INSTALLED"; then
    echo "tingle update: the target $TARGET is older than the installed" \
        "$INSTALLED; refusing a rollback that was not asked for (pin it," \
        "e.g. 'tingle update $TARGET', to downgrade); nothing was changed" >&2
    exit 1
fi

if [ "$CHECK" -eq 1 ]; then
    if tingle_json_tracks_hashes "$TINGLE_JSON"; then
        edited=""
        while IFS= read -r entry; do
            hash="${entry%%  *}"
            path="${entry#*  }"
            case "$path" in
                ""|/*|..|../*|*/..|*/../*) continue ;;
            esac
            file="$TINGLE_FOLDER/$path"
            if [ ! -f "$file" ] || [ -L "$file" ]; then
                continue
            fi
            current="$(tingle_sha256 "$file")" || continue
            if [ "$current" != "$hash" ]; then
                edited="$edited  $path"$'\n'
            fi
        done < <(tingle_json_entries "$TINGLE_JSON")
        if [ -n "$edited" ]; then
            echo "Locally edited shipped files (use --force to overwrite them):"
            printf '%s' "$edited"
        fi
    fi
    # Release images are tagged with the tingle version.
    if [ "$PRUNE" -eq 1 ]; then
        prune_core_images 1 "$TARGET"
    fi
    exit 0
fi

# The prompt (step 5) comes after the download, but a missing /dev/tty is
# caught here, before any network call.
# The group makes 2>/dev/null also hide the error from opening /dev/tty.
if [ -z "${TINGLE_ASSUME_YES:-}" ] && ! { : > /dev/tty; } 2>/dev/null; then
    echo "tingle update: no /dev/tty available to confirm; re-run with" \
        "TINGLE_ASSUME_YES=1 to skip the prompt" >&2
    exit 1
fi

# --- 4. Download and verify (E7, E8, E9, E9b) -------------------------------

# S1: no trap here. Every failure from now on goes through fail, which
# removes the temp dir itself before exiting.
WORK="$(mktemp -d)"

fail() {
    rm -rf "$WORK"
    echo "tingle update: $*" >&2
    exit 1
}

# fetch <url> <dest>: downloads <url> into <dest> and prints the HTTP status
# ("200" on success). A curl failure prints "000", or "404" for a file:// URL
# (a missing local file); file:// reports no status, so success is a 200.
fetch() {
    local url="$1" dest="$2" code
    if code="$(curl -L -sS -o "$dest" -w '%{http_code}' "$url")"; then
        if [ "$code" = "000" ]; then
            code=200
        fi
    else
        case "$url" in
            file://*) code=404 ;;
            *) code=000 ;;
        esac
    fi
    printf '%s\n' "$code"
}

ZIP_NAME="tingle-$TARGET.zip"
ZIP_URL="$BASE_URL/$TARGET/$ZIP_NAME"
ZIP="$WORK/$ZIP_NAME"

status="$(fetch "$ZIP_URL" "$ZIP")"
case "$status" in
    200) ;;
    404)
        rm -rf "$WORK"
        echo "release $TARGET not found in $REPO" >&2
        exit 1
        ;;
    403|429)
        fail "the GitHub rate limit was hit (HTTP $status) while downloading" \
            "$ZIP_URL; try again later"
        ;;
    000)
        fail "could not download $ZIP_URL (network failure); nothing was changed"
        ;;
    *)
        fail "unexpected response (HTTP $status) while downloading $ZIP_URL;" \
            "nothing was changed"
        ;;
esac

status="$(fetch "$ZIP_URL.sha256" "$ZIP.sha256")"
if [ "$status" != "200" ]; then
    fail "could not download the checksum $ZIP_URL.sha256 (HTTP $status);" \
        "nothing was changed"
fi

expected="$(awk 'NR == 1 { print $1; exit }' "$ZIP.sha256")"
actual="$(tingle_sha256 "$ZIP")" || actual=""
if [ -z "$expected" ] || [ "$expected" != "$actual" ]; then
    fail "checksum mismatch for $ZIP_NAME (expected '$expected', got" \
        "'$actual'); the download was deleted and nothing was changed"
fi

# Signature. The .sha256 above comes from the same place as the zip: it
# checks integrity, not authenticity. The signature is checked against a key
# that did not come with this download (the pin), except on a first pin.
SIG="$ZIP.sig"
VERIFIED=0
VERIFY_KEY=""
# The key handed to the installer as the new pin ("" keeps the old pin).
NEW_PIN=""
KEY_NOTE=""

# check_new_key <key line>: sets NEW_FINGERPRINT to the fingerprint of a key
# about to be trusted, and fails when TINGLE_RELEASE_KEY_FINGERPRINT is set
# and differs (TINGLE_ASSUME_YES does not matter). Never call it in $(...):
# fail must exit this shell.
NEW_FINGERPRINT=""
check_new_key() {
    NEW_FINGERPRINT="$(tingle_key_fingerprint "$1")" \
        || fail "the release key shipped in $ZIP_NAME is not valid; nothing" \
            "was changed"
    if [ -n "${TINGLE_RELEASE_KEY_FINGERPRINT:-}" ] \
        && [ "$TINGLE_RELEASE_KEY_FINGERPRINT" != "$NEW_FINGERPRINT" ]; then
        fail "release key fingerprint mismatch: expected" \
            "$TINGLE_RELEASE_KEY_FINGERPRINT, $ZIP_NAME carries" \
            "$NEW_FINGERPRINT; nothing was changed"
    fi
}

status="$(fetch "$ZIP_URL.sig" "$SIG")"
if [ "$status" = "200" ]; then
    if [ -n "$PINNED_KEY" ]; then
        VERIFY_KEY="$PINNED_KEY"
    else
        # Unpinned install: trust on first use of the key the zip ships. It
        # is pinned only if the zip verifies with it.
        if unzip -p "$ZIP" install/release_key.pub > "$WORK/shipped_key.pub" \
            2>/dev/null; then
            VERIFY_KEY="$(head -n 1 "$WORK/shipped_key.pub")"
        fi
        if ! tingle_key_is_valid "$VERIFY_KEY"; then
            fail "signature verification failed for $ZIP_NAME (it ships no" \
                "valid install/release_key.pub); nothing was changed"
        fi
    fi
    verify_status=0
    tingle_verify_zip "$ZIP" "$SIG" "$VERIFY_KEY" || verify_status=$?
    case "$verify_status" in
        0) VERIFIED=1 ;;
        2) fail "ssh-keygen (OpenSSH 8.0 or later) is required to verify the" \
            "release; nothing was changed" ;;
        *) fail "signature verification failed for $ZIP_NAME; nothing was" \
            "changed" ;;
    esac
elif [ "$status" = "404" ] && [ "${TINGLE_ALLOW_UNSIGNED:-}" = "1" ]; then
    KEY_NOTE="WARNING: $ZIP_NAME is not signed; installing it UNVERIFIED"
    KEY_NOTE="$KEY_NOTE because TINGLE_ALLOW_UNSIGNED=1"
else
    fail "could not download the signature $ZIP_URL.sig (HTTP $status);" \
        "nothing was changed"
fi

if ! unzip -q "$ZIP" -d "$WORK"; then
    fail "$ZIP_NAME could not be unzipped; nothing was changed"
fi

if [ ! -f "$WORK/install/installer.sh" ] || [ ! -x "$WORK/install/installer.sh" ]; then
    fail "$ZIP_NAME has no executable install/installer.sh; nothing was changed"
fi

# Anti-rollback: VERSION is covered by the signature, so a signed zip of
# another version served under this target's URL is caught here. Unsigned
# (pre-signing) zips have no VERSION.
zip_version=""
if [ -f "$WORK/VERSION" ]; then
    zip_version="$(head -n 1 "$WORK/VERSION")"
fi
if { [ "$VERIFIED" -eq 1 ] || [ -f "$WORK/VERSION" ]; } \
    && [ "$zip_version" != "$TARGET" ]; then
    fail "$ZIP_NAME carries VERSION '$zip_version', expected '$TARGET';" \
        "nothing was changed"
fi

if [ "$VERIFIED" -eq 1 ]; then
    if [ -z "$PINNED_KEY" ]; then
        NEW_PIN="$VERIFY_KEY"
        check_new_key "$NEW_PIN"
        KEY_NOTE="Release key (not pinned yet, trust on first use; it will be"
        KEY_NOTE="$KEY_NOTE pinned now): $NEW_FINGERPRINT"
    else
        # Rotation: a zip verified with the pinned key may ship a new key.
        shipped_key=""
        if [ -f "$WORK/install/release_key.pub" ]; then
            shipped_key="$(head -n 1 "$WORK/install/release_key.pub")"
        fi
        if [ -n "$shipped_key" ] && [ "$shipped_key" != "$PINNED_KEY" ]; then
            if ! tingle_key_is_valid "$shipped_key"; then
                fail "$ZIP_NAME ships an invalid install/release_key.pub;" \
                    "nothing was changed"
            fi
            old_fingerprint="$(tingle_key_fingerprint "$PINNED_KEY")" \
                || fail "could not read the pinned release key; nothing was changed"
            NEW_PIN="$shipped_key"
            check_new_key "$NEW_PIN"
            KEY_NOTE="Release key rotation (signed by the pinned key):"
            KEY_NOTE="$KEY_NOTE $old_fingerprint → $NEW_FINGERPRINT"
        else
            KEY_NOTE="Signature verified with the pinned release key:"
            KEY_NOTE="$KEY_NOTE $(tingle_key_fingerprint "$PINNED_KEY" || true)"
        fi
    fi
fi

# --- 5. Confirmation --------------------------------------------------------

[ -n "$KEY_NOTE" ] && echo "$KEY_NOTE"

if [ -z "${TINGLE_ASSUME_YES:-}" ]; then
    # The group makes 2>/dev/null also hide the error from opening /dev/tty.
    if ! { printf '%s' "Proceed? [y/N] " > /dev/tty; } 2>/dev/null; then
        fail "no /dev/tty available to confirm; re-run with" \
            "TINGLE_ASSUME_YES=1 to skip the prompt"
    fi

    reply=""
    read -r reply < /dev/tty || true
    case "$reply" in
        y|Y|yes|YES) ;;
        *)
            rm -rf "$WORK"
            echo "Aborted."
            exit 1
            ;;
    esac
fi

# --- 6. Hand off (S1) -------------------------------------------------------

# The installer's EXIT trap removes $WORK (TINGLE_UPDATE_CLEANUP=1). Nothing
# may run after this exec.
# Only --force may reach the installer as TINGLE_UPDATE_FORCE=1.
if [ "$FORCE" -eq 1 ]; then
    export TINGLE_UPDATE_FORCE=1
else
    unset TINGLE_UPDATE_FORCE
fi
# Likewise, only --prune-images may make the installer prune.
if [ "$PRUNE" -eq 1 ]; then
    export TINGLE_UPDATE_PRUNE_IMAGES=1
else
    unset TINGLE_UPDATE_PRUNE_IMAGES
fi
# Only a key vouched for by this run's verification may become the pin.
if [ -n "$NEW_PIN" ]; then
    export TINGLE_VERIFIED_RELEASE_KEY="$NEW_PIN"
else
    unset TINGLE_VERIFIED_RELEASE_KEY
fi
TINGLE_UPDATE_TARGET="$TINGLE_FOLDER" TINGLE_UPDATE_CLEANUP=1 \
TINGLE_REPO="$REPO" TINGLE_VERSION="$TARGET" \
exec "$WORK/install/installer.sh"
