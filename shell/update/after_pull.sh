#!/usr/bin/env bash
#
# after_pull.sh - What `tingle update --prune-images` runs on a git checkout
# once `git pull --ff-only` succeeded: executor.sh execs this freshly pulled
# script in place of `bin/tingle install`. It runs `bin/tingle install`, then
# removes the local core images tagged with another release than the one in
# shell/linux/VERSION (install/core_images.sh).
#
# Usage:
#   after_pull.sh
#
# Exit codes:
#   0             - Installed, and the old core images removed (or none).
#   install's     - `bin/tingle install` failed: its status, nothing removed.
#   1             - Installed, but Docker is unavailable or an image could not
#                   be removed. The pull and the install stay applied.
#
# Dependencies: <tingle root>/bin/tingle, install/core_images.sh (and
# install/docker.sh), docker, jq.
#
set -euo pipefail

TINGLE_FOLDER="$(cd "$(dirname "$0")/../.." && pwd)"

# A failure exits here with its status: nothing is removed then.
"$TINGLE_FOLDER/bin/tingle" install

# shellcheck source=SCRIPTDIR/../../install/core_images.sh disable=SC1091
. "$TINGLE_FOLDER/install/core_images.sh"

tag="$(cat "$TINGLE_FOLDER/shell/linux/VERSION" 2>/dev/null)" || tag=""
status=0
core_prune_images "$TINGLE_FOLDER" "$tag" 0 || status=$?
exit "$status"
