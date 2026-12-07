#!/usr/bin/env bash
#
# lock.sh - Sourced helper library holding the write lock of an install root,
# shared by `tingle update` (install/update.sh) and the module write paths
# (install/module.sh).
#
# This file only defines functions and two empty globals: it sets no shell
# options and runs nothing when sourced. Bash 3.2 compatible.
#
# Protocol: the lock is <root>/.tingle-update.lock/, taken with an atomic
# mkdir, with the owner's pid written to "pid" inside it. The name is the one
# `tingle update` has always used, so an already-released `tingle update`
# also serializes against module writes. A lock is never waited for.
#
# A lock is stale when it has no pid file, its pid is not all digits, or the
# process it names is gone (kill -0; a live process of another user, which
# kill -0 cannot signal, still holds it). A stale lock is cleared by an atomic
# rename to <lock>.stale.<$$>, which is then deleted, so that when two
# processes judge the same lock stale only one clearer wins the rename; each
# clearer then retries the mkdir. A clearer that finds, after its rename, a pid
# other than the one it judged stale has renamed a fresh lock another clearer
# just took: it puts that lock back and retries, so it never deletes another
# process's fresh lock. Leftover <lock>.stale.* folders are removed once the
# lock is taken.
#
# mv and rm are called through PATH (never as absolute paths).
#
# Functions:
#
#   tingle_lock_take <root>
#     Tries once (plus the stale-lock retries) to take <root>/.tingle-update.lock/.
#     status 0: taken; TINGLE_LOCK_DIR is set to the lock path.
#     status 1: held by a running process; TINGLE_LOCK_HOLDER is set to its
#               pid. Prints nothing: the caller prints its own refusal.
#     status 2: could not be taken for another reason (the root is not
#               writable, the pid file cannot be written, the lock keeps
#               coming back). Prints nothing.
#     Before clearing a stale lock it calls the caller-supplied hook
#     `tingle_lock_on_stale <lock> <old pid, or empty>` when that function is
#     defined, so each caller keeps its own warning text.
#
#   tingle_lock_release
#     Removes TINGLE_LOCK_DIR when this process holds it (its pid file holds
#     $$), then clears the variable. Safe to call twice, and when no lock was
#     taken.
#

TINGLE_LOCK_DIR=""
# shellcheck disable=SC2034  # read by the callers after a busy refusal
TINGLE_LOCK_HOLDER=""

# tingle_lock_pid <lock>
# Prints the all-digit pid recorded in <lock>/pid, or nothing.
tingle_lock_pid() {
    local lock="$1" pid=""
    if [ -f "$lock/pid" ] && [ ! -L "$lock/pid" ]; then
        pid="$(cat "$lock/pid" 2>/dev/null || true)"
    fi
    case "$pid" in
        ''|*[!0-9]*) pid="" ;;
    esac
    printf '%s' "$pid"
}

# tingle_lock_pid_alive <pid>
# Succeeds when process <pid> exists. kill -0 fails with EPERM for a live
# process of another user (pid 1, for example): that one is alive too.
tingle_lock_pid_alive() {
    local LC_ALL=C err
    if err="$(kill -0 "$1" 2>&1)"; then
        return 0
    fi
    case "$err" in
        *[Nn]ot\ permitted*) return 0 ;;
    esac
    return 1
}

# tingle_lock_clear_stale_leftovers <lock>
# Removes every <lock>.stale.* folder left by an interrupted clearer.
tingle_lock_clear_stale_leftovers() {
    local lock="$1" leftover
    for leftover in "$lock".stale.*; do
        if [ -e "$leftover" ] || [ -L "$leftover" ]; then
            rm -rf -- "$leftover" 2>/dev/null || true
        fi
    done
}

tingle_lock_take() {
    local root="$1" lock pid attempt stale
    lock="$root/.tingle-update.lock"
    TINGLE_LOCK_HOLDER=""
    for attempt in 1 2 3; do
        if mkdir "$lock" 2>/dev/null; then
            if ! printf '%s\n' "$$" > "$lock/pid" 2>/dev/null; then
                rm -rf -- "$lock" 2>/dev/null || true
                return 2
            fi
            TINGLE_LOCK_DIR="$lock"
            tingle_lock_clear_stale_leftovers "$lock"
            return 0
        fi
        if [ ! -e "$lock" ] && [ ! -L "$lock" ]; then
            # mkdir failed with no lock in the way: the holder just released
            # it (retry), or the root cannot be written (give up below).
            continue
        fi
        pid="$(tingle_lock_pid "$lock")"
        if [ -n "$pid" ] && tingle_lock_pid_alive "$pid"; then
            # shellcheck disable=SC2034  # read by the caller
            TINGLE_LOCK_HOLDER="$pid"
            return 1
        fi
        if [ "$attempt" -eq 3 ]; then
            break
        fi
        if declare -F tingle_lock_on_stale >/dev/null 2>&1; then
            tingle_lock_on_stale "$lock" "$pid"
        fi
        stale="$lock.stale.$$"
        rm -rf -- "$stale" 2>/dev/null || true
        # Only one clearer wins the rename; a loser just retries the mkdir.
        if mv -- "$lock" "$stale" 2>/dev/null; then
            if [ "$(tingle_lock_pid "$stale")" != "$pid" ]; then
                # What was renamed is not the lock judged stale: a faster
                # clearer already took a fresh one. Put it back and retry, so
                # the loop sees its live holder and refuses.
                if [ ! -e "$lock" ] && [ ! -L "$lock" ] \
                    && mv -- "$stale" "$lock" 2>/dev/null; then
                    continue
                fi
            fi
            rm -rf -- "$stale" 2>/dev/null || true
        fi
    done
    return 2
}

tingle_lock_release() {
    local lock="$TINGLE_LOCK_DIR"
    TINGLE_LOCK_DIR=""
    if [ -z "$lock" ]; then
        return 0
    fi
    if [ "$(tingle_lock_pid "$lock")" = "$$" ]; then
        rm -rf -- "$lock" 2>/dev/null || true
    fi
    return 0
}
