#!/usr/bin/env bash
#
# core_images.sh - Sourced helper library of `tingle update --prune-images`:
# selects and removes the local images of the core repositories
# (darthjee/tingle, darthjee/tingle_rubycritic, darthjee/tingle_js_complexity,
# darthjee/tingle_php_complexity) tagged with another release than the
# installed one. Used by shell/update/executor.sh, install/update.sh and
# shell/update/after_pull.sh.
#
# This file only defines functions: it sets no shell options and runs nothing
# when sourced, apart from sourcing install/docker.sh from its own folder.
# Sourcing it twice is harmless. Bash 3.2 compatible (no associative arrays,
# no mapfile) and safe under `set -euo pipefail`.
#
# Usage (the whole interface; every other function is internal):
#
#   core_prune_images <install_root> <installed_tag> <dry_run>
#
#     <installed_tag>  the content of <install_root>/shell/linux/VERSION (under
#                      --check, the target version). Never removed.
#     <dry_run>        "1": remove nothing, print what would be removed. "0"
#                      or empty: remove.
#
#     1. Docker preflight (docker_preflight).
#     2. Candidates: the images of the four core repositories whose tag is
#        X.Y.Z or X.Y.Z-<suffix> and differs from <installed_tag>. Untagged
#        images and other tags are never candidates. With none, prints
#        "No old core image to remove".
#     3. A candidate is kept, with "tingle update: kept image <ref> (<reason>)"
#        on stderr, when its image ID is one an installed module declares in
#        the "images" of its module.json ("used by module <name>"; a malformed
#        list is ignored with a warning), or one a container uses, running or
#        not ("in use by a container").
#     4. The others are removed by tag with docker_remove_refs.
#
#     Returns 0 on success, 1 when Docker is unavailable, a removal fails, or
#     what is needed to decide cannot be read (nothing is removed then).
#
# Dependencies: docker, jq, install/docker.sh.
#

# shellcheck source=SCRIPTDIR/docker.sh
. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/docker.sh"

# core_warn <text...>
# Prints "tingle update: <text>" on stderr, sanitized.
core_warn() {
    docker_sanitize "tingle update: $*" >&2
}

# core_tag_is_release <tag>
# Succeeds when <tag> is X.Y.Z or X.Y.Z-<suffix>.
core_tag_is_release() {
    local LC_ALL=C re='^[0-9]+\.[0-9]+\.[0-9]+(-[0-9A-Za-z.-]+)?$'
    [[ "$1" =~ $re ]]
}

# core_module_name_is_valid <name>
# The module name rule of install/module.sh's module_name_is_valid.
core_module_name_is_valid() {
    local LC_ALL=C
    case "$1" in
        ''|[!a-z]*|*[!a-z0-9-]*) return 1 ;;
    esac
    return 0
}

# core_has_line <newline-separated lines> <line>
# Succeeds when <line> is one of the lines.
core_has_line() {
    case $'\n'"$1"$'\n' in
        *$'\n'"$2"$'\n'*) return 0 ;;
    esac
    return 1
}

# core_module_image_ids <install_root>
# Prints "<id>\t<name>" for each image that an installed module (a
# vendor/<name>/ folder with a valid name, never a symlink) declares and that
# resolves to a local image. An entry starting with "-" is never passed to
# Docker. Returns 1 when a list cannot be collected.
core_module_image_ids() {
    local root="$1" dir name ref id out status
    for dir in "$root"/vendor/*; do
        [ -d "$dir" ] && [ ! -L "$dir" ] || continue
        name="${dir##*/}"
        core_module_name_is_valid "$name" || continue
        out="$(mktemp "${TMPDIR:-/tmp}/tingle-images.XXXXXX")" || return 1
        status=0
        docker_read_images "$dir/module.json" > "$out" 2>/dev/null || status=$?
        if [ "$status" -eq 2 ]; then
            core_warn "ignoring malformed images list of module $name"
        elif [ "$status" -eq 0 ]; then
            while IFS= read -r -d '' ref; do
                case "$ref" in -*) continue ;; esac
                if id="$(docker_image_id "$ref")"; then
                    printf '%s\t%s\n' "$id" "$name"
                fi
            done < "$out"
        fi
        rm -f -- "$out"
    done
    return 0
}

core_prune_images() {
    local root="$1" installed="$2" dry_run="${3:-}"
    local listing repo tag id ref mid name used_by modules containers
    local candidates=""
    local -a refs=()

    docker_preflight "tingle update" || return 1
    # Without it, every release tag would be a candidate.
    if [ -z "$installed" ]; then
        core_warn "could not read the installed core tag; no image was removed"
        return 1
    fi
    if ! listing="$(docker_core_images)"; then
        core_warn "could not list the Docker images; no image was removed"
        return 1
    fi
    while IFS=$'\t' read -r repo tag id; do
        [ -n "$id" ] || continue
        core_tag_is_release "$tag" || continue
        [ "$tag" != "$installed" ] || continue
        candidates="$candidates$repo:$tag"$'\t'"$id"$'\n'
    done <<< "$listing"
    if [ -z "$candidates" ]; then
        echo "No old core image to remove"
        return 0
    fi
    candidates="$(printf '%s' "$candidates" | LC_ALL=C sort -u)"

    if ! modules="$(core_module_image_ids "$root")"; then
        core_warn "could not read the images of the installed modules; no image was removed"
        return 1
    fi
    if ! containers="$(docker_container_image_ids)"; then
        core_warn "could not list the Docker containers; no image was removed"
        return 1
    fi

    while IFS=$'\t' read -r ref id; do
        used_by=""
        while IFS=$'\t' read -r mid name; do
            if [ "$mid" = "$id" ]; then
                used_by="$name"
                break
            fi
        done <<< "$modules"
        if [ -n "$used_by" ]; then
            core_warn "kept image $ref (used by module $used_by)"
        elif core_has_line "$containers" "$id"; then
            core_warn "kept image $ref (in use by a container)"
        else
            refs+=("$ref")
        fi
    done <<< "$candidates"

    docker_remove_refs "tingle update" "$dry_run" ${refs[@]+"${refs[@]}"}
}
