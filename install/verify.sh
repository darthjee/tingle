#!/usr/bin/env bash
#
# verify.sh - Sourced helper library that verifies the signature of a tingle
# release zip (see scripts/release_cli.sh sign).
#
# This file only defines functions: it sets no shell options (no set -e/-u)
# and runs nothing when sourced. Bash 3.2 compatible. Sourced by:
#   - install/installer.sh:     "$SCRIPT_DIR/verify.sh" (its sibling). It
#                               only checks TINGLE_VERIFIED_RELEASE_KEY with
#                               tingle_key_is_valid; install/update.sh (also
#                               sourced by the installer) relies on the same
#                               function in update mode.
#   - shell/update/executor.sh: "<tingle root>/install/verify.sh", i.e. the
#                               installed copy, never the one in the zip
#                               being verified
#
# Not sourced by install/bootstrap.sh: this file ships inside the zip that
# bootstrap.sh verifies, so bootstrap.sh carries its own inline copy of the
# `ssh-keygen -Y verify` call (same namespace, same allowed_signers line).
# Keep the two in step.
#
# Signature format: a detached SSH signature (ssh-keygen -Y sign) with the
# fixed namespace "tingle-release", made by an Ed25519 key. A key line is one
# OpenSSH public key line, "ssh-ed25519 <base64> [comment]", as found in
# install/release_key.pub and in tingle.json's "release_key" pin.
#
# Dependencies: ssh-keygen (OpenSSH 8.0 or later, for -Y verify), mktemp.
#
# Functions:
#
#   tingle_key_is_valid <key line>
#     status: 0 when <key line> is a single "ssh-ed25519 <base64> [comment]"
#             line with no control character, non-zero otherwise. Prints
#             nothing.
#
#   tingle_key_fingerprint <key line>
#     stdout: the key's SHA256 fingerprint ("SHA256:<base64>"), alone on one
#             line, from `ssh-keygen -lf` on a temp file holding the key line.
#     status: non-zero (message on stderr) when ssh-keygen is missing or the
#             key line is not a valid Ed25519 public key line.
#
#   tingle_verify_zip <zip> <sig> <key line>
#     Runs
#       ssh-keygen -Y verify -f <allowed_signers> -I tingle-release \
#         -n tingle-release -s <sig> < <zip>
#     against a temp allowed_signers file holding the single line
#     "tingle-release <key line>". Temp files are always removed.
#     status: 0 only on a valid signature by <key line> in namespace
#             tingle-release;
#             1 on any verification failure (bad or missing signature,
#               tampered zip, wrong key, wrong namespace, invalid key line;
#               ssh-keygen's own output is discarded, the caller reports);
#             2 when ssh-keygen is missing or too old for -Y verify, after
#               printing "ssh-keygen (OpenSSH 8.0 or later) is required to
#               verify the release" on stderr.

TINGLE_SIGN_NAMESPACE="tingle-release"

tingle_key_is_valid() {
    local key="$1"
    local LC_ALL=C
    # No control character (newline, CR, tab...): the line is written to an
    # allowed_signers file and to tingle.json.
    case "$key" in
        *[[:cntrl:]]*) return 1 ;;
    esac
    # Exactly: type, base64 blob, optional comment.
    case "$key" in
        'ssh-ed25519 '?*) ;;
        *) return 1 ;;
    esac
    local blob="${key#ssh-ed25519 }"
    blob="${blob%% *}"
    [ -n "$blob" ] || return 1
    case "$blob" in
        *[!A-Za-z0-9+/=]*) return 1 ;;
    esac
    return 0
}

tingle_ssh_keygen_missing() {
    echo "ssh-keygen (OpenSSH 8.0 or later) is required to verify the release" >&2
}

tingle_key_fingerprint() {
    local key="$1"
    local tmp out fp status=0
    if ! command -v ssh-keygen >/dev/null 2>&1; then
        tingle_ssh_keygen_missing
        return 1
    fi
    if ! tingle_key_is_valid "$key"; then
        echo "tingle_key_fingerprint: not an ssh-ed25519 public key line" >&2
        return 1
    fi
    tmp="$(mktemp)" || return 1
    printf '%s\n' "$key" > "$tmp" || status=1
    if [ "$status" -eq 0 ]; then
        out="$(ssh-keygen -lf "$tmp" 2>/dev/null)" || status=1
    fi
    rm -f "$tmp"
    if [ "$status" -ne 0 ]; then
        echo "tingle_key_fingerprint: ssh-keygen could not read the key" >&2
        return 1
    fi
    # "256 SHA256:<base64> <comment> (ED25519)"
    fp="${out#* }"
    fp="${fp%% *}"
    case "$fp" in
        SHA256:?*) printf '%s\n' "$fp" ;;
        *)
            echo "tingle_key_fingerprint: unexpected ssh-keygen output: $out" >&2
            return 1
            ;;
    esac
}

tingle_verify_zip() {
    local zip="$1" sig="$2" key="$3"
    local allowed out status=0
    if ! command -v ssh-keygen >/dev/null 2>&1; then
        tingle_ssh_keygen_missing
        return 2
    fi
    [ -f "$zip" ] && [ -f "$sig" ] || return 1
    tingle_key_is_valid "$key" || return 1

    allowed="$(mktemp)" || return 1
    if ! printf '%s %s\n' "$TINGLE_SIGN_NAMESPACE" "$key" > "$allowed"; then
        rm -f "$allowed"
        return 1
    fi
    out="$(ssh-keygen -Y verify -f "$allowed" -I "$TINGLE_SIGN_NAMESPACE" \
        -n "$TINGLE_SIGN_NAMESPACE" -s "$sig" < "$zip" 2>&1)" || status=1
    rm -f "$allowed"

    if [ "$status" -ne 0 ]; then
        # OpenSSH before 8.0 has no -Y: fail closed with a clear message.
        case "$out" in
            *"illegal option"*|*"unknown option"*|*"invalid option"*)
                tingle_ssh_keygen_missing
                return 2
                ;;
        esac
        return 1
    fi
    return 0
}
