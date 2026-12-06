#!/bin/sh
# Entrypoint of the test images (python/Dockerfile, python/Dockerfile.bash32).
#
# docker-compose.yml runs the containers as the host user
# (HOST_UID:HOST_GID), which usually has no passwd entry in the image.
# Tools such as ssh-keygen refuse to run without one ("No user exists for
# uid N"), so append an entry for the current uid when it is missing, then
# run the given command. The images make /etc/passwd writable for this.
#
# Usage: test-entrypoint.sh <command> [args...]
# Dependencies: POSIX sh, id, grep.

uid="$(id -u)"
if ! grep -q "^[^:]*:[^:]*:${uid}:" /etc/passwd && [ -w /etc/passwd ]; then
  printf 'tingle-host:x:%s:%s:tingle host user:%s:/bin/sh\n' \
    "$uid" "$(id -g)" "${HOME:-/tmp}" >> /etc/passwd
fi

exec "$@"
