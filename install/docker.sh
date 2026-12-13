#!/usr/bin/env bash
#
# docker.sh - Sourced helper library of the Docker calls behind --prune-images:
# the preflight, the image lookups and the removal. Used by install/module.sh
# (`tingle module install/remove`) and install/core_images.sh (`tingle update`).
#
# This file only defines functions and DOCKER_TIMEOUT: it sets no shell options
# and runs nothing when sourced. Sourcing it twice is harmless. Bash 3.2
# compatible (no associative arrays, no mapfile) and safe under
# `set -euo pipefail`.
#
# Functions (every message passes through docker_sanitize; <who> is the
# caller's message prefix, such as "tingle update"):
#
#   docker_preflight <who>
#     Succeeds when the docker CLI is installed and `docker info` answers
#     within DOCKER_TIMEOUT seconds (10). macOS has no timeout(1): `docker
#     info` runs in the background under a watchdog that kills it. Otherwise
#     prints the "not installed" or "not running" refusal and returns 1.
#
#   docker_image_id <ref>
#     Prints the ID of the local image <ref>, or returns 1 when there is none.
#
#   docker_read_images <module_json>
#     Prints the entries of the "images" key of <module_json>, NUL-terminated,
#     from one jq call. Status 0: the key is absent (nothing printed) or a
#     valid list of non-empty strings; 2: the key is malformed (not an array,
#     or an entry that is not a non-empty string, or one that holds a NUL),
#     nothing printed; 1: the file is not a regular file (a symlink is never
#     read), cannot be read, is not valid JSON or is not an object: treat it as
#     "no images".
#
#   docker_container_image_ids
#     Prints, one per line, the IDs of the images the containers (running or
#     not) were created from: one `docker ps -a`, then one `docker image
#     inspect` of every distinct image it names. Returns 1 when `docker ps`
#     fails.
#
#   docker_core_images
#     Prints "<repo>\t<tag>\t<id>" for every local image of the four core
#     repositories (matched exactly, a docker.io/ prefix stripped), from one
#     `docker image ls`. Returns 1 when that call fails.
#
#   docker_remove_refs <who> <dry_run> <ref...>
#     Removes each <ref> with `docker image rm -- <ref>` (never -f, never
#     prune) and prints "Removed image <ref>"; with <dry_run> "1" (any value
#     but empty or "0") it deletes nothing and prints "Would remove image
#     <ref>". A failed removal
#     is reported on stderr and the function returns 1 at the end, after
#     trying the others.
#
# Dependencies: docker; jq (docker_read_images only).
#

# Seconds the `docker info` preflight may take.
DOCKER_TIMEOUT=10

# docker_sanitize <text>
# Prints <text> with every control character (C0, DEL, and C1 in its UTF-8
# encoding) replaced with "?", whatever the locale.
docker_sanitize() {
    local LC_ALL=C text="$1" c1=$'\xc2[\x80-\x9f]'
    text="${text//$c1/?}"
    text="${text//[[:cntrl:]]/?}"
    printf '%s\n' "$text"
}

docker_preflight() {
    local who="$1" pid ticks=0 limit=$((DOCKER_TIMEOUT * 10)) status=0
    if ! command -v docker >/dev/null 2>&1; then
        docker_sanitize "$who: --prune-images needs Docker, which is not installed; retry without --prune-images" >&2
        return 1
    fi
    docker info >/dev/null 2>&1 < /dev/null &
    pid=$!
    while kill -0 "$pid" 2>/dev/null; do
        if [ "$ticks" -ge "$limit" ]; then
            kill "$pid" 2>/dev/null || true
            wait "$pid" 2>/dev/null || true
            status=1
            break
        fi
        sleep 0.1
        ticks=$((ticks + 1))
    done
    if [ "$status" -eq 0 ]; then
        wait "$pid" 2>/dev/null || status=$?
    fi
    if [ "$status" -ne 0 ]; then
        docker_sanitize "$who: --prune-images needs Docker, which is not running; start it or retry without --prune-images" >&2
        return 1
    fi
    return 0
}

docker_image_id() {
    local id
    id="$(docker image inspect --format '{{.Id}}' -- "$1" 2>/dev/null < /dev/null)" || return 1
    id="${id%%$'\n'*}"
    [ -n "$id" ] || return 1
    printf '%s\n' "$id"
}

docker_read_images() {
    local file="$1" out status=0
    if [ -L "$file" ] || [ ! -f "$file" ] || [ ! -r "$file" ]; then
        return 1
    fi
    if ! out="$(mktemp "${TMPDIR:-/tmp}/tingle-images.XXXXXX")" || [ -z "$out" ]; then
        return 1
    fi
    # halt_error codes: 3 not an object, 4 malformed key. A jq failure (a
    # file that is not JSON, for one) exits with 2 or 5, so no clash.
    jq -j '
        if type != "object" then (null | halt_error(3))
        elif has("images") | not then empty
        elif (.images | type) != "array"
            or (any(.images[]; (type != "string") or (. == "")
                or (index("\u0000") != null)))
        then (null | halt_error(4))
        else .images[] + "\u0000" end' "$file" > "$out" 2>/dev/null || status=$?
    case "$status" in
        0) cat -- "$out" ;;
        4) status=2 ;;
        *) status=1 ;;
    esac
    rm -f -- "$out"
    return "$status"
}

docker_container_image_ids() {
    local out ref seen=$'\n'
    local -a refs=()
    out="$(docker ps -a --no-trunc --format '{{.Image}}' 2>/dev/null < /dev/null)" || return 1
    while IFS= read -r ref; do
        case "$ref" in ''|-*) continue ;; esac
        case "$seen" in *$'\n'"$ref"$'\n'*) continue ;; esac
        seen="$seen$ref"$'\n'
        refs+=("$ref")
    done <<< "$out"
    [ "${#refs[@]}" -gt 0 ] || return 0
    # A ref that is gone fails the call but the others are still printed.
    docker image inspect --format '{{.Id}}' -- "${refs[@]}" 2>/dev/null < /dev/null || true
}

docker_core_images() {
    local out repo tag id
    out="$(docker image ls --no-trunc --format '{{.Repository}}\t{{.Tag}}\t{{.ID}}' \
        2>/dev/null < /dev/null)" || return 1
    while IFS=$'\t' read -r repo tag id; do
        repo="${repo#docker.io/}"
        case "$repo" in
            darthjee/tingle|darthjee/tingle_rubycritic) ;;
            darthjee/tingle_js_complexity|darthjee/tingle_php_complexity) ;;
            *) continue ;;
        esac
        if [ -n "$tag" ] && [ -n "$id" ]; then
            printf '%s\t%s\t%s\n' "$repo" "$tag" "$id"
        fi
    done <<< "$out"
    return 0
}

docker_remove_refs() {
    local who="$1" dry_run="$2" ref status=0
    shift 2
    for ref in "$@"; do
        if [ -n "$dry_run" ] && [ "$dry_run" != "0" ]; then
            docker_sanitize "Would remove image $ref"
        elif docker image rm -- "$ref" >/dev/null 2>&1 < /dev/null; then
            docker_sanitize "Removed image $ref"
        else
            docker_sanitize "$who: could not remove image $ref; remove it with 'docker image rm $ref'" >&2
            status=1
        fi
    done
    return "$status"
}
