#!/usr/bin/env bash
#
# bootstrap.sh - Web-install entry point for tingle, meant to be fetched
# fresh from `main` and piped straight into bash:
#
#   curl -fsSL https://raw.githubusercontent.com/darthjee/tingle/main/install/bootstrap.sh | bash
#
# Downloads the pinned release zip (tingle-<tag>.zip), its checksum
# (tingle-<tag>.zip.sha256) and its detached signature (tingle-<tag>.zip.sig)
# from GitHub Releases, checks the zip against the checksum, verifies the
# signature against the release public key embedded below, unpacks the zip
# into a disposable work directory, and hands off to the installer shipped
# inside the zip (install/installer.sh), which pins the key in tingle.json.
#
# Kept deliberately small and boring: this is the only script ever run
# blindly via `curl | bash`, so its surface must stay easy to audit. It
# cannot source install/verify.sh (that file is inside the zip it is about
# to verify), so it carries a minimal inline copy of the verify call and of
# the sha256 helper (install/manifest.sh's tingle_sha256).
#
# Trust: the embedded key arrives through the same channel as this script,
# so a first install is trust-on-first-use unless the user compares the
# fingerprint printed in the prompt (or TINGLE_RELEASE_KEY_FINGERPRINT) with
# one obtained out of band. Every later `tingle update` is verified against
# the key pinned at install time. The .sha256 comes from the same GitHub
# Release as the zip, so it is an integrity check only: it catches a
# corrupted or truncated download, not a swapped release. Authentication is
# the .sig; on the TINGLE_ALLOW_UNSIGNED=1 path the checksum is the only
# check.
#
# Flow:
#   1. Require curl, unzip, bash, ssh-keygen (OpenSSH 8.0 or later) and
#      sha256sum or shasum.
#   2. Compute the embedded key's fingerprint. When
#      TINGLE_RELEASE_KEY_FINGERPRINT is set and differs, abort (even with
#      TINGLE_ASSUME_YES).
#   3. Print the URL and the fingerprint, then confirm (y/N on /dev/tty).
#   4. Download the zip and its .sha256 and check the zip's hash against the
#      first field of the .sha256's first line, before the .sig and before
#      unzipping. A .sha256 that can't be downloaded ("could not download the
#      checksum <url>.sha256 (HTTP <status>); nothing was changed") or a hash
#      that doesn't match ("checksum mismatch for tingle-<version>.zip
#      (expected '<expected>', got '<actual>'); nothing was changed") aborts,
#      also under TINGLE_ALLOW_UNSIGNED=1.
#   5. Download the .sig. A .sig that can't be downloaded aborts ("could not
#      download the signature <url> (HTTP <status>); nothing was changed")
#      unless TINGLE_ALLOW_UNSIGNED=1, which installs unverified and pins no
#      key. On an HTTP 404 the message ends with a hint that releases made
#      before signing have no .sig and that TINGLE_ALLOW_UNSIGNED=1 installs
#      one unverified. Verify the zip (ssh-keygen -Y verify, namespace
#      tingle-release) before unzipping; a failure aborts ("signature
#      verification failed for tingle-<version>.zip; nothing was changed").
#      Then unzip and, when the zip was verified, require its VERSION to equal
#      the requested version (an unsigned zip installed under
#      TINGLE_ALLOW_UNSIGNED=1 is not checked).
#   6. exec install/installer.sh with TINGLE_REPO, TINGLE_VERSION and, when
#      verified, TINGLE_VERIFIED_RELEASE_KEY (the key line used).
#
# Env vars:
#   TINGLE_REPO        - GitHub "owner/repo" to install from.
#                         Default: darthjee/tingle
#   TINGLE_VERSION      - Release tag to install (plain X.Y.Z, no "v" prefix).
#                         Default: pinned literal below.
#   TINGLE_ASSUME_YES  - When set (to any value), skips the y/N confirmation
#                         prompt. Meant as a one-off prefix, e.g.:
#                           TINGLE_ASSUME_YES=1 curl -fsSL ... | bash
#                         not something you export permanently. It never
#                         skips a fingerprint mismatch.
#   TINGLE_RELEASE_KEY_FINGERPRINT
#                      - Optional "SHA256:..." fingerprint the embedded
#                         release key must match.
#   TINGLE_ALLOW_UNSIGNED
#                      - "1" installs a release that has no .sig (pre-signing
#                         versions), unverified and without a pinned key. An
#                         invalid signature is never accepted, and the
#                         .sha256 check is never skipped.
#
# Test-only hook (NOT user-facing; do not document it elsewhere):
#   TINGLE_RELEASE_BASE_URL - Default: https://github.com/<repo>/releases/download
#
# Dependencies: curl, unzip, bash, ssh-keygen (OpenSSH 8.0 or later),
# sha256sum or shasum, mktemp.
#
set -euo pipefail

REPO="${TINGLE_REPO:-darthjee/tingle}"
VERSION="${TINGLE_VERSION:-0.10.0}"
# The release public key: the same line as install/release_key.pub.
RELEASE_KEY="ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIG4tiSkRA3cIOKBJaMpyHiBdyAo8MMEDnUnaEbxpIo3/ tingle-release"
NAMESPACE="tingle-release"

for tool in curl unzip bash ssh-keygen; do
    if ! command -v "$tool" >/dev/null 2>&1; then
        if [ "$tool" = "ssh-keygen" ]; then
            echo "bootstrap.sh: ssh-keygen (OpenSSH 8.0 or later) is required" \
                "to verify the release" >&2
        else
            echo "bootstrap.sh: required tool '$tool' not found on PATH" >&2
        fi
        exit 1
    fi
done
if ! command -v sha256sum >/dev/null 2>&1 \
    && ! command -v shasum >/dev/null 2>&1; then
    echo "bootstrap.sh: sha256sum or shasum is required to verify the release" \
        "download" >&2
    exit 1
fi

# Prints the lowercase hex sha256 of <file> (sha256sum, else shasum -a 256).
zip_sha256() {
    local out
    if command -v sha256sum >/dev/null 2>&1; then
        out="$(sha256sum < "$1")" || return 1
    else
        out="$(shasum -a 256 < "$1")" || return 1
    fi
    printf '%s\n' "${out%% *}"
}

# Downloads <url> into <out> and prints the HTTP status. file:// (test hook)
# reports none, so a successful curl is a 200 and a failed one a 404; any
# other failed curl is a 000.
fetch_status() {
    local status
    if status="$(curl -L -sS -o "$2" -w '%{http_code}' "$1")"; then
        [ "$status" = "000" ] && status=200
    else
        case "$1" in
            file://*) status=404 ;;
            *) status=000 ;;
        esac
    fi
    printf '%s\n' "$status"
}

WORK="$(mktemp -d)"
cleanup() {
    rm -rf "$WORK"
}
trap cleanup EXIT

printf '%s\n' "$RELEASE_KEY" > "$WORK/release_key.pub"
FINGERPRINT="$(ssh-keygen -lf "$WORK/release_key.pub" | awk '{ print $2 }')"
case "$FINGERPRINT" in
    SHA256:?*) ;;
    *)
        echo "bootstrap.sh: could not compute the release key fingerprint" >&2
        exit 1
        ;;
esac

if [ -n "${TINGLE_RELEASE_KEY_FINGERPRINT:-}" ] \
    && [ "$TINGLE_RELEASE_KEY_FINGERPRINT" != "$FINGERPRINT" ]; then
    echo "bootstrap.sh: release key fingerprint mismatch: expected" \
        "$TINGLE_RELEASE_KEY_FINGERPRINT, this script carries $FINGERPRINT;" \
        "nothing was changed" >&2
    exit 1
fi

BASE_URL="${TINGLE_RELEASE_BASE_URL:-https://github.com/$REPO/releases/download}"
ZIP_NAME="tingle-$VERSION.zip"
URL="$BASE_URL/$VERSION/$ZIP_NAME"
echo "This will download and install tingle from:"
echo "  $URL"
echo "Release signing key fingerprint:"
echo "  $FINGERPRINT"
if [ -z "${TINGLE_RELEASE_KEY_FINGERPRINT:-}" ]; then
    echo "(trust on first use: compare it with a fingerprint you got out of" \
        "band, or set TINGLE_RELEASE_KEY_FINGERPRINT)"
fi

if [ -z "${TINGLE_ASSUME_YES:-}" ]; then
    if ! printf '%s' "Proceed? [y/N] " > /dev/tty 2>/dev/null; then
        echo "bootstrap.sh: no /dev/tty available to confirm; re-run with" \
            "TINGLE_ASSUME_YES=1 to skip the prompt" >&2
        exit 1
    fi

    read -r reply < /dev/tty
    case "$reply" in
        y|Y|yes|YES) ;;
        *)
            echo "Aborted."
            exit 1
            ;;
    esac
fi

ZIP="$WORK/tingle.zip"
SUM="$WORK/tingle.zip.sha256"
SIG="$WORK/tingle.zip.sig"

curl -f -fsSL -o "$ZIP" "$URL"

# Integrity: the .sha256 comes from the same release as the zip, so it only
# catches corruption; authentication is the .sig below. Never skipped.
SUM_STATUS="$(fetch_status "$URL.sha256" "$SUM")"
if [ "$SUM_STATUS" != "200" ]; then
    echo "bootstrap.sh: could not download the checksum $URL.sha256 (HTTP" \
        "$SUM_STATUS); nothing was changed" >&2
    exit 1
fi
# curl may not create the file for an empty body: that is an empty hash.
EXPECTED_SUM=""
if [ -f "$SUM" ]; then
    EXPECTED_SUM="$(awk 'NR == 1 { print $1; exit }' "$SUM")"
fi
ACTUAL_SUM="$(zip_sha256 "$ZIP")" || ACTUAL_SUM=""
if [ -z "$EXPECTED_SUM" ] || [ "$EXPECTED_SUM" != "$ACTUAL_SUM" ]; then
    echo "bootstrap.sh: checksum mismatch for $ZIP_NAME (expected" \
        "'$EXPECTED_SUM', got '$ACTUAL_SUM'); nothing was changed" >&2
    exit 1
fi

SIG_STATUS="$(fetch_status "$URL.sig" "$SIG")"

VERIFIED_KEY=""
if [ "$SIG_STATUS" != "200" ]; then
    if [ "${TINGLE_ALLOW_UNSIGNED:-}" != "1" ]; then
        HINT=""
        if [ "$SIG_STATUS" = "404" ]; then
            HINT=" (releases made before signing have no .sig: set"
            HINT="$HINT TINGLE_ALLOW_UNSIGNED=1 to install one unverified)"
        fi
        echo "bootstrap.sh: could not download the signature $URL.sig (HTTP" \
            "$SIG_STATUS); nothing was changed$HINT" >&2
        exit 1
    fi
    echo "bootstrap.sh: warning: no signature for $ZIP_NAME (HTTP" \
        "$SIG_STATUS); installing it UNVERIFIED because" \
        "TINGLE_ALLOW_UNSIGNED=1, and pinning no release key" >&2
else
    printf '%s %s\n' "$NAMESPACE" "$RELEASE_KEY" > "$WORK/allowed_signers"
    if ! VERIFY_OUT="$(ssh-keygen -Y verify -f "$WORK/allowed_signers" \
        -I "$NAMESPACE" -n "$NAMESPACE" -s "$SIG" < "$ZIP" 2>&1)"; then
        case "$VERIFY_OUT" in
            *"illegal option"*|*"unknown option"*|*"invalid option"*)
                echo "bootstrap.sh: ssh-keygen (OpenSSH 8.0 or later) is" \
                    "required to verify the release" >&2
                ;;
            *)
                echo "bootstrap.sh: signature verification failed for" \
                    "$ZIP_NAME; nothing was changed" >&2
                ;;
        esac
        exit 1
    fi
    VERIFIED_KEY="$RELEASE_KEY"
    echo "Signature verified ($FINGERPRINT)"
fi

unzip -q "$ZIP" -d "$WORK/tree"

if [ -n "$VERIFIED_KEY" ]; then
    ZIP_VERSION=""
    if [ -f "$WORK/tree/VERSION" ]; then
        ZIP_VERSION="$(head -n 1 "$WORK/tree/VERSION")"
    fi
    if [ "$ZIP_VERSION" != "$VERSION" ]; then
        echo "bootstrap.sh: $ZIP_NAME carries VERSION '$ZIP_VERSION', expected" \
            "'$VERSION'; nothing was changed" >&2
        exit 1
    fi
    export TINGLE_VERIFIED_RELEASE_KEY="$VERIFIED_KEY"
else
    unset TINGLE_VERIFIED_RELEASE_KEY
fi

export TINGLE_REPO="$REPO" TINGLE_VERSION="$VERSION"
exec "$WORK/tree/install/installer.sh"
