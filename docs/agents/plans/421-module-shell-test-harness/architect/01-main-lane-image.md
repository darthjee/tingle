# Main-lane image and compose service
Turn the existing `tingle_tests` image into the main lane: Debian, bash 5, GNU tools.

- `python/Dockerfile`: before switching to `USER tingle`, add `apt-get update && apt-get install -y --no-install-recommends jq openssl curl ca-certificates zip unzip && rm -rf /var/lib/apt/lists/*`. Do not install the Docker CLI, `git` or `wget`. Keep the non-root `tingle` user (uid 1000) and `CMD ["pytest"]`.
- `docker-compose.yml`, service `tingle_tests`: keep the current mounts (`./python:/app`, `./examples:/examples:ro`, `./scripts:/scripts:ro`). Add `.:/repo:ro`, `environment: TINGLE_REPO_ROOT=/repo` and `HOME=/tmp`, and `user: "${HOST_UID:-1000}:${HOST_GID:-1000}"`.
- Check that the base image's `jq` is 1.6 or newer. `python:3.11-slim` on Debian trixie ships 1.7.1; bookworm's 1.6 also passes.

## Files to Change
- `python/Dockerfile` — install the shell-test tools.
- `docker-compose.yml` — `/repo` mount, `TINGLE_REPO_ROOT`, `HOME`, `user:`.
